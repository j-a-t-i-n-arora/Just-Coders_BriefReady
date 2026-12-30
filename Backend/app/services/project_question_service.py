
from app.database import supabase


def get_project_questions(project_id: str) -> list[dict]:
    """
    Fetch project questions for freelancer review.

    Supports:
    1. Existing question-bank questions
    2. AI-generated questions
    3. Freelancer-created questions

    Keeps the question_bank response structure compatible
    with the existing frontend.
    """

    response = (
        supabase.table("project_questions")
        .select(
            """
            id,
            project_id,
            question_id,
            priority,
            status,
            is_selected,
            source,
            custom_question_data,
            question_bank (
                category,
                freelancer_question,
                client_question,
                reason,
                answer_type,
                options
            )
            """
        )
        .eq("project_id", project_id)
        .execute()
    )

    questions = response.data or []

    priority_order = {
        "High": 1,
        "Medium": 2,
        "Low": 3
    }

    normalized_questions = []

    for question in questions:
        bank_data = question.get("question_bank")
        custom_data = question.get("custom_question_data") or {}

        # Supabase relationship can return a dictionary or a list.
        if isinstance(bank_data, list):
            bank_data = bank_data[0] if bank_data else None

        # Use custom question data when no question-bank record exists.
        question_data = bank_data or custom_data

        normalized_question = {
            **question,
            "question_bank": question_data
        }

        normalized_questions.append(normalized_question)

    normalized_questions.sort(
        key=lambda item: priority_order.get(
            item.get("priority", "Low"),
            4
        )
    )

    return normalized_questions


def save_ai_questions(
    project_id: str,
    ai_questions: list[dict]
) -> list[dict]:
    """
    Save AI-generated questions into project_questions.

    Avoids inserting duplicate AI questions for the same project.
    AI questions do not require a question_bank question_id.
    """

    if not ai_questions:
        return []

    existing_response = (
        supabase.table("project_questions")
        .select("id, custom_question_data")
        .eq("project_id", project_id)
        .eq("source", "ai_generated")
        .execute()
    )

    existing_questions = existing_response.data or []

    existing_texts = set()

    for item in existing_questions:
        custom_data = item.get("custom_question_data") or {}

        client_question = custom_data.get("client_question", "")

        normalized_text = " ".join(
            client_question.lower().split()
        )

        if normalized_text:
            existing_texts.add(normalized_text)

    rows_to_insert = []

    for question in ai_questions:
        client_question = question.get("client_question", "").strip()

        if not client_question:
            continue

        normalized_text = " ".join(
            client_question.lower().split()
        )

        if normalized_text in existing_texts:
            continue

        custom_question_data = {
            "category": question.get("category", "General"),
            "freelancer_question": question.get(
                "freelancer_question", ""
            ),
            "client_question": client_question,
            "reason": question.get("reason", ""),
            "answer_type": question.get("answer_type", "text"),
            "options": question.get("options", [])
        }

        rows_to_insert.append({
            "project_id": project_id,
            "question_id": None,
            "priority": question.get("priority", "Medium"),
            "status": "Pending",
            "source": "ai_generated",
            "custom_question_data": custom_question_data
        })

        # Also prevent duplicates within the current AI response.
        existing_texts.add(normalized_text)

    if not rows_to_insert:
        return []

    insert_response = (
        supabase.table("project_questions")
        .insert(rows_to_insert)
        .execute()
    )

    return insert_response.data or []


def update_question_selection(
    project_question_id: str,
    is_selected: bool
) -> dict:
    """
    Save freelancer's selection for a project question.
    """

    response = (
        supabase.table("project_questions")
        .update({"is_selected": is_selected})
        .eq("id", project_question_id)
        .execute()
    )

    if not response.data:
        raise ValueError("Project question not found.")

    return response.data[0]
