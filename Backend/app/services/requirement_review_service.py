
from datetime import datetime, timezone
from typing import Any

from app.database import supabase


VALID_CATEGORIES = {"confirmed", "unclear", "missing"}


def get_latest_analysis(project_id: str) -> dict:
    response = (
        supabase.table("requirement_analysis")
        .select("analysis_data")
        .eq("project_id", project_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("No AI analysis found for this project.")

    analysis_data = response.data[0].get("analysis_data")

    if not isinstance(analysis_data, dict):
        raise ValueError("The stored AI analysis data is invalid.")

    return analysis_data


def get_creator_edited_analysis(project_id: str) -> dict | None:
    """Return the creator-edited analysis when one exists."""
    response = (
        supabase.table("creator_edited_analyses")
        .select("analysis_data")
        .eq("project_id", project_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        return None

    analysis_data = response.data[0].get("analysis_data")
    if not isinstance(analysis_data, dict):
        raise ValueError("The stored creator-edited analysis data is invalid.")

    return analysis_data


def get_effective_analysis(project_id: str) -> dict:
    """Return creator-edited analysis if present, otherwise original AI analysis."""
    return get_creator_edited_analysis(project_id) or get_latest_analysis(project_id)


def save_creator_edited_analysis(project_id: str, analysis_data: Any) -> dict:
    """Validate and separately persist the creator-edited analysis."""
    from app.schemas.analysis import RequirementAnalysis

    project_response = (
        supabase.table("projects")
        .select("id")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )
    if not project_response.data:
        raise ValueError("Project not found.")

    if hasattr(analysis_data, "model_dump"):
        analysis_data = analysis_data.model_dump(mode="json")

    if not isinstance(analysis_data, dict):
        raise ValueError("Analysis data must be a JSON object.")

    validated_analysis = RequirementAnalysis.model_validate(analysis_data)
    normalized_data = validated_analysis.model_dump(mode="json")

    # Preserve the original AI analysis and its evidence. Only the separate
    # creator_edited_analyses row is inserted or updated here.
    now = datetime.now(timezone.utc).isoformat()
    response = (
        supabase.table("creator_edited_analyses")
        .upsert(
            {
                "project_id": project_id,
                "analysis_data": normalized_data,
                "is_creator_edited": True,
                "updated_at": now,
            },
            on_conflict="project_id",
        )
        .execute()
    )

    if not response.data:
        raise RuntimeError("Failed to save creator-edited analysis.")

    return response.data[0]


def find_ai_requirement(
    analysis_data: dict,
    requirement_category: str,
    requirement_text: str
) -> dict:

    if requirement_category not in VALID_CATEGORIES:
        raise ValueError("Invalid requirement category.")

    category_items = analysis_data.get(requirement_category, [])

    if not isinstance(category_items, list):
        raise ValueError("Invalid requirement category data.")

    for item in category_items:
        if (
            isinstance(item, dict)
            and item.get("requirement") == requirement_text
        ):
            return item

    raise ValueError(
        "Requirement not found in the original AI analysis."
    )


def save_requirement_review(
    project_id: str,
    review_data: Any
) -> dict:

    if hasattr(review_data, "model_dump"):
        review_data = review_data.model_dump()

    if not isinstance(review_data, dict):
        raise ValueError("Invalid review data.")

    requirement_category = review_data.get("requirement_category")
    requirement_text = review_data.get("requirement_text", "").strip()

    reviewed_status = review_data.get("reviewed_status")
    reviewed_priority = review_data.get("reviewed_priority")
    reviewer_note = review_data.get("reviewer_note")
    is_reviewed = review_data.get("is_reviewed", True)

    if not requirement_text:
        raise ValueError("Requirement text cannot be empty.")

    project_response = (
        supabase.table("projects")
        .select("id")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )

    if not project_response.data:
        raise ValueError("Project not found.")

    analysis_data = get_latest_analysis(project_id)

    ai_requirement = find_ai_requirement(
        analysis_data=analysis_data,
        requirement_category=requirement_category,
        requirement_text=requirement_text
    )

    ai_status = ai_requirement.get("status")
    ai_priority = ai_requirement.get("priority")

    if not ai_status or not ai_priority:
        raise ValueError(
            "Original AI requirement is missing status or priority."
        )

    now = datetime.now(timezone.utc).isoformat()

    review_record = {
        "project_id": project_id,
        "requirement_category": requirement_category,
        "requirement_text": requirement_text,
        "ai_status": ai_status,
        "reviewed_status": reviewed_status,
        "ai_priority": ai_priority,
        "reviewed_priority": reviewed_priority,
        "reviewer_note": reviewer_note,
        "is_reviewed": is_reviewed,
        "reviewed_at": now if is_reviewed else None,
        "updated_at": now
    }

    response = (
        supabase.table("requirement_reviews")
        .upsert(
            review_record,
            on_conflict=(
                "project_id,requirement_category,requirement_text"
            )
        )
        .execute()
    )

    if not response.data:
        raise RuntimeError("Failed to save the requirement review.")

    return response.data[0]


def get_project_requirement_reviews(project_id: str) -> dict:
    """
    Fetch all AI requirements and merge saved freelancer reviews.
    Requirements without a review remain marked as unreviewed.
    """

    project_response = (
        supabase.table("projects")
        .select("id")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )

    if not project_response.data:
        raise ValueError("Project not found.")

    analysis_data = get_effective_analysis(project_id)

    review_response = (
        supabase.table("requirement_reviews")
        .select("*")
        .eq("project_id", project_id)
        .execute()
    )

    saved_reviews = review_response.data or []

    review_lookup = {
        (
            review["requirement_category"],
            review["requirement_text"]
        ): review
        for review in saved_reviews
    }

    requirements = []

    for category in ("confirmed", "unclear", "missing"):
        category_items = analysis_data.get(category, [])
        if not isinstance(category_items, list):
            continue

        for item in category_items:
            if not isinstance(item, dict):
                continue
            requirement_text = item.get("requirement", "")
            if not requirement_text:
                continue

            saved_review = review_lookup.get(
                (category, requirement_text)
            )

            requirements.append({
                "requirement_category": category,
                "requirement_text": requirement_text,
                "source_quote": item.get("source_quote"),
                "reason": item.get("reason"),
                "clarification_question": item.get(
                    "clarification_question"
                ),
                "confidence": item.get("confidence"),

                "ai_status": item.get("status"),
                "ai_priority": item.get("priority"),

                "reviewed_status": (
                    saved_review["reviewed_status"]
                    if saved_review
                    else item.get("status")
                ),

                "reviewed_priority": (
                    saved_review["reviewed_priority"]
                    if saved_review
                    else item.get("priority")
                ),

                "reviewer_note": (
                    saved_review.get("reviewer_note")
                    if saved_review
                    else None
                ),

                "is_reviewed": (
                    saved_review.get("is_reviewed", False)
                    if saved_review
                    else False
                ),

                "reviewed_at": (
                    saved_review.get("reviewed_at")
                    if saved_review
                    else None
                )
            })

    reviewed_count = sum(
        1 for item in requirements if item["is_reviewed"]
    )

    return {
        "project_id": project_id,
        "requirements": requirements,
        "total_requirements": len(requirements),
        "reviewed_count": reviewed_count,
        "pending_count": len(requirements) - reviewed_count
    }
