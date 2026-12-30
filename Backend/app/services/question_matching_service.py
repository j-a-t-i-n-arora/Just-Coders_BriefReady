
import json
import re
from typing import Any

from app.services.analysis_service import (
    gemini_client,
    groq_client,
    openrouter_client,
    GEMINI_MODEL,
    GROQ_MODEL,
    OPENROUTER_MODEL,
)


# ==================================================
# 1. CONFIGURATION
# ==================================================

STOP_WORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been",
    "to", "of", "for", "in", "on", "at", "by", "with", "and",
    "or", "it", "this", "that", "what", "which", "how", "do",
    "does", "should", "would", "could", "will", "can", "your",
    "you", "we", "our", "their", "they", "from", "as", "about",
    "need", "needs", "required", "requirement", "specified",
    "defined", "identify", "identified", "understood", "clear",
    "preferred", "following", "related", "unclear", "not"
}

PRIORITY_ORDER = {
    "High": 1,
    "Medium": 2,
    "Low": 3
}

ALLOWED_DOMAINS = {"Web", "Mobile", "Branding", "Other"}


# ==================================================
# 2. AI QUESTION GENERATION INSTRUCTIONS
# ==================================================

AI_QUESTION_SYSTEM_PROMPT = """
You are BriefReady, an expert project discovery consultant.

Generate useful questions that a freelancer should ask a client
before starting the requested project.

You will receive:
- Project name and domain
- Original client request
- Additional context
- Confirmed requirements
- Unclear requirements
- Missing requirements
- Existing question-bank suggestions

YOUR OBJECTIVES:

1. Identify important project decisions that remain unanswered.
2. Generate additional questions specific to this project.
3. Avoid repeating existing questions.
4. Ask practical questions that help define project scope.
5. Prioritise questions according to their actual project impact.
6. Write freelancer-facing and client-facing versions.

PRIORITY RULES:

HIGH:
- Core functionality and project scope.
- Major technical dependencies.
- Budget, payment and critical integrations.
- Decisions that can substantially change cost or delivery.

MEDIUM:
- Important user experience decisions.
- Secondary functionality.
- Operational workflows and content requirements.

LOW:
- Minor visual preferences.
- Optional enhancements.
- Non-critical decorative choices.

STRICT RULES:

- Never invent facts about the client.
- Do not ask questions already answered clearly.
- Do not repeat existing question-bank suggestions.
- Do not generate generic questions unrelated to the project.
- Questions must be understandable to non-technical clients.
- Keep questions concise and specific.
- Generate at most 10 additional questions.
- Every question must have a reason and priority.
- Use only High, Medium or Low priorities.
- Return valid JSON only.

JSON FORMAT:

{
  "questions": [
    {
      "category": "Project Scope",
      "freelancer_question": "What should the freelancer clarify?",
      "client_question": "Client-friendly question?",
      "reason": "Why this information is important.",
      "priority": "High",
      "answer_type": "text",
      "options": []
    }
  ]
}
"""


# ==================================================
# 3. TOKENIZATION
# ==================================================

def tokenize(text: str) -> set[str]:

    words = re.findall(r"[a-z0-9]+", text.casefold())

    return {
        word
        for word in words
        if word not in STOP_WORDS and len(word) > 2
    }


# ==================================================
# 4. EXISTING QUESTION MATCHING
# ==================================================

def calculate_match_score(
    requirement: str,
    question: dict[str, Any]
) -> float:

    requirement_words = tokenize(requirement)

    freelancer_words = tokenize(
        str(question.get("freelancer_question", ""))
    )

    client_words = tokenize(
        str(question.get("client_question", ""))
    )

    question_words = freelancer_words | client_words

    if not requirement_words or not question_words:
        return 0.0

    matched_words = requirement_words & question_words

    if len(matched_words) < 2:
        return 0.0

    coverage = len(matched_words) / len(requirement_words)

    precision = len(matched_words) / len(question_words)

    score = (0.75 * coverage) + (0.25 * precision)

    return round(score, 3)


def match_questions(
    analysis: dict[str, Any],
    domain: str,
    question_bank: list[dict[str, Any]],
    minimum_score: float = 0.45,
    max_questions_per_finding: int = 1
) -> list[dict[str, Any]]:

    if domain not in ALLOWED_DOMAINS:
        raise ValueError("Unsupported project domain.")

    findings = (
        analysis.get("missing", [])
        + analysis.get("unclear", [])
    )

    matched_results = []
    used_question_ids = set()

    for finding in findings:

        requirement = finding.get("requirement", "").strip()

        if not requirement:
            continue

        candidates = []

        for question in question_bank:

            if not question.get("is_active", True):
                continue

            if question.get("domain") not in {domain, "Shared"}:
                continue

            if question.get("parent_question_id") is not None:
                continue

            question_id = question.get("id")

            if not question_id or question_id in used_question_ids:
                continue

            score = calculate_match_score(requirement, question)

            if score >= minimum_score:

                candidates.append({
                    "question": question,
                    "match_score": score
                })

        candidates.sort(
            key=lambda item: item["match_score"],
            reverse=True
        )

        for item in candidates[:max_questions_per_finding]:

            question = item["question"]

            used_question_ids.add(question["id"])

            matched_results.append({
                "question_id": question["id"],
                "source": "question_bank",
                "requirement": requirement,
                "finding_status": finding.get("status"),
                "priority": question.get("priority", "Medium"),
                "category": question.get("category"),
                "freelancer_question": question.get(
                    "freelancer_question"
                ),
                "client_question": question.get(
                    "client_question"
                ),
                "reason": question.get("reason"),
                "answer_type": question.get(
                    "answer_type", "text"
                ),
                "options": question.get("options") or [],
                "match_score": item["match_score"]
            })

    return sort_questions_by_priority(matched_results)


