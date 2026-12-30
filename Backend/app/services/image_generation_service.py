
import os
import base64
import logging
import uuid
from urllib.parse import quote

import httpx
from google import genai
from google.genai import types

from app.services.storage_service import upload_design_preview


logger = logging.getLogger(__name__)


# ==================================================
# 1. MODEL CONFIGURATION
# ==================================================

GEMINI_PROMPT_MODEL = "gemini-3.1-flash-lite"

POLLINATIONS_MODEL = "black-forest-labs/flux.1-schnell"
CLOUDFLARE_MODEL = "@cf/black-forest-labs/flux-2-klein-4b"
GEMINI_IMAGE_MODEL = "gemini-3.1-flash-image"

REQUEST_TIMEOUT = 120.0

SUPPORTED_DOMAINS = {"Web", "Mobile", "Branding"}

MIN_PROMPT_WORDS = 150
MAX_PROMPT_WORDS = 350

PROMPT_GENERATION_ATTEMPTS = 2


# ==================================================
# 2. GEMINI DYNAMIC PROMPT GENERATOR
# ==================================================

def generate_concise_image_prompt(
    project_description: str,
    design_preferences: str,
    domain: str,
) -> str:
    """
    Generate a dynamic image-generation prompt using Gemini.

    Prompt length must be between 200 and 500 words.
    If the generated prompt is too short, Gemini gets
    one additional attempt.
    """

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing.")

    if domain not in SUPPORTED_DOMAINS:
        raise ValueError("Unsupported project domain.")

    client = genai.Client(api_key=api_key)

    instructions = f"""
You are an expert UI/UX and visual design prompt engineer.

Your task is to create ONE detailed, professional image-generation
prompt using the project information and client preferences below.

PROMPT REQUIREMENTS:

1. The final prompt MUST contain between {MIN_PROMPT_WORDS}
   and {MAX_PROMPT_WORDS} words.
2. Write a detailed but focused visual description.
3. Prioritize the client's explicitly stated preferences.
4. Do not invent business features, services or requirements.
5. Describe relevant visual hierarchy and layout.
6. Include colour palette and typography directions
   when supported by the client information.
7. Include spacing, alignment and composition details.
8. Adapt the visual instructions to the specified domain.
9. Make the result polished, realistic and professional.
10. Avoid repetitive descriptions and unnecessary filler.
11. Do not include explanations, headings or alternatives.
12. Return only the final image-generation prompt.
13. The result must be an illustrative design concept,
    not a final approved design.
14. Do not use or request reference images.

DOMAIN:
{domain}

PROJECT DESCRIPTION:
{project_description.strip()}

CLIENT DESIGN PREFERENCES:
{design_preferences.strip()}
""".strip()

    for attempt in range(1, PROMPT_GENERATION_ATTEMPTS + 1):

        try:
            response = client.models.generate_content(
                model=GEMINI_PROMPT_MODEL,
                contents=instructions,
                config=types.GenerateContentConfig(
                    temperature=0.2,
                    max_output_tokens=800,
                ),
            )

            if not response.text:
                raise RuntimeError(
                    "Gemini did not return an image-generation prompt."
                )

            prompt = " ".join(response.text.strip().split())

            if not prompt:
                raise RuntimeError(
                    "Gemini generated an empty prompt."
                )

            word_count = len(prompt.split())

            # Accept only prompts within the requested range.
            if MIN_PROMPT_WORDS <= word_count <= MAX_PROMPT_WORDS:

                logger.info(
                    "Gemini prompt generated successfully. "
                    "Word count: %s",
                    word_count,
                )

                return prompt

            logger.warning(
                "Gemini prompt length outside allowed range. "
                "Attempt: %s, Word count: %s",
                attempt,
                word_count,
            )

            # Ask Gemini to correct the prompt length.
            instructions = f"""
Rewrite the following image-generation prompt.

STRICT REQUIREMENT:
The rewritten prompt must contain between
{MIN_PROMPT_WORDS} and {MAX_PROMPT_WORDS} words.

Preserve all important project requirements and client preferences.
Add useful visual details where necessary.
Do not repeat information or add unsupported project features.
Return only the rewritten image-generation prompt.

PROMPT TO REWRITE:
{prompt}
""".strip()

        except Exception as error:
            logger.warning(
                "Gemini prompt generation attempt %s failed: %s",
                attempt,
                str(error)[:300],
            )

            if attempt == PROMPT_GENERATION_ATTEMPTS:
                raise RuntimeError(
                    "Gemini could not generate a valid "
                    "200-500 word image prompt."
                ) from error

    raise RuntimeError(
        "Could not generate an image prompt within the required word range."
    )


