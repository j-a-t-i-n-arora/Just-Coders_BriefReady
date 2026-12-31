import os
import json
from typing import Any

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

4. Contradictions:
Two or more requirements that directly conflict with
each other and cannot reasonably be satisfied together.

5. Potential Conflicts:
Two or more requirements that can reasonably be satisfied
together, but may create implementation trade-offs,
technical challenges, resource constraints or competing
priorities.

CONTRADICTION DETECTION RULES:

- Identify only genuine contradictions.
- Both requirements must be fundamentally incompatible.
- Do not classify different but compatible requirements
  as contradictions.
- Do not confuse implementation difficulty with impossibility.
- Do not invent conflicting statements.
- Do not classify a requirement and its clarification
  as contradictory when they can coexist.
- A contradiction can exist between statements in the
  original request or additional context.
- If both conflicting statements are from the original
  request, provide their exact source quotes.
- Source quotes must be exact continuous substrings.
- If a statement comes only from additional context,
  its source quote must be null.
- Explain clearly why the requirements cannot reasonably
  be satisfied together.
- Generate one neutral clarification question.
- Never choose one requirement on behalf of the client.
- Do not duplicate the same contradiction.
- Include no more than 10 contradictions.
- If no genuine contradiction exists, return an empty array.

POTENTIAL CONFLICT RULES:

- Identify requirements that can coexist but may require
  a technical or practical trade-off.
- Examples include visual richness versus page speed,
  low development cost versus advanced functionality,
  and extensive features versus a short delivery timeline.
- Do not classify these as genuine contradictions.
- Explain what needs to be balanced or optimized.
- Generate one neutral clarification question where useful.
- Never assume that a trade-off makes either requirement
  impossible.
- Do not invent conflicts.
- Do not duplicate the same potential conflict.
- Include no more than 10 potential conflicts.
- If no potential conflicts exist, return an empty array.

IMPORTANT DISTINCTION:

A requirement pair must not appear in both categories.

If requirements are genuinely incompatible, put them in
Contradictions.

If requirements can coexist but require balancing,
put them in Potential Conflicts.

If requirements are compatible without a meaningful
conflict, do not include them in either category.

STRICT CLASSIFICATION RULES:

- Never invent facts or client statements.
- Confirmed and Unclear source_quote must be an exact,
  continuous substring copied from the original request.
- Do not paraphrase, summarize or modify source quotes.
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
- Include no more than 5 items in each requirement category.

Every requirement item must contain:
requirement, status, source_quote, reason,
priority, confidence and clarification_question.

Every contradiction item must contain:
type, requirement_a, requirement_b, source_quote_a,
source_quote_b, explanation, clarification_question,
priority and confidence.

Every potential conflict item must contain:
type, requirement_a, requirement_b, source_quote_a,
source_quote_b, explanation, clarification_question,
priority and confidence.

Return only valid JSON matching the requested schema.
"""

def detect_project_domain(
    project_name: str,
    original_request: str,
    additional_context: str | None = None,
) -> str:

    prompt = f"""
Identify the primary domain of this project.

Project: {project_name}
Request: {original_request}
Additional Context: {additional_context or "None"}

Choose exactly one:
Web, Mobile, Branding, Other.

Web = websites, portfolios, web applications.
Mobile = Android, iOS, mobile applications.
Branding = logos, brand identity, branding.
Other = unrelated or genuinely ambiguous projects.

