"""Context-aware technical skill extraction."""

import re

from talent_v2.taxonomy import SKILL_ALIASES


def build_skill_patterns():
    """Compile case-insensitive alias patterns."""

    patterns = {}

    for skill, aliases in SKILL_ALIASES.items():
        sorted_aliases = sorted(
            aliases,
            key=len,
            reverse=True,
        )

        alternatives = "|".join(
            re.escape(alias)
            for alias in sorted_aliases
        )

        patterns[skill] = re.compile(
            rf"(?<!\w)(?:{alternatives})(?!\w)",
            flags=re.IGNORECASE,
        )

    return patterns


SKILL_PATTERNS = build_skill_patterns()

EVIDENCE_HEADINGS = {
    "project experience",
    "projects",
    "work experience",
    "professional experience",
    "technical experience",
    "experience",
    "employment history",
}

LEARNING_HEADINGS = {
    "learning goals",
    "interests",
    "career objectives",
    "skills to learn",
    "future learning",
}

SELF_REPORTED_HEADINGS = {
    "skills",
    "technical skills",
    "technical competencies",
}

OTHER_HEADINGS = {
    "education",
    "certifications",
    "summary",
    "profile",
}

NEGATIVE_CONTEXT = re.compile(
    r"\b(?:"
    r"no experience|"
    r"not experienced|"
    r"never used|"
    r"have not used|"
    r"not familiar|"
    r"interested in learning|"
    r"planning to learn|"
    r"want to learn|"
    r"learning goals"
    r")\b",
    flags=re.IGNORECASE,
)


def find_skills(text: str) -> set[str]:
    """Identify canonical skill mentions."""

    return {
        skill
        for skill, pattern in SKILL_PATTERNS.items()
        if pattern.search(text)
    }


def extract_skills(text: str) -> dict:
    """Separate demonstrated evidence from mentions."""

    all_mentions = set()
    demonstrated = set()
    learning = set()
    self_reported = set()

    evidence = {}

    section = "unknown"

    for line_number, raw_line in enumerate(
        text.splitlines(),
        start=1,
    ):
        line = raw_line.strip()

        if not line:
            continue

        heading = line.lower().rstrip(":")

        if heading in EVIDENCE_HEADINGS:
            section = "experience"
            continue

        if heading in LEARNING_HEADINGS:
            section = "learning"
            continue

        if heading in SELF_REPORTED_HEADINGS:
            section = "self_reported"
            continue

        if heading in OTHER_HEADINGS:
            section = "unknown"
            continue

        matches = find_skills(line)

        all_mentions.update(matches)

        if not matches:
            continue

        if (
            section == "learning"
            or NEGATIVE_CONTEXT.search(line)
        ):
            learning.update(matches)
            continue

        if section == "self_reported":
            self_reported.update(matches)
            continue

        if section != "experience":
            continue

        for skill in sorted(matches):
            demonstrated.add(skill)

            evidence.setdefault(
                skill,
                [],
            ).append(
                {
                    "line_number": line_number,
                    "text": line,
                    "section": section,
                }
            )

    return {
        "mentioned_skills": sorted(all_mentions),
        "demonstrated_skills": sorted(demonstrated),
        "self_reported_skills": sorted(
            self_reported
        ),
        "learning_or_negative_mentions": sorted(
            learning
        ),
        "evidence": evidence,
    }