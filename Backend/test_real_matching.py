
from app.services.question_bank_service import fetch_question_bank
from app.services.question_matching_service import match_questions


# Step 1: Sample AI analysis
sample_analysis = {
    "confirmed": [
        {
            "requirement": "Customers can browse products",
            "status": "Confirmed"
        }
    ],
    "unclear": [
        {
            "requirement": "The website design style and visual preferences are unclear",
            "status": "Unclear"
        }
    ],
    "missing": [
        {
            "requirement": "Payment gateway and payment methods are not specified",
            "status": "Missing"
        },
        {
            "requirement": "Delivery and pickup requirements are not specified",
            "status": "Missing"
        }
    ]
}


# Step 2: Fetch real questions from Supabase
domain = "Web"

print("\nFETCHING REAL QUESTIONS...")
question_bank = fetch_question_bank(domain)

print("Questions fetched:", len(question_bank))


# Step 3: Match findings with real questions
results = match_questions(
    analysis=sample_analysis,
    domain=domain,
    question_bank=question_bank
)


# Step 4: Display selected questions
print("\nREAL QUESTION MATCHING RESULTS")
print("--------------------------------")

for index, result in enumerate(results, start=1):
    print(f"\nMatch {index}")
    print("Requirement:", result["requirement"])
    print("Question ID:", result["question_id"])
    print("Category:", result["category"])
    print("Priority:", result["priority"])
    print("Match score:", result["match_score"])
    print("Freelancer:", result["freelancer_question"])
    print("Client:", result["client_question"])


print("\nTOTAL MATCHES:", len(results))

print("\nREAL MATCHING TEST COMPLETED!")
