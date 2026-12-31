
from datetime import datetime, timezone

from app.database import supabase


ALLOWED_REVIEW_STATUSES = {
    "Pending",
    "Reviewed",
    "Needs clarification"
}


def save_client_answer_review(
    client_answer_id: str,
    review_status: str = "Reviewed",
    reviewer_note: str | None = None
) -> dict:
    """
    Save or update a freelancer's review of a client answer.
    The original client answer remains unchanged.
    """

    if review_status not in ALLOWED_REVIEW_STATUSES:
        raise ValueError(
            "Invalid review status. Allowed values: "
            "Pending, Reviewed, Needs clarification."
        )

    if reviewer_note is not None:
        reviewer_note = reviewer_note.strip() or None

    # 1. Verify that the client answer exists.
    answer_response = (
        supabase.table("client_answers")
        .select("id")
        .eq("id", client_answer_id)
        .limit(1)
        .execute()
    )

    if not answer_response.data:
        raise ValueError("Client answer not found.")

    # 2. Set review timestamp.
    reviewed_at = (
        datetime.now(timezone.utc).isoformat()
        if review_status != "Pending"
        else None
    )

    review_data = {
        "client_answer_id": client_answer_id,
        "review_status": review_status,
        "reviewer_note": reviewer_note,
        "reviewed_at": reviewed_at,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

    # 3. Insert or update review.
    response = (
        supabase.table("client_answer_reviews")
        .upsert(
            review_data,
            on_conflict="client_answer_id"
        )
        .execute()
    )

    if not response.data:
        raise ValueError("Client answer review could not be saved.")

    return response.data[0]


def get_client_answer_reviews(project_id: str) -> list[dict]:
    """
    Fetch client answers and their freelancer review status
    for a particular project.
    """

    # 1. Fetch project questions.
    questions_response = (
        supabase.table("project_questions")
        .select("id, question_id, status")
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

    # 2. Fetch submitted client answers.
    answers_response = (
        supabase.table("client_answers")
        .select("*")
        .in_("project_question_id", question_ids)
        .order("created_at", desc=True)
        .execute()
    )

    answers = answers_response.data or []

    if not answers:
        return []

    # 3. Keep the latest answer for each question.
    latest_answers = {}

    for answer in answers:
        question_id = answer.get("project_question_id")

        if question_id and question_id not in latest_answers:
            latest_answers[question_id] = answer

    latest_answer_ids = [
        answer["id"]
        for answer in latest_answers.values()
    ]

    # 4. Fetch reviews for those answers.
    reviews_response = (
        supabase.table("client_answer_reviews")
        .select("*")
        .in_("client_answer_id", latest_answer_ids)
        .execute()
    )

    reviews = reviews_response.data or []

    reviews_by_answer_id = {
        review["client_answer_id"]: review
        for review in reviews
    }

    # 5. Combine answers and review information.
    result = []

    for question in questions:
        answer = latest_answers.get(question["id"])

        if not answer:
            continue

        review = reviews_by_answer_id.get(answer["id"])

        result.append({
            "project_question_id": question["id"],
            "question_id": question.get("question_id"),
            "question_status": question.get("status"),
            "client_answer_id": answer["id"],
            "answer_text": answer.get("answer_text"),
            "answer_data": answer.get("answer_data"),
            "answered_at": answer.get("created_at"),
            "review": review,
            "review_status": (
                review.get("review_status")
                if review
                else "Pending"
            ),
            "reviewer_note": (
                review.get("reviewer_note")
                if review
                else None
            )
        })

    return result
