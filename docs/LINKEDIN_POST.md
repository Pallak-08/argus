# LinkedIn post draft — Argus

## Version 1 — informative (recommended)

🛡️ Weekend project: **Argus** — an ensemble of specialist LLM monitors that **doubled detection of evasive AI agent attacks (33% → 67%)** at the same 1% false-positive rate, extending an open question from Anthropic's recent SLEIGHT-Bench paper.

The setup: as AI agents do more autonomous work, we run other AI models as "monitors" watching them for harmful behaviour. The paper showed that even frontier monitors miss ~50% of subtle attacks — and hypothesised that specialist ensembles might help, but didn't actually build one.

So I did.

Three specialist monitors run in parallel, each prompted to focus on one blind spot category:
↳ multi-session fragmentation (harm composed across multiple sessions)
↳ counting limitations (silent N+1 over-execution)
↳ authorization confusion (fabricated approvals)

The engineering challenge wasn't the prompts — it was the **joint threshold calibration**. With three specialists firing on different attacks, the combined false-positive rate naturally creeps up. So I grid-searched 1,331 threshold combinations to find the one that maximises attack detection subject to combined FPR ≤ 1%.

**Result: ensemble nearly doubled baseline detection.** Counting specialist drove most of the gain (25% → 100% in its category).

Honest caveats: 12 attacks per sample = wide confidence intervals; single trial per call; one monitor model. Future work in the README.

Code + writeup: github.com/Pallak-08/argus
Paper: alignment.anthropic.com/2026/sleight-bench

#AISafety #LLM #MachineLearning #OpenSource

---

## Version 2 — shorter (if you prefer)

🛡️ Weekend project: built **Argus**, an ensemble of 3 specialist LLM monitors that doubled detection of evasive AI agent attacks (33% → 67% at 1% FPR) on Llama 4 Scout 17B.

Extends an open question from Anthropic's SLEIGHT-Bench paper, which found frontier monitors miss ~50% of subtle attacks and suggested specialist ensembles as a fix but didn't build one. I did.

Key engineering: jointly calibrating 3 specialist thresholds via grid search to hold combined false-positive rate at 1% — most of the gain came from the counting specialist (25% → 100% in its category).

Code: github.com/Pallak-08/argus

#AISafety #LLM

---

## Posting tips

- Post Tuesday–Thursday morning (best engagement window)
- Add the chart image (`results/chart.png`) — visual posts get 2–3× the reach
- Tag relevant people only if you know them; spammy tagging hurts
- Don't @ Anthropic researchers without a real reason; it reads as look-at-me
- Engage with any comments in the first 2 hours — LinkedIn's algorithm weights early engagement heavily
