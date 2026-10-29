# Validation study results

Saved records from the four completed validation studies, one folder per
experiment (numbered as in the manuscript). Methods are in
[validation-studies.md](../../docs/validation-studies.md).

| Experiment | Folder |
|---|---|
| 1: Starting trust | [starting-trust-six-case/](starting-trust-six-case/) |
| 2: Conversation history | [conversation-six-case/](conversation-six-case/) |
| 3: Trust × frustration | [trust-frustration-six-case/](trust-frustration-six-case/) |
| 4: Enforcement ablation | [enforcement-six-case/](enforcement-six-case/) |

Each folder contains:

| File | Contents |
|---|---|
| `transcripts.jsonl` | One record per conversation or probe reply: full dialogue, assigned and observed state, guardrail actions, and (Exp 4) the constructed prompt |
| `scores.jsonl` | Accepted factual-disclosure extractions with exact-quote evidence |
| `tone_scores.jsonl` | Experiment 3 only: accepted irritation and willingness extractions |
| `report.md`, `report.json`, `effects.csv` | Condition outcomes, contrasts and coverage |
| `examples.md`, `appraisals.md`, `gate_trace.md` | Readable transcripts, qualitative-state traces and quantitative gate/prompt audits |
| `manifest.json` | Config, source and case-file hashes, git revision and request settings |
| `design_checks.json`, `run_status.json`, `complete_pairs.jsonl` | Completion and design checks |
| `migration.json` | Experiment 3 only: record of the reduction from three repetitions to one |

These records are enough to rebuild every report offline:

```sh
venv/bin/python scripts/run_validation_studies.py report --output-root experiments/results
```

Raw provider request logs and rejected extraction attempts are not included.
New runs write to `artifacts/` (git-ignored) by default.
