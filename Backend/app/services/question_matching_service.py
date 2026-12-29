
import re
from typing import Any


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


def tokenize(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.casefold())

    return {
        word for word in words
        if word not in STOP_WORDS and len(word) > 2
    }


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

    # Require meaningful coverage of the requirement.
    coverage = len(matched_words) / len(requirement_words)

    # Also check that the question contains enough of the
    # important terms in the requirement.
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

    if domain not in {"Web", "Mobile", "Branding", "Other"}:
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

            # Follow-up questions are handled separately.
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
                "requirement": requirement,
                "finding_status": finding.get("status"),
                "priority": question.get("priority", "Medium"),
                "category": question.get("category"),
                "freelancer_question": question.get(
                    "freelancer_question"
                ),
                "client_question": question.get("client_question"),
                "reason": question.get("reason"),
                "match_score": item["match_score"]
            })

    return matched_results
