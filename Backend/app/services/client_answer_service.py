
import json
from typing import Any

from app.database import supabase
from app.services.followup_service import get_client_followups


def submit_client_answer(
    project_question_id: str,
    answer: Any
) -> dict:
    """
    Save a client's answer and retrieve relevant
    client-facing follow-up questions.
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
    parent_question_id = project_question["question_id"]

    # 2. Save the client's answer.
    answer_text = (
        answer if isinstance(answer, str)
        else json.dumps(answer, ensure_ascii=False)
    )

    supabase.table("client_answers").insert({
        "project_question_id": project_question_id,
        "answer_text": answer_text,
        "answer_data": answer
    }).execute()

    # 3. Mark the main project question as answered.
    supabase.table("project_questions").update({
        "status": "Answered"
    }).eq("id", project_question_id).execute()

    # 4. Fetch active follow-up questions linked to this parent.
    followup_response = (
        supabase.table("question_bank")
        .select("*")
        .eq("parent_question_id", parent_question_id)
        .eq("is_active", True)
        .execute()
    )

    # 5. Select follow-ups based on the client's answer.
    followups = get_client_followups(
        parent_answer=answer,
        followup_questions=followup_response.data or []
    )

    return {
        "project_question_id": project_question_id,
        "answer_saved": True,
        "followups": followups,
        "total_followups": len(followups)
    }
