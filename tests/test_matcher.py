import pytest
from matcher import ContentMatcher, CONFIDENCE_THRESHOLD

SAMPLE_CONTENT = [
    {
        "id": 1,
        "title": "Adding fractions with different denominators",
        "body": "To add fractions with different denominators, find a common "
                "denominator, rewrite each fraction, then add the numerators.",
    },
    {
        "id": 2,
        "title": "Solving two-step linear equations",
        "body": "Solve two-step equations by undoing addition or subtraction "
                "first, then undoing multiplication or division.",
    },
    {
        "id": 3,
        "title": "Finding the area of a triangle",
        "body": "The area of a triangle equals one half times base times "
                "height, using the formula A = 1/2 * b * h.",
    },
]


@pytest.fixture
def matcher():
    return ContentMatcher(SAMPLE_CONTENT)


def test_matches_clear_case_to_correct_content(matcher):
    result = matcher.match(
        response_id=1,
        error_description="Student added fractions with different denominators "
        "without finding a common denominator first.",
    )
    assert result.matched_content_id == 1
    assert result.confidence_score > CONFIDENCE_THRESHOLD
    assert result.flagged_for_review is False


def test_matches_second_clear_case(matcher):
    result = matcher.match(
        response_id=2,
        error_description="Student solved a two-step equation but only undid "
        "the multiplication step, forgetting the addition step.",
    )
    assert result.matched_content_id == 2
    assert result.flagged_for_review is False


def test_flags_vague_input_for_review(matcher):
    result = matcher.match(
        response_id=3,
        error_description="idk the student was just confused about stuff",
    )
    assert result.flagged_for_review is True
    assert result.confidence_score < CONFIDENCE_THRESHOLD


def test_handles_empty_input_without_crashing(matcher):
    result = matcher.match(response_id=4, error_description="")
    assert result.matched_content_id is None
    assert result.confidence_score == 0.0
    assert result.flagged_for_review is True


def test_handles_whitespace_only_input(matcher):
    result = matcher.match(response_id=5, error_description="   \n  ")
    assert result.matched_content_id is None
    assert result.flagged_for_review is True


def test_batch_matching_returns_one_result_per_response(matcher):
    responses = [
        {"id": 1, "error_description": "forgot common denominator when adding fractions"},
        {"id": 2, "error_description": "area of triangle computed without dividing by two"},
    ]
    results = matcher.match_batch(responses)
    assert len(results) == 2
    assert {r.response_id for r in results} == {1, 2}


def test_batch_matching_handles_empty_list(matcher):
    assert matcher.match_batch([]) == []


def test_batch_matching_preserves_order_and_flags_empty(matcher):
    responses = [
        {"id": 1, "error_description": ""},
        {"id": 2, "error_description": "forgot common denominator when adding fractions"},
    ]
    results = matcher.match_batch(responses)
    assert len(results) == 2
    assert results[0].matched_content_id is None
    assert results[0].flagged_for_review is True
    assert results[1].matched_content_id == 1


def test_raises_on_empty_content_bank():
    with pytest.raises(ValueError):
        ContentMatcher([])