# ==================================================
# 3. POLLINATIONS IMAGE GENERATION
# ==================================================

def generate_with_pollinations(prompt: str) -> tuple[bytes, str]:
    """Primary provider: Pollinations text-to-image API."""

    api_key = os.getenv("POLLINATIONS_API_KEY")

    if not api_key:
        raise RuntimeError("POLLINATIONS_API_KEY is missing.")

    encoded_prompt = quote(prompt, safe="")
    url = f"https://gen.pollinations.ai/image/{encoded_prompt}"

    response = httpx.get(
        url,
        headers={
            "Authorization": f"Bearer {api_key}"
        },
        params={
            "model": POLLINATIONS_MODEL
        },
        timeout=REQUEST_TIMEOUT,
        follow_redirects=True,
    )

    response.raise_for_status()

    content_type = response.headers.get("content-type", "")

    if not content_type.startswith("image/"):
        raise RuntimeError(
            f"Pollinations returned a non-image response: {content_type}"
        )

    if not response.content:
        raise RuntimeError(
            "Pollinations returned an empty image."
        )

    return response.content, content_type.split(";")[0]


# ==================================================
# 4. CLOUDFLARE IMAGE GENERATION
# ==================================================

def generate_with_cloudflare(prompt: str) -> tuple[bytes, str]:
    """Backup 1: Cloudflare Workers AI text-to-image API."""

    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")

    if not account_id or not api_token:
        raise RuntimeError(
            "Cloudflare credentials are missing."
        )

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{CLOUDFLARE_MODEL}"
    )

    response = httpx.post(
        url,
        headers={
            "Authorization": f"Bearer {api_token}"
        },
        files={
            "prompt": (None, prompt),
            "width": (None, "1024"),
            "height": (None, "768"),
        },
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    content_type = response.headers.get("content-type", "")

    if content_type.startswith("image/"):
        return response.content, content_type.split(";")[0]

    result = response.json()

    if not result.get("success", False):
        raise RuntimeError(
            "Cloudflare Workers AI reported a failed request."
        )

    image_data = result.get("result", {}).get("image")

    if not image_data:
        raise RuntimeError(
            "Cloudflare response did not contain an image."
        )

    image_bytes = base64.b64decode(image_data)

    if not image_bytes:
        raise RuntimeError(
            "Cloudflare returned an empty image."
        )

    return image_bytes, "image/jpeg"


# ==================================================
# 5. GEMINI IMAGE GENERATION
# ==================================================

def generate_with_gemini(prompt: str) -> tuple[bytes, str]:
    """Backup 2: Gemini text-to-image API."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY is missing."
        )

    client = genai.Client(api_key=api_key)

    response = client.models.generate_content(
        model=GEMINI_IMAGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"]
        ),
    )

    if not response.candidates:
        raise RuntimeError(
            "Gemini returned no image candidates."
        )

    for candidate in response.candidates:

        if not candidate.content:
            continue

        for part in candidate.content.parts or []:

            if part.inline_data and part.inline_data.data:

                image_bytes = part.inline_data.data

                mime_type = (
                    part.inline_data.mime_type or "image/png"
                )

                if isinstance(image_bytes, str):
                    image_bytes = base64.b64decode(image_bytes)

                if not image_bytes:
                    continue

                return image_bytes, mime_type

    raise RuntimeError(
        "Gemini response did not contain an image."
    )


# ==================================================
# 6. MAIN DESIGN PREVIEW GENERATOR
# ==================================================

def generate_design_preview(
    project_description: str,
    design_preferences: str,
    domain: str,
    project_id: str,
) -> dict:
    """
    Generate an illustrative design concept.

    STEP 1:
        Gemini generates a dynamic 200-500 word prompt.

    STEP 2:
        Try image generation providers in order:

        1. Pollinations
        2. Cloudflare Workers AI
        3. Gemini

    STEP 3:
        Upload the first successfully generated image
        to Supabase storage.
    """

    if not project_description or not project_description.strip():
        raise ValueError(
            "Project description cannot be empty."
        )

    if not design_preferences or not design_preferences.strip():
        raise ValueError(
            "Design preferences cannot be empty."
        )

    if domain not in SUPPORTED_DOMAINS:
        raise ValueError(
            "Domain must be Web, Mobile or Branding."
        )

    if not project_id or not project_id.strip():
        raise ValueError(
            "Project ID cannot be empty."
        )

    # ----------------------------------------------
    # STEP 1: GENERATE DYNAMIC GEMINI PROMPT
    # ----------------------------------------------

    prompt = generate_concise_image_prompt(
        project_description=project_description,
        design_preferences=design_preferences,
        domain=domain,
    )

    prompt_word_count = len(prompt.split())

    logger.info(
        "Image prompt ready. Word count: %s",
        prompt_word_count,
    )

    # ----------------------------------------------
    # STEP 2: IMAGE PROVIDER FALLBACK
    # ----------------------------------------------

    providers = [
        (
            "Pollinations",
            POLLINATIONS_MODEL,
            generate_with_pollinations,
        ),
        (
            "Cloudflare Workers AI",
            CLOUDFLARE_MODEL,
            generate_with_cloudflare,
        ),
        (
            "Gemini",
            GEMINI_IMAGE_MODEL,
            generate_with_gemini,
        ),
    ]

    failures = []

    for provider_name, model_name, generate_function in providers:

        try:
            logger.info(
                "Trying image provider: %s",
                provider_name,
            )

            image_bytes, content_type = generate_function(prompt)

            if not image_bytes:
                raise RuntimeError(
                    "Image provider returned empty image data."
                )

            # --------------------------------------
            # STEP 3: CREATE UNIQUE STORAGE PATH
            # --------------------------------------

            extension = {
                "image/jpeg": "jpg",
                "image/png": "png",
                "image/webp": "webp",
            }.get(content_type, "png")

            file_path = (
                f"{project_id}/design-preview-"
                f"{uuid.uuid4().hex}.{extension}"
            )

            # --------------------------------------
            # STEP 4: UPLOAD IMAGE TO SUPABASE
            # --------------------------------------

            preview_url = upload_design_preview(
                file_bytes=image_bytes,
                file_path=file_path,
                content_type=content_type,
            )

            logger.info(
                "Design concept generated successfully using %s",
                provider_name,
            )

            return {
                "project_id": project_id,
                "preview_url": preview_url,
                "domain": domain,
                "provider_name": provider_name,
                "model": model_name,
                "prompt_model": GEMINI_PROMPT_MODEL,
                "generated_prompt": prompt,
                "prompt_word_count": prompt_word_count,
                "concept_status": (
                    "Illustrative concept - awaiting human selection"
                ),
            }

        except Exception as error:

            logger.warning(
                "%s image generation failed: %s",
                provider_name,
                str(error)[:300],
            )

            failures.append(provider_name)

    raise RuntimeError(
        "All image generation providers failed: "
        + ", ".join(failures)
        + ". Please use curated design samples as the fallback."
    )
