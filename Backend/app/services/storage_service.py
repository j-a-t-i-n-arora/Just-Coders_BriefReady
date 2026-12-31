
from app.database import supabase


DESIGN_SAMPLES_BUCKET = "design-samples"
DESIGN_PREVIEWS_BUCKET = "design-previews"

SIGNED_URL_EXPIRY = 3600


def upload_design_sample(
    file_bytes: bytes,
    file_path: str,
    content_type: str = "image/png"
) -> str:
    """Upload a reusable design sample and return its public URL."""

    if not file_bytes:
        raise ValueError("Design sample image cannot be empty.")

    storage = supabase.storage.from_(DESIGN_SAMPLES_BUCKET)

    storage.upload(
        path=file_path,
        file=file_bytes,
        file_options={
            "content-type": content_type,
            "upsert": "true"
        }
    )

    return storage.get_public_url(file_path)


def upload_design_preview(
    file_bytes: bytes,
    file_path: str,
    content_type: str = "image/png"
) -> str:
    """Upload a private design preview and return its signed URL."""

    if not file_bytes:
        raise ValueError("Design preview image cannot be empty.")

    storage = supabase.storage.from_(DESIGN_PREVIEWS_BUCKET)

    storage.upload(
        path=file_path,
        file=file_bytes,
        file_options={
            "content-type": content_type,
            "upsert": "true"
        }
    )

    response = storage.create_signed_url(
        path=file_path,
        expires_in=SIGNED_URL_EXPIRY
    )

    signed_url = response.get("signedURL")

    if not signed_url:
        raise RuntimeError("Supabase failed to create a signed URL.")

    return signed_url
