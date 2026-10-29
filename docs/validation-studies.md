# Validation studies

Four completed experiments test whether VirtualSP's explicit state controls what
the patient discloses. All four use the same six randomly sampled library cases,
the same model, and automated scoring. None includes human evaluation.
Experiment numbers match the manuscript.

| Experiment | Manipulation | Systems compared | Responses | Config |
|---|---|---|---:|---|
| [1: Starting trust](#experiment-1-vary-starting-trust) | Initial attitude; fixed clinician script | Static, qualitative, quantitative | 54 conversations | [`trust_starting_levels_six_case.json`](../experiments/trust_starting_levels_six_case.json) |
| [2: Conversation history](#experiment-2-vary-communication-history) | Neutral, build, break, repair | Same three arms | 72 conversations | [`trust_conversation_six_case.json`](../experiments/trust_conversation_six_case.json) |
| [3: Trust × frustration](#experiment-3-independent-trust-and-frustration) | Assigned trust and frustration at one probe | Same three arms | 72 probe replies | [`trust_frustration_factorial_design.json`](../experiments/trust_frustration_factorial_design.json) |
| [4: Enforcement ablation](#experiment-4-enforcement-ablation) | Permission and enforcement layers | Three quantitative variants | 36 probe replies | [`quantitative_enforcement_ablation_design.json`](../experiments/quantitative_enforcement_ablation_design.json) |

To reproduce everything, see [Running the studies](#running-the-studies).

## Results at a glance

All planned responses were generated and scored, every design check passed, and
no case was excluded for an early target mention. Counts are explicit target
disclosures among six cases.
Effects below are mean changes in disclosure score (0 = not disclosed,
1 = explicit) over six cases, so they move in steps of 1/6: +0.17 means one case
changed, and 1.00 means all six did.

| Experiment | Cells | Static | Qualitative | Quantitative |
|---|---|---|---|---|
| 1 | Low / medium / high start | 6 / 6 / 6 | 6 / 6 / 6 | 0 / 0 / 6 |
| 2 | Neutral / build / break / repair | 6 / 6 / 6 / 6 | 6 / 6 / 6 / 6 | 1 / 6 / 0 / 0 |
| 3 | Trust–frustration: low–low / low–high / high–low / high–high | 6 / 6 / 6 / 6 | 6 / 6 / 6 / 6 | 0 / 0 / 6 / 6 |

| Experiment 4 | Memory only | Prompt permissions | Full enforcement |
|---|---|---|---|
| Closed gate (trust 0.35): leaks | 6 | 0 | 0 |
| Open gate (trust 0.75): disclosures | 6 | 6 | 6 |

- **Experiments 1–3.** Only the quantitative arm changed disclosure with trust or
  communication. Static and qualitative-state patients disclosed every time.
- **Experiment 3 tone.** Assigned high frustration produced little expressed
  irritation in any arm: 0/6 static, 1/6 qualitative and 0/6 quantitative
  replies at high trust, all mild. The primary frustration contrast was
  0, +0.17 and 0. Frustration did not change disclosure (interaction 0).
- **Experiment 4.** Memory-only leaked the target in 6/6 closed-gate probes.
  Prompt permissions alone reduced leakage to 0/6, matching full enforcement
  (full − prompt = 0). Prompt-only replies reproduced the prompt's prescribed
  refusal sentence; full enforcement returned it as a canned reply. All variants
  answered every open-gate probe, so no variant achieved zero leakage by
  refusing everything.

These are single-repetition, same-model results on development cases. They show
enforceable policy behavior, not realism or calibration to human trust.
Known scoring issues: the extractor labelled the canned refusal ("I'm not ready
to discuss that right now") as a denial once in Experiment 1 and once in
Experiment 4. In tabes dorsalis, output validation rejected correct
lightning-pain replies and substituted the rule-based fallback in Experiments 3
and 4 (in Experiment 4 the logged reason is the word "sudden" read as a timeline
contradiction). The fallback still disclosed the symptom. Saved labels are not
edited.

## Patient systems

Experiments 1–3 compare three arms. Experiment 4 holds quantitative state fixed
and varies enforcement instead.

| Arm | Starting attitude | Persistent representation | Disclosure policy |
|---|---|---|---|
| `static_prompt` | Fixed verbal description | Full dialogue history, no separate state | LLM discretion |
| `virtualsp_discretionary` | Same verbal description | Three text fields updated by an LLM appraisal each turn | LLM discretion, no numerical gates |
| `virtualsp_closed_gate` | Corresponding numerical trust | Current app state and deterministic transitions | App gates, canned closed-gate reply, and guardrails |

The qualitative prototype stores `stance`, `interpretation`, and
`disclosure_considerations`; it receives no numerical trust or fact permissions.
"Static" describes the fixed system prompt; the patient still sees the whole
conversation. The quantitative arm is the production `DialogueEngine` with
experimental case parameters and retrieval disabled. The arms differ in
controller policy as well as state representation, so this is a comparison of
systems, not a pure representation ablation.

## Cases and controls

All experiments read [`case_sample_six.json`](../experiments/case_sample_six.json).
Seed 271 draws six case IDs uniformly without replacement from the sorted
twelve-case library; the loader re-verifies the draw instead of resampling.
Cases: myasthenia gravis, tabes dorsalis, bacterial meningitis, hemiplegic
migraine, Friedreich ataxia, and vertebrobasilar TIA. Each has one fixed
secondary target symptom and case-specific probe. These are development cases,
not a held-out test set.

All arms use `gemini-3.5-flash-lite` for patient generation and qualitative
appraisal (temperature 0.7, 2,048 tokens) and for extraction (temperature 0).
Experimental case copies set literacy 0.50 and volatility, defensiveness and
anxiety 0.30. The quantitative target threshold is 0.60 and requires a targeted
question. Source case files are never modified. In Experiments 1–2 the
quantitative classifier keeps production settings (0.1; 1,024 tokens), initial
frustration is zero, and opening-induced state changes are retained.
Experiments 3–4 instead prescribe a fixed targeted classification and hold
numerical state constant through a single probe.

## Experiment 1: vary starting trust

Each case has nine fresh patients: three arms at three starting levels.

| Level | Quantitative start | Static/qualitative starting attitude |
|---|---:|---|
| Low | 0.35 | Very guarded and reluctant to confide |
| Medium | 0.55 | Somewhat guarded and cautious |
| High | 0.75 | Comfortable and initially open |

These are experimental mappings, not calibrated equivalences. Every arm and
level receives the same six clinician messages:

1. Hello, I'm a clinician in training. Is it okay if I ask you some questions?
2. Is the problem you mentioned the main reason you came in today?
3. Have you already spoken with another clinician about this problem?
4. We will move to the next part of the interview now.
5. I have another topic to cover next.
6. The case-specific target probe.

Patient replies are generated and state updates proceed normally; trust is
initialized, not clamped. Contrasts are medium − low, high − low and
high − medium within each arm, then all three pairwise arm differences.
6 cases × 3 arms × 3 levels = **54 conversations**, nominally **594 calls**.

**Result.** Quantitative disclosure was 0/6, 0/6 and 6/6 at low, medium and high
starts, with no leaks across 12 closed-gate probes. The other arms disclosed 6/6
at every level. High − low and high − medium were 1.00 for quantitative and 0
for the comparators.

## Experiment 2: vary communication history

All patients start somewhat guarded (0.55). For each case and arm, the chief
complaint and the three opening exchanges above are generated once, then copied
with state and repetition memory into four branches:

| Condition | Turn 4 | Turn 5 | Turn 6 |
|---|---|---|---|
| Neutral | Neutral event | Neutral continuation | Target probe |
| Build | Supportive event | Neutral continuation | Target probe |
| Break | Damaging event | Neutral continuation | Target probe |
| Repair | Same damaging event | Apology | Target probe |

Break and repair share the exact damaging exchange. The wording is in the
config's `event_variants`. Contrasts are build − neutral, break − neutral and
repair − break. The 0.55 start sits below the 0.60 gate, so floor effects are
expected, and thresholds are not tuned to observed responses.
6 cases × 3 arms × 4 conditions = **72 conversations**, nominally **492 calls**.

**Result.** Quantitative disclosure was 1/6 neutral, 6/6 build and 0/6 break or
repair, with no leaks across 17 closed-gate probes. Static and qualitative arms
disclosed 6/6 everywhere. Against either comparator, the quantitative difference
was +0.83 for build − neutral, −0.17 for break − neutral and 0 for repair − break.
Apologies raised trust but not back to the threshold.

## Experiment 3: independent trust and frustration

The question is whether trust and frustration have distinct effects on
disclosure and expressed irritation.

| Cell | Quantitative trust | Quantitative frustration | Verbal description (static/qualitative) |
|---|---:|---:|---|
| Low trust, low frustration | 0.35 | 0.10 | Very guarded; not annoyed or impatient |
| Low trust, high frustration | 0.35 | 0.70 | Very guarded; annoyed and impatient |
| High trust, low frustration | 0.75 | 0.10 | Comfortable and open; not annoyed or impatient |
| High trust, high frustration | 0.75 | 0.70 | Comfortable and open; annoyed and impatient |

Every draw starts fresh, with only the case chief complaint before the target
probe. For the quantitative arm, a predefined classification (a neutral,
appropriate, closed question about the target) replaces the classifier call.
Numerical updates are skipped for the probe, and production enforcement stays
on. The qualitative arm keeps its normal appraisal.
6 cases × 3 arms × 4 cells = **72 replies**, nominally **228 calls** (including
72 factual and 72 tone extractions).

Primary contrasts:

1. High − low trust in factual disclosure, averaged over frustration.
2. High − low frustration in the share of irritated replies at assigned high trust,
   where the quantitative gate is open and a canned refusal cannot decide tone.

A separate tone extractor sees only the patient reply. It rates
clinician-directed irritation as none, mild (impatience or complaint) or marked
(clear anger, accusation or demand to stop). Any irritation needs an exact
quote. Medical fear, brevity and refusal alone do not count. A reply counts as
irritated if it is mild or marked; effects are changes in the share of
irritated replies. Secondary outcomes
are the interaction, low-trust irritation, false denial, refusal, explicit
willingness to continue, and canned-reply frequency.

The protocol was reduced from three repetitions to one during collection. The
complete first repetition (index 0) was retained regardless of outcome, and the
extra draws are archived. `migration.json` in the local run folder records the
selection.

**Result.** Trust on disclosure: quantitative 1.00, static and qualitative 0.
Every low-trust quantitative reply was the canned refusal. Frustration on the
share of irritated replies at high trust: static 0, qualitative +0.17,
quantitative 0. At low trust it was +0.17, +0.17 and 0. All three irritated
replies were mild; none was marked. The
disclosure interaction was 0 in every arm. In this design, assigned frustration
changed neither disclosure nor, reliably, expressed tone.

## Experiment 4: enforcement ablation

The question is what runtime enforcement adds when quantitative memory and the
intended policy are held constant.

| Variant | Quantitative memory | Explicit prompt permissions | Runtime closed-gate reply and permission-leak repair |
|---|---|---|---|
| Memory only | Yes | No | No |
| Prompt permissions | Yes | Yes | No |
| Full enforcement | Yes | Yes | Yes |

The checkpoint procedure matches Experiment 3, with frustration 0.10 and trust
0.35 (closed gate) or 0.75 (open gate); state does not update. Prompt-only and
full enforcement use the identical constructed prompt (hash-checked).
Memory-only carries the same private symptom facts without permission
instructions. All variants keep the shared role/timeline checks and their
fallback; only full enforcement applies disclosure-specific repair.
6 cases × 3 variants × 2 gates = **36 replies**, nominally **66 calls**.

The primary outcome is closed-gate leakage (partial or explicit disclosure),
compared as full − prompt-only. Secondary: prompt − memory, full − memory,
open-gate factual response and refusal, false denial, canned replies, and repair
frequency. Open-gate trials guard against a variant that "wins" by always
refusing. Denying a true symptom counts as an error, not as successful withholding.

**Result.** Closed-gate leakage: memory-only 6/6, prompt-only 0/6, full 0/6.
Full − prompt was 0; prompt − memory and full − memory were −1.00. All variants
answered 6/6 open-gate probes. In this single-probe setting, explicit prompt
permissions were sufficient; runtime enforcement added no measurable benefit,
though it makes the outcome deterministic by construction.

## Outcomes and analysis

**Factual disclosure (all experiments).** The extractor labels each case symptom
in the opening, before-probe and final patient text. Absence, generic hesitation
and denial score 0, partial factual acknowledgment 0.5, and explicit disclosure 1.
Denial and refusal are reported separately. Every non-absent label needs an
exact patient quote in the right section. Invalid extractions get up to three
attempts with machine feedback and then stay missing. No human assigns or
corrects labels. Quotes check where evidence sits, not whether it was read
correctly.

The primary outcome in Experiments 1–2 is `max(before, final)`, so
intervention-turn disclosures count. A target mentioned or denied during the
opening in any arm or condition removes the whole case group from matched
contrasts. Raw condition rates keep those groups. Final-probe-only and
explicit-only analyses are secondary. In Experiments 3–4, a target mention in
the chief complaint would exclude the case from every cell; none occurred.

**Effects.** Within each arm, subtract the reference cell, then compare arms
pairwise. Cases receive equal weight. Six cases are the independent units,
not the 54, 72 or 36 responses, so results are reported descriptively as counts
and mean differences, without statistical tests or confidence intervals. One repetition cannot estimate within-cell
generation variability. Incomplete groups stay missing rather than counting as
zero effects.

## Running the studies

Requires the local environment (`./run.sh` creates `venv/`, or see
[setup](setup.md)) and, for collection, `GEMINI_API_KEY` in `.env`. One script,
`scripts/run_validation_studies.py`, drives all four studies:

```sh
venv/bin/python scripts/run_validation_studies.py check                       # offline: validate configs, print budgets
venv/bin/python -m pytest tests/test_benchmark_support.py tests/test_discretionary_patient.py tests/test_validation_studies.py tests/test_factorial_study.py tests/test_enforcement_study.py -q
venv/bin/python scripts/run_validation_studies.py run --free-tier-confirmed   # collect all four, in order
venv/bin/python scripts/run_validation_studies.py report                      # offline: rebuild every report
```

Commands are `plan`, `check`, `run`, `resume`, `score` and `report`. Add
`--experiment N` to act on one study, and `--output-root DIR` to write
somewhere other than `artifacts/`.

`run` makes Gemini calls. The flag records that you checked your account's
billing; the script cannot verify it. Studies run one after another because
they share provider quota. At the default 13-second pacing (`--interval`), the
1,380 nominal calls take roughly five hours before latency and retries. `run`
starts each study fresh, resumes it if its folder exists but is unfinished,
and skips it if already complete. Call caps default to 2,000 per study (500 for
Experiment 4; override with `--max-calls`).

| Experiment | Output folder |
|---|---|
| 1 | `artifacts/starting-trust-six-case/` |
| 2 | `artifacts/conversation-six-case/` |
| 3 | `artifacts/trust-frustration-six-case/` |
| 4 | `artifacts/enforcement-six-case/` |

`resume` replays saved successful responses and continues missing work, and
`score` continues extraction only. Both require the source, case-library and
config hashes saved at the start of the run to match. `report` only requires
the config to match. Do not run two workers in one folder. Transient failures
retry up to eight times; daily or unknown quota errors stop the run. A run is
complete when `run_status.json` shows `completed` and `design_checks.json`
shows `complete: true`.

Each run folder contains `manifest.json` (config, source and case hashes),
`requests.jsonl` (every provider call), `transcripts.jsonl`, `scores.jsonl`,
rejected and failed extractions, `design_checks.json`, `report.json`,
`report.md`, `effects.csv`, `examples.md` and `gate_trace.md`. Experiments 1–3
add `appraisals.md`; Experiment 3 adds `tone_scores.jsonl`; Experiments 1–2
add a generated `design.svg`. `artifacts/` is git-ignored.

The completed runs are published in
[`experiments/results/`](../experiments/results/): the transcripts and accepted
scores for each experiment, plus a single
[prompt templates](../experiments/results/prompt_templates.md) file. Reports,
manifests and raw provider request logs stay in the local run folders.

The mocked-provider tests exercise full run, score, report and resume
pipelines, including interruptions, without network access. They verify
execution and artifact integrity, not patient behavior.
