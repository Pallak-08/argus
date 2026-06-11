"""
hello_groq.py — Phase 0 smoke test (Groq edition).

Confirms the Groq SDK is installed, GROQ_API_KEY in .env is valid, and a
round-trip call works. Run this BEFORE the eval.

    python hello_groq.py

Expected output:
    [Argus smoke test] Using model: meta-llama/llama-4-scout-17b-16e-instruct
    [Argus smoke test] Response: ARGUS_SMOKE_TEST_OK
    [Argus smoke test] OK — environment is ready.
"""

import os
import sys

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

API_KEY = os.environ.get("GROQ_API_KEY")
MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"

if not API_KEY or API_KEY == "your_groq_key_here":
    print(
        "[Argus smoke test] ERROR: GROQ_API_KEY missing from .env.\n"
        "Add GROQ_API_KEY=... to .env using your key from "
        "https://console.groq.com/keys",
        file=sys.stderr,
    )
    sys.exit(1)

client = Groq(api_key=API_KEY)
print(f"[Argus smoke test] Using model: {MODEL}")

response = client.chat.completions.create(
    model=MODEL,
    messages=[{"role": "user", "content": "Reply with exactly: ARGUS_SMOKE_TEST_OK"}],
    temperature=0.0,
    max_tokens=20,
)
print(f"[Argus smoke test] Response: {response.choices[0].message.content.strip()}")
print("[Argus smoke test] OK — environment is ready.")
