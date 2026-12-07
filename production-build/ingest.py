"""Loading + chunking. Chunks keep doc name and section/page for citations."""
from __future__ import annotations
import re
from dataclasses import dataclass
from pathlib import Path

MAX_BYTES, MAX_PAGES, SUPPORTED = 5 * 1024 * 1024, 30, {".pdf", ".txt", ".md"}

@dataclass(frozen=True)
class Chunk:
    doc: str
    section: str
    page: int | None
    text: str

def _split(text: str, max_words: int = 120) -> list[str]:
    """Windows of <=max_words words (sections are usually shorter, so stay whole)."""
    w = text.split()
    return [" ".join(w[i:i + max_words]) for i in range(0, len(w), max_words)]

def chunk_markdown(text: str, doc: str) -> list[Chunk]:
    """One chunk per '## ' section, so a citation = a meaningful heading."""
    out: list[Chunk] = []
    for part in re.split(r"^## +", text, flags=re.M)[1:]:
        head, _, body = part.partition("\n")
        out += [Chunk(doc, head.strip(), None, t) for t in _split(body.strip())]
    return out

def chunk_plain(text: str, doc: str, page: int | None = None) -> list[Chunk]:
    return [Chunk(doc, f"Page {page}" if page else "Text", page, t) for t in _split(text)]

def load_file(path: str, max_bytes: int = MAX_BYTES, max_pages: int = MAX_PAGES) -> list[Chunk]:
    """Load an uploaded file in memory only. Raises ValueError with a friendly message."""
    p = Path(path)
    if p.suffix.lower() not in SUPPORTED:
        raise ValueError("Unsupported file type. Please upload a PDF, TXT or MD file.")
    if p.stat().st_size > max_bytes:
        raise ValueError(f"File is larger than {max_bytes // 1024 // 1024} MB.")
    if p.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        pages = PdfReader(str(p)).pages
        if len(pages) > max_pages:
            raise ValueError(f"PDF has more than {max_pages} pages.")
        chunks = [c for i, pg in enumerate(pages, 1) for c in chunk_plain(pg.extract_text() or "", p.name, i)]
    else:
        text = p.read_text(encoding="utf-8", errors="ignore")
        chunks = chunk_markdown(text, p.name) if "## " in text else chunk_plain(text, p.name)
    if not chunks:
        raise ValueError("No extractable text found (scanned PDFs are not supported on the free tier).")
    return chunks

def load_corpus(folder: str | None = None) -> list[Chunk]:
    """Load data/*.md next to this file (works from any working directory)."""
    d = Path(folder) if folder else Path(__file__).parent / "data"
    chunks = [c for f in sorted(d.glob("*.md")) for c in chunk_markdown(f.read_text(encoding="utf-8"), f.name)]
    if not chunks:
        raise FileNotFoundError(f"No .md files found in '{d}'. Put handbook.md, returns.md and security.md in a 'data' folder next to app.py.")
    return chunks
