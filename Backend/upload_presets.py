
import argparse
import re
import sys
from pathlib import Path

from app.database import supabase
from app.services.storage_service import upload_design_sample


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
PRESET_FOLDER = BASE_DIR / "preset_assets"

DOMAIN = "Web"
BUCKET_FOLDER = "web"

SUPPORTED_EXTENSIONS = {".png"}

# --------------------------------------------------
# HELPERS
# --------------------------------------------------


def slugify(value: str) -> str:
    """Convert text into a safe storage filename."""

    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "-", value)
    return value.strip("-")


def parse_filename(file_path: Path):
    """
    Expected filename:
    Project Category_Visual Style.png

    Split only at the first underscore so that
    additional underscores remain part of the style.
    """

    filename = file_path.stem

    if "_" not in filename:
        raise ValueError(
            "Filename does not follow Category_Style format"
        )

    category, visual_style = filename.split("_", 1)

    category = category.strip()
    visual_style = visual_style.strip()

    if not category or not visual_style:
        raise ValueError("Category or visual style is empty")

    return category, visual_style


def find_preset_files():
    """Find all PNG files, including nested folders."""

    if not PRESET_FOLDER.exists():
        raise FileNotFoundError(
            f"Preset folder not found: {PRESET_FOLDER}"
        )

    files = [
        path
        for path in PRESET_FOLDER.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]

    return sorted(files)


def check_existing_record(category: str, filename: str):
    """
    Check whether this exact preset already exists
    in the design_samples table.
    """

    response = (
        supabase.table("design_samples")
        .select("id, name, preview_url")
        .eq("domain", DOMAIN)
        .eq("project_category", category)
        .eq("name", filename)
        .limit(1)
        .execute()
    )

    return bool(response.data)


# --------------------------------------------------
# DRY RUN
# --------------------------------------------------


def run_dry_run(files):
    print("\n========== PRESET DRY RUN ==========\n")

    valid = []
    invalid = []

    for file_path in files:
        try:
            category, visual_style = parse_filename(file_path)

            valid.append(
                (file_path, category, visual_style)
            )

            print(f"[VALID] {file_path.name}")
            print(f"        Category: {category}")
            print(f"        Style:    {visual_style}")

        except ValueError as error:
            invalid.append((file_path.name, str(error)))
            print(f"[INVALID] {file_path.name}: {error}")

    print("\n========== SUMMARY ==========")
    print(f"Total PNG files: {len(files)}")
    print(f"Valid presets:   {len(valid)}")
    print(f"Invalid files:   {len(invalid)}")
    print(f"Domain:          {DOMAIN}")

    print("\nNo files were uploaded or database records changed.")

    return valid


# --------------------------------------------------
# ACTUAL UPLOAD
# --------------------------------------------------


def upload_presets(valid_presets):
    print("\n========== STARTING UPLOAD ==========\n")

    uploaded = 0
    skipped = 0
    failed = 0

    for index, (file_path, category, visual_style) in enumerate(
        valid_presets, start=1
    ):

        filename = file_path.stem

        print(
            f"\n[{index}/{len(valid_presets)}] "
            f"Processing: {file_path.name}"
        )

        try:
            # Check database for an existing record.
            if check_existing_record(category, filename):
                print("[SKIPPED] Preset already exists in database.")
                skipped += 1
                continue

            # Read image.
            file_bytes = file_path.read_bytes()

            if not file_bytes:
                raise ValueError("Image file is empty")

            # Build a deterministic storage path.
            category_slug = slugify(category)
            style_slug = slugify(visual_style)

            storage_path = (
                f"{BUCKET_FOLDER}/"
                f"{category_slug}/"
                f"{style_slug}.png"
            )

            # Upload image using existing storage service.
            public_url = upload_design_sample(
                file_bytes=file_bytes,
                file_path=storage_path,
                content_type="image/png"
            )

            # Save metadata in Supabase.
            record = {
                "project_category": category,
                "domain": DOMAIN,
                "name": filename,
                "tagline": visual_style,
                "description": (
                    f"{visual_style} visual preset "
                    f"for {category}."
                ),
                "preview_url": public_url,
                "design_data": {
                    "visual_style": visual_style,
                    "source_filename": file_path.name,
                    "storage_path": storage_path
                },
                "is_active": True,
            }

            supabase.table("design_samples").insert(
                record
            ).execute()

            print("[SUCCESS] Image and database record uploaded.")
            uploaded += 1

        except Exception as error:
            print(f"[FAILED] {file_path.name}")
            print(f"         Reason: {error}")
            failed += 1

    print("\n========== UPLOAD SUMMARY ==========")
    print(f"Uploaded: {uploaded}")
    print(f"Skipped:  {skipped}")
    print(f"Failed:   {failed}")
    print(f"Total:    {len(valid_presets)}")

    print("\nUpload process finished.")


# --------------------------------------------------
# MAIN
# --------------------------------------------------


def main():

    parser = argparse.ArgumentParser(
        description="Bulk upload BriefReady Web design presets"
    )

    parser.add_argument(
        "--upload",
        action="store_true",
        help="Perform actual Supabase upload"
    )

    args = parser.parse_args()

    print("\nBriefReady - Web Preset Bulk Uploader")
    print("------------------------------------")

    try:
        files = find_preset_files()

        if not files:
            print(
                f"\nNo PNG files found inside: {PRESET_FOLDER}"
            )
            sys.exit(1)

        valid_presets = run_dry_run(files)

        if not args.upload:
            print(
                "\nTo perform the actual upload after checking "
                "the dry-run output, run:"
            )
            print("python upload_presets.py --upload")
            return

        if not valid_presets:
            print("\nNo valid presets available for upload.")
            return

        print(
            "\nIMPORTANT: This will upload images to Supabase "
            "and create database records."
        )

        confirmation = input(
            "\nType UPLOAD to continue: "
        ).strip()

        if confirmation != "UPLOAD":
            print("\nUpload cancelled. No changes made.")
            return

        upload_presets(valid_presets)

    except Exception as error:
        print(f"\nERROR: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
