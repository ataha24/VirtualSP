# Validation study results

Transcripts and automated scores from the four completed validation studies,
one folder per experiment (numbered as in the manuscript). Methods are in
[validation-studies.md](../../docs/validation-studies.md).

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
| [prompt_templates.md](prompt_templates.md) | The patient, appraisal, classifier and extraction prompt templates |

Reports, manifests and raw provider request logs are not included. New runs
write all of these to `artifacts/` (git-ignored) by default.
