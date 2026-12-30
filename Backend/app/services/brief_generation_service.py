
from datetime import datetime, timezone
from typing import Any

from app.database import supabase

from app.services.requirement_review_service import (
    get_effective_analysis,
    get_project_requirement_reviews,
)

from app.services.client_answer_service import (
    get_client_answers_for_project,
)

from app.services.client_answer_review_service import (
    get_client_answer_reviews,
)


# ==================================================
# 1. PROJECT DATA
# ==================================================

def get_project_details(project_id: str) -> dict:
    """Fetch the project details required for brief generation."""

    response = (
        supabase.table("projects")
        .select("*")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Project not found.")

    return response.data[0]


# ==================================================
# 2. REQUIREMENT DATA
# ==================================================

def build_requirement_sections(
    project_id: str,
) -> dict[str, list[dict]]:
    """
    Build requirement sections using the effective analysis
    and saved freelancer reviews.

    Creator-reviewed statuses take precedence over AI statuses.
    """

    review_data = get_project_requirement_reviews(project_id)

    requirements = review_data.get("requirements", [])

    confirmed = []
    unclear = []
    missing = []

    for item in requirements:

        status = item.get("reviewed_status")

        requirement = {
            "requirement": item.get("requirement_text"),
            "status": status,
            "priority": item.get("reviewed_priority"),
            "source_quote": item.get("source_quote"),
            "reason": item.get("reason"),
            "clarification_question": item.get(
                "clarification_question"
            ),
            "creator_reviewed": item.get("is_reviewed", False),
            "creator_note": item.get("reviewer_note"),
        }

        if status == "Confirmed":
            confirmed.append(requirement)

        elif status == "Unclear":
            unclear.append(requirement)

        elif status == "Missing":
            missing.append(requirement)

    return {
        "confirmed": confirmed,
        "unclear": unclear,
        "missing": missing,
    }


# ==================================================
# 3. CLIENT DISCOVERY RESPONSES
# ==================================================

def build_client_discovery_section(
    project_id: str,
) -> list[dict]:
    """
    Fetch the latest client answers and their freelancer reviews.
    Original client answers are not modified.
    """

    answers = get_client_answers_for_project(project_id)

    reviews = get_client_answer_reviews(project_id)

    review_lookup = {
        item["client_answer_id"]: item
        for item in reviews
        if item.get("client_answer_id")
    }

    discovery_responses = []

    for answer in answers:

        if not answer.get("has_answer"):
            continue

        answer_review = None

        for review in reviews:
            if review.get("project_question_id") == answer.get(
                "project_question_id"
            ):
                answer_review = review
                break

        discovery_responses.append({
            "project_question_id": answer.get(
                "project_question_id"
            ),
            "question_id": answer.get("question_id"),
            "answer": answer.get("answer"),
            "answer_data": answer.get("answer_data"),
            "answered_at": answer.get("answered_at"),
            "freelancer_review": {
                "status": (
                    answer_review.get("review_status")
                    if answer_review
                    else "Pending"
                ),
                "note": (
                    answer_review.get("reviewer_note")
                    if answer_review
                    else None
                ),
            },
        })

    return discovery_responses


# ==================================================
# 4. VISUAL PREFERENCES
# ==================================================

def extract_visual_preferences(
    discovery_responses: list[dict],
) -> list[dict]:
    """
    Extract client visual feedback and combination instructions.

    A visual preference is recorded as a preference, not as
    an automatically approved final design specification.
    """

    visual_preferences = []

    for response in discovery_responses:

        answer_data = response.get("answer_data") or {}

        if not isinstance(answer_data, dict):
            continue

        feedback_items = answer_data.get("visual_feedback", [])

        if not isinstance(feedback_items, list):
            feedback_items = []

        for feedback in feedback_items:

            if not isinstance(feedback, dict):
                continue

            visual_preferences.append({
                "project_question_id": response.get(
                    "project_question_id"
                ),
                "sample_id": feedback.get("sample_id"),
                "feedback": feedback.get("feedback"),
                "liked_elements": feedback.get(
                    "liked_elements", []
                ),
                "disliked_elements": feedback.get(
                    "disliked_elements", []
                ),
                "explanation": feedback.get("explanation"),
                "is_client_confirmed": answer_data.get(
                    "confirmed", False
                ),
            })

        combination_instructions = answer_data.get(
            "combination_instructions"
        )

        if combination_instructions:
            visual_preferences.append({
                "project_question_id": response.get(
                    "project_question_id"
                ),
                "type": "combination_instructions",
                "instructions": combination_instructions,
                "is_client_confirmed": answer_data.get(
                    "confirmed", False
                ),
            })

        if answer_data.get("rejected_all") is True:
            visual_preferences.append({
                "project_question_id": response.get(
                    "project_question_id"
                ),
                "type": "rejected_all_visual_options",
                "description": (
                    "The client rejected all presented visual options."
                ),
            })

    return visual_preferences


# ==================================================
# 5. BUILD EDITABLE PROJECT BRIEF
# ==================================================

def build_project_brief(project_id: str) -> dict:
    """
    Build a structured editable project brief.

    AI suggestions and unresolved requirements remain separate
    from confirmed project scope.
    """

    project = get_project_details(project_id)

    analysis = get_effective_analysis(project_id)

    requirement_sections = build_requirement_sections(project_id)

    discovery_responses = build_client_discovery_section(
        project_id
    )

    visual_preferences = extract_visual_preferences(
        discovery_responses
    )

    # Only creator-reviewed Confirmed requirements are treated
    # as confirmed scope in the generated brief.
    confirmed_requirements = requirement_sections["confirmed"]

    unresolved_requirements = (
        requirement_sections["unclear"]
        + requirement_sections["missing"]
    )

    brief_content = {
        "project_overview": {
            "project_name": project.get("project_name"),
            "domain": project.get("domain"),
            "project_summary": analysis.get("project_summary"),
            "original_client_request": project.get(
                "original_request"
            ),
            "additional_context": project.get(
                "additional_context"
            ),
        },

        "agreed_scope": {
            "description": (
                "Requirements currently classified as Confirmed "
                "after applying the freelancer's saved reviews."
            ),
            "requirements": confirmed_requirements,
        },

        "deliverables_checklist": [
            {
                "deliverable": item["requirement"],
                "priority": item["priority"],
                "status": "To be delivered",
                "acceptance_criteria": (
                    "To be defined and confirmed by the project "
                    "creator and client."
                ),
            }
            for item in confirmed_requirements
        ],

        "client_discovery": {
            "responses": discovery_responses,
            "visual_preferences": visual_preferences,
        },

        "unresolved_requirements": {
            "description": (
                "These items need further clarification. "
                "They must not be treated as agreed scope."
            ),
            "requirements": unresolved_requirements,
        },

        "contradictions": analysis.get("contradictions", []),

        "potential_conflicts": analysis.get(
            "potential_conflicts", []
        ),

        "approval_information": {
            "status": "Pending",
            "client_approval_required": True,
            "creator_review_required": True,
            "is_legal_signature": False,
        },

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
    }

    return brief_content


# ==================================================
# 6. SAVE BRIEF TO SUPABASE
# ==================================================

def generate_and_save_project_brief(
    project_id: str,
) -> dict:
    """
    Generate the project brief and save it as Pending approval.

    A new version is created each time this function is called.
    """

    # Verify project exists.
    get_project_details(project_id)

    # Build the structured brief.
    brief_content = build_project_brief(project_id)

    # Determine the next version number.
    latest_response = (
        supabase.table("generated_briefs")
        .select("version")
        .eq("project_id", project_id)
        .order("version", desc=True)
        .limit(1)
        .execute()
    )

    if latest_response.data:
        latest_version = latest_response.data[0].get(
            "version", 0
        )
        next_version = int(latest_version) + 1
    else:
        next_version = 1

    # Save the generated brief.
    save_response = (
        supabase.table("generated_briefs")
        .insert({
            "project_id": project_id,
            "brief_content": brief_content,
            "version": next_version,
            "approval_status": "Pending",
        })
        .execute()
    )

    if not save_response.data:
        raise RuntimeError(
            "Generated project brief could not be saved."
        )

    saved_brief = save_response.data[0]

    return {
        "message": "Project brief generated successfully.",
        "project_id": project_id,
        "brief_id": saved_brief.get("id"),
        "version": saved_brief.get("version"),
        "approval_status": saved_brief.get(
            "approval_status"
        ),
        "brief_content": saved_brief.get("brief_content"),
    }
