# Validation study results

Transcripts and automated scores from the four validation studies, numbered as
in the manuscript. Each experiment was run with two patient models and three
clinician wordings, each repeated 3 times. Methods are in
[validation-studies.md](../../docs/validation-studies.md).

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
| `failed_scores.jsonl`, `failed_facts.jsonl`, `failed_tone.jsonl` | Replies whose extraction failed validation in both passes; these stay missing and are never imputed |
| `rescued_extractions.jsonl` | Extractions that failed the first pass and were accepted in the second (`score --retry-failed`) |
| [pooled_report.md](pooled_report.md) | Pooled estimates for every cell and contrast, with case-level bootstrap 95% intervals, per-wording estimates, repetition concordance and model differences (`pooled_report.json` holds the full results) |
| [prompt_templates.md](prompt_templates.md) | The patient, appraisal, classifier and extraction prompt templates, shared by both models |

Run manifests, reports and raw provider request logs are not included. New runs
write all of these to `artifacts/validation/` (git-ignored) by default, and
`scripts/run_validation_studies.py publish` copies the files above here.

The earlier single-repetition Gemini runs are in the git history at commit
`58d9e7a`.
