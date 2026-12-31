from app.services.followup_service import get_client_followups


sample_questions = [
    {
        "id": "q1",
        "client_question": "Which areas should home delivery cover?",
        "freelancer_question": "Are delivery zones defined?",
        "trigger_answer": "Home delivery",
        "answer_type": "text",
        "options": [],
        "priority": "High",
        "is_active": True,
    },
    {
        "id": "q2",
        "client_question": "Where can customers collect their orders?",
        "freelancer_question": "Are pickup locations defined?",
        "trigger_answer": "Store pickup",
        "answer_type": "text",
        "options": [],
        "priority": "Medium",
        "is_active": True,
    },
    {
        "id": "q3",
        "client_question": "What should happen if an online payment fails?",
        "freelancer_question": "Is failed-payment handling defined?",
        "trigger_answer": "Online payment",
        "answer_type": "text",
        "options": [],
        "priority": "High",
        "is_active": False,
    },
]


# Test 1: Home delivery
result = get_client_followups("Home delivery", sample_questions)

assert len(result) == 1
assert result[0]["id"] == "q1"
assert "freelancer_question" not in result[0]

# Test 2: Store pickup
result = get_client_followups("Store pickup", sample_questions)

assert len(result) == 1
assert result[0]["id"] == "q2"

# Test 3: Multiple selected answers
result = get_client_followups(
    ["Home delivery", "Store pickup"],
    sample_questions
)

assert len(result) == 2

# Test 4: Unmatched answer
result = get_client_followups("Digital delivery", sample_questions)

assert result == []

# Test 5: Empty answer
result = get_client_followups(None, sample_questions)

assert result == []

# Test 6: Inactive follow-up must not appear
result = get_client_followups("Online payment", sample_questions)

assert result == []

print("All follow-up tests passed!")