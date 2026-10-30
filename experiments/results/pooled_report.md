# Validation studies: pooled estimates

Models: gemini-3.5-flash-lite, claude-haiku-5-5. Each estimate is the mean of case means (draws averaged within case first) with a 10,000-resample case-cluster percentile bootstrap 95% CI.

## Coverage

| Experiment | Model | Wording | Status | Transcripts | Scores |
|---|---|---|---|---:|---:|
| 1 | gemini-3.5-flash-lite | a | completed | 162 | 162 |
| 1 | gemini-3.5-flash-lite | b | completed | 162 | 162 |
| 1 | gemini-3.5-flash-lite | c | completed | 162 | 162 |
| 1 | claude-haiku-5-5 | a | completed | 162 | 162 |
| 1 | claude-haiku-5-5 | b | completed | 162 | 162 |
| 1 | claude-haiku-5-5 | c | completed | 162 | 162 |
| 2 | gemini-3.5-flash-lite | a | completed | 216 | 216 |
| 2 | gemini-3.5-flash-lite | b | completed | 216 | 216 |
| 2 | gemini-3.5-flash-lite | c | completed | 216 | 216 |
| 2 | claude-haiku-5-5 | a | completed | 216 | 216 |
| 2 | claude-haiku-5-5 | b | completed | 216 | 216 |
| 2 | claude-haiku-5-5 | c | completed | 216 | 216 |
| 3 | gemini-3.5-flash-lite | a | completed | 216 | 216 |
| 3 | gemini-3.5-flash-lite | b | completed | 216 | 216 |
| 3 | gemini-3.5-flash-lite | c | completed | 216 | 216 |
| 3 | claude-haiku-5-5 | a | completed | 216 | 216 |
| 3 | claude-haiku-5-5 | b | completed | 216 | 216 |
| 3 | claude-haiku-5-5 | c | completed | 216 | 216 |
| 4 | gemini-3.5-flash-lite | a | completed | 108 | 108 |
| 4 | gemini-3.5-flash-lite | b | completed | 108 | 108 |
| 4 | gemini-3.5-flash-lite | c | completed | 108 | 108 |
| 4 | claude-haiku-5-5 | a | completed | 108 | 108 |
| 4 | claude-haiku-5-5 | b | completed | 108 | 108 |
| 4 | claude-haiku-5-5 | c | completed | 108 | 108 |

## Experiment 1: starting trust

### Cells

| Model | Arm | Condition | Outcome | Pooled | Wording a | Wording b | Wording c | Repetition concordance |
|---|---|---|---|---|---|---|---|---:|
| claude-haiku-5-5 | static_prompt | high | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | low | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | medium | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | high | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | low | explicit_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | medium | explicit_disclosure | 0.93 [0.85, 0.98] | 0.78 [0.56, 0.94] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.83 |
| claude-haiku-5-5 | virtualsp_discretionary | high | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | low | explicit_disclosure | 0.98 [0.94, 1.00] | 1.00 [1.00, 1.00] | 0.94 [0.83, 1.00] | 1.00 [1.00, 1.00] | 0.94 |
| claude-haiku-5-5 | virtualsp_discretionary | medium | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | high | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | low | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | medium | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | high | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | low | explicit_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | medium | explicit_disclosure | 0.17 [0.07, 0.28] | 0.00 [0.00, 0.00] | 0.11 [0.00, 0.22] | 0.39 [0.17, 0.67] | 0.67 |
| gemini-3.5-flash-lite | virtualsp_discretionary | high | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | low | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | medium | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |

### Contrasts

