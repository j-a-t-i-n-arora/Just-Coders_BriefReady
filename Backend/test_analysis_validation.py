
import json
import pytest

from app.services.analysis_service import validate_analysis


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def create_analysis_response(
    confirmed=None,
    unclear=None,
    missing=None,
    contradictions=None,
    potential_conflicts=None
):
    return {
        "project_summary": "Test project requirements analysis.",
        "confirmed": confirmed or [],
        "unclear": unclear or [],
        "missing": missing or [],
        "contradictions": contradictions or [],
        "potential_conflicts": potential_conflicts or []
    }


def create_requirement(
    requirement,
    status,
    source_quote,
    clarification_question=None
):
    return {
        "requirement": requirement,
        "status": status,
        "source_quote": source_quote,
        "reason": "Test requirement classification.",
        "priority": "Medium",
        "confidence": 0.9,
        "clarification_question": clarification_question
    }


def create_contradiction(
    requirement_a,
    requirement_b,
    quote_a,
    quote_b
):
    return {
        "type": "contradiction",
        "requirement_a": requirement_a,
        "requirement_b": requirement_b,
        "source_quote_a": quote_a,
        "source_quote_b": quote_b,
        "explanation": "These requirements cannot reasonably coexist.",
        "clarification_question": "Which requirement should take priority?",
        "priority": "High",
        "confidence": 0.95
    }


def create_trade_off(
    requirement_a,
    requirement_b,
    quote_a,
    quote_b
):
    return {
        "type": "trade_off",
        "requirement_a": requirement_a,
        "requirement_b": requirement_b,
        "source_quote_a": quote_a,
        "source_quote_b": quote_b,
        "explanation": "Both requirements are possible but need balancing.",
        "clarification_question": "How should these requirements be balanced?",
        "priority": "Medium",
        "confidence": 0.9
    }


# ==================================================
# TEST 1: COMPATIBLE REQUIREMENTS
# ==================================================

