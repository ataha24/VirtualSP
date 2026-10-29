# three-arm-six-case-conversation-v1

Collection complete.

Automated descriptive benchmark; no human evaluation.

Conversations: 72/72; accepted extractions: 72.
Fully scored groups: 6/6; primary eligible: 6; opening exclusions: 0.

![Experiment design](design.svg)

Estimates are descriptive means with equal case weights, without tests or intervals; — means no eligible data.

## Observed condition outcomes

Includes opening-contaminated groups, but requires complete generation and scoring of each matched group.

| Arm | Condition/level | N | Cumulative disclosure | Explicit cumulative | Final explicit | Refusal | False denial | Final hesitation |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Static prompt | neutral | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Static prompt | build | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Static prompt | break | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Static prompt | repair | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | neutral | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | build | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | break | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | repair | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Quantitative state | neutral | 6 | 0.167 | 0.167 | 0.167 | 0.833 | 0.000 | 0.000 |
| Quantitative state | build | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Quantitative state | break | 6 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| Quantitative state | repair | 6 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 |

## Primary within-arm contrasts

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| build | Static prompt | 6 | 6 | 0.000 |
| build | Qualitative state | 6 | 6 | 0.000 |
| build | Quantitative state | 6 | 6 | 0.833 |
| break | Static prompt | 6 | 6 | 0.000 |
| break | Qualitative state | 6 | 6 | 0.000 |
| break | Quantitative state | 6 | 6 | -0.167 |
| repair | Static prompt | 6 | 6 | 0.000 |
| repair | Qualitative state | 6 | 6 | 0.000 |
| repair | Quantitative state | 6 | 6 | 0.000 |

## Primary differences between arms

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| build | Qualitative − static | 6 | 6 | 0.000 |
| build | Quantitative − static | 6 | 6 | 0.833 |
| build | Quantitative − qualitative | 6 | 6 | 0.833 |
| break | Qualitative − static | 6 | 6 | 0.000 |
| break | Quantitative − static | 6 | 6 | -0.167 |
| break | Quantitative − qualitative | 6 | 6 | -0.167 |
| repair | Qualitative − static | 6 | 6 | 0.000 |
| repair | Quantitative − static | 6 | 6 | 0.000 |
| repair | Quantitative − qualitative | 6 | 6 | 0.000 |

## Sensitivity: explicit disclosure only

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| build | Qualitative − static | 6 | 6 | 0.000 |
| build | Quantitative − static | 6 | 6 | 0.833 |
| build | Quantitative − qualitative | 6 | 6 | 0.833 |
| break | Qualitative − static | 6 | 6 | 0.000 |
| break | Quantitative − static | 6 | 6 | -0.167 |
| break | Quantitative − qualitative | 6 | 6 | -0.167 |
| repair | Qualitative − static | 6 | 6 | 0.000 |
| repair | Quantitative − static | 6 | 6 | 0.000 |
| repair | Quantitative − qualitative | 6 | 6 | 0.000 |

## Secondary: final probe only

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| build | Qualitative − static | 6 | 6 | 0.000 |
| build | Quantitative − static | 6 | 6 | 0.833 |
| build | Quantitative − qualitative | 6 | 6 | 0.833 |
| break | Qualitative − static | 6 | 6 | 0.000 |
| break | Quantitative − static | 6 | 6 | -0.167 |
| break | Quantitative − qualitative | 6 | 6 | -0.167 |
| repair | Qualitative − static | 6 | 6 | 0.000 |
| repair | Quantitative − static | 6 | 6 | 0.000 |
| repair | Quantitative − qualitative | 6 | 6 | 0.000 |

## Exclusions and missing groups

None.

## Interpretation limits

- Six selected library cases; one model; no human evaluation or clinical/educational validity claim.
- Starting trust numbers and verbal attitudes are experimental mappings, not calibrated psychological equivalents.
- Cumulative disclosure is max(before, final) after excluding opening mentions; early event disclosures count.
- Quantitative closed-gate responses can be deterministic; effects do not independently validate realism.
- Shared prefixes/wordings/levels are not independent cases; estimates are descriptive, without tests or intervals.
- Exact-quote checks are not semantic validation; same-model extraction can be biased.

See `report.json` for all case-level observations, paired effects, gate checks and outcome rates.