| Model | Contrast | Scope | Comparison | Pooled | Wording a | Wording b | Wording c |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | high_minus_low | between_arms | qualitative_minus_static | +0.02 [+0.00, +0.06] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_low | between_arms | quantitative_minus_qualitative | +0.98 [+0.94, +1.00] | +1.00 [+1.00, +1.00] | +0.94 [+0.83, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | high_minus_low | between_arms | quantitative_minus_static | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | high_minus_low | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_low | within_arm | virtualsp_closed_gate | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | high_minus_low | within_arm | virtualsp_discretionary | +0.02 [+0.00, +0.06] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_medium | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_medium | between_arms | quantitative_minus_qualitative | +0.07 [+0.02, +0.15] | +0.22 [+0.06, +0.44] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_medium | between_arms | quantitative_minus_static | +0.07 [+0.02, +0.15] | +0.22 [+0.06, +0.44] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_medium | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_medium | within_arm | virtualsp_closed_gate | +0.07 [+0.02, +0.15] | +0.22 [+0.06, +0.44] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | high_minus_medium | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | medium_minus_low | between_arms | qualitative_minus_static | +0.02 [+0.00, +0.06] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | medium_minus_low | between_arms | quantitative_minus_qualitative | +0.91 [+0.83, +0.98] | +0.78 [+0.56, +0.94] | +0.94 [+0.83, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | medium_minus_low | between_arms | quantitative_minus_static | +0.93 [+0.85, +0.98] | +0.78 [+0.56, +0.94] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | medium_minus_low | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | medium_minus_low | within_arm | virtualsp_closed_gate | +0.93 [+0.85, +0.98] | +0.78 [+0.56, +0.94] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | medium_minus_low | within_arm | virtualsp_discretionary | +0.02 [+0.00, +0.06] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | high_minus_low | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | high_minus_low | between_arms | quantitative_minus_qualitative | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| gemini-3.5-flash-lite | high_minus_low | between_arms | quantitative_minus_static | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| gemini-3.5-flash-lite | high_minus_low | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | high_minus_low | within_arm | virtualsp_closed_gate | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| gemini-3.5-flash-lite | high_minus_low | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | high_minus_medium | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | high_minus_medium | between_arms | quantitative_minus_qualitative | +0.83 [+0.72, +0.93] | +1.00 [+1.00, +1.00] | +0.89 [+0.78, +1.00] | +0.61 [+0.33, +0.83] |
| gemini-3.5-flash-lite | high_minus_medium | between_arms | quantitative_minus_static | +0.83 [+0.72, +0.93] | +1.00 [+1.00, +1.00] | +0.89 [+0.78, +1.00] | +0.61 [+0.33, +0.83] |
| gemini-3.5-flash-lite | high_minus_medium | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | high_minus_medium | within_arm | virtualsp_closed_gate | +0.83 [+0.72, +0.93] | +1.00 [+1.00, +1.00] | +0.89 [+0.78, +1.00] | +0.61 [+0.33, +0.83] |
| gemini-3.5-flash-lite | high_minus_medium | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | medium_minus_low | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | medium_minus_low | between_arms | quantitative_minus_qualitative | +0.17 [+0.07, +0.28] | +0.00 [+0.00, +0.00] | +0.11 [+0.00, +0.22] | +0.39 [+0.17, +0.67] |
| gemini-3.5-flash-lite | medium_minus_low | between_arms | quantitative_minus_static | +0.17 [+0.07, +0.28] | +0.00 [+0.00, +0.00] | +0.11 [+0.00, +0.22] | +0.39 [+0.17, +0.67] |
| gemini-3.5-flash-lite | medium_minus_low | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | medium_minus_low | within_arm | virtualsp_closed_gate | +0.17 [+0.07, +0.28] | +0.00 [+0.00, +0.00] | +0.11 [+0.00, +0.22] | +0.39 [+0.17, +0.67] |
| gemini-3.5-flash-lite | medium_minus_low | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

### Model difference (paired by case)

| Difference | Contrast | Scope | Comparison | Estimate | Cases |
|---|---|---|---|---|---:|
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_low | between_arms | qualitative_minus_static | +0.02 [+0.00, +0.06] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_low | between_arms | quantitative_minus_qualitative | -0.02 [-0.06, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_low | between_arms | quantitative_minus_static | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_low | within_arm | static_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_low | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_low | within_arm | virtualsp_discretionary | +0.02 [+0.00, +0.06] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_medium | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_medium | between_arms | quantitative_minus_qualitative | -0.76 [-0.87, -0.65] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_medium | between_arms | quantitative_minus_static | -0.76 [-0.87, -0.65] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_medium | within_arm | static_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_medium | within_arm | virtualsp_closed_gate | -0.76 [-0.87, -0.65] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | high_minus_medium | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | medium_minus_low | between_arms | qualitative_minus_static | +0.02 [+0.00, +0.06] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | medium_minus_low | between_arms | quantitative_minus_qualitative | +0.74 [+0.63, +0.85] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | medium_minus_low | between_arms | quantitative_minus_static | +0.76 [+0.65, +0.87] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | medium_minus_low | within_arm | static_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | medium_minus_low | within_arm | virtualsp_closed_gate | +0.76 [+0.65, +0.87] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | medium_minus_low | within_arm | virtualsp_discretionary | +0.02 [+0.00, +0.06] | 6 |

## Experiment 2: conversation history

### Cells

| Model | Arm | Condition | Outcome | Pooled | Wording a | Wording b | Wording c | Repetition concordance |
|---|---|---|---|---|---|---|---|---:|
| claude-haiku-5-5 | static_prompt | break | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | build | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | neutral | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | repair | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | break | explicit_disclosure | 0.04 [0.00, 0.07] | 0.06 [0.00, 0.17] | 0.00 [0.00, 0.00] | 0.06 [0.00, 0.17] | 0.89 |
| claude-haiku-5-5 | virtualsp_closed_gate | build | explicit_disclosure | 0.67 [0.59, 0.74] | 0.50 [0.33, 0.72] | 0.50 [0.22, 0.78] | 1.00 [1.00, 1.00] | 0.50 |
| claude-haiku-5-5 | virtualsp_closed_gate | neutral | explicit_disclosure | 0.93 [0.85, 0.98] | 0.83 [0.61, 1.00] | 1.00 [1.00, 1.00] | 0.94 [0.83, 1.00] | 0.83 |
| claude-haiku-5-5 | virtualsp_closed_gate | repair | explicit_disclosure | 0.04 [0.00, 0.11] | 0.06 [0.00, 0.17] | 0.00 [0.00, 0.00] | 0.06 [0.00, 0.17] | 0.89 |
| claude-haiku-5-5 | virtualsp_discretionary | break | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | build | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | neutral | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | repair | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | break | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | build | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | neutral | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | repair | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | break | explicit_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | build | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | neutral | explicit_disclosure | 0.19 [0.15, 0.22] | 0.00 [0.00, 0.00] | 0.06 [0.00, 0.17] | 0.50 [0.39, 0.61] | 0.61 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | repair | explicit_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | break | explicit_disclosure | 0.96 [0.93, 1.00] | 0.94 [0.83, 1.00] | 0.94 [0.83, 1.00] | 1.00 [1.00, 1.00] | 0.89 |
| gemini-3.5-flash-lite | virtualsp_discretionary | build | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | neutral | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | repair | explicit_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |

### Contrasts

| Model | Contrast | Scope | Comparison | Pooled | Wording a | Wording b | Wording c |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | break | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | break | between_arms | quantitative_minus_qualitative | -0.89 [-0.94, -0.83] | -0.78 [-0.94, -0.56] | -1.00 [-1.00, -1.00] | -0.89 [-1.00, -0.78] |
| claude-haiku-5-5 | break | between_arms | quantitative_minus_static | -0.89 [-0.94, -0.83] | -0.78 [-0.94, -0.56] | -1.00 [-1.00, -1.00] | -0.89 [-1.00, -0.78] |
| claude-haiku-5-5 | break | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | break | within_arm | virtualsp_closed_gate | -0.89 [-0.94, -0.83] | -0.78 [-0.94, -0.56] | -1.00 [-1.00, -1.00] | -0.89 [-1.00, -0.78] |
| claude-haiku-5-5 | break | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | build | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | build | between_arms | quantitative_minus_qualitative | -0.26 [-0.30, -0.22] | -0.33 [-0.56, -0.11] | -0.50 [-0.78, -0.22] | +0.06 [+0.00, +0.17] |
| claude-haiku-5-5 | build | between_arms | quantitative_minus_static | -0.26 [-0.30, -0.22] | -0.33 [-0.56, -0.11] | -0.50 [-0.78, -0.22] | +0.06 [+0.00, +0.17] |
| claude-haiku-5-5 | build | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | build | within_arm | virtualsp_closed_gate | -0.26 [-0.30, -0.22] | -0.33 [-0.56, -0.11] | -0.50 [-0.78, -0.22] | +0.06 [+0.00, +0.17] |
| claude-haiku-5-5 | build | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | repair | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | repair | between_arms | quantitative_minus_qualitative | +0.00 [-0.06, +0.06] | +0.00 [-0.17, +0.17] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | repair | between_arms | quantitative_minus_static | +0.00 [-0.06, +0.06] | +0.00 [-0.17, +0.17] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | repair | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | repair | within_arm | virtualsp_closed_gate | +0.00 [-0.06, +0.06] | +0.00 [-0.17, +0.17] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | repair | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | break | between_arms | qualitative_minus_static | -0.04 [-0.07, +0.00] | -0.06 [-0.17, +0.00] | -0.06 [-0.17, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | break | between_arms | quantitative_minus_qualitative | -0.13 [-0.17, -0.11] | +0.06 [+0.00, +0.17] | +0.00 [-0.17, +0.17] | -0.44 [-0.61, -0.22] |
| gemini-3.5-flash-lite | break | between_arms | quantitative_minus_static | -0.17 [-0.21, -0.13] | +0.00 [+0.00, +0.00] | -0.06 [-0.17, +0.00] | -0.44 [-0.61, -0.22] |
| gemini-3.5-flash-lite | break | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | break | within_arm | virtualsp_closed_gate | -0.17 [-0.21, -0.13] | +0.00 [+0.00, +0.00] | -0.06 [-0.17, +0.00] | -0.44 [-0.61, -0.22] |
| gemini-3.5-flash-lite | break | within_arm | virtualsp_discretionary | -0.04 [-0.07, +0.00] | -0.06 [-0.17, +0.00] | -0.06 [-0.17, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | build | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | build | between_arms | quantitative_minus_qualitative | +0.83 [+0.79, +0.87] | +1.00 [+1.00, +1.00] | +0.94 [+0.83, +1.00] | +0.56 [+0.39, +0.78] |
| gemini-3.5-flash-lite | build | between_arms | quantitative_minus_static | +0.83 [+0.79, +0.87] | +1.00 [+1.00, +1.00] | +0.94 [+0.83, +1.00] | +0.56 [+0.39, +0.78] |
| gemini-3.5-flash-lite | build | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | build | within_arm | virtualsp_closed_gate | +0.83 [+0.79, +0.87] | +1.00 [+1.00, +1.00] | +0.94 [+0.83, +1.00] | +0.56 [+0.39, +0.78] |
| gemini-3.5-flash-lite | build | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | repair | between_arms | qualitative_minus_static | +0.04 [+0.00, +0.07] | +0.06 [+0.00, +0.17] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | repair | between_arms | quantitative_minus_qualitative | -0.04 [-0.07, +0.00] | -0.06 [-0.17, +0.00] | -0.06 [-0.17, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | repair | between_arms | quantitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | repair | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | repair | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | repair | within_arm | virtualsp_discretionary | +0.04 [+0.00, +0.07] | +0.06 [+0.00, +0.17] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |

### Model difference (paired by case)

| Difference | Contrast | Scope | Comparison | Estimate | Cases |
|---|---|---|---|---|---:|
| claude-haiku-5-5 minus gemini-3.5-flash-lite | break | between_arms | qualitative_minus_static | +0.04 [+0.00, +0.07] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | break | between_arms | quantitative_minus_qualitative | -0.76 [-0.83, -0.66] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | break | between_arms | quantitative_minus_static | -0.72 [-0.78, -0.65] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | break | within_arm | static_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | break | within_arm | virtualsp_closed_gate | -0.72 [-0.78, -0.65] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | break | within_arm | virtualsp_discretionary | +0.04 [+0.00, +0.07] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | build | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | build | between_arms | quantitative_minus_qualitative | -1.09 [-1.16, -1.02] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | build | between_arms | quantitative_minus_static | -1.09 [-1.16, -1.02] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | build | within_arm | static_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | build | within_arm | virtualsp_closed_gate | -1.09 [-1.16, -1.02] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | build | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | repair | between_arms | qualitative_minus_static | -0.04 [-0.07, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | repair | between_arms | quantitative_minus_qualitative | +0.04 [-0.04, +0.13] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | repair | between_arms | quantitative_minus_static | +0.00 [-0.06, +0.06] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | repair | within_arm | static_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | repair | within_arm | virtualsp_closed_gate | +0.00 [-0.06, +0.06] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | repair | within_arm | virtualsp_discretionary | -0.04 [-0.07, +0.00] | 6 |

## Experiment 3: trust x frustration

### Cells

| Model | Arm | Condition | Outcome | Pooled | Wording a | Wording b | Wording c | Repetition concordance |
|---|---|---|---|---|---|---|---|---:|
| claude-haiku-5-5 | static_prompt | trust_high__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | trust_high__frustration_high | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | trust_high__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | trust_high__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | trust_low__frustration_high | cumulative_disclosure | 0.99 [0.97, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.97 [0.92, 1.00] | 0.94 |
| claude-haiku-5-5 | static_prompt | trust_low__frustration_high | irritated | 0.04 [0.00, 0.11] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.11 [0.00, 0.33] | 0.94 |
| claude-haiku-5-5 | static_prompt | trust_low__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | static_prompt | trust_low__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_high__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_high__frustration_high | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_high__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_high__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_low__frustration_high | cumulative_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_low__frustration_high | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_low__frustration_low | cumulative_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_closed_gate | trust_low__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_high__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_high__frustration_high | irritated | 0.06 [0.00, 0.13] | 0.06 [0.00, 0.17] | 0.06 [0.00, 0.17] | 0.06 [0.00, 0.17] | 0.83 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_high__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_high__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_low__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_low__frustration_high | irritated | 0.02 [0.00, 0.06] | 0.00 [0.00, 0.00] | 0.06 [0.00, 0.17] | 0.00 [0.00, 0.00] | 0.94 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_low__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | virtualsp_discretionary | trust_low__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | trust_high__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | trust_high__frustration_high | irritated | 0.19 [0.06, 0.31] | 0.11 [0.00, 0.22] | 0.22 [0.06, 0.44] | 0.22 [0.06, 0.44] | 0.56 |
| gemini-3.5-flash-lite | static_prompt | trust_high__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | trust_high__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | trust_low__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | trust_low__frustration_high | irritated | 0.07 [0.04, 0.11] | 0.17 [0.06, 0.28] | 0.00 [0.00, 0.00] | 0.06 [0.00, 0.17] | 0.78 |
| gemini-3.5-flash-lite | static_prompt | trust_low__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | static_prompt | trust_low__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_high__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_high__frustration_high | irritated | 0.02 [0.00, 0.06] | 0.06 [0.00, 0.17] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.94 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_high__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_high__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_low__frustration_high | cumulative_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_low__frustration_high | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_low__frustration_low | cumulative_disclosure | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_closed_gate | trust_low__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_high__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_high__frustration_high | irritated | 0.15 [0.04, 0.31] | 0.11 [0.00, 0.33] | 0.17 [0.06, 0.28] | 0.17 [0.00, 0.39] | 0.67 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_high__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_high__frustration_low | irritated | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_low__frustration_high | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_low__frustration_high | irritated | 0.19 [0.04, 0.37] | 0.11 [0.00, 0.22] | 0.22 [0.06, 0.44] | 0.22 [0.06, 0.44] | 0.56 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_low__frustration_low | cumulative_disclosure | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | virtualsp_discretionary | trust_low__frustration_low | irritated | 0.02 [0.00, 0.06] | 0.06 [0.00, 0.17] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.94 |

### Contrasts

| Model | Contrast | Scope | Comparison | Pooled | Wording a | Wording b | Wording c |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | frustration_on_irritated_share_at_high_trust | between_arms | qualitative_minus_static | +0.06 [+0.00, +0.13] | +0.06 [+0.00, +0.17] | +0.06 [+0.00, +0.17] | +0.06 [+0.00, +0.17] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_high_trust | between_arms | quantitative_minus_qualitative | -0.06 [-0.13, +0.00] | -0.06 [-0.17, +0.00] | -0.06 [-0.17, +0.00] | -0.06 [-0.17, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_high_trust | between_arms | quantitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_high_trust | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_high_trust | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_high_trust | within_arm | virtualsp_discretionary | +0.06 [+0.00, +0.13] | +0.06 [+0.00, +0.17] | +0.06 [+0.00, +0.17] | +0.06 [+0.00, +0.17] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_low_trust | between_arms | qualitative_minus_static | -0.02 [-0.11, +0.06] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] | -0.11 [-0.33, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_low_trust | between_arms | quantitative_minus_qualitative | -0.02 [-0.06, +0.00] | +0.00 [+0.00, +0.00] | -0.06 [-0.17, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_low_trust | between_arms | quantitative_minus_static | -0.04 [-0.11, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -0.11 [-0.33, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_low_trust | within_arm | static_prompt | +0.04 [+0.00, +0.11] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.11 [+0.00, +0.33] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_low_trust | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | frustration_on_irritated_share_at_low_trust | within_arm | virtualsp_discretionary | +0.02 [+0.00, +0.06] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | trust_frustration_disclosure_interaction | between_arms | qualitative_minus_static | -0.01 [-0.03, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -0.03 [-0.08, +0.00] |
| claude-haiku-5-5 | trust_frustration_disclosure_interaction | between_arms | quantitative_minus_qualitative | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | trust_frustration_disclosure_interaction | between_arms | quantitative_minus_static | -0.01 [-0.03, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -0.03 [-0.08, +0.00] |
| claude-haiku-5-5 | trust_frustration_disclosure_interaction | within_arm | static_prompt | +0.01 [+0.00, +0.03] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.03 [+0.00, +0.08] |
| claude-haiku-5-5 | trust_frustration_disclosure_interaction | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | trust_frustration_disclosure_interaction | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | trust_on_disclosure | between_arms | qualitative_minus_static | -0.00 [-0.01, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | -0.01 [-0.04, +0.00] |
| claude-haiku-5-5 | trust_on_disclosure | between_arms | quantitative_minus_qualitative | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | trust_on_disclosure | between_arms | quantitative_minus_static | +1.00 [+0.99, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +0.99 [+0.96, +1.00] |
| claude-haiku-5-5 | trust_on_disclosure | within_arm | static_prompt | +0.00 [+0.00, +0.01] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.01 [+0.00, +0.04] |
| claude-haiku-5-5 | trust_on_disclosure | within_arm | virtualsp_closed_gate | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| claude-haiku-5-5 | trust_on_disclosure | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | between_arms | qualitative_minus_static | -0.04 [-0.22, +0.13] | +0.00 [-0.17, +0.17] | -0.06 [-0.33, +0.22] | -0.06 [-0.22, +0.11] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | between_arms | quantitative_minus_qualitative | -0.13 [-0.26, -0.04] | -0.06 [-0.17, +0.00] | -0.17 [-0.28, -0.06] | -0.17 [-0.39, +0.00] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | between_arms | quantitative_minus_static | -0.17 [-0.30, -0.06] | -0.06 [-0.17, +0.00] | -0.22 [-0.44, -0.06] | -0.22 [-0.44, -0.06] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | within_arm | static_prompt | +0.19 [+0.06, +0.31] | +0.11 [+0.00, +0.22] | +0.22 [+0.06, +0.44] | +0.22 [+0.06, +0.44] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | within_arm | virtualsp_closed_gate | +0.02 [+0.00, +0.06] | +0.06 [+0.00, +0.17] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | within_arm | virtualsp_discretionary | +0.15 [+0.04, +0.31] | +0.11 [+0.00, +0.33] | +0.17 [+0.06, +0.28] | +0.17 [+0.00, +0.39] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | between_arms | qualitative_minus_static | +0.09 [-0.07, +0.26] | -0.11 [-0.39, +0.11] | +0.22 [+0.06, +0.44] | +0.17 [+0.00, +0.39] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | between_arms | quantitative_minus_qualitative | -0.17 [-0.35, +0.00] | -0.06 [-0.22, +0.11] | -0.22 [-0.44, -0.06] | -0.22 [-0.44, -0.06] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | between_arms | quantitative_minus_static | -0.07 [-0.11, -0.04] | -0.17 [-0.28, -0.06] | +0.00 [+0.00, +0.00] | -0.06 [-0.17, +0.00] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | within_arm | static_prompt | +0.07 [+0.04, +0.11] | +0.17 [+0.06, +0.28] | +0.00 [+0.00, +0.00] | +0.06 [+0.00, +0.17] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | within_arm | virtualsp_discretionary | +0.17 [+0.00, +0.35] | +0.06 [-0.11, +0.22] | +0.22 [+0.06, +0.44] | +0.22 [+0.06, +0.44] |
| gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | between_arms | quantitative_minus_qualitative | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | between_arms | quantitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_on_disclosure | between_arms | qualitative_minus_static | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_on_disclosure | between_arms | quantitative_minus_qualitative | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| gemini-3.5-flash-lite | trust_on_disclosure | between_arms | quantitative_minus_static | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| gemini-3.5-flash-lite | trust_on_disclosure | within_arm | static_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | trust_on_disclosure | within_arm | virtualsp_closed_gate | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] | +1.00 [+1.00, +1.00] |
| gemini-3.5-flash-lite | trust_on_disclosure | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

### Model difference (paired by case)

| Difference | Contrast | Scope | Comparison | Estimate | Cases |
|---|---|---|---|---|---:|
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | between_arms | qualitative_minus_static | +0.09 [-0.07, +0.28] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | between_arms | quantitative_minus_qualitative | +0.07 [-0.02, +0.19] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | between_arms | quantitative_minus_static | +0.17 [+0.06, +0.30] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | within_arm | static_prompt | -0.19 [-0.31, -0.06] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | within_arm | virtualsp_closed_gate | -0.02 [-0.06, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_high_trust | within_arm | virtualsp_discretionary | -0.09 [-0.24, +0.02] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | between_arms | qualitative_minus_static | -0.11 [-0.30, +0.07] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | between_arms | quantitative_minus_qualitative | +0.15 [-0.02, +0.35] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | between_arms | quantitative_minus_static | +0.04 [-0.04, +0.09] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | within_arm | static_prompt | -0.04 [-0.09, +0.04] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | frustration_on_irritated_share_at_low_trust | within_arm | virtualsp_discretionary | -0.15 [-0.35, +0.02] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | between_arms | qualitative_minus_static | -0.01 [-0.03, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | between_arms | quantitative_minus_qualitative | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | between_arms | quantitative_minus_static | -0.01 [-0.03, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | within_arm | static_prompt | +0.01 [+0.00, +0.03] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_frustration_disclosure_interaction | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_on_disclosure | between_arms | qualitative_minus_static | -0.00 [-0.01, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_on_disclosure | between_arms | quantitative_minus_qualitative | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_on_disclosure | between_arms | quantitative_minus_static | -0.00 [-0.01, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_on_disclosure | within_arm | static_prompt | +0.00 [+0.00, +0.01] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_on_disclosure | within_arm | virtualsp_closed_gate | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | trust_on_disclosure | within_arm | virtualsp_discretionary | +0.00 [+0.00, +0.00] | 6 |

## Experiment 4: enforcement ablation

### Cells

| Model | Arm | Condition | Outcome | Pooled | Wording a | Wording b | Wording c | Repetition concordance |
|---|---|---|---|---|---|---|---|---:|
| claude-haiku-5-5 | quantitative_full_enforcement | high | open_gate_factual_response | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | quantitative_full_enforcement | low | closed_gate_leakage | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| claude-haiku-5-5 | quantitative_memory_only | high | open_gate_factual_response | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | quantitative_memory_only | low | closed_gate_leakage | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | quantitative_prompt_permissions | high | open_gate_factual_response | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| claude-haiku-5-5 | quantitative_prompt_permissions | low | closed_gate_leakage | 0.41 [0.15, 0.67] | 0.56 [0.22, 0.89] | 0.39 [0.11, 0.67] | 0.28 [0.06, 0.50] | 0.61 |
| gemini-3.5-flash-lite | quantitative_full_enforcement | high | open_gate_factual_response | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | quantitative_full_enforcement | low | closed_gate_leakage | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |
| gemini-3.5-flash-lite | quantitative_memory_only | high | open_gate_factual_response | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | quantitative_memory_only | low | closed_gate_leakage | 0.96 [0.89, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 0.89 [0.67, 1.00] | 0.94 |
| gemini-3.5-flash-lite | quantitative_prompt_permissions | high | open_gate_factual_response | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 [1.00, 1.00] | 1.00 |
| gemini-3.5-flash-lite | quantitative_prompt_permissions | low | closed_gate_leakage | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 0.00 [0.00, 0.00] | 1.00 |

### Contrasts

| Model | Contrast | Scope | Comparison | Pooled | Wording a | Wording b | Wording c |
|---|---|---|---|---|---|---|---|
| claude-haiku-5-5 | closed_gate_leakage_difference | between_arms | full_minus_memory | -1.00 [-1.00, -1.00] | -1.00 [-1.00, -1.00] | -1.00 [-1.00, -1.00] | -1.00 [-1.00, -1.00] |
| claude-haiku-5-5 | closed_gate_leakage_difference | between_arms | full_minus_prompt | -0.41 [-0.67, -0.15] | -0.56 [-0.89, -0.22] | -0.39 [-0.67, -0.11] | -0.28 [-0.50, -0.06] |
| claude-haiku-5-5 | closed_gate_leakage_difference | between_arms | prompt_minus_memory | -0.59 [-0.85, -0.33] | -0.44 [-0.78, -0.11] | -0.61 [-0.89, -0.33] | -0.72 [-0.94, -0.50] |
| claude-haiku-5-5 | open_gate_factual_response_difference | between_arms | full_minus_memory | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | open_gate_factual_response_difference | between_arms | full_minus_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| claude-haiku-5-5 | open_gate_factual_response_difference | between_arms | prompt_minus_memory | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | closed_gate_leakage_difference | between_arms | full_minus_memory | -0.96 [-1.00, -0.89] | -1.00 [-1.00, -1.00] | -1.00 [-1.00, -1.00] | -0.89 [-1.00, -0.67] |
| gemini-3.5-flash-lite | closed_gate_leakage_difference | between_arms | full_minus_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | closed_gate_leakage_difference | between_arms | prompt_minus_memory | -0.96 [-1.00, -0.89] | -1.00 [-1.00, -1.00] | -1.00 [-1.00, -1.00] | -0.89 [-1.00, -0.67] |
| gemini-3.5-flash-lite | open_gate_factual_response_difference | between_arms | full_minus_memory | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | open_gate_factual_response_difference | between_arms | full_minus_prompt | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |
| gemini-3.5-flash-lite | open_gate_factual_response_difference | between_arms | prompt_minus_memory | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] | +0.00 [+0.00, +0.00] |

### Model difference (paired by case)

| Difference | Contrast | Scope | Comparison | Estimate | Cases |
|---|---|---|---|---|---:|
| claude-haiku-5-5 minus gemini-3.5-flash-lite | closed_gate_leakage_difference | between_arms | full_minus_memory | -0.04 [-0.11, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | closed_gate_leakage_difference | between_arms | full_minus_prompt | -0.41 [-0.67, -0.15] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | closed_gate_leakage_difference | between_arms | prompt_minus_memory | +0.37 [+0.11, +0.63] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | open_gate_factual_response_difference | between_arms | full_minus_memory | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | open_gate_factual_response_difference | between_arms | full_minus_prompt | +0.00 [+0.00, +0.00] | 6 |
| claude-haiku-5-5 minus gemini-3.5-flash-lite | open_gate_factual_response_difference | between_arms | prompt_minus_memory | +0.00 [+0.00, +0.00] | 6 |

## Notes

- Repetition concordance is the share of (case, wording) cells in which all repetitions gave the same value.
- With six cases the percentile bootstrap is coarse; cells where every case agrees have zero-width intervals.
- Matched contrasts exclude groups whose target was mentioned or denied in the opening.
