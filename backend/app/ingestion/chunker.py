"""Recursive-character-style chunking (LangChain-compatible logic).

Splits sections -> paragraphs -> sentences, then packs into chunks of
~chunk_size_tokens (words are a conservative token proxy, ~1 word ≈ 1.3 tokens
in FR/EN; we convert tokens -> words with a 0.75 factor) with overlap.
Every chunk keeps full metadata; DOCX/TXT page_number stays None.
"""
from __future__ import annotations

import re
import uuid

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÀ-Þ0-9])")


def _tokens_to_words(tokens: int) -> int:
    return max(50, int(tokens * 0.75))


def _split_long(text: str, max_words: int, overlap_words: int) -> list[str]:
    words = text.split()
    if len(words) <= max_words:
        return [text] if text.strip() else []
    chunks, start = [], 0
    while start < len(words):
        end = min(start + max_words, len(words))
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        if end >= len(words):
            break
        start = end - overlap_words
    return chunks


def _pack(paragraph_texts: list[str], max_words: int, overlap_words: int) -> list[str]:
    chunks: list[str] = []
    buffer: list[str] = []
    buffer_words = 0

    def flush():
        nonlocal buffer, buffer_words
        if buffer:
            chunks.append(" ".join(buffer))
            buffer, buffer_words = [], 0

    for para in paragraph_texts:
        units = _SENTENCE_SPLIT.split(para) if len(para.split()) > max_words else [para]
        for unit in units:
            w = len(unit.split())
            if w > max_words:
                flush()
                chunks.extend(_split_long(unit, max_words, overlap_words))
                continue
            if buffer_words + w > max_words and buffer:
                tail = " ".join(buffer).split()[-overlap_words:] if overlap_words else []
                flush()
                if tail:
                    buffer = [" ".join(tail)]
                    buffer_words = len(tail)
            buffer.append(unit)
            buffer_words += w
    flush()
    return [c.strip() for c in chunks if c.strip()]


def chunk_sections(
    sections: list[dict],
    *,
    chunk_size_tokens: int = 400,
    chunk_overlap_tokens: int = 60,
    document_id: str = "",
    document_name: str = "",
    department: str = "",
    confidentiality_level: str = "INTERNAL",
    document_version: str = "1.0",
) -> list[dict]:
    max_words = _tokens_to_words(chunk_size_tokens)
    overlap_words = _tokens_to_words(chunk_overlap_tokens)
    out: list[dict] = []
    idx = 0
    for section in sections:
        texts = _pack(section.get("paragraphs", []), max_words, overlap_words)
        for pi, text in enumerate(texts):
            out.append({
                "chunk_id": f"{document_id or 'doc'}_{idx:05d}_{uuid.uuid4().hex[:8]}" if document_id else f"chunk_{idx:05d}",
                "document_id": document_id,
                "document_name": document_name,
                "content": text,
                "page_number": section.get("page_number"),
                "section_title": section.get("title", ""),
                "paragraph_index": pi,
                "department": department,
                "confidentiality_level": confidentiality_level,
                "document_version": document_version,
                "chunk_index": idx,
            })
            idx += 1
    return out
