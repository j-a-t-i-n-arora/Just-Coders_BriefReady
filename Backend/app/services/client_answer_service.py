
import json
from typing import Any

from app.database import supabase
from app.services.followup_service import get_client_followups


def submit_client_answer(
    project_question_id: str,
    answer: Any
) -> dict:
    """
    Save the complete client discovery response.

    Follow-up questions are fetched only when the client
    explicitly rejects all visual options.
    """

    # 1. Find the project question.
    project_question_response = (
        supabase.table("project_questions")
        .select("id, project_id, question_id, status")
        .eq("id", project_question_id)
        .limit(1)
        .execute()
    )

    if not project_question_response.data:
        raise ValueError("Project question not found.")

    project_question = project_question_response.data[0]
    parent_question_id = project_question.get("question_id")

    # 2. Normalize the incoming answer payload.
    if hasattr(answer, "model_dump"):
        answer_data = answer.model_dump(mode="json")

    elif isinstance(answer, dict):
        answer_data = answer

    else:
        answer_data = {
            "answer": answer,
            "visual_feedback": [],
            "rejected_all": False,
            "combination_instructions": None,
            "confirmed": False
        }

    client_answer = answer_data.get("answer")

    if client_answer is None:
        raise ValueError("Client answer cannot be empty.")

    if isinstance(client_answer, str) and not client_answer.strip():
        raise ValueError("Client answer cannot be empty.")

    if isinstance(client_answer, list) and not client_answer:
        raise ValueError("Client answer cannot be empty.")

    # 3. Read visual discovery information.
    rejected_all = answer_data.get("rejected_all", False)

    visual_feedback = answer_data.get("visual_feedback", [])

    combination_instructions = answer_data.get(
        "combination_instructions"
    )

    confirmed = answer_data.get("confirmed", False)

    # 4. Prepare answer text for the existing text column.
    if isinstance(client_answer, str):
        answer_text = client_answer

    else:
        answer_text = json.dumps(
            client_answer,
            ensure_ascii=False
        )

    # 5. Save the complete response in answer_data JSONB.
    save_data = {
        "answer": client_answer,
        "visual_feedback": visual_feedback,
        "rejected_all": rejected_all,
        "combination_instructions": combination_instructions,
        "confirmed": confirmed
    }

    answer_response = (
        supabase.table("client_answers")
        .insert({
            "project_question_id": project_question_id,
            "answer_text": answer_text,
            "answer_data": save_data
        })
        .execute()
    )

    if not answer_response.data:
        raise ValueError("Client answer could not be saved.")

    # 6. Mark the main project question as answered.
    supabase.table("project_questions").update({
        "status": "Answered"
    }).eq("id", project_question_id).execute()

    followups = []

    # 7. Fetch follow-ups ONLY when all visual options are rejected.
    if rejected_all and parent_question_id:

        followup_response = (
            supabase.table("question_bank")
            .select("*")
            .eq("parent_question_id", parent_question_id)
            .eq("is_active", True)
            .execute()
        )

        followups = get_client_followups(
            parent_answer="reject_all",
            followup_questions=followup_response.data or []
        )

    # 8. Return saved answer and any eligible follow-ups.
    return {
        "client_answer_id": answer_response.data[0]["id"],
        "project_question_id": project_question_id,
        "answer_saved": True,
        "rejected_all": rejected_all,
        "visual_feedback_saved": len(visual_feedback),
        "followups": followups,
        "total_followups": len(followups)
    }


def get_client_answers_for_project(project_id: str) -> list[dict]:
    """
    Fetch the latest saved client answer for every question
    belonging to a project.

    This supports reopening a client discovery session
    without losing previously submitted answers.
    """

    # 1. Fetch project questions.
    questions_response = (
        supabase.table("project_questions")
        .select("id, project_id, question_id, status")
        .eq("project_id", project_id)
        .execute()
    )

    questions = questions_response.data or []

    if not questions:
        return []

    question_ids = [
        question["id"]
        for question in questions
    ]

    # 2. Fetch all saved answers for these questions.
    answers_response = (
        supabase.table("client_answers")
        .select("*")
        .in_("project_question_id", question_ids)
        .order("created_at", desc=True)
        .execute()
    )

    answers = answers_response.data or []

    # 3. Keep only the latest answer for each question.
    latest_answers = {}

    for saved_answer in answers:
        question_id = saved_answer.get("project_question_id")

        if question_id and question_id not in latest_answers:
            latest_answers[question_id] = saved_answer

    # 4. Combine project questions with their latest answers.
    result = []

    for question in questions:
        question_id = question["id"]
        latest_answer = latest_answers.get(question_id)

        result.append({
            "client_answer_id": latest_answer.get("id") if latest_answer else None,
            "project_question_id": question_id,
            "question_id": question.get("question_id"),
            "status": question.get("status"),
            "has_answer": latest_answer is not None,
            "answer": latest_answer.get("answer_text")
            if latest_answer else None,
            "answer_data": latest_answer.get("answer_data")
            if latest_answer else None,
            "answered_at": latest_answer.get("created_at")
            if latest_answer else None
        })

    return result
