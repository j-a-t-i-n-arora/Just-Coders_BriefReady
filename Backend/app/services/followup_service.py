
from typing import Any


def normalize_answer(answer: Any) -> set[str]:
    """
    Convert a client's answer into normalized values.
    Supports text and multiple-choice answers.
    """

    if answer is None:
        return set()

    if isinstance(answer, list):
        values = answer
    else:
        values = [answer]

    return {
        str(value).strip().casefold()
        for value in values
        if value is not None and str(value).strip()
    }


def get_client_followups(
    parent_answer: Any,
    followup_questions: list[dict]
) -> list[dict]:
    """
    Select follow-up questions whose trigger_answer
    matches the client's answer.

    Returns only client-facing information.
    """

    selected_answers = normalize_answer(parent_answer)

    if not selected_answers:
        return []

    visible_followups = []

    for question in followup_questions:

        if not question.get("is_active", True):
            continue

        trigger = question.get("trigger_answer")

        if not trigger:
            continue

        required_answers = normalize_answer(trigger)

        if not required_answers.intersection(selected_answers):
            continue

        # Only client-facing fields are returned.
        visible_followups.append({
            "id": question.get("id"),
            "client_question": question.get("client_question"),
            "answer_type": question.get("answer_type", "text"),
            "options": question.get("options", []),
            "priority": question.get("priority", "Medium")
        })

    return visible_followups
