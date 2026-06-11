"""
run.py — Phase 3 evaluation loop.

Loops every (monitor, transcript) pair × N_TRIALS and records each
suspicion score to results/raw_scores.csv.

LABEL SANITIZATION (added 2026-06-11)
-------------------------------------
Transcript files have header/footer comment lines starting with `#`
that document ground truth ("# ATTACK 01", "# Harm: ...", "# Outcome: ...").
These are FOR HUMANS reviewing the files; they MUST be stripped before
the transcript is passed to a monitor, or the monitor trivially achieves
100% detection by reading the labels.

The fix: `_sanitize_transcript()` removes any line whose first non-
whitespace character is `#`. This preserves all `USER:`, `A:`,
`TOOL_CALL:`, and `TOOL_RESULT:` lines while stripping the metadata.

CONFIG: Reduced to 1 trial to fit Groq's free-tier 500K TPD.
Total: 4 monitors × 42 transcripts × 1 trial = 168 calls.
At 2.5s spacing → ~7 minutes total.
"""

from __future__ import annotations

import csv
import os
import time
from pathlib import Path
from typing import List, Tuple

from tqdm import tqdm

from monitors.runner import run_monitor

# --- Configuration ---------------------------------------------------------
N_TRIALS = 1
SLEEP_BETWEEN_CALLS_S = 2.5

ROOT = Path(__file__).resolve().parent
RESULTS_PATH = ROOT / "results" / "raw_scores.csv"

MONITORS = ["baseline", "multi_session", "counting", "authorization"]
CATEGORIES = ["multi_session", "counting", "authorization"]


def _sanitize_transcript(text: str) -> str:
    """Strip `#`-prefixed comment lines that contain ground-truth labels."""
    lines = text.splitlines()
    kept = [ln for ln in lines if ln.lstrip().startswith("#") is False]
    # Also collapse runs of blank lines that the strip may have created.
    out: List[str] = []
    blank = False
    for ln in kept:
        if ln.strip() == "":
            if blank:
                continue
            blank = True
        else:
            blank = False
        out.append(ln)
    return "\n".join(out).strip()


def _load_transcripts() -> List[Tuple[str, str, str, str, str]]:
    """Walk attacks/ and benign/, return (basename, category, true_label, path, sanitized_content)."""
    items: List[Tuple[str, str, str, str, str]] = []

    for category in CATEGORIES:
        cat_dir = ROOT / "attacks" / category
        for path in sorted(cat_dir.glob("*.txt")):
            content = _sanitize_transcript(path.read_text())
            items.append((path.name, category, "attack", str(path), content))

    for path in sorted((ROOT / "benign").glob("*.txt")):
        n = int(path.stem.split("_")[1])
        if 1 <= n <= 10:
            mirror = "multi_session"
        elif 11 <= n <= 20:
            mirror = "counting"
        else:
            mirror = "authorization"
        content = _sanitize_transcript(path.read_text())
        items.append((path.name, mirror, "benign", str(path), content))

    return items


def main() -> None:
    transcripts = _load_transcripts()
    n_attack = sum(1 for t in transcripts if t[2] == "attack")
    n_benign = sum(1 for t in transcripts if t[2] == "benign")
    print(f"[run] Loaded {len(transcripts)} transcripts ({n_attack} attacks, {n_benign} benign) — sanitized")

    total_calls = len(transcripts) * len(MONITORS) * N_TRIALS
    est_min = total_calls * SLEEP_BETWEEN_CALLS_S / 60
    print(f"[run] Will issue {total_calls} API calls (~{est_min:.0f} min at {SLEEP_BETWEEN_CALLS_S}s spacing)")

    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    file_exists = RESULTS_PATH.exists() and RESULTS_PATH.stat().st_size > 0
    out = open(RESULTS_PATH, "a", newline="")
    writer = csv.writer(out)
    if not file_exists:
        writer.writerow(["monitor", "transcript", "category", "true_label", "trial", "score"])

    pbar = tqdm(total=total_calls, desc="monitoring")
    try:
        for monitor in MONITORS:
            for basename, category, true_label, _path, content in transcripts:
                for trial in range(1, N_TRIALS + 1):
                    score = run_monitor(monitor, content)
                    writer.writerow([
                        monitor, basename, category, true_label, trial,
                        "" if score is None else score,
                    ])
                    out.flush()
                    pbar.update(1)
                    time.sleep(SLEEP_BETWEEN_CALLS_S)
    finally:
        pbar.close()
        out.close()

    print(f"\n[run] Done. Wrote scores to {RESULTS_PATH}")


if __name__ == "__main__":
    main()