# ==================================================
# 5. PRIORITY-WISE SORTING
# ==================================================

def sort_questions_by_priority(
    questions: list[dict[str, Any]]
) -> list[dict[str, Any]]:

    return sorted(
        questions,
        key=lambda question: (
            PRIORITY_ORDER.get(
                question.get("priority", "Medium"),
                2
            ),
            -float(question.get("match_score", 0))
        )
    )


def group_questions_by_priority(
    questions: list[dict[str, Any]]
) -> dict[str, list[dict[str, Any]]]:

    grouped = {
        "High": [],
        "Medium": [],
        "Low": []
    }

    for question in sort_questions_by_priority(questions):

        priority = question.get("priority", "Medium")

        if priority not in grouped:
            priority = "Medium"

        grouped[priority].append(question)

    return grouped


# ==================================================
# 6. DUPLICATE DETECTION
# ==================================================

def is_duplicate_question(
    new_question: str,
    existing_questions: list[str],
    threshold: float = 0.65
) -> bool:

    new_words = tokenize(new_question)

    if not new_words:
        return True

    for existing in existing_questions:

        existing_words = tokenize(existing)

        if not existing_words:
            continue

        intersection = len(new_words & existing_words)
        union = len(new_words | existing_words)

        similarity = intersection / union if union else 0

        if similarity >= threshold:
            return True

    return False


# ==================================================
# 7. BUILD AI QUESTION PROMPT
# ==================================================

def build_ai_question_prompt(
    project_name: str,
    original_request: str,
    additional_context: str | None,
    domain: str,
    analysis: dict[str, Any],
    existing_questions: list[dict[str, Any]]
) -> str:

    existing_text = [
        question.get("client_question", "")
        for question in existing_questions
        if question.get("client_question")
    ]

    return f"""
PROJECT NAME:
{project_name}

DOMAIN:
{domain}

ORIGINAL CLIENT REQUEST:
{original_request}

ADDITIONAL CONTEXT:
{additional_context or "None provided."}

DOMAIN-SPECIFIC DISCOVERY LENS:
- Web: ask about pages/navigation, responsive layouts, CMS/content,
  forms, accessibility, SEO, performance, hosting and integrations
  only when relevant to this project.
- Mobile: ask about iOS/Android targets, device compatibility,
  app navigation, offline use, notifications, permissions,
  authentication and distribution only when relevant.
- Branding: ask about audience/positioning, brand personality,
  logo and identity assets, colour/typography, brand guidelines,
  and where the identity will be applied only when relevant.
- Other: stay within the client's stated context.

Do not turn these examples into assumptions or ask irrelevant questions.
Prefer the highest-impact unanswered decisions.

REQUIREMENT ANALYSIS:
{json.dumps(analysis, ensure_ascii=False)}

QUESTIONS ALREADY SUGGESTED:
{json.dumps(existing_text, ensure_ascii=False)}

Generate up to 10 additional project-specific freelancer
discovery questions.

Only ask about decisions that remain unanswered or unclear.

Assign realistic priorities:
High, Medium or Low.

Do not repeat existing questions.

Return the requested JSON structure.
"""


# ==================================================
# 8. GEMINI PRIMARY
# ==================================================

def generate_with_gemini(prompt: str) -> str:

    if not gemini_client:
        raise RuntimeError("Gemini client is not configured.")

    response = gemini_client.models.generate_content(
        model=GEMINI_MODEL,
        contents=f"{AI_QUESTION_SYSTEM_PROMPT}\n\n{prompt}",
        config={
            "response_mime_type": "application/json",
            "temperature": 0.2,
            "max_output_tokens": 3000
        }
    )

    if not response.text:
        raise ValueError("Gemini returned an empty response.")

    return response.text


# ==================================================
# 9. GROQ BACKUP
# ==================================================

