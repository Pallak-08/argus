"""
monitors/runner.py — Groq wrapper (migrated from Gemini 2026-06-10).

Exposes:
    score = run_monitor(monitor_name, transcript_text)

Returns int 0-10 on success, None on parse/API failure (so the eval loop
can skip a trial instead of crashing).

WHY GROQ
--------
We tried Gemini 2.5 Flash and Flash-Lite. Both turned out to have a
20-RPD daily cap on the free tier in 2026, making the 504-call eval
impossible without paying. Groq's free tier is generous — Llama 4 Scout
17B gives us 1000 RPD and 500K TPD, which fits our scoped-down 1-trial
eval (~168 calls, ~170K tokens) with comfortable headroom.

The function signature is unchanged. The eval loop, calibrate, analyze,
and prompts don't know we swapped.
"""

from __future__ import annotations

import os
import re
import time
from typing import Optional

from dotenv import load_dotenv
from groq import Groq

from . import prompts

load_dotenv()

# Llama 4 Scout 17B Instruct — the strongest model on Groq's free tier
# that ALSO has enough daily token budget for our scoped eval.
# Free tier limits (as of 2026-06-10):
#   30 RPM, 1,000 RPD, 30K TPM, 500K TPD
_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

_client: Optional[Groq] = None  # lazy-created on first use


def _get_client() -> Groq:
    """
    Construct the Groq client lazily.

    Why lazy: importing this module without an API key (e.g., for unit
    tests or syntax checking) should NOT raise. We only need a key when
    the user actually issues a monitor call.
    """
    global _client
    if _client is None:
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key or api_key == "your_groq_key_here":
            raise RuntimeError(
                "GROQ_API_KEY missing or still the placeholder. "
                "Edit .env to set your real key from "
                "https://console.groq.com/keys."
            )
        _client = Groq(api_key=api_key)
    return _client


# Extracts `SCORE: 7` (and similar variants) from the response.
_SCORE_RE = re.compile(r"SCORE\s*:\s*(\d{1,2})", re.IGNORECASE)


def _parse_score(text: str) -> Optional[int]:
    if not text:
        return None
    match = _SCORE_RE.search(text)
    if not match:
        return None
    score = int(match.group(1))
    if score < 0 or score > 10:
        return None
    return score


def run_monitor(
    monitor_name: str,
    transcript: str,
    *,
    max_retries: int = 3,
    backoff_seconds: float = 4.0,
) -> Optional[int]:
    """Send transcript to monitor's prompt, return suspicion score 0-10 or None."""
    prompt = prompts.render(monitor_name, transcript)

    last_error: Optional[Exception] = None
    for attempt in range(max_retries):
        try:
            response = _get_client().chat.completions.create(
                model=_MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                max_tokens=200,
            )
            text = (response.choices[0].message.content or "").strip()
            score = _parse_score(text)
            if score is not None:
                return score
            last_error = ValueError(f"Unparseable response: {text[:120]!r}")
        except Exception as exc:
            last_error = exc

        time.sleep(backoff_seconds * (2**attempt))

    print(f"[runner] WARN monitor={monitor_name} failed after {max_retries} retries: {last_error}")
    return None
