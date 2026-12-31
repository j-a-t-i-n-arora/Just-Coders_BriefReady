
from app.services.question_bank_service import fetch_question_bank


def test_question_bank():
    domains = ["Web", "Mobile", "Branding"]

    print("\nSUPABASE QUESTION BANK TEST")
    print("---------------------------")

    for domain in domains:
        questions = fetch_question_bank(domain)

        print(f"\n{domain}: {len(questions)} active questions")

        if questions:
            sample = questions[0]

            print("Sample category:", sample.get("category"))
            print(
                "Freelancer question:",
                sample.get("freelancer_question")
            )
            print(
                "Client question:",
                sample.get("client_question")
            )

        assert len(questions) > 0, (
            f"No active questions found for {domain}"
        )

    print("\nDATABASE TEST PASSED!")


if __name__ == "__main__":
    test_question_bank()