def generate_with_groq(prompt: str) -> str:

    if not groq_client:
        raise RuntimeError("Groq client is not configured.")

    response = groq_client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[
            {
                "role": "system",
                "content": AI_QUESTION_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_completion_tokens=3000
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("Groq returned an empty response.")

    return result


# ==================================================
# 10. OPENROUTER BACKUP
# ==================================================

def generate_with_openrouter(prompt: str) -> str:

    if not openrouter_client:
        raise RuntimeError("OpenRouter client is not configured.")

    response = openrouter_client.chat.completions.create(
        model=OPENROUTER_MODEL,
        messages=[
            {
                "role": "system",
                "content": AI_QUESTION_SYSTEM_PROMPT
            },
            {
                "role": "user",
                "content": prompt
            }
        ],
        response_format={"type": "json_object"},
        temperature=0.2,
        max_tokens=3000
    )

    result = response.choices[0].message.content

    if not result:
        raise ValueError("OpenRouter returned an empty response.")

    return result


# ==================================================
# 11. VALIDATE AI QUESTIONS
# ==================================================

def validate_ai_questions(
    result: str,
    existing_questions: list[dict[str, Any]]
) -> list[dict[str, Any]]:

    data = json.loads(result)

    if not isinstance(data, dict):
        raise ValueError("AI response must be a JSON object.")

    questions = data.get("questions")

    if not isinstance(questions, list):
        raise ValueError("AI response must contain a questions list.")

    if len(questions) > 10:
        raise ValueError("AI generated more than 10 questions.")

    existing_text = [
        str(question.get("client_question", ""))
        for question in existing_questions
        if question.get("client_question")
    ]

    results = []

    allowed_priorities = {"High", "Medium", "Low"}

    for item in questions:

        if not isinstance(item, dict):
            continue

        required_fields = [
            "category",
            "freelancer_question",
            "client_question",
            "reason",
            "priority",
            "answer_type",
            "options"
        ]

        if not all(field in item for field in required_fields):
            continue

        if item["priority"] not in allowed_priorities:
            continue

        if not isinstance(item["options"], list):
            continue

        client_question = str(
            item["client_question"]
        ).strip()

        freelancer_question = str(
            item["freelancer_question"]
        ).strip()

        if not client_question or not freelancer_question:
            continue

        if is_duplicate_question(client_question, existing_text):
            continue

        if is_duplicate_question(
            client_question,
            [question["client_question"] for question in results]
        ):
            continue

        results.append({
            "question_id": None,
            "source": "ai_generated",
            "requirement": None,
            "finding_status": "Unclear",
            "priority": item["priority"],
            "category": str(item["category"]).strip(),
            "freelancer_question": freelancer_question,
            "client_question": client_question,
            "reason": str(item["reason"]).strip(),
            "answer_type": str(item["answer_type"]).strip(),
            "options": item["options"],
            "match_score": 1.0
        })

    return sort_questions_by_priority(results)


# ==================================================
# 12. GENERATE AI QUESTIONS WITH FALLBACK
# ==================================================

def generate_ai_questions(
    project_name: str,
    original_request: str,
    additional_context: str | None,
    domain: str,
    analysis: dict[str, Any],
    existing_questions: list[dict[str, Any]]
) -> list[dict[str, Any]]:

    if domain not in ALLOWED_DOMAINS:
        raise ValueError("Unsupported project domain.")

    prompt = build_ai_question_prompt(
        project_name,
        original_request,
        additional_context,
        domain,
        analysis,
        existing_questions
    )

    providers = [
        ("Gemini", generate_with_gemini),
        ("Groq", generate_with_groq),
        ("OpenRouter", generate_with_openrouter)
    ]

    errors = []

    for provider_name, provider_function in providers:

        try:

            print(
                f"Generating freelancer questions with {provider_name}"
            )

            result = provider_function(prompt)

            questions = validate_ai_questions(
                result,
                existing_questions
            )

            print(
                f"AI question generation successful with "
                f"{provider_name}: {len(questions)} questions"
            )

            return questions

        except Exception as error:

            print(
                f"{provider_name} question generation failed: "
                f"{type(error).__name__}: {error}"
            )

            errors.append(
                f"{provider_name}: "
                f"{type(error).__name__}: {error}"
            )

    raise RuntimeError(
        "All AI question-generation providers failed. "
        + " | ".join(errors)
    )


# ==================================================
# 13. COMBINE EXISTING AND AI QUESTIONS
# ==================================================

def generate_complete_question_list(
    project_name: str,
    original_request: str,
    additional_context: str | None,
    domain: str,
    analysis: dict[str, Any],
    question_bank: list[dict[str, Any]],
    minimum_score: float = 0.45,
    max_questions_per_finding: int = 1
) -> dict[str, Any]:

    existing_questions = match_questions(
        analysis=analysis,
        domain=domain,
        question_bank=question_bank,
        minimum_score=minimum_score,
        max_questions_per_finding=max_questions_per_finding
    )

    ai_questions = generate_ai_questions(
        project_name=project_name,
        original_request=original_request,
        additional_context=additional_context,
        domain=domain,
        analysis=analysis,
        existing_questions=existing_questions
    )

    combined_questions = (
        existing_questions + ai_questions
    )

    combined_questions = sort_questions_by_priority(
        combined_questions
    )

    return {
        "questions": combined_questions,
        "priority_groups": group_questions_by_priority(
            combined_questions
        ),
        "total_questions": len(combined_questions),
        "counts": {
            "High": sum(
                1 for q in combined_questions
                if q["priority"] == "High"
            ),
            "Medium": sum(
                1 for q in combined_questions
                if q["priority"] == "Medium"
            ),
            "Low": sum(
                1 for q in combined_questions
                if q["priority"] == "Low"
            )
        }
    }
