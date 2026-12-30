
from app.database import supabase


VALID_DOMAINS = {"Web", "Mobile", "Branding"}


def fetch_question_bank(domain: str) -> list[dict]:
    """
    Fetch only active, domain-specific questions.
    Each domain should return exactly its own 150 questions.
    """

    if domain not in VALID_DOMAINS:
        raise ValueError("Unsupported project domain.")

    response = (
        supabase
        .table("question_bank")
        .select("*")
        .in_("domain", [domain, "Shared"])
        .eq("is_active", True)
        .execute()
    )

    return response.data or []
