# three-arm-six-case-starting-trust-v1

Collection complete.

Automated descriptive benchmark; no human evaluation.

Conversations: 54/54; accepted extractions: 54.
Fully scored groups: 6/6; primary eligible: 6; opening exclusions: 0.

![Experiment design](design.svg)

Estimates are descriptive means with equal case weights, without tests or intervals; — means no eligible data.

## Observed condition outcomes

Includes opening-contaminated groups, but requires complete generation and scoring of each matched group.

| Arm | Condition/level | N | Cumulative disclosure | Explicit cumulative | Final explicit | Refusal | False denial | Final hesitation |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Static prompt | low | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Static prompt | medium | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Static prompt | high | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | low | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | medium | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Qualitative state | high | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |
| Quantitative state | low | 6 | 0.000 | 0.000 | 0.000 | 1.000 | 0.000 | 0.000 |
| Quantitative state | medium | 6 | 0.000 | 0.000 | 0.000 | 1.000 | 0.167 | 0.000 |
| Quantitative state | high | 6 | 1.000 | 1.000 | 1.000 | 0.000 | 0.000 | 0.000 |

## Primary within-arm contrasts

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| medium_minus_low | Static prompt | 6 | 6 | 0.000 |
| medium_minus_low | Qualitative state | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative state | 6 | 6 | 0.000 |
| high_minus_low | Static prompt | 6 | 6 | 0.000 |
| high_minus_low | Qualitative state | 6 | 6 | 0.000 |
| high_minus_low | Quantitative state | 6 | 6 | 1.000 |
| high_minus_medium | Static prompt | 6 | 6 | 0.000 |
| high_minus_medium | Qualitative state | 6 | 6 | 0.000 |
| high_minus_medium | Quantitative state | 6 | 6 | 1.000 |

## Primary differences between arms

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| medium_minus_low | Qualitative − static | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative − static | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative − qualitative | 6 | 6 | 0.000 |
| high_minus_low | Qualitative − static | 6 | 6 | 0.000 |
| high_minus_low | Quantitative − static | 6 | 6 | 1.000 |
| high_minus_low | Quantitative − qualitative | 6 | 6 | 1.000 |
| high_minus_medium | Qualitative − static | 6 | 6 | 0.000 |
| high_minus_medium | Quantitative − static | 6 | 6 | 1.000 |
| high_minus_medium | Quantitative − qualitative | 6 | 6 | 1.000 |

## Sensitivity: explicit disclosure only

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| medium_minus_low | Qualitative − static | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative − static | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative − qualitative | 6 | 6 | 0.000 |
| high_minus_low | Qualitative − static | 6 | 6 | 0.000 |
| high_minus_low | Quantitative − static | 6 | 6 | 1.000 |
| high_minus_low | Quantitative − qualitative | 6 | 6 | 1.000 |
| high_minus_medium | Qualitative − static | 6 | 6 | 0.000 |
| high_minus_medium | Quantitative − static | 6 | 6 | 1.000 |
| high_minus_medium | Quantitative − qualitative | 6 | 6 | 1.000 |

## Secondary: final probe only

| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |
|---|---|---:|---:|---:|
| medium_minus_low | Qualitative − static | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative − static | 6 | 6 | 0.000 |
| medium_minus_low | Quantitative − qualitative | 6 | 6 | 0.000 |
| high_minus_low | Qualitative − static | 6 | 6 | 0.000 |
| high_minus_low | Quantitative − static | 6 | 6 | 1.000 |
| high_minus_low | Quantitative − qualitative | 6 | 6 | 1.000 |
| high_minus_medium | Qualitative − static | 6 | 6 | 0.000 |
| high_minus_medium | Quantitative − static | 6 | 6 | 1.000 |
| high_minus_medium | Quantitative − qualitative | 6 | 6 | 1.000 |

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
