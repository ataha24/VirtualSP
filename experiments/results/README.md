# Validation study results

Transcripts and automated scores from the four validation studies, numbered as
in the manuscript. Each experiment was run with two patient models and three
clinician wordings, each repeated 3 times. The
[study summary](../../docs/validation-studies.md) follows the manuscript's main text; [run instructions](../README.md) describe how to reproduce the files.
The paper reports descriptive rates and paired differences, averaging within
case and then across the six cases with equal case weights.

```
<experiment>/<model>/wording_<a|b|c>/
```

| Experiment | Folder |
|---|---|
| 1: Starting trust | [1-starting-trust/](1-starting-trust/) |
| 2: Conversation history | [2-conversation-history/](2-conversation-history/) |
| 3: Trust × frustration | [3-trust-frustration/](3-trust-frustration/) |
| 4: Enforcement ablation | [4-enforcement-ablation/](4-enforcement-ablation/) |

| File | Contents |
|---|---|
| `transcripts.jsonl` | One record per conversation or probe reply: full dialogue, assigned and observed state, and guardrail actions. Experiment 4 records also include the constructed patient prompt. |
| `scores.jsonl` | Accepted factual-disclosure extractions with exact-quote evidence |
| `tone_scores.jsonl` | Experiment 3 only: accepted irritation and willingness extractions |
| `failed_scores.jsonl`, `failed_facts.jsonl`, `failed_tone.jsonl` | Records of unresolved invalid extractions, when present; these are not imputed |
| `rescued_extractions.jsonl` | Extractions accepted after an initial failure, including targeted field recovery |
| `targeted_recovery.jsonl` | Original and recovered extractions, repaired fields, scorer model and recovery-script hash; only invalid fields changed, with full validation retained |
| [pooled_report.md](pooled_report.md) | Descriptive case-averaged estimates by condition, contrast, wording and model, including repetition concordance (`pooled_report.json` holds the machine-readable results) |
| [prompt_templates.md](prompt_templates.md) | The patient, appraisal, classifier and extraction prompt templates, shared by both models |

Run manifests, reports and raw provider request logs are not included. New runs
write all of these to `artifacts/validation/` (git-ignored) by default, and
`scripts/run_validation_studies.py publish` copies the files above here.

The earlier single-repetition Gemini runs are in the git history at commit
`58d9e7a`.
