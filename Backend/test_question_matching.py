
from app.services.question_matching_service import match_questions


sample_analysis = {
    "confirmed": [
        {"requirement": "Customers can browse products"}
    ],
    "unclear": [
        {
            "requirement": "The website design style is not specified",
            "status": "Unclear"
        }
    ],
    "missing": [
        {
            "requirement": "Payment gateway is not specified",
            "status": "Missing"
        }
    ]
}


sample_question_bank = [
    {
        "id": "q1",
        "domain": "Web",
        "category": "Payment Integration",
        "freelancer_question": "Check which payment gateway is required.",
        "client_question": "Which payment methods or payment gateway would you prefer?",
        "reason": "Payment integration must be clarified.",
        "priority": "High",
        "is_active": True
    },
    {
        "id": "q2",
        "domain": "Web",
        "category": "Visual Design",
        "freelancer_question": "Clarify the website's visual design preferences.",
        "client_question": "Do you have a preferred visual style for your website?",
        "reason": "The design direction is unclear.",
        "priority": "Medium",
        "is_active": True
    },
    {
        "id": "q3",
        "domain": "Mobile",
        "category": "App Notifications",
        "freelancer_question": "Check notification requirements.",
        "client_question": "Do you need push notifications?",
        "reason": "Mobile notification requirements.",
        "priority": "Medium",
        "is_active": True
    }
]


results = match_questions(
    analysis=sample_analysis,
    domain="Web",
    question_bank=sample_question_bank
)


print("\nMATCHING TEST RESULTS")
print("--------------------")

for result in results:
    print("\nRequirement:", result["requirement"])
    print("Question ID:", result["question_id"])
    print("Freelancer:", result["freelancer_question"])
    print("Client:", result["client_question"])
    print("Match score:", result["match_score"])


selected_ids = {result["question_id"] for result in results}

assert "q1" in selected_ids, "Payment question was not matched"
assert "q2" in selected_ids, "Design question was not matched"
assert "q3" not in selected_ids, "Wrong domain question was matched"

print("\nTEST PASSED!")
