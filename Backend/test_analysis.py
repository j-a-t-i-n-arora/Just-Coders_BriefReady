
from app.services.analysis_service import analyse_requirements


def main():
    print("Testing BriefReady requirement analysis...")

    result = analyse_requirements(
        project_name="Bakery Website",
        original_request=(
            "I want a modern bakery website where customers "
            "can browse cakes and pastries, place orders online, "
            "and make online payments."
        ),
        additional_context=(
            "The business is an independent bakery."
        ),
        domain="Web"
    )

    print("\n========== ANALYSIS RESULT ==========")
    print(result.model_dump_json(indent=2))
    print("\n========== TEST PASSED ==========")


if __name__ == "__main__":
    main()
