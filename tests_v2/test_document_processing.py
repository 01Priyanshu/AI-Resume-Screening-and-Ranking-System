import pytest
from docx import Document
from pypdf import PdfWriter

from talent_v2.document_parser import (
    DocumentValidationError,
    extract_document,
)
from talent_v2.skill_extractor import (
    extract_skills,
    find_skills,
)


def test_text_document(tmp_path):
    path = tmp_path / "profile.txt"

    path.write_text(
        "Python and SQL project experience.",
        encoding="utf-8",
    )

    result = extract_document(path)

    assert result["format"] == "txt"
    assert "Python" in result["text"]


def test_docx_document(tmp_path):
    path = tmp_path / "profile.docx"

    document = Document()
    document.add_paragraph(
        "Implemented Python analytics."
    )
    document.save(path)

    result = extract_document(path)

    assert result["format"] == "docx"
    assert "Python" in result["text"]


def test_docx_table_extraction(tmp_path):
    path = tmp_path / "table.docx"

    document = Document()

    table = document.add_table(
        rows=1,
        cols=2,
    )

    table.cell(0, 0).text = "Python"
    table.cell(0, 1).text = "SQL"

    document.save(path)

    result = extract_document(path)

    assert "Python | SQL" in result["text"]


def test_blank_pdf(tmp_path):
    path = tmp_path / "blank.pdf"

    writer = PdfWriter()

    writer.add_blank_page(
        width=200,
        height=200,
    )

    with path.open("wb") as output:
        writer.write(output)

    with pytest.raises(DocumentValidationError):
        extract_document(path)


def test_unsupported_file(tmp_path):
    path = tmp_path / "invalid.exe"
    path.write_bytes(b"test")

    with pytest.raises(DocumentValidationError):
        extract_document(path)


def test_missing_document(tmp_path):
    with pytest.raises(DocumentValidationError):
        extract_document(
            tmp_path / "missing.pdf"
        )


def test_empty_document(tmp_path):
    path = tmp_path / "empty.txt"
    path.touch()

    with pytest.raises(DocumentValidationError):
        extract_document(path)


def test_large_document(tmp_path):
    path = tmp_path / "large.txt"

    with path.open("wb") as file:
        file.truncate(
            11 * 1024 * 1024
        )

    with pytest.raises(DocumentValidationError):
        extract_document(path)


def test_skill_aliases():
    result = find_skills(
        "PowerBI, Postgres, sklearn and PySpark"
    )

    assert {
        "Power BI",
        "PostgreSQL",
        "Scikit-learn",
        "Spark",
    }.issubset(result)


def test_case_insensitive():
    assert "Python" in find_skills("PYTHON")


def test_word_boundaries():
    result = find_skills("JavaScript")

    assert "JavaScript" in result
    assert "Java" not in result


def test_demonstrated_skills():
    result = extract_skills(
        "PROJECT EXPERIENCE\n"
        "Implemented Python and SQL workflows."
    )

    assert result["demonstrated_skills"] == [
        "Python",
        "SQL",
    ]


def test_learning_goals_excluded():
    result = extract_skills(
        "PROJECT EXPERIENCE\n"
        "Implemented Python workflows.\n"
        "LEARNING GOALS\n"
        "Interested in learning PyTorch."
    )

    assert "PyTorch" in result["mentioned_skills"]

    assert (
        "PyTorch"
        not in result["demonstrated_skills"]
    )


def test_negative_context():
    result = extract_skills(
        "WORK EXPERIENCE\n"
        "No experience with Kubernetes."
    )

    assert (
        "Kubernetes"
        not in result["demonstrated_skills"]
    )


def test_self_reported_skills():
    result = extract_skills(
        "TECHNICAL SKILLS\n"
        "Python, SQL"
    )

    assert result["self_reported_skills"] == [
        "Python",
        "SQL",
    ]

    assert result["demonstrated_skills"] == []


def test_evidence_tracking():
    result = extract_skills(
        "PROJECT EXPERIENCE\n"
        "Implemented Python analytics."
    )

    evidence = result["evidence"]["Python"][0]

    assert evidence["line_number"] == 2

    assert (
        evidence["text"]
        == "Implemented Python analytics."
    )


def test_unknown_section():
    result = extract_skills(
        "Interested in Python and AWS."
    )

    assert result["demonstrated_skills"] == []


def test_empty_text():
    result = extract_skills("")

    assert result["mentioned_skills"] == []
    assert result["demonstrated_skills"] == []