"""Bounded PDF, DOCX, and UTF-8 text parsing in a subprocess."""

import io
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile

from docx import Document
from pypdf import PdfReader

SUPPORTED = frozenset({".pdf", ".docx", ".txt"})
MAX_EXTRACTED_CHARACTERS = 400_000
MAX_DOCX_UNCOMPRESSED_BYTES = 24 * 1024 * 1024


def filename_for(name: str) -> str:
    """Select a safe display basename and validate its extension."""
    basename = name.replace("\\", "/").rsplit("/", 1)[-1]
    basename = re.sub(r"[^\w .()-]", "_", basename).strip(" .")
    suffix = Path(basename).suffix.lower()
    if suffix not in SUPPORTED:
        raise ValueError("Use a PDF, DOCX, or UTF-8 text file.")
    return Path(basename).stem[: 160 - len(suffix)] + suffix


def extract(raw: bytes, extension: str, max_pages: int) -> list[tuple[int | None, str]]:
    """Read text and preserve PDF page numbers, enforcing decompression and text limits."""
    if extension == ".pdf" and raw.startswith(b"%PDF-"):
        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted or len(reader.pages) > max_pages:
            raise ValueError("Encrypted PDFs and PDFs over the page limit are not supported.")
        pages: list[tuple[int | None, str]] = []
        remaining = MAX_EXTRACTED_CHARACTERS
        for number, page in enumerate(reader.pages, start=1):
            text = (page.extract_text() or "").strip()
            remaining -= len(text)
            if remaining < 0:
                raise ValueError("The file contains too much text.")
            pages.append((number, text))
        return pages

    if extension == ".docx" and raw.startswith(b"PK\x03\x04"):
        with ZipFile(io.BytesIO(raw)) as archive:
            entries = archive.infolist()
            if (
                len(entries) > 1000
                or sum(entry.file_size for entry in entries) > MAX_DOCX_UNCOMPRESSED_BYTES
                or not {"[Content_Types].xml", "word/document.xml"}.issubset(archive.namelist())
                or any("vbaproject" in name.lower() for name in archive.namelist())
            ):
                raise ValueError("Invalid or oversized DOCX package.")
        document = Document(io.BytesIO(raw))
        paragraphs = [paragraph.text for paragraph in document.paragraphs]
        for table in document.tables:
            paragraphs.extend(" | ".join(cell.text for cell in row.cells) for row in table.rows)
        text = "\n".join(paragraphs).strip()
    elif extension == ".txt":
        text = raw.decode("utf-8-sig").strip()
        if any(ord(character) < 32 and character not in "\r\n\t" for character in text):
            raise ValueError("Text file contains binary data.")
    else:
        raise ValueError("File contents do not match the selected format.")
    if len(text) > MAX_EXTRACTED_CHARACTERS:
        raise ValueError("The file contains too much text.")
    return [(None, text)]


def main() -> None:
    """Execute the parser entry point with process-level CPU and memory ceilings."""
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
        resource.setrlimit(resource.RLIMIT_CPU, (45, 45))
    try:
        content = extract(sys.stdin.buffer.read(), sys.argv[1], int(sys.argv[2]))
        print(json.dumps(content))
    except Exception:
        sys.exit(2)


if __name__ == "__main__":
    main()
