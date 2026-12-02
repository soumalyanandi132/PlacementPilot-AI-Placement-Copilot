"""Gemini client with retries and model fallback.

Set GEMINI_API_KEY (free key from https://aistudio.google.com/apikey). Without a key the
AI features return a clear error; the fit score, prep packs, planner and tracker still work.
"""
from __future__ import annotations

import json
import os
import re
import time

import httpx

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
RETRYABLE = {429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    pass


class LLM:
    def __init__(self, api_key: str | None = None, timeout: float = 40, retries: int = 2, backoff: float = 1.0):
        self.api_key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")
        main = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
        fb = os.environ.get("GEMINI_FALLBACK_MODELS", "gemini-3.5-flash,gemini-3.5-flash-lite")
        self.models = [main] + [m.strip() for m in fb.split(",") if m.strip() and m.strip() != main]
        self.timeout, self.retries, self.backoff = timeout, retries, backoff
        self.last_model: str | None = None

    @property
    def ready(self) -> bool:
        return bool(self.api_key)

    def complete(self, system: str, prompt: str, temperature: float = 0.3, max_tokens: int = 1500,
                 json_mode: bool = False) -> str:
        if not self.api_key:
            raise LLMError("AI features need a GEMINI_API_KEY on the server. Fit score, prep packs, "
                           "planner and tracker work without it.")
        cfg = {"temperature": temperature, "maxOutputTokens": max_tokens}
        if json_mode:
            cfg["responseMimeType"] = "application/json"
        body = {"systemInstruction": {"parts": [{"text": system}]},
                "contents": [{"role": "user", "parts": [{"text": prompt}]}], "generationConfig": cfg}
        errors = []
        for model in self.models:
            for attempt in range(self.retries + 1):
                try:
                    r = httpx.post(GEMINI_URL.format(model=model), json=body,
                                   headers={"x-goog-api-key": self.api_key}, timeout=self.timeout)
                    status = r.status_code
                except httpx.HTTPError as e:
                    errors.append(f"{model}: network error ({type(e).__name__})")
                    status = 503
                else:
                    if status == 200:
                        self.last_model = model
                        return _text(r)
                    errors.append(f"{model}: {status}")
                    if status in (400, 401, 403):
                        raise LLMError(f"Gemini returned {status}: {r.text[:200]}")
                if status == 404 or status not in RETRYABLE:
                    break
                if attempt < self.retries:
                    time.sleep(self.backoff * (2 ** attempt))
        raise LLMError("The AI model is busy right now (" + "; ".join(errors[-3:]) + "). Try again in a minute.")

    def complete_json(self, system: str, prompt: str, **kw) -> dict:
        raw = self.complete(system, prompt, json_mode=True, **kw)
        return parse_json(raw)


def _text(r) -> str:
    try:
        return "".join(p.get("text", "") for p in r.json()["candidates"][0]["content"]["parts"]).strip()
    except (KeyError, IndexError, ValueError) as e:
        raise LLMError("The model returned no text.") from e


def parse_json(raw: str) -> dict:
    """Parse JSON even if the model wrapped it in ``` fences."""
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        m = re.search(r"\{.*\}", raw, re.S)
        if m:
            return json.loads(m.group(0))
        raise LLMError("The model's answer was not valid JSON.") from e
