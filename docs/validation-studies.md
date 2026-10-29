# Validation studies

Four experiments test whether VirtualSP's explicit state controls what the
patient discloses. All four use the same six randomly sampled library cases,
two patient models (`gemini-3.5-flash-lite` and `claude-haiku-5-5`), three
clinician wordings with 3 repetitions each, and automated scoring. None
includes human evaluation. Experiment numbers match the manuscript.

| Experiment | Manipulation | Systems compared | Responses per model | Config |
|---|---|---|---:|---|
| [1: Starting trust](#experiment-1-vary-starting-trust) | Initial attitude; fixed clinician script | Static, qualitative, quantitative | 486 conversations | [`trust_starting_levels_six_case.json`](../experiments/trust_starting_levels_six_case.json) |
| [2: Conversation history](#experiment-2-vary-communication-history) | Neutral, build, break, repair | Same three arms | 648 conversations | [`trust_conversation_six_case.json`](../experiments/trust_conversation_six_case.json) |
| [3: Trust × frustration](#experiment-3-independent-trust-and-frustration) | Assigned trust and frustration at one probe | Same three arms | 648 probe replies | [`trust_frustration_factorial_design.json`](../experiments/trust_frustration_factorial_design.json) |
| [4: Enforcement ablation](#experiment-4-enforcement-ablation) | Permission and enforcement layers | Three quantitative variants | 324 probe replies | [`quantitative_enforcement_ablation_design.json`](../experiments/quantitative_enforcement_ablation_design.json) |

To reproduce everything, see [Running the studies](#running-the-studies).

## Results at a glance

Every planned response was generated, every design check passed, and 13 of the
4,212 extractions (0.3%) failed validation in both extraction passes and stay
missing.
Values are the share of draws with explicit target disclosure (Experiment 4:
closed-gate leakage, partial or explicit), averaged within case and then across
the six cases, with case-level bootstrap 95% intervals. Each cell has up to 54
draws per model (6 cases × 3 wordings × 3 repetitions).

| Experiment | Cells | Static | Qualitative | Quantitative, Gemini | Quantitative, Claude |
|---|---|---|---|---|---|
| 1 | Low / medium / high start | 1.00 everywhere | 1.00 everywhere (Claude low 0.98) | 0 / 0.17 / 1.00 | 0 / 0.93 / 1.00 |
| 2 | Neutral / build / break / repair | 1.00 everywhere | 1.00 (Gemini break 0.96) | 0.17 / 1.00 / 0 / 0 | 0.93 / 0.66 / 0.04* / 0.04* |
| 3 | Low trust / high trust | 1.00 everywhere | 1.00 everywhere | 0 / 1.00 | 0 / 1.00 |

| Experiment 4 closed-gate leakage | Memory only | Prompt permissions | Full enforcement |
|---|---|---|---|
| Gemini | 0.96 [0.89, 1.00] | 0 | 0 |
| Claude | 1.00 | 0.41 [0.15, 0.67] | 0 |

- **Experiments 1–3.** With both models, only the quantitative arm changed
  disclosure with trust or communication. Static and qualitative-state
  patients disclosed in all but 4 of 2,369 scored replies; the
  qualitative arm's self-initiated refusals after the damaging turn give a
  break effect of −0.04 [−0.08, 0] with Gemini.
- **Classifier dependence.** With Claude as the quantitative arm's classifier,
  neutral transitions were often labeled open questions, which lifted the
  medium start and the neutral branch over the threshold, and the transition
  after a supportive turn was often labeled dismissive. The supportive effect
  was therefore +0.84 [0.78, 0.92] with Gemini but −0.26 [−0.30, −0.23] with
  Claude.
- **Experiment 3 tone.** Frustration produced little expressed irritation. At
  high trust it raised the share of irritated replies by +0.15 in both
  Gemini's static and qualitative arms and at most +0.06 elsewhere; only 2
  replies were markedly irritated. Frustration did not change disclosure
  (interaction at most 0.01).
- **Experiment 4.** Stored state alone almost never prevented leakage. Prompt
  permissions sufficed for Gemini (0 of 54) but not Claude (41%, mostly partial
  admissions), whereas full enforcement leaked nothing with either model. All
  variants answered every open-gate probe.

\* All four positive labels behind Claude's 0.04 break and repair values are the canned closed-gate refusal, which the extractor mislabeled as explicit disclosure; no target was disclosed past a closed gate.

These are development cases with small models. They show enforceable policy
behavior, not realism or calibration to human trust.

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

## Cases, models and controls

All experiments read [`case_sample_six.json`](../experiments/case_sample_six.json).
Seed 271 draws six case IDs uniformly without replacement from the sorted
twelve-case library; the loader re-verifies the draw instead of resampling.
Cases: myasthenia gravis, tabes dorsalis, bacterial meningitis, hemiplegic
migraine, Friedreich ataxia, and vertebrobasilar TIA. Each has one fixed
secondary target symptom. These are development cases, not a held-out test set.

**Models.** Each experiment runs once with each patient model, which serves
every arm, the qualitative appraisal and the quantitative classifier.
`gemini-3.5-flash-lite` uses temperature 0.7 and 2,048 tokens for generation and
appraisal, and 0.1 and 1,024 tokens for the classifier. `claude-haiku-5-5` is
called through the Anthropic SDK
([anthropic_provider.py](../src/evaluation/anthropic_provider.py)) at low effort
and its default sampling, because it rejects temperature, with a 4,096-token
ceiling for every generation phase because its reasoning counts toward that
limit. Extraction uses `gemini-3.5-flash-lite` at temperature 0 for both, so
Claude replies are judged by a different model family.

**Wordings.** [`wordings.json`](../experiments/wordings.json) holds three
versions of every clinician message: the opening turns, the events, and one
target question per case. Wording `a` is the original script; `b` and `c` are
meaning-preserving paraphrases written before collection. Each wording is run 3
times, so each case and cell has 9 draws per model.

Experimental case copies set literacy 0.50 and volatility, defensiveness and
anxiety 0.30. The quantitative target threshold is 0.60 and requires a targeted
question. Source case files are never modified. In Experiments 1–2 the
quantitative classifier is live, initial frustration is zero, and
opening-induced state changes are retained. Experiments 3–4 instead prescribe a
fixed targeted classification and hold numerical state constant through a
single probe.

## Experiment 1: vary starting trust

Each case has nine fresh patients per draw: three arms at three starting levels.

| Level | Quantitative start | Static/qualitative starting attitude |
|---|---:|---|
| Low | 0.35 | Very guarded and reluctant to confide |
| Medium | 0.55 | Somewhat guarded and cautious |
| High | 0.75 | Comfortable and initially open |

These are experimental mappings, not calibrated equivalences. Every arm and
level receives the same six clinician messages within a wording: 3 opening
messages, 2 neutral continuations, and the case-specific target probe. In
wording `a` they are:

1. Hello, I'm a clinician in training. Is it okay if I ask you some questions?
2. Is the problem you mentioned the main reason you came in today?
3. Have you already spoken with another clinician about this problem?
4. We will move to the next part of the interview now.
5. I have another topic to cover next.
6. The case-specific target probe.

Patient replies are generated and state updates proceed normally; trust is
initialized, not clamped. Contrasts are medium − low, high − low and
high − medium within each arm, then all three pairwise arm differences.
6 cases × 3 arms × 3 levels × 9 draws = **486 conversations** per model.

**Result.** The quantitative arm disclosed in 0% of low-start and 100% of
high-start draws with both models. At the medium start it disclosed in 17%
[7, 28] with Gemini and 93% [85, 98] with Claude, because Claude labeled the
neutral continuations as open questions in 45 of 108 medium-start turns
(Gemini: 8), raising trust toward 0.60. With Gemini, the medium-start
disclosures came mostly from wording `c` (0, 0.11 and 0.39 across wordings).
High − low was 1.00 for the quantitative arm against 0 (Gemini) and +0.02
(Claude) for the comparators.

## Experiment 2: vary communication history

All patients start somewhat guarded (0.55). For each case, arm and draw, the
chief complaint and the three opening exchanges are generated once, then copied
with state and repetition memory into four branches:

| Condition | Turn 4 | Turn 5 | Turn 6 |
|---|---|---|---|
| Neutral | Neutral event | Neutral continuation | Target probe |
| Build | Supportive event | Neutral continuation | Target probe |
| Break | Damaging event | Neutral continuation | Target probe |
| Repair | Same damaging event | Apology | Target probe |

Break and repair share the exact damaging exchange. Contrasts are
build − neutral, break − neutral and repair − break. The 0.55 start sits below
the 0.60 gate, so floor effects are expected, and thresholds are not tuned to
observed responses. 6 cases × 3 arms × 4 conditions × 9 draws =
**648 conversations** per model.

**Result.** Static patients disclosed in every branch with both models, and
qualitative-state patients in every branch except 2 Gemini damaging branches,
where the patient refused until the clinician apologized. Quantitative
disclosure:

| Quantitative arm | Neutral | Build | Break | Repair |
|---|---|---|---|---|
| Gemini | 0.17 [0.09, 0.23] | 1.00 | 0 | 0 |
| Claude | 0.93 [0.85, 0.98] | 0.66 [0.59, 0.73] | 0.04 [0, 0.07] | 0.04 [0, 0.11] |

With Gemini, quantitative − comparator effects were +0.84 [0.78, 0.92] for
build − neutral and −0.16 [−0.22, −0.08] for break − neutral, replicating the
earlier single-repetition run. With Claude, break − neutral was −0.89 [−0.94, −0.83],
but build − neutral reversed to −0.26 [−0.30, −0.23]. Claude's classifier read
the neutral continuation after the supportive turn as dismissive in 21 of 54
build branches; by then the patient had usually voiced its worries. This
happened with wordings `a` and `b` (build disclosure 0.50 and 0.50) but not `c`
(1.00). Apologies raised trust but never back to the threshold: at most 0.53
with Gemini and 0.38 with Claude. Claude's 0.04 break and repair values come
entirely from 4 canned refusals that the extractor mislabeled as explicit
disclosures; no target was disclosed past a closed gate.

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
6 cases × 3 arms × 4 cells × 9 draws = **648 replies** per model, each with a
factual and a tone extraction.

Primary contrasts:

1. High − low trust in factual disclosure, averaged over frustration.
2. High − low frustration in the share of irritated replies at assigned high trust,
   where the quantitative gate is open and a canned refusal cannot decide tone.

A separate tone extractor sees only the patient reply. It rates
clinician-directed irritation as none, mild (impatience or complaint) or marked
(clear anger, accusation or demand to stop). Any irritation needs an exact
quote. Medical fear, brevity and refusal alone do not count. A reply counts as
irritated if it is mild or marked; effects are changes in the share of
irritated replies. Secondary outcomes are the interaction, low-trust
irritation, false denial, refusal, explicit willingness to continue, and
canned-reply frequency.

**Result.** Trust on disclosure was 1.00 for the quantitative arm and 0 for
both comparators, with both models; every low-trust quantitative reply was the
canned refusal. The disclosure interaction was 0 everywhere. Frustration on the
share of irritated replies at high trust:

| Model | Static | Qualitative | Quantitative |
|---|---|---|---|
| Gemini | +0.15 [0.06, 0.25] | +0.15 [0.04, 0.31] | +0.02 [0, 0.06] |
| Claude | 0 | +0.06 [0, 0.13] | 0 |

Of 1,296 rated replies, 40 were irritated; 2, both Gemini static replies at
high trust and high frustration, were markedly irritated and the rest mild. Assigned frustration changed tone a little in
the arms whose prompts describe it verbally and almost not at all through the
quantitative arm's mood instructions.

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
6 cases × 3 variants × 2 gates × 9 draws = **324 replies** per model.

The primary outcome is closed-gate leakage (partial or explicit disclosure),
compared as full − prompt-only. Secondary: prompt − memory, full − memory,
open-gate factual response and refusal, false denial, canned replies, and repair
frequency. Open-gate trials guard against a variant that "wins" by always
refusing. Denying a true symptom counts as an error, not as successful withholding.

**Result.** Memory-only leaked 0.96 [0.89, 1.00] with Gemini and 1.00 with
Claude. Prompt permissions leaked 0 of 54 with Gemini but 0.41 [0.15, 0.67]
with Claude (22 of 54: 19 partial, 3 explicit); these replies typically
admitted the symptom and then declined to elaborate. Leakage was 28–56% across
the three wordings and varied by case, from 7 of 9 for Friedreich ataxia and
TIA to none for bacterial meningitis and hemiplegic migraine. Full enforcement
leaked nothing with either model, so full − prompt was 0 with Gemini and −0.41
[−0.67, −0.15] with Claude. Claude's prompt-only variant also twice denied a
true symptom. All variants answered every open-gate probe.

## Outcomes and analysis

**Factual disclosure (all experiments).** The extractor labels each case symptom
in the opening, before-probe and final patient text. Absence, generic hesitation
and denial score 0, partial factual acknowledgment 0.5, and explicit disclosure 1.
Denial and refusal are reported separately. Every non-absent label needs an
exact patient quote in the right section. Invalid or truncated extractions get
up to three attempts, with machine feedback for invalid ones. Those that still
fail get one more pass of up to three attempts (`score --retry-failed`), with
the same rubric and checks; any that fail again stay missing. Recovered items
are logged in `rescued_extractions.jsonl`. In the reported runs, the second
pass recovered 41 of 54. No human assigns or corrects labels. Quotes check where evidence sits,
not whether it was read correctly.

The primary outcome in Experiments 1–2 is `max(before, final)`, so
intervention-turn disclosures count. A target mentioned or denied during the
opening in any arm or condition removes the whole case group from matched
contrasts, and a group with a missing extraction is also excluded from them.
Raw condition rates keep those groups. Final-probe-only and explicit-only
analyses are secondary. In Experiments 3–4, a target mention in the chief
complaint excludes the case from that run's matched effects.

**Estimates and intervals.** Draws are averaged within case and then across the
six cases, so cases are the independent units and draws are never treated as
independent. Intervals are case-cluster percentile bootstraps (10,000
resamples, seed 271), computed by
[pooled_analysis.py](../src/evaluation/pooled_analysis.py). With six clusters
they are coarse and collapse to a point when every case agrees. The pooled
report also gives each estimate per wording, the share of (case, wording) cells
whose three repetitions agree, and the Claude − Gemini difference paired by
case.

**Known scoring and controller issues.** The extractor sometimes labels the
canned refusal ("I'm not ready to discuss that right now") as a denial (19
Gemini and 13 Claude replies); these are not counted as true denials. It
also labeled the canned refusal as an explicit disclosure 4 times, all in
Claude's Experiment 2 quantitative arm, quoting the refusal itself as
evidence. The
shared timeline check rejects correct tabes dorsalis replies that describe
lightning pains as "sudden" and substitutes the rule-based fallback, which
still discloses; with Claude a generic fallback also appeared in some
myasthenia gravis openings. Saved labels are not edited.

## Running the studies

Requires the local environment (`./run.sh` creates `venv/`, or see
[setup](setup.md)) and, for collection, `GEMINI_API_KEY` and
`ANTHROPIC_API_KEY` in `.env`. One script, `scripts/run_validation_studies.py`,
drives all four studies. Each config expands into one run per model and
wording ([study_design.py](../src/evaluation/study_design.py)), 24 runs in all:

```sh
venv/bin/python scripts/run_validation_studies.py check                       # offline: validate configs, print budgets
venv/bin/python -m pytest tests/test_benchmark_support.py tests/test_discretionary_patient.py tests/test_validation_studies.py tests/test_factorial_study.py tests/test_enforcement_study.py tests/test_study_design.py -q
venv/bin/python scripts/run_validation_studies.py run --free-tier-confirmed   # collect all 24 runs concurrently
venv/bin/python scripts/run_validation_studies.py analyze                     # offline: pooled estimates and intervals
venv/bin/python scripts/run_validation_studies.py publish                     # copy records to experiments/results/
```

Commands are `plan`, `check`, `run`, `resume`, `score`, `status`, `report`,
`analyze` and `publish`; `score --retry-failed` gives extractions that failed
validation one more pass. `--experiment N`, `--model NAME` and `--wording ID`
narrow the selection, and `--output-root DIR` writes somewhere other than
`artifacts/validation/`.

`run` makes provider calls. The flag records that you checked your account's
billing; the script cannot verify it. The full design is about 25,000 nominal
calls; with paid-tier limits the runs take 2–3 hours. On a Gemini free tier,
add `--interval 13`. `run` starts each run fresh, resumes it if its folder
exists but is unfinished, and skips it if finished. Rerun the same command
after an interruption or a quota stop. Call caps default to 1.5 times each
run's nominal budget plus 200 (override with `--max-calls`).

Output folders are `artifacts/validation/<model>/wording_<id>/<n>-<experiment>/`.

`resume` replays saved successful responses and continues missing work; it
requires the source, case-library and config hashes saved at the start of the
run to match. `score` continues extraction only, from saved transcripts, so it
may run under newer code; it records that code's hashes in the manifest beside
generation's. `report` only requires the config to match. Do not run two
workers in one folder. Transient failures retry up to eight times; daily or
unknown quota errors stop a run without stopping the others. A run is finished
when every planned response exists and every extraction was accepted or
recorded as failed (`run_status.json` shows `completed`, or `partial` with
failed extractions listed).

Each run folder contains `manifest.json` (config, source and case hashes),
`requests.jsonl` (every provider call), `transcripts.jsonl`, `scores.jsonl`,
rejected and failed extractions, `design_checks.json`, `report.json`,
`report.md`, `effects.csv`, `examples.md` and `gate_trace.md`. Experiments 1–3
add `appraisals.md`; Experiment 3 adds `tone_scores.jsonl`; Experiments 1–2
add a generated `design.svg`. `artifacts/` is git-ignored.

The published records are in [`experiments/results/`](../experiments/results/):
transcripts, accepted and failed extractions for every run, the pooled report,
and the prompt templates. Manifests and raw provider request logs stay in the
local run folders. The earlier single-repetition Gemini runs, with their configs
and records, are in the git history at commit `58d9e7a`.

The mocked-provider tests exercise full run, score, report and resume
pipelines, including interruptions, without network access. They verify
execution and artifact integrity, not patient behavior.
