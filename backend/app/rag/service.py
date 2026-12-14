"""RAG orchestration: retrieval (permission-filtered) -> grounded generation
-> citation validation (only retrieved, authorised chunks may be cited)."""
from __future__ import annotations

import re

from app.rag.llm import get_llm
from app.rag.prompts import INSUFFICIENT_ANSWER, build_messages
from app.services.search_service import retrieve

_FOLLOWUP_HINTS = ("et ", "alors", "ensuite", "aussi", "cela", "ça", "ce délai", "ces", "il ", "elle ", "y a-t-il aussi")


def reformulate(question: str, history: list[dict]) -> str:
    """For follow-up questions, prepend the previous user turn for retrieval."""
    if not history:
        return question
    last_user = next((h["content"] for h in reversed(history) if h.get("role") == "user"), "")
    q_low = question.lower().strip()
    if last_user and (len(q_low.split()) <= 6 or any(h in q_low for h in _FOLLOWUP_HINTS)):
        return f"{last_user} — {question}"
    return question


def validate_citations(answer: str, valid_indices: set[int]) -> str:
    """Remove citation markers [n] that do not correspond to retrieved chunks."""

    def repl(m: re.Match) -> str:
        return m.group(0) if int(m.group(1)) in valid_indices else ""

    return re.sub(r"\[(\d+)\]", repl, answer).strip()


def answer_question(db, role: str, question: str, strategy: str = "hybrid_rerank",
                    top_k: int = 5, history: list[dict] | None = None) -> dict:
    retrieval_query = reformulate(question, history or [])
    hits = retrieve(db, role, retrieval_query, strategy=strategy, final_top_k=top_k)
    plain = [dict(h) for h in hits]
    if not plain or is_insufficient_context(plain, question):
        return {
            "answer": INSUFFICIENT_ANSWER,
            "sources": [],
            "retrieved": plain,
            "generation_mode": "no_answer",
        }
    messages = build_messages(question, plain, history)
    llm = get_llm()
    raw = llm.complete(messages)
    valid = set(range(1, len(plain) + 1))
    answer = validate_citations(raw, valid) or INSUFFICIENT_ANSWER
    if answer.strip() == INSUFFICIENT_ANSWER:
        # Provider itself refused / found nothing usable: never attach sources.
        return {
            "answer": INSUFFICIENT_ANSWER,
            "sources": [],
            "retrieved": plain,
            "generation_mode": "no_answer",
        }
    cited = {int(n) for n in re.findall(r"\[(\d+)\]", answer)}
    sources = []
    for i, chunk in enumerate(plain, start=1):
        # Include cited chunks; in extractive mode every shown chunk is cited.
        if not cited or i in cited:
            sources.append({
                "document_name": chunk.get("document_name", ""),
                "page": chunk.get("page_number"),
                "section": chunk.get("section_title", ""),
                "excerpt": _excerpt(chunk.get("content", ""), question),
                "chunk_id": chunk.get("chunk_id", ""),
                "document_id": chunk.get("document_id", ""),
            })
    return {
        "answer": answer,
        "sources": sources,
        "retrieved": plain,
        "generation_mode": llm.mode,
    }


def _excerpt(content: str, question: str) -> str:
    flat = " ".join(content.split())
    if len(flat) <= 300:
        return flat
    words = {w.lower() for w in re.findall(r"[a-zà-ÿ0-9]+", question.lower())}
    sentences = re.split(r"(?<=[.!?])\s+", flat)
    best = max(sentences, key=lambda s: len(words.intersection(set(re.findall(r"[a-zà-ÿ0-9]+", s.lower())))))
    return best.strip()[:300]


def is_insufficient_context(hits: list[dict], question: str) -> bool:
    """Guard against answering from irrelevant context.

    A context is usable only if at least one passage shares >= 2 distinct
    content tokens with the question, or the passages jointly cover >= 50%
    of the question tokens (single-token questions included). This rejects
    spurious hits such as « recette » (project acceptance) for a question
    about cooking. Multilingual questions are covered by the bilingual
    corpus and, in production, by multilingual E5 embeddings.
    """
    if not hits:
        return True
    from app.retrieval.bm25 import STOPWORDS
    from app.retrieval.embeddings import tokenize

    q_tokens = {t for t in tokenize(question) if t not in STOPWORDS}
    if not q_tokens:
        return True
    union: set[str] = set()
    max_hits_per_chunk = 0
    for h in hits:
        chunk_tokens = set(tokenize(h.get("content", "")))
        union.update(chunk_tokens)
        max_hits_per_chunk = max(max_hits_per_chunk, len(q_tokens & chunk_tokens))
    coverage = len(q_tokens & union) / len(q_tokens)
    return not (max_hits_per_chunk >= 2 or coverage >= 0.5)


# Backwards-compatible private alias
_insufficient_context = is_insufficient_context