Return only JSON:
{{"domain": "Web"}}
"""

    # Gemini
    try:
        if gemini_client:
            response = gemini_client.models.generate_content(
                model=GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.1,
                    max_output_tokens=100,
                ),
            )

            result = json.loads(response.text or "{}")
            domain = result.get("domain")

            if domain in {"Web", "Mobile", "Branding", "Other"}:
                return domain

    except Exception as error:
        print("Gemini domain detection failed:", error)

    # Groq
    try:
        if groq_client:
            response = groq_client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_completion_tokens=100,
            )

            result = json.loads(
                response.choices[0].message.content or "{}"
            )
            domain = result.get("domain")

            if domain in {"Web", "Mobile", "Branding", "Other"}:
                return domain

    except Exception as error:
        print("Groq domain detection failed:", error)

    # OpenRouter
    try:
        if openrouter_client:
            response = openrouter_client.chat.completions.create(
                model=OPENROUTER_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.1,
                max_tokens=100,
            )

            result = json.loads(
                response.choices[0].message.content or "{}"
            )
            domain = result.get("domain")

            if domain in {"Web", "Mobile", "Branding", "Other"}:
                return domain

    except Exception as error:
        print("OpenRouter domain detection failed:", error)

    return "Other"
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

ORIGINAL CLIENT REQUEST:
{original_request}

ADDITIONAL CONTEXT:
{additional_context or "None provided."}

DOMAIN-SPECIFIC REVIEW GUIDANCE:
- Web: consider page and navigation structure, responsive behaviour,
  content management, forms, accessibility, SEO, performance,
  integrations, hosting and browser support where relevant.
- Mobile: consider target platforms, device support, navigation,
  offline needs, notifications, permissions, authentication,
  app-store distribution and device-specific behaviour where relevant.
- Branding: consider brand strategy, target audience, positioning,
  brand personality, logo needs, colour and typography, visual identity
  assets, usage rules and required brand applications where relevant.
- Other: use only the context explicitly supplied by the client.

These are discovery areas, not facts or automatically required scope.
Classify an item as Missing only when it is genuinely important to
the described project. Do not add every checklist item automatically.

Analyse the original request.

Identify:
- Confirmed requirements
- Unclear requirements
- Missing requirements
- Genuine contradictions
- Potential conflicts or trade-offs

IMPORTANT SOURCE QUOTE RULE:

For every Confirmed and Unclear item, copy a short,
exact and continuous phrase from ORIGINAL CLIENT REQUEST.

The source_quote must be copied character-for-character.
Do not use additional context as a source quote.

For every contradiction:
- Identify both incompatible requirements.
- Explain why they cannot reasonably coexist.
- Ask the client a neutral clarification question.
- Provide exact source quotes when available.
- Use null when a statement comes only from additional context.
- Set type to "contradiction".

For every potential conflict:
- Identify both requirements involved in the trade-off.
- Explain why they may compete or require balancing.
- Do not describe them as impossible to satisfy together.
- Ask a neutral clarification question.
- Provide exact source quotes when available.
- Use null when a statement comes only from additional context.
- Set type to "trade_off".

Do not put the same requirement pair in both categories.

Do not invent contradictions or potential conflicts.

If there are no genuine contradictions,
return an empty contradictions array.

If there are no potential conflicts,
return an empty potential_conflicts array.

For Missing items, source_quote must be null.

Keep each explanation and question short.
Do not exceed 5 items in each requirement category.
Do not exceed 10 contradictions.
Do not exceed 10 potential conflicts.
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
            max_output_tokens=3500,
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
        max_completion_tokens=3500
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
        max_tokens=3500
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("OpenRouter returned an empty response.")

    return result


# ==================================================
# 8. NORMALIZE AI RESPONSE
# ==================================================

def normalize_analysis_data(
    analysis_data: dict[str, Any]
) -> dict[str, Any]:

    if not isinstance(analysis_data, dict):
        raise ValueError("AI response must be a JSON object.")

    project_summary = analysis_data.get("project_summary")

    if not isinstance(project_summary, str):
        project_summary = "Project requirements analysis"

    normalized_data = {
        "project_summary": project_summary
    }

    categories = {
        "confirmed": "Confirmed",
        "unclear": "Unclear",
        "missing": "Missing"
    }

    for category, expected_status in categories.items():

        items = analysis_data.get(category, [])

        if not isinstance(items, list):
            items = []

        normalized_items = []

        for item in items:

            if not isinstance(item, dict):
                continue

            requirement = item.get("requirement")

            if not isinstance(requirement, str):
                continue

            requirement = requirement.strip()

            if not requirement:
                continue

            priority = item.get("priority")

            if priority not in {"High", "Medium", "Low"}:
                priority = "Medium"

            confidence = item.get("confidence")

            if (
                not isinstance(confidence, (int, float))
                or isinstance(confidence, bool)
                or not 0 <= confidence <= 1
            ):
                confidence = 0.5

            reason = item.get("reason")

            if not isinstance(reason, str) or not reason.strip():
                reason = "Further clarification is needed."

            source_quote = item.get("source_quote")

            if expected_status == "Missing":
                source_quote = None

            clarification_question = item.get(
                "clarification_question"
            )

            if not isinstance(clarification_question, str):
                clarification_question = None

            normalized_items.append({
                "requirement": requirement,
                "status": expected_status,
                "source_quote": source_quote,
                "reason": reason.strip(),
                "priority": priority,
                "confidence": confidence,
                "clarification_question": clarification_question
            })

        normalized_data[category] = normalized_items[:5]

    # ----------------------------------------------
    # Normalize contradictions and potential conflicts
    # ----------------------------------------------

    def normalize_conflict_items(
        items: Any,
        expected_type: str
    ) -> list[dict]:

        if not isinstance(items, list):
            return []

        normalized_items = []

        for item in items:

            if not isinstance(item, dict):
                continue

            requirement_a = item.get("requirement_a")
            requirement_b = item.get("requirement_b")
            explanation = item.get("explanation")
            clarification_question = item.get(
                "clarification_question"
            )

            if not all([
                isinstance(requirement_a, str),
                isinstance(requirement_b, str),
                isinstance(explanation, str),
                isinstance(clarification_question, str)
            ]):
                continue

            requirement_a = requirement_a.strip()
            requirement_b = requirement_b.strip()
            explanation = explanation.strip()
            clarification_question = clarification_question.strip()

            if not all([
                requirement_a,
                requirement_b,
                explanation,
                clarification_question
            ]):
                continue

            priority = item.get("priority")

            if priority not in {"High", "Medium", "Low"}:
                priority = "Medium"

            confidence = item.get("confidence")

            if (
                not isinstance(confidence, (int, float))
                or isinstance(confidence, bool)
                or not 0 <= confidence <= 1
            ):
                confidence = 0.5

            normalized_items.append({
                "type": expected_type,
                "requirement_a": requirement_a,
                "requirement_b": requirement_b,
                "source_quote_a": item.get("source_quote_a"),
                "source_quote_b": item.get("source_quote_b"),
                "explanation": explanation,
                "clarification_question": clarification_question,
                "priority": priority,
                "confidence": confidence
            })

        return normalized_items

    normalized_data["contradictions"] = normalize_conflict_items(
        analysis_data.get("contradictions", []),
        "contradiction"
    )[:10]

    normalized_data["potential_conflicts"] = normalize_conflict_items(
        analysis_data.get("potential_conflicts", []),
        "trade_off"
    )[:10]

    return normalized_data


# ==================================================
# 9. VALIDATE THE CLASSIFICATION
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

    if not isinstance(analysis_data, dict):
        raise ValueError("AI response must be a JSON object.")

    normalized_data = normalize_analysis_data(analysis_data)

    # ----------------------------------------------
    # Validate exact quotes in Confirmed and Unclear
    # ----------------------------------------------

    for category in ("confirmed", "unclear"):

        valid_items = []

        for item in normalized_data[category]:

            source_quote = item.get("source_quote")

            if not isinstance(source_quote, str) or not source_quote:
                print(
                    f"Skipping {category} item because "
                    "its source quote is missing."
                )
                continue

            if source_quote not in original_request:
                print(
                    f"Skipping {category} item because "
                    f"its source quote is not exact: {source_quote}"
                )
                continue

            valid_items.append(item)

        normalized_data[category] = valid_items

    # ----------------------------------------------
    # Missing requirements must have null source quote
    # ----------------------------------------------

    for item in normalized_data["missing"]:
        item["source_quote"] = None

    # ----------------------------------------------
    # Validate quotes in conflict categories
    # ----------------------------------------------

    for category in ("contradictions", "potential_conflicts"):

        for item in normalized_data[category]:

            for quote_field in (
                "source_quote_a",
                "source_quote_b"
            ):

                source_quote = item.get(quote_field)

                if source_quote is not None:

                    if (
                        not isinstance(source_quote, str)
                        or not source_quote
                        or source_quote not in original_request
                    ):
                        print(
                            f"Invalid {category} quote. "
                            f"Setting {quote_field} to null."
                        )

                        item[quote_field] = None

    # ----------------------------------------------
    # Remove duplicate requirement pairs
    # ----------------------------------------------

    seen_conflict_pairs = set()

    for category in ("contradictions", "potential_conflicts"):

        valid_items = []

        for item in normalized_data[category]:

            requirement_a = item["requirement_a"].casefold()
            requirement_b = item["requirement_b"].casefold()

            if requirement_a == requirement_b:
                continue

            pair = tuple(sorted([
                requirement_a,
                requirement_b
            ]))

            if pair in seen_conflict_pairs:
                print(
                    f"Skipping duplicate conflict pair: {pair}"
                )
                continue

            seen_conflict_pairs.add(pair)
            valid_items.append(item)

        normalized_data[category] = valid_items

    # ----------------------------------------------
    # Validate final Pydantic model
    # ----------------------------------------------

    analysis = RequirementAnalysis.model_validate(
        normalized_data
    )

    # ----------------------------------------------
    # Validate requirement statuses and duplicates
    # ----------------------------------------------

    categories = {
        "confirmed": "Confirmed",
        "unclear": "Unclear",
        "missing": "Missing"
    }

    seen_requirements = set()

    for category, expected_status in categories.items():

        for item in getattr(analysis, category):

            if item.status != expected_status:
                raise ValueError(
                    f"Incorrect status in {category}: "
                    f"{item.requirement}"
                )

            normalized_requirement = (
                item.requirement.strip().casefold()
            )

            if normalized_requirement in seen_requirements:
                raise ValueError(
                    f"Duplicate requirement: {item.requirement}"
                )

            seen_requirements.add(normalized_requirement)

            if expected_status in {"Confirmed", "Unclear"}:

                if (
                    not item.source_quote
                    or item.source_quote not in original_request
                ):
                    raise ValueError(
                        f"Invalid source quote: {item.requirement}"
                    )

            elif item.source_quote is not None:
                raise ValueError(
                    "Missing requirements must have null source_quote."
                )

    # ----------------------------------------------
    # Final conflict validation
    # ----------------------------------------------

    for item in analysis.contradictions:

        if item.type != "contradiction":
            raise ValueError(
                "Incorrect type in contradictions category."
            )

    for item in analysis.potential_conflicts:

        if item.type != "trade_off":
            raise ValueError(
                "Incorrect type in potential_conflicts category."
            )

    return analysis


# ==================================================
# 10. MAIN ANALYSIS FUNCTION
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

    providers = [
        ("Gemini", analyse_with_gemini),
        ("Groq", analyse_with_groq),
        ("OpenRouter", analyse_with_openrouter)
    ]

    errors = []

    for provider_name, provider_function in providers:

        try:
            print(f"Trying provider: {provider_name}")

            result = provider_function(user_prompt)

            if not result:
                raise ValueError("Empty AI response.")

            analysis = validate_analysis(
                result,
                original_request
            )

            print(
                f"Analysis successful with {provider_name}"
            )

            print(
                "Contradictions detected:",
                len(analysis.contradictions)
            )

            print(
                "Potential conflicts detected:",
                len(analysis.potential_conflicts)
            )

            return analysis

        except Exception as error:

            print(
                f"{provider_name} failed: "
                f"{type(error).__name__}: {error}"
            )

            errors.append(
                f"{provider_name}: "
                f"{type(error).__name__}: {error}"
            )

    raise RuntimeError(
        "All configured AI providers failed. "
        + " | ".join(errors)
    )