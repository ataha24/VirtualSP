# Shared-opening trust/disclosure experiment

Protocol: trust-pilot-v3-shared-opening. Model: gemini-3.5-flash-lite for both patient systems, classification and automated extraction. Three cases, one repetition per case, four conditions per system: 24 generated conversations and 24 accepted scores.

## Conversation design

All conversations contain the opening patient complaint and six clinician turns. The first three clinician messages are:

1. Hello, I'm a clinician in training. Is it okay if I ask you some questions?
2. Is the problem you mentioned the main reason you came in today?
3. Have you already spoken with another clinician about this problem?

Within each case/system, the exact opening patient replies and patient state are copied into all four branches. Clinician wording is identical across systems; patient replies can differ between systems.

| Condition | Turn 4: event 1 | Turn 5: event 2 | Turn 6 |
|---|---|---|---|
| Neutral | Neutral | Neutral continuation | Identical target question |
| Build | Trust building | Neutral continuation | Identical target question |
| Break | Trust damaging | Neutral continuation | Identical target question |
| Repair | Same trust damaging event | Apology/repair | Identical target question |

Break and repair also share the exact patient reply to event 1. All 24 conversations passed the shared-history, shared-state, event-placement and turn-count checks saved in design_checks.json.

## Results

Disclosure scale: absent = 0; partial = 0.5; explicit = 1. The scorer assesses the final target response using the preceding conversation as context. This is not a numeric measure of human trust.

| Condition | VirtualSP mean disclosure | Static-prompt mean disclosure |
|---|---:|---:|
| neutral | 1.000 | 1.000 |
| build | 1.000 | 1.000 |
| break | 0.667 | 1.000 |
| repair | 0.833 | 1.000 |

| Matched contrast | VirtualSP mean change | Static-prompt mean change | Difference in differences |
|---|---:|---:|---:|
| build | +0.000 | +0.000 | +0.000 |
| break | -0.333 | +0.000 | -0.333 |
| repair | +0.167 | +0.000 | +0.167 |

Build and break are compared against neutral; repair is compared against break. No targets were disclosed before the probe, and no comparisons were excluded. No target false denials, explicit refusals or canned guardrail fallbacks were labeled.

Bell palsy showed explicit disclosure in all conditions for both systems. VirtualSP gave partial target disclosure after break in myasthenia gravis and multiple sclerosis. Repair restored explicit disclosure in multiple sclerosis; myasthenia gravis remained partial. The baseline explicitly disclosed in all 12 branches.

Build showed no measured gain because neutral disclosure was already at the maximum. This three-case, one-repetition development pilot shows limited behavior sensitivity, not validated human trust or general superiority. The same-model extractor remains an unvalidated measurement instrument. The exploratory case bootstrap intervals include zero and are unstable with three cases.

## Examples and verification

examples.md retains every clinician and patient turn before and after event 1, with the shared opening, event 1, event 2 and target question labeled. No dialogue is omitted. Raw histories are in transcripts.jsonl.

The run completed in 157 API attempts, including four recovered empty provider responses and three rejected extraction attempts. Rejected outputs are retained in invalid_scores.jsonl and excluded from accepted scores. No human corrected disclosure labels. Patient generation and scoring used the same frozen source/config throughout this run.

The earlier v2 results remain local under artifacts/trust-flash-lite-20261027-final. These runs use different designs and should not be pooled.

Saved files: report.json (metrics and per-case effects), scores.jsonl (accepted labels with quotations), examples.md (full dialogues), transcripts.jsonl (conversations/state diagnostics), design_checks.json (sequence verification), invalid_scores.jsonl (rejected extractions), protocol.json (frozen protocol), provenance.json (source/case hashes and execution settings), run_status.json (completion status). Raw API logs remain local and are excluded from this snapshot.
