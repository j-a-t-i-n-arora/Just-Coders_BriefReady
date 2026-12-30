
from datetime import datetime, timezone

from app.database import supabase


def get_pending_client_brief(project_id: str) -> dict:
    """
    Fetch the latest brief awaiting client approval.
    """

    response = (
        supabase.table("generated_briefs")
        .select("*")
        .eq("project_id", project_id)
        .eq("approval_status", "Pending")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError(
            "No brief is currently awaiting client approval."
        )

    return response.data[0]


def update_client_brief_approval(
    project_id: str,
    approval_status: str
) -> dict:
    """
    Allow the client to approve or reject the latest
    brief that is currently pending approval.
    """

    if approval_status not in {"Approved", "Rejected"}:
        raise ValueError(
            "Approval status must be Approved or Rejected."
        )

    # 1. Find the latest brief awaiting approval.
    pending_brief = get_pending_client_brief(project_id)

    # 2. Update its approval status.
    response = (
        supabase.table("generated_briefs")
        .update({
            "approval_status": approval_status
        })
        .eq("id", pending_brief["id"])
        .eq("project_id", project_id)
        .eq("approval_status", "Pending")
        .execute()
    )

    if not response.data:
        raise ValueError(
            "Brief approval could not be updated. "
            "It may no longer be pending."
        )

    return response.data[0]