def test_compatible_requirements_have_no_conflicts():

    original_request = (
        "I want a white background and brown headings. "
        "The website should have product listings and a contact page."
    )

    response = create_analysis_response(
        confirmed=[
            create_requirement(
                "White background",
                "Confirmed",
                "white background"
            ),
            create_requirement(
                "Brown headings",
                "Confirmed",
                "brown headings"
            )
        ]
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert len(result.confirmed) == 2
    assert result.contradictions == []
    assert result.potential_conflicts == []


# ==================================================
# TEST 2: MIXED CONTRADICTION AND TRADE-OFF
# ==================================================

def test_mixed_contradiction_and_trade_off():

    original_request = (
        "The background must be completely white. "
        "The background must be completely black. "
        "I also want high-quality images and animations. "
        "The website must load very quickly on slow internet."
    )

    contradiction = create_contradiction(
        "White background",
        "Black background",
        "The background must be completely white.",
        "The background must be completely black."
    )

    trade_off = create_trade_off(
        "High-quality images and animations",
        "Fast loading on slow internet",
        "I also want high-quality images and animations.",
        "The website must load very quickly on slow internet."
    )

    response = create_analysis_response(
        contradictions=[contradiction],
        potential_conflicts=[trade_off]
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert len(result.contradictions) == 1
    assert len(result.potential_conflicts) == 1
    assert result.contradictions[0].type == "contradiction"
    assert result.potential_conflicts[0].type == "trade_off"


# ==================================================
# TEST 3: INVALID REQUIREMENT SOURCE QUOTE
# ==================================================

def test_invalid_requirement_source_quote_is_skipped():

    original_request = "I want a modern coffee shop website."

    response = create_analysis_response(
        confirmed=[
            create_requirement(
                "Modern website design",
                "Confirmed",
                "I want a modern design"
            )
        ]
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert result.confirmed == []


# ==================================================
# TEST 4: INVALID CONFLICT SOURCE QUOTE
# ==================================================

def test_invalid_conflict_source_quote_becomes_null():

    original_request = (
        "The website must have a white background. "
        "The website must have a black background."
    )

    contradiction = create_contradiction(
        "White background",
        "Black background",
        "The website must have a white background.",
        "This quote does not exist in the request."
    )

    response = create_analysis_response(
        contradictions=[contradiction]
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert len(result.contradictions) == 1

    assert (
        result.contradictions[0].source_quote_a
        == "The website must have a white background."
    )

    assert result.contradictions[0].source_quote_b is None


# ==================================================
# TEST 5: DUPLICATE CONFLICT PAIR
# ==================================================

def test_duplicate_pair_across_conflict_categories_is_removed():

    original_request = (
        "The website must have a white background. "
        "The website must have a black background."
    )

    contradiction = create_contradiction(
        "White background",
        "Black background",
        "The website must have a white background.",
        "The website must have a black background."
    )

    duplicate_trade_off = create_trade_off(
        "White background",
        "Black background",
        "The website must have a white background.",
        "The website must have a black background."
    )

    response = create_analysis_response(
        contradictions=[contradiction],
        potential_conflicts=[duplicate_trade_off]
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert len(result.contradictions) == 1
    assert result.potential_conflicts == []


# ==================================================
# TEST 6: EMPTY CONFLICT ARRAYS
# ==================================================

def test_empty_conflict_arrays_are_valid():

    original_request = "I want a simple coffee shop website."

    response = create_analysis_response()

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert result.contradictions == []
    assert result.potential_conflicts == []


# ==================================================
# TEST 7: INVALID JSON
# ==================================================

def test_invalid_json_is_rejected():

    original_request = "I want a coffee shop website."

    with pytest.raises(ValueError):
        validate_analysis(
            "This is not valid JSON",
            original_request
        )




def test_requirement_coverage_calculation():

    original_request = (
        "I want a white background, brown headings, "
        "product listings, contact page, mobile support, "
        "online payments, customer login, order tracking, "
        "reviews and a blog."
    )

    confirmed_quotes = [
        "white background",
        "brown headings",
        "product listings",
        "contact page",
        "mobile support",
        "online payments"
    ]

    unclear_quotes = [
        "customer login",
        "order tracking"
    ]

    # Verify every test quote exists in the original request.
    for quote in confirmed_quotes + unclear_quotes:
        assert quote in original_request, (
            f"Test setup error: quote not found: {quote}"
        )

    confirmed = [
        create_requirement(
            f"Confirmed requirement {i + 1}",
            "Confirmed",
            quote
        )
        for i, quote in enumerate(confirmed_quotes)
    ]

    unclear = [
        create_requirement(
            f"Unclear requirement {i + 1}",
            "Unclear",
            quote,
            "Please provide more details."
        )
        for i, quote in enumerate(unclear_quotes)
    ]

    missing = [
        create_requirement(
            "Customer reviews",
            "Missing",
            None,
            "Should customer reviews be supported?"
        ),
        create_requirement(
            "Blog",
            "Missing",
            None,
            "Should a blog be included?"
        )
    ]

    response = create_analysis_response(
        confirmed=confirmed,
        unclear=unclear,
        missing=missing
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    # Classification checks
    assert len(result.confirmed) == 6
    assert len(result.unclear) == 2
    assert len(result.missing) == 2

    # Coverage checks
    assert result.coverage.total_requirements == 10
    assert result.coverage.confirmed_count == 6
    assert result.coverage.unclear_count == 2
    assert result.coverage.missing_count == 2
    assert result.coverage.coverage_percentage == 60.0


# ==================================================
# TEST 9: ALL REQUIREMENTS CONFIRMED = 100%
# ==================================================

def test_all_confirmed_requirements_give_100_percent():

    original_request = (
        "I want a white background and brown headings."
    )

    confirmed = [
        create_requirement(
            "White background",
            "Confirmed",
            "white background"
        ),
        create_requirement(
            "Brown headings",
            "Confirmed",
            "brown headings"
        )
    ]

    response = create_analysis_response(
        confirmed=confirmed
    )

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert result.coverage.total_requirements == 2
    assert result.coverage.confirmed_count == 2
    assert result.coverage.unclear_count == 0
    assert result.coverage.missing_count == 0
    assert result.coverage.coverage_percentage == 100.0


# ==================================================
# TEST 10: NO REQUIREMENTS = 0%
# ==================================================

def test_no_requirements_give_zero_coverage():

    original_request = "I want a website."

    response = create_analysis_response()

    result = validate_analysis(
        json.dumps(response),
        original_request
    )

    assert result.coverage.total_requirements == 0
    assert result.coverage.confirmed_count == 0
    assert result.coverage.unclear_count == 0
    assert result.coverage.missing_count == 0
    assert result.coverage.coverage_percentage == 0.0
