"""LLM provider abstraction: Groq API | Ollama | none.

`none` is NOT a simulated LLM: it builds an explicitly-labelled extractive
answer from the retrieved passages (generation_mode=extractive_fallback_no_llm)
so search/ask remain usable without any API key. Production LLM calls go to
the real provider configured by env vars; keys are never hard-coded.
"""
from __future__ import annotations

import re

import httpx

from app.core.config import get_settings
from app.core.exceptions import LLMUnavailableError


class BaseLLM:
    mode = "base"

    def complete(self, messages: list[dict]) -> str:
        raise NotImplementedError


class GroqLLM(BaseLLM):
    mode = "groq"

    def __init__(self, api_key: str, model: str, timeout: float = 60.0):
        if not api_key:
            raise LLMUnavailableError("GROQ_API_KEY manquant : configurez la clé API Groq dans .env.")
        self.api_key, self.model, self.timeout = api_key, model, timeout

    def complete(self, messages: list[dict]) -> str:
        try:
            r = httpx.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
                json={"model": self.model, "messages": messages, "temperature": 0.1},
                timeout=self.timeout,
            )
            r.raise_for_status()
            return r.json()["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as exc:
            raise LLMUnavailableError(f"Groq API erreur HTTP {exc.response.status_code}.") from exc
        except httpx.TimeoutException as exc:
            raise LLMUnavailableError("Groq API : délai dépassé (timeout).") from exc
        except LLMUnavailableError:
            raise
        except Exception as exc:
            raise LLMUnavailableError(f"Groq API indisponible : {exc}") from exc


class OllamaLLM(BaseLLM):
    mode = "ollama"

    def __init__(self, base_url: str, model: str, timeout: float = 60.0):
        self.base_url, self.model, self.timeout = base_url.rstrip("/"), model, timeout

    def complete(self, messages: list[dict]) -> str:
        try:
            r = httpx.post(
                f"{self.base_url}/api/chat",
                json={"model": self.model, "messages": messages, "stream": False},
                timeout=self.timeout,
            )
            r.raise_for_status()
            return r.json()["message"]["content"]
        except Exception as exc:
            raise LLMUnavailableError(
                f"Ollama indisponible sur {self.base_url} (modèle '{self.model}') : {exc}"
            ) from exc


class ExtractiveFallback(BaseLLM):
    """No-LLM mode: answer = top retrieved sentences, verbatim, with citations."""

    mode = "extractive_fallback_no_llm"

    def complete(self, messages: list[dict]) -> str:
        # messages carry the context blocks built by prompts.build_messages;
        # extract [n] blocks and quote their first sentences.
        text = "\n".join(
            m.get("content", "") for m in messages if m.get("role") in ("user", "human")
        )
        blocks = re.findall(r"\[(\d+)\] Document:.*?\n(.*?)(?=\n\n---\n\n\[|\n\nQuestion :|$)", text, re.S)
        lines = []
        for num, body in blocks[:3]:
            sentences = re.findall(r"[^.!?]+[.!?]", body.replace("\n", " "))
            quote = " ".join(s.strip() for s in sentences[:2]) if sentences else body.strip()[:200]
            if quote:
                lines.append(f"{quote} [{num}]")
        if not lines:
            return "Je n'ai pas trouvé suffisamment d'informations dans les documents disponibles pour répondre à cette question."
        return "\n".join(lines)


def get_llm() -> BaseLLM:
    s = get_settings()
    provider = (s.llm_provider or "none").lower()
    if provider == "groq":
        return GroqLLM(s.groq_api_key, s.groq_model, s.llm_timeout_seconds)
    if provider == "ollama":
        return OllamaLLM(s.ollama_base_url, s.ollama_model, s.llm_timeout_seconds)
    return ExtractiveFallback()
