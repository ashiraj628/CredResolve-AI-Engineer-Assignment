from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import httpx

from .config import (
    ANTHROPIC_API_KEY,
    ANTHROPIC_MODEL,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    OPENAI_API_KEY,
    OPENAI_MODEL,
    resolve_active_provider,
)


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    tokens_used: int
    latency_ms: float
    estimated_cost_usd: float


def _estimate_cost(provider: str, tokens: int) -> float:
    # Approximate blended USD per 1K tokens for transparent cost awareness
    rates = {
        "gemini": 0.0004,
        "openai": 0.0006,
        "anthropic": 0.0030,
        "local": 0.0,
    }
    return round((tokens / 1000.0) * rates.get(provider, 0.0), 6)


def generate_text(
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 900,
    temperature: float = 0.2,
) -> LLMResponse | None:
    """Call configured LLM provider if an API key is available.

    Returns None when running in 'local' mode so the orchestrator uses its
    deterministic evidence-grounded reasoning engine instead.
    """
    provider = resolve_active_provider()
    if provider == "local":
        return None

    started = time.perf_counter()
    try:
        if provider == "gemini":
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
            )
            payload: dict[str, Any] = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": temperature,
                    "maxOutputTokens": max_tokens,
                },
            }
            with httpx.Client(timeout=25.0) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            tokens = int(data.get("usageMetadata", {}).get("totalTokenCount", max(1, len(user_prompt + text) // 4)))
            latency_ms = round((time.perf_counter() - started) * 1000, 1)
            return LLMResponse(text, "gemini", GEMINI_MODEL, tokens, latency_ms, _estimate_cost("gemini", tokens))

        if provider == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            headers = {"Authorization": f"Bearer {OPENAI_API_KEY}"}
            payload = {
                "model": OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "max_tokens": max_tokens,
            }
            with httpx.Client(timeout=25.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            text = data["choices"][0]["message"]["content"]
            tokens = int(data.get("usage", {}).get("total_tokens", max(1, len(user_prompt + text) // 4)))
            latency_ms = round((time.perf_counter() - started) * 1000, 1)
            return LLMResponse(text, "openai", OPENAI_MODEL, tokens, latency_ms, _estimate_cost("openai", tokens))

        if provider == "anthropic":
            url = "https://api.anthropic.com/v1/messages"
            headers = {
                "x-api-key": ANTHROPIC_API_KEY,
                "anthropic-version": "2023-06-01",
            }
            payload = {
                "model": ANTHROPIC_MODEL,
                "max_tokens": max_tokens,
                "system": system_prompt,
                "messages": [{"role": "user", "content": user_prompt}],
            }
            with httpx.Client(timeout=25.0) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            text = data["content"][0]["text"]
            usage = data.get("usage", {})
            tokens = int(usage.get("input_tokens", 0) + usage.get("output_tokens", 0)) or max(
                1, len(user_prompt + text) // 4
            )
            latency_ms = round((time.perf_counter() - started) * 1000, 1)
            return LLMResponse(text, "anthropic", ANTHROPIC_MODEL, tokens, latency_ms, _estimate_cost("anthropic", tokens))
    except Exception:
        # Graceful failure handling: fall back to deterministic evidence engine rather than crashing
        return None

    return None
