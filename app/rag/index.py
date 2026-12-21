"""Local TF-IDF index over versioned synthetic policy documents.

Offline-friendly retrieval (README section 9: TF-IDF fallback). Documents
are parsed into section-level chunks carrying document/version/section/
chunk_id metadata for citations.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer

POLICIES_DIR = Path(__file__).resolve().parent / "policies"

_CHUNK_ID_RE = re.compile(r"<!--\s*chunk_id:\s*([A-Z0-9\-]+)\s*-->")


@dataclass(frozen=True)
class PolicyChunk:
    document: str
    version: str
    section: str
    chunk_id: str
    text: str


def parse_policy_doc(path: Path) -> list[PolicyChunk]:
    lines = path.read_text().splitlines()
    document, version = path.stem, "unknown"
    chunks: list[PolicyChunk] = []
    section = "Preamble"
    chunk_id = f"{path.stem.upper().replace('_', '-')}-000"
    buf: list[str] = []

    def flush() -> None:
        text = " ".join(buf).strip()
        if text:
            chunks.append(PolicyChunk(document, version, section, chunk_id, text))
        buf.clear()

    for line in lines:
        if line.startswith("# ") and document == path.stem:
            document = line[2:].strip()
        elif line.lower().startswith("version:"):
            version = line.split(":", 1)[1].strip()
        elif line.startswith("## "):
            flush()
            section = line[3:].strip()
        elif (match := _CHUNK_ID_RE.search(line)):
            chunk_id = match.group(1)
        else:
            buf.append(line)
    flush()
    return chunks


@dataclass(frozen=True)
class PolicyIndex:
    chunks: tuple[PolicyChunk, ...]
    vectorizer: TfidfVectorizer
    matrix: object


@lru_cache
def load_index() -> PolicyIndex:
    chunks: list[PolicyChunk] = []
    for path in sorted(POLICIES_DIR.glob("*.md")):
        chunks.extend(parse_policy_doc(path))
    vectorizer = TfidfVectorizer()
    matrix = vectorizer.fit_transform([c.text for c in chunks]) if chunks else None
    return PolicyIndex(chunks=tuple(chunks), vectorizer=vectorizer, matrix=matrix)
