
import os
import json

from dotenv import load_dotenv
from google import genai
from google.genai import types
from groq import Groq
from openai import OpenAI

from app.schemas.analysis import RequirementAnalysis


# ==================================================
# 1. ENVIRONMENT CONFIGURATION
# ==================================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

GEMINI_MODEL = "gemini-3.1-flash-lite"
GROQ_MODEL = "openai/gpt-oss-20b"
OPENROUTER_MODEL = "openrouter/free"


# ==================================================
# 2. INITIALIZE CLIENTS
# ==================================================

gemini_client = (
    genai.Client(api_key=GEMINI_API_KEY)
    if GEMINI_API_KEY else None
)

groq_client = (
    Groq(
        api_key=GROQ_API_KEY,
        max_retries=0,
        timeout=60.0
    )
    if GROQ_API_KEY else None
)

openrouter_client = (
    OpenAI(
        api_key=OPENROUTER_API_KEY,
        base_url="https://openrouter.ai/api/v1",
        max_retries=0,
        timeout=60.0
    )
    if OPENROUTER_API_KEY else None
)


# ==================================================
# 3. CLASSIFICATION INSTRUCTIONS
# ==================================================

SYSTEM_PROMPT = """
You are BriefReady, an expert project requirements analyst.

Analyse the client's original project request.

CLASSIFY REQUIREMENTS INTO:

1. Confirmed:
Explicitly and clearly stated by the client.

2. Unclear:
Mentioned by the client but lacking sufficient detail.

3. Missing:
Important information needed for the requested project
but not provided by the client.

STRICT RULES:

- Never invent client statements or requirements.
- Confirmed and Unclear source_quote must be exact text
  copied from the original client request.
- Missing source_quote must be null.
- Additional context is not an original client quote.
- Never treat assumptions as confirmed.
- Include only relevant missing requirements.
- Avoid duplicate requirements.
- Keep explanations concise.
- Ask clarification questions for Unclear and Missing items.
- Priority must be High, Medium or Low.
- Confidence must be between 0 and 1.
- Use the correct status for every category.
- Use empty arrays when a category has no items.
- Include no more than 5 items in each category.

Return only data matching the supplied JSON schema.
"""


# ==================================================
# 4. BUILD USER PROMPT
# ==================================================

def build_user_prompt(
    project_name: str,
    original_request: str,
    additional_context: str | None,
    domain: str
) -> str:

    return f"""
Project Name: {project_name}
Domain: {domain}

Original Client Request:
{original_request}

Additional Context:
{additional_context or "None provided."}

Analyse the original request.

Identify:
- Confirmed requirements
- Unclear requirements
- Missing requirements

Keep each explanation and question short.
Use exact quotes from the original request only.
Do not exceed 5 items in each category.
"""


# ==================================================
# 5. GEMINI PRIMARY
# ==================================================

def analyse_with_gemini(user_prompt: str) -> str:

    if not gemini_client:
        raise RuntimeError("Gemini API key is not configured.")

    response = gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"{SYSTEM_PROMPT}\n\n{user_prompt}",
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=RequirementAnalysis,
            max_output_tokens=2500,
            temperature=0.1
        )
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    return response.text


# ==================================================
# 6. GROQ BACKUP
# ==================================================

def analyse_with_groq(user_prompt: str) -> str:

    if not groq_client:
        raise RuntimeError("Groq API key is not configured.")

    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
        reasoning_effort="low",
        temperature=0.1,
        max_completion_tokens=2500
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("Groq returned an empty response.")

    return result


# ==================================================
# 7. OPENROUTER BACKUP
# ==================================================

def analyse_with_openrouter(user_prompt: str) -> str:

    if not openrouter_client:
        raise RuntimeError("OpenRouter API key is not configured.")

    response = openrouter_client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
        max_tokens=2500
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("OpenRouter returned an empty response.")

    return result


# ==================================================
# 8. VALIDATE THE CLASSIFICATION
# ==================================================

def validate_analysis(
    result: str,
    original_request: str
) -> RequirementAnalysis:

    try:
        analysis_data = json.loads(result)

    except json.JSONDecodeError as error:
        raise ValueError(
            f"AI returned invalid JSON: {error}"
        ) from error

    analysis = RequirementAnalysis.model_validate(analysis_data)

    categories = {
        "confirmed": "Confirmed",
        "unclear": "Unclear",
        "missing": "Missing"
    }

    seen_requirements = set()

    for category, expected_status in categories.items():

        items = getattr(analysis, category)

        if len(items) > 5:
            raise ValueError(
                f"Too many items in {category}."
            )

        for item in items:

            if item.status != expected_status:
                raise ValueError(
                    f"Incorrect status in {category}: "
                    f"{item.requirement}"
                )

            # Reject duplicate requirements
            normalized_requirement = item.requirement.strip().casefold()

            if normalized_requirement in seen_requirements:
                raise ValueError(
                    f"Duplicate requirement: {item.requirement}"
                )

            seen_requirements.add(normalized_requirement)

            # Confirmed and Unclear require exact source quotes
            if expected_status in ["Confirmed", "Unclear"]:

                if not item.source_quote:
                    raise ValueError(
                        f"Source quote missing: {item.requirement}"
                    )

                if item.source_quote not in original_request:
                    raise ValueError(
                        f"Invalid source quote: {item.requirement}"
                    )

            # Missing requirements cannot have source quotes
            else:

                if item.source_quote is not None:
                    raise ValueError(
                        "Missing requirements must have null source_quote."
                    )

    return analysis


# ==================================================
# 9. MAIN ANALYSIS FUNCTION
# ==================================================

def analyse_requirements(
    project_name: str,
    original_request: str,
    additional_context: str | None = None,
    domain: str = "Other"
) -> RequirementAnalysis:

    user_prompt = build_user_prompt(
        project_name,
        original_request,
        additional_context,
        domain
    )

    # Provider order: Gemini -> Groq -> OpenRouter
    providers = [
        ("Gemini", analyse_with_gemini),
        ("Groq", analyse_with_groq),
        ("OpenRouter", analyse_with_openrouter)
    ]

    analysis = None
    errors = []

    # Try each provider only when the previous one fails
    for provider_name, provider_function in providers:

        try:
            print(f"Trying provider: {provider_name}")

            result = provider_function(user_prompt)

            if not result:
                raise ValueError("Empty AI response.")

            # Validate before accepting the provider's response
            analysis = validate_analysis(
                result,
                original_request
            )

            print(f"Analysis successful with {provider_name}")
            break

        except Exception as error:

            print(
                f"{provider_name} failed: "
                f"{type(error).__name__}: {error}"
            )

            errors.append(
                f"{provider_name}: "
                f"{type(error).__name__}: {error}"
            )

    if analysis is None:
        raise RuntimeError(
            "All configured AI providers failed. "
            + " | ".join(errors)
        )

    return analysis
