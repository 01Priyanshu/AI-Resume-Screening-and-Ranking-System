import json

import pytest

from talent_v2.synthetic_data import (
    generate_profiles,
    write_dataset,
)
from talent_v2.taxonomy import (
    JOB_ROLES,
    SKILL_ALIASES,
)


def test_profile_count():
    profiles = list(generate_profiles(100))

    assert len(profiles) == 100


def test_unique_identifiers():
    profiles = list(generate_profiles(1000))

    identifiers = {
        profile["candidate_id"]
        for profile in profiles
    }

    assert len(identifiers) == 1000


def test_reproducible_generation():
    first = list(generate_profiles(100, seed=42))
    second = list(generate_profiles(100, seed=42))

    assert first == second


def test_different_seeds():
    first = list(generate_profiles(100, seed=42))
    second = list(generate_profiles(100, seed=99))

    assert first != second


def test_all_job_families():
    profiles = list(generate_profiles(1000))

    roles = {
        profile["target_role"]
        for profile in profiles
    }

    assert roles == set(JOB_ROLES)


def test_valid_skill_annotations():
    for profile in generate_profiles(1000):
        skills = profile["demonstrated_skills"]

        assert set(skills).issubset(
            SKILL_ALIASES
        )


def test_relevance_grades():
    profiles = list(generate_profiles(1000))

    expected = {
        "strong_match": 3,
        "partial_match": 1,
        "keyword_only": 0,
    }

    for profile in profiles:
        assert (
            profile["relevance_grade"]
            == expected[profile["scenario"]]
        )


def test_learning_goals_are_not_evidence():
    for profile in generate_profiles(1000):
        demonstrated = set(
            profile["demonstrated_skills"]
        )

        goals = set(
            profile["learning_goals"]
        )

        assert not demonstrated.intersection(goals)


def test_no_personal_identity_fields():
    for profile in generate_profiles(100):
        forbidden = {
            "name",
            "email",
            "gender",
            "age",
            "race",
            "nationality",
            "address",
        }

        assert not forbidden.intersection(
            profile
        )


def test_jsonl_output(tmp_path):
    output = tmp_path / "profiles.jsonl"

    report = write_dataset(
        100,
        42,
        output,
    )

    lines = output.read_text(
        encoding="utf-8"
    ).splitlines()

    records = [
        json.loads(line)
        for line in lines
    ]

    assert len(records) == 100
    assert report["total_profiles"] == 100
    assert len(report["sha256"]) == 64


def test_identical_dataset_hashes(tmp_path):
    first = write_dataset(
        100,
        42,
        tmp_path / "first.jsonl",
    )

    second = write_dataset(
        100,
        42,
        tmp_path / "second.jsonl",
    )

    assert first["sha256"] == second["sha256"]


@pytest.mark.parametrize("rows", [0, -1])
def test_invalid_dataset_size(rows):
    with pytest.raises(ValueError):
        list(generate_profiles(rows))