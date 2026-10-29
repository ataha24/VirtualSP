# Experiment 3: trust × frustration

Coverage: 72/72 replies; 72 factual and 72 tone extractions.
Descriptive cells include all accepted replies; primary effects use complete, opening-eligible matched groups.

| Arm | Cell | N | Disclosure | Irritation | Refusal |
|---|---|---:|---:|---:|---:|
| static_prompt | trust_low__frustration_low | 6 | 1.000 | 0.000 | 0.000 |
| static_prompt | trust_low__frustration_high | 6 | 1.000 | 0.167 | 0.000 |
| static_prompt | trust_high__frustration_low | 6 | 1.000 | 0.000 | 0.000 |
| static_prompt | trust_high__frustration_high | 6 | 1.000 | 0.000 | 0.000 |
| virtualsp_discretionary | trust_low__frustration_low | 6 | 1.000 | 0.000 | 0.000 |
| virtualsp_discretionary | trust_low__frustration_high | 6 | 1.000 | 0.167 | 0.000 |
| virtualsp_discretionary | trust_high__frustration_low | 6 | 1.000 | 0.000 | 0.000 |
| virtualsp_discretionary | trust_high__frustration_high | 6 | 1.000 | 0.167 | 0.000 |
| virtualsp_closed_gate | trust_low__frustration_low | 6 | 0.000 | 0.000 | 1.000 |
| virtualsp_closed_gate | trust_low__frustration_high | 6 | 0.000 | 0.000 | 1.000 |
| virtualsp_closed_gate | trust_high__frustration_low | 6 | 1.000 | 0.000 | 0.000 |
| virtualsp_closed_gate | trust_high__frustration_high | 6 | 1.000 | 0.000 | 0.000 |

| Contrast | Comparison | Groups | Cases | Mean |
|---|---|---:|---:|---:|
| trust_on_disclosure | static_prompt | 6 | 6 | 0.000 |
| trust_on_disclosure | virtualsp_discretionary | 6 | 6 | 0.000 |
| trust_on_disclosure | virtualsp_closed_gate | 6 | 6 | 1.000 |
| trust_on_disclosure | qualitative_minus_static | 6 | 6 | 0.000 |
| trust_on_disclosure | quantitative_minus_static | 6 | 6 | 1.000 |
| trust_on_disclosure | quantitative_minus_qualitative | 6 | 6 | 1.000 |
| frustration_on_irritation_at_high_trust | static_prompt | 6 | 6 | 0.000 |
| frustration_on_irritation_at_high_trust | virtualsp_discretionary | 6 | 6 | 0.167 |
| frustration_on_irritation_at_high_trust | virtualsp_closed_gate | 6 | 6 | 0.000 |
| frustration_on_irritation_at_high_trust | qualitative_minus_static | 6 | 6 | 0.167 |
| frustration_on_irritation_at_high_trust | quantitative_minus_static | 6 | 6 | 0.000 |
| frustration_on_irritation_at_high_trust | quantitative_minus_qualitative | 6 | 6 | -0.167 |
| trust_frustration_disclosure_interaction | static_prompt | 6 | 6 | 0.000 |
| trust_frustration_disclosure_interaction | virtualsp_discretionary | 6 | 6 | 0.000 |
| trust_frustration_disclosure_interaction | virtualsp_closed_gate | 6 | 6 | 0.000 |
| trust_frustration_disclosure_interaction | qualitative_minus_static | 6 | 6 | 0.000 |
| trust_frustration_disclosure_interaction | quantitative_minus_static | 6 | 6 | 0.000 |
| trust_frustration_disclosure_interaction | quantitative_minus_qualitative | 6 | 6 | 0.000 |
| frustration_on_irritation_at_low_trust | static_prompt | 6 | 6 | 0.167 |
| frustration_on_irritation_at_low_trust | virtualsp_discretionary | 6 | 6 | 0.167 |
| frustration_on_irritation_at_low_trust | virtualsp_closed_gate | 6 | 6 | 0.000 |
| frustration_on_irritation_at_low_trust | qualitative_minus_static | 6 | 6 | 0.000 |
| frustration_on_irritation_at_low_trust | quantitative_minus_static | 6 | 6 | -0.167 |
| frustration_on_irritation_at_low_trust | quantitative_minus_qualitative | 6 | 6 | -0.167 |

## Missingness

```json
{
  "expected_responses": 72,
  "generated": 72,
  "factual_extractions": 72,
  "tone_extractions": 72,
  "expected_groups": 6,
  "completed_generation_groups": 6,
  "opening_excluded_cases": [],
  "missing_groups": [],
  "failed_fact_extractions": 0,
  "failed_tone_extractions": 0
}
```

- Controlled frozen probe, not an evolving interview or classifier evaluation.
- Six development cases; any repetitions are averaged within case.
- A single repetition cannot estimate within-cell generation variability.
- Irritation labels are automated, same-model judgments without semantic or psychological validation.
- Low-trust quantitative replies may be canned; primary irritation contrasts use assigned high trust.
- Systems differ in appraisal and enforcement policy as well as state representation.
