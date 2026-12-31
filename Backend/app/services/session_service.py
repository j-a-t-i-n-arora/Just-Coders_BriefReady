"""Secure client discovery session operations for BriefReady."""

from datetime import datetime, timedelta, timezone
import hashlib
import secrets

from app.database import supabase


DEFAULT_SESSION_LIFETIME_DAYS = 7
MIN_SESSION_LIFETIME_DAYS = 1
MAX_SESSION_LIFETIME_DAYS = 30


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _hash_token(token: str) -> str:
    """Return a SHA-256 hash; never store the raw access token."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _get_project(project_id: str) -> dict:
    response = (
        supabase.table("projects")
        .select("id, project_name, status")
        .eq("id", project_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Project not found.")

    return response.data[0]


def create_client_session(
    project_id: str,
    lifetime_days: int = DEFAULT_SESSION_LIFETIME_DAYS,
) -> dict:
    """Create a private client session and return its raw token once."""
    if not MIN_SESSION_LIFETIME_DAYS <= lifetime_days <= MAX_SESSION_LIFETIME_DAYS:
        raise ValueError(
            f"Session lifetime must be between {MIN_SESSION_LIFETIME_DAYS} "
            f"and {MAX_SESSION_LIFETIME_DAYS} days."
        )

    _get_project(project_id)

    raw_token = secrets.token_urlsafe(32)
    token_hash = _hash_token(raw_token)
    expires_at = _utc_now() + timedelta(days=lifetime_days)

    response = (
        supabase.table("client_sessions")
        .insert(
            {
                "project_id": project_id,
                "token_hash": token_hash,
                "status": "active",
                "expires_at": expires_at.isoformat(),
            }
        )
        .execute()
    )

    if not response.data:
        raise ValueError("Client session could not be created.")

    session = response.data[0]

    return {
        "session": {
            "id": session["id"],
            "project_id": session["project_id"],
            "status": session["status"],
            "expires_at": session["expires_at"],
            "created_at": session["created_at"],
        },
        "access_token": raw_token,
        "token_type": "Bearer",
    }


def validate_client_session(token: str) -> dict:
    """Validate a client token and return its session and project context."""
    if not isinstance(token, str) or not token.strip():
        raise ValueError("A valid session token is required.")

    token_hash = _hash_token(token.strip())

    response = (
        supabase.table("client_sessions")
        .select("id, project_id, status, expires_at, revoked_at")
        .eq("token_hash", token_hash)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Invalid client session token.")

    session = response.data[0]

    if session.get("status") != "active":
        raise ValueError("This client session has been revoked.")

    expires_at = datetime.fromisoformat(
        session["expires_at"].replace("Z", "+00:00")
    )

    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at <= _utc_now():
        raise ValueError("This client session has expired.")

    supabase.table("client_sessions").update(
        {"last_accessed_at": _utc_now().isoformat()}
    ).eq("id", session["id"]).execute()

    return {
        "session_id": session["id"],
        "project_id": session["project_id"],
        "expires_at": session["expires_at"],
    }


def revoke_client_session(project_id: str, session_id: str) -> dict:
    """Revoke one session belonging to the specified project."""
    response = (
        supabase.table("client_sessions")
        .select("id, status")
        .eq("id", session_id)
        .eq("project_id", project_id)
        .limit(1)
        .execute()
    )

    if not response.data:
        raise ValueError("Client session not found for this project.")

    session = response.data[0]

    if session.get("status") == "revoked":
        return {
            "session_id": session_id,
            "status": "revoked",
            "already_revoked": True,
        }

    revoked_at = _utc_now().isoformat()

    update_response = (
        supabase.table("client_sessions")
        .update(
            {
                "status": "revoked",
                "revoked_at": revoked_at,
            }
        )
        .eq("id", session_id)
        .eq("project_id", project_id)
        .execute()
    )

    if not update_response.data:
        raise ValueError("Client session could not be revoked.")

    return {
        "session_id": session_id,
        "status": "revoked",
        "already_revoked": False,
    }
