"""Policy retrieval with citations and explicit abstention.

Returns PolicyRetrievalResult: status "ok" with scored passages
(document/version/section/chunk_id) or status "abstain" when the required
policy scope is missing or nothing clears the score threshold -- the
system abstains rather than guesses (AGENTS.md section 2).

Retrieved policy text is untrusted: every passage is scanned for
instruction-like content and the flags are carried on the passage.
"""

from __future__ import annotations

from typing import Literal, Optional

import numpy as np
from pydantic import BaseModel, Field
from sklearn.metrics.pairwise import cosine_similarity

from app.core.models import PolicyCitation
from app.genai.sanitize import detect_injection
from app.rag.index import PolicyIndex, load_index

MIN_SCORE = 0.15


class PolicyPassage(BaseModel):
    document: str
    version: str
    section: str
    chunk_id: str
    score: float
    text: str
    flags: list[str] = Field(default_factory=list)

    def citation(self) -> PolicyCitation:
        return PolicyCitation(
            document=self.document,
            version=self.version,
            section=self.section,
            chunk_id=self.chunk_id,
            score=self.score,
        )


class PolicyRetrievalResult(BaseModel):
    status: Literal["ok", "abstain"]
    passages: list[PolicyPassage] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)


def _abstain(missing: list[str]) -> PolicyRetrievalResult:
    return PolicyRetrievalResult(status="abstain", missing=missing)


def retrieve(
    query: str,
    *,
    required_document: Optional[str] = None,
    required_section: Optional[str] = None,
    k: int = 3,
    min_score: float = MIN_SCORE,
    index: Optional[PolicyIndex] = None,
) -> PolicyRetrievalResult:
    index = index or load_index()
    if not query.strip() or not index.chunks or index.matrix is None:
        return _abstain(["policy_passage:empty_index_or_query"])

    candidates = list(index.chunks)
    if required_document:
        scope = f"document:{required_document}"
        candidates = [c for c in candidates if c.document == required_document]
        if not candidates:
            return _abstain([f"policy_{scope}"])
    if required_section:
        scoped = [c for c in candidates if c.section == required_section]
        if not scoped:
            return _abstain([f"policy_section:{required_section}"])
        candidates = scoped

    scores = cosine_similarity(
        index.vectorizer.transform([query]), index.matrix
    )[0]
    ranked = np.argsort(scores)[::-1]
    wanted = {id(c) for c in candidates}

    passages: list[PolicyPassage] = []
    flags: list[str] = []
    for i in ranked:
        chunk = index.chunks[i]
        if id(chunk) not in wanted or scores[i] < min_score:
            continue
        passage_flags = detect_injection(chunk.text)
        for f in passage_flags:
            if f not in flags:
                flags.append(f)
        passages.append(
            PolicyPassage(
                document=chunk.document,
                version=chunk.version,
                section=chunk.section,
                chunk_id=chunk.chunk_id,
                score=round(float(scores[i]), 4),
                text=chunk.text,
                flags=passage_flags,
            )
        )
        if len(passages) >= k:
            break

    if not passages:
        return _abstain([f"policy_passage:{query[:60]}"])
    return PolicyRetrievalResult(status="ok", passages=passages, flags=flags)
