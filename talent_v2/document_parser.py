"""Bounded document extraction for local demonstrations."""

from pathlib import Path
from zipfile import ZipFile

from docx import Document
from pypdf import PdfReader

SUPPORTED_FORMATS = {".pdf", ".docx", ".txt"}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_EXPANDED_SIZE = 50 * 1024 * 1024
MAX_ARCHIVE_ENTRIES = 1000
MAX_PAGES = 50
MAX_TEXT_LENGTH = 200_000


class DocumentValidationError(ValueError):
    """Raised when document validation fails."""


def extract_document(
    filepath: str | Path,
) -> dict:
    """Extract text from a local supported document."""

    path = Path(filepath)

    if not path.is_file():
        raise DocumentValidationError(
            "Document does not exist."
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_FORMATS:
        raise DocumentValidationError(
            "Unsupported document format."
        )

    file_size = path.stat().st_size

    if file_size == 0:
        raise DocumentValidationError(
            "Document is empty."
        )

    if file_size > MAX_FILE_SIZE:
        raise DocumentValidationError(
            "Document exceeds the 10 MB limit."
        )

    pages = None

    if extension == ".txt":
        text = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

    elif extension == ".pdf":
        reader = PdfReader(path)

        if reader.is_encrypted:
            raise DocumentValidationError(
                "Encrypted PDFs are unsupported."
            )

        pages = len(reader.pages)

        if pages > MAX_PAGES:
            raise DocumentValidationError(
                "PDF exceeds the page limit."
            )

        text = "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    else:
        with ZipFile(path) as archive:
            entries = archive.infolist()

            if len(entries) > MAX_ARCHIVE_ENTRIES:
                raise DocumentValidationError(
                    "DOCX contains too many entries."
                )

            expanded = sum(
                entry.file_size
                for entry in entries
            )

            if expanded > MAX_EXPANDED_SIZE:
                raise DocumentValidationError(
                    "Expanded DOCX is too large."
                )

        document = Document(path)

        paragraphs = [
            paragraph.text
            for paragraph in document.paragraphs
        ]

        table_rows = []

        for table in document.tables:
            for row in table.rows:
                table_rows.append(
                    " | ".join(
                        cell.text
                        for cell in row.cells
                    )
                )

        text = "\n".join(
            paragraphs + table_rows
        )

    text = text.strip()

    if not text:
        raise DocumentValidationError(
            "No extractable document text found."
        )

    if len(text) > MAX_TEXT_LENGTH:
        raise DocumentValidationError(
            "Extracted text exceeds the character limit."
        )

    return {
        "filename": path.name,
        "format": extension.removeprefix("."),
        "file_size_bytes": file_size,
        "pages": pages,
        "characters": len(text),
        "words": len(text.split()),
        "text": text,
    }