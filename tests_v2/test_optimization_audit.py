import pytest

from talent_v2.optimized_retrieval import two_stage_rank
from talent_v2.responsible_ai import (
    challenge_evaluation,
    counterfactual_evaluation,
)
from talent_v2.retrieval import RetrievalIndex


@pytest.fixture(scope="module")
def index():
    return RetrievalIndex(
        ["A", "B", "C"],
        [
            "Implemented Python SQL projects",
            "Interested in Python SQL",
            "Implemented Docker services",
        ],
        [
            ["Python", "SQL"],
            ["Python", "SQL"],
            ["Docker"],
        ],
        [
            ["Python", "SQL"],
            [],
            ["Docker"],
        ],
    )


def test_two_stage_retrieval(index):
    ranking = two_stage_rank(
        index,
        "Python SQL",
        top_k=2,
        pool_size=3,
    )

    assert ranking[0]["candidate_id"] == "A"


def test_full_pool_matches_hybrid(index):
    expected = index.rank(
        "Python SQL",
        "hybrid",
        top_k=3,
    )

    actual = two_stage_rank(
        index,
        "Python SQL",
        top_k=3,
        pool_size=3,
    )

    assert [
        row["candidate_id"]
        for row in actual
    ] == [
        row["candidate_id"]
        for row in expected
    ]


def test_pool_smaller_than_top_k(index):
    with pytest.raises(ValueError):
        two_stage_rank(
            index,
            "Python",
            top_k=5,
            pool_size=2,
        )


def test_invalid_top_k(index):
    with pytest.raises(ValueError):
        two_stage_rank(
            index,
            "Python",
            top_k=0,
        )


def test_empty_query(index):
    with pytest.raises(ValueError):
        two_stage_rank(index, "")


def test_bounded_results(index):
    result = two_stage_rank(
        index,
        "Python",
        top_k=10,
        pool_size=100,
    )

    assert len(result) == 3


def test_challenge_evaluation():
    result = challenge_evaluation()

    assert result["total_cases"] == 16

    assert 0 <= result[
        "evidence_extraction"
    ]["f1"] <= 1

    assert len(result["cases"]) == 16


def test_counterfactual_extraction():
    result = counterfactual_evaluation(
        pairs=16
    )

    assert result[
        "extraction_invariance_rate"
    ] == 1.0


def test_evidence_score_invariance():
    result = counterfactual_evaluation(
        pairs=16
    )

    evidence = result[
        "retrieval_score_invariance"
    ]["evidence"]

    assert evidence[
        "score_invariance_rate"
    ] == 1.0


def test_invalid_pair_count():
    with pytest.raises(ValueError):
        counterfactual_evaluation(pairs=0)