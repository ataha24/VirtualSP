# Validation studies

Four experiments test whether explicit relational state makes patient disclosure
respond to the patient's starting attitude and the clinician's communication.
Configurations and run instructions are in [experiments/README.md](../experiments/README.md),
and transcripts and scores are in [experiments/results/](../experiments/results/).

Experiments 1–3 compare three patient systems:

| System | Relational state | Disclosure control |
|---|---|---|
| Static prompted LLM | Fixed persona and starting attitude | Generator discretion |
| Qualitative-state VirtualSP | LLM-updated stance and interpretation before each reply | Generator discretion |
| Quantitative-state VirtualSP | Numerical trust and frustration with deterministic updates | Symptom gates enforced in code |

Experiment 4 compares enforcement variants within the quantitative system.

| Experiment | Manipulation | Outcome |
|---|---|---|
| 1: Starting attitude | Low, medium or high starting trust, then neutral turns | Target disclosure by starting level |
| 2: Communication history | Neutral, supportive, damaging or damaging-then-apology turns | Disclosure change relative to neutral |
| 3: Assigned trust and frustration | Low/high trust crossed with low/high frustration | Disclosure and irritation |
| 4: Enforcement ablation | Memory only, prompt permissions or full enforcement | Closed-gate leakage and open-gate disclosure |

All experiments use the same six development cases, each with one target symptom
and question. Each runs with two patient models (`gemini-3.5-flash-lite` and
`claude-haiku-5-5`), three clinician wordings and three repetitions. A Gemini judge
scores disclosure from exact patient quotes, without seeing arm labels or state.
Results are averaged within case, then across cases. There is no human evaluation.
