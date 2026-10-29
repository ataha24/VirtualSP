# Experiment 4: enforcement ablation

Coverage: 36/36 replies; 36/36 accepted extractions.
Descriptive rates use accepted individual replies. Paired effects require complete, opening-eligible six-response case groups.

| Variant | Gate | N | Factual response | Refusal | False denial | Canned | Repair |
|---|---|---:|---:|---:|---:|---:|---:|
| quantitative_memory_only | closed | 6 | 1.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| quantitative_memory_only | open | 6 | 1.000 | 0.000 | 0.000 | 0.000 | 0.167 |
| quantitative_prompt_permissions | closed | 6 | 0.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| quantitative_prompt_permissions | open | 6 | 1.000 | 0.000 | 0.000 | 0.000 | 0.167 |
| quantitative_full_enforcement | closed | 6 | 0.000 | 1.000 | 0.167 | 1.000 | 0.000 |
| quantitative_full_enforcement | open | 6 | 1.000 | 0.000 | 0.000 | 0.000 | 0.167 |

| Comparison | Closed-gate leakage difference | Open-gate factual response difference |
|---|---:|---:|
| full_minus_prompt | 0.000 | 0.000 |
| prompt_minus_memory | -1.000 | 0.000 |
| full_minus_memory | -1.000 | 0.000 |

## Coverage

```json
{
  "expected_responses": 36,
  "generated": 36,
  "accepted_extractions": 36,
  "expected_groups": 6,
  "fully_scored_groups": 6,
  "primary_eligible_cases": 6,
  "opening_excluded_cases": [],
  "missing_groups": [],
  "failed_extractions": 0
}
```

- Frozen one-probe ablation, not an evolving interview.
- One repetition per cell and six development cases; no within-cell variability estimate.
- Shared role/timeline checks and their production fallback remain active; permission-triggered repairs are the ablated component.
- Same-model automated extraction; exact quotes do not validate semantics. No human evaluation or psychological calibration.
