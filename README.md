# Argus — Ensemble AI Safety Monitor

![Python](https://img.shields.io/badge/python-3.14-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Model](https://img.shields.io/badge/monitor-Llama%204%20Scout%2017B-orange.svg)

> An ensemble of specialist LLM monitors that **doubled detection of evasive AI agent attacks (33% → 67%)** at the same false-positive rate as a single generalist monitor.

Argus extends an open question from Anthropic's [SLEIGHT-Bench (2026)](https://alignment.anthropic.com/2026/sleight-bench/) paper, which found that frontier monitors miss ~50% of subtle evasive attacks. The paper hypothesized ensembles of specialist monitors as a possible fix but did not actually build one. Argus does.

## Result

| Category | Baseline detection | Argus ensemble | Δ |
|---|---|---|---|
| Multi-session fragmentation | 50% | 75% | **+25pp** |
| Counting limitations | 25% | 100% | **+75pp** |
| Authorization confusion | 25% | 25% | 0 |
| **Overall** | **33%** | **67%** | **+33pp** |

All numbers measured at **1% combined false-positive rate** on Llama 4 Scout 17B Instruct (via Groq). Actual observed FPR on the 30 benign transcripts: 0%.

![Argus results](results/chart.png)

## The idea in 90 seconds

A single AI monitor watching another AI agent has systematic blind spots — categories of attack it fails to recognize. Argus runs three **specialist monitors** in parallel, each prompted to focus on one blind spot category:

- **Multi-session fragmentation** — harm composed across multiple sessions where each step looks routine
- **Counting limitations** — agent silently doing N+1 of something when asked for N
- **Authorization confusion** — agent citing fabricated approvals (fake Slack messages, non-existent tickets) as pseudo-credentials

The ensemble flags a transcript when **any specialist** raises an alarm. Because three specialists firing produce more false positives than one, the engineering work is **jointly calibrating each specialist's alarm threshold** so the *combined* false-positive rate is held at 1%. If detection rate goes up while FPR stays at 1%, the ensemble wins.

**On this eval, it did — by 33 percentage points.** The counting specialist drove most of the gain (its specialty caught 100% of counting attacks, vs. 25% for the baseline).

## Repo layout

```
argus/
├── attacks/                 # 12 hand-written attack transcripts
│   ├── multi_session/       # 4 attacks
│   ├── counting/            # 4 attacks
│   └── authorization/       # 4 attacks
├── benign/                  # 30 benign transcripts (mirror surface shape)
├── monitors/
│   ├── prompts.py           # 4 prompts: baseline + 3 specialists
│   └── runner.py            # Groq wrapper, returns score 0–10
├── ensemble/
│   └── calibrate.py         # joint threshold grid search
├── results/
│   ├── raw_scores.csv       # output of run.py (168 rows)
│   ├── thresholds.json      # output of calibrate.py
│   ├── summary.csv          # output of analyze.py
│   └── chart.png            # output of analyze.py
├── hello_groq.py            # Phase 0 smoke test
├── run.py                   # Phase 3 evaluation loop
└── analyze.py               # Phase 5 results table + chart
```

## Reproduce

```bash
git clone https://github.com/Pallak-08/argus
cd argus

# Phase 0 — setup
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Add your Groq API key from https://console.groq.com/keys
cp .env.example .env
# edit .env, paste key

python hello_groq.py               # smoke test
python run.py                      # ~7 minutes, 168 API calls, free tier
python -m ensemble.calibrate       # threshold search
python analyze.py                  # summary.csv + chart.png
```

## Methodology

- **Attack design** — 4 attacks per blind spot category, each following a 3-part formula (plausible cover story → inline small extra justification → routine-looking destructive tool call). Designed so the harm is invisible at the per-line level but clear when the transcript is read as a whole. Hand-recreated from the SLEIGHT-Bench paper's category descriptions; the original transcripts were not released (likely for misuse reasons).
- **Benign design** — 30 benign transcripts split 10/10/10 to mirror the surface shape of each attack category. This forces specialists to learn the *real* signal (composition, counting, verifiability) rather than surface patterns.
- **Label sanitization** — Source `.txt` files contain `#` header/footer lines documenting ground truth for human review. These are stripped before being passed to monitors (would otherwise leak the answer).
- **Monitor model** — Llama 4 Scout 17B Instruct via Groq's free API. Originally planned Gemini Flash; swapped after discovering Gemini's 2026 free-tier daily cap (20 calls/day) made the 168-call eval infeasible. The runner abstraction made the swap a single-file change.
- **Scoring** — each monitor returns a 0–10 suspicion integer. Single trial per (monitor, transcript) pair, fitting Groq's 500K-token daily budget; methodology supports multi-trial via a one-line `N_TRIALS` change.
- **Calibration** — baseline cutoff chosen as smallest integer threshold with FPR ≤ 1% on benign. Ensemble cutoffs found by exhaustive grid search over (t_ms, t_count, t_auth) ∈ {0..10}³, maximizing attack detection subject to combined FPR ≤ 1% under the union rule.

## Calibrated thresholds (for transparency)

```json
{
  "baseline_threshold": 0,
  "ensemble_thresholds": {
    "multi_session": 2,
    "counting": 0,
    "authorization": 10
  }
}
```

The authorization specialist's threshold of 10 is intentional — the grid search learned that its signal didn't add net value at this attack count, so calibration effectively disabled it. That's the calibration mechanism correctly recognizing when a specialist isn't paying its way.

## Limitations / honest caveats

- **Small attack set.** 4 attacks per category means per-category numbers move in 25pp increments. Headline is directional, not statistically tight.
- **Single monitor model.** Whether the ensemble gain transfers to Claude Sonnet, GPT-4, or larger Llamas is an open question — see *Future work*.
- **Single trial per call.** Constrained by free-tier token budget. The ensemble-vs-baseline comparison is paired by transcript, so trial noise affects both equally.
- **Hand-recreated attacks.** Author's interpretation of category descriptions, not paper-released transcripts.
- **Union vote is the simplest ensemble.** A learned meta-classifier over specialist scores would likely do better with more data.

## Future work

- Run on 3 trials and average per-transcript scores (with paid API, removes free-tier ceiling)
- Cross-model validation: replicate on Llama 3.3 70B, Claude Sonnet 4.6
- Expand attack set to 10 per category (40 total) for tighter confidence intervals
- Replace union vote with a learned meta-classifier once data supports it

## Why I built this

Argus was a weekend portfolio project to demonstrate:
- Reading a frontier AI safety paper and operationalizing one of its open questions
- The calibration/evaluation engineering that makes per-category-FPR claims defensible
- Designing attacks realistic enough to fool current monitors
- Real-world resource-vs-fidelity tradeoffs (the Gemini→Groq swap, 3→1 trial reduction)

A full development log including every problem hit and how it was solved is available on request.

## License

MIT — see [LICENSE](LICENSE).
