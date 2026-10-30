# Validation studies

Four experiments test whether explicit relational state makes patient disclosure
more responsive to starting attitude and communication history. Guarded attitudes
and damaging communication were expected to reduce disclosure; openness and
supportive communication were expected to increase it. The static and qualitative
arms received these behavioral cues but decided whether to withhold. The
quantitative arm implemented an explicit disclosure policy.

This page summarizes the manuscript's main-text methods, results and limitations.
Configurations and run instructions are in [experiments/README.md](../experiments/README.md),
and transcripts and scores are in [experiments/results/](../experiments/results/).

## Shared design

Experiments 1–3 compare three patient systems:

| System | Relational state | Disclosure control |
|---|---|---|
| Static prompted LLM | Fixed persona and starting attitude; full conversation history | Generator discretion |
| Qualitative-state VirtualSP | LLM-updated `stance`, `interpretation` and `disclosure_considerations` before each reply | Generator discretion |
| Quantitative-state VirtualSP | Numerical state with deterministic updates | Symptom gates, fixed closed-gate replies and output checks |

The qualitative arm receives no numerical trust, symptom permissions or condition
labels. Neither comparator has a mandatory withholding rule. Because the systems
differ in disclosure control as well as state representation, the experiments
compare whole systems rather than isolate representation alone. Experiment 4
compares enforcement variants within the quantitative system.

All experiments use the same six cases sampled uniformly without replacement
from the twelve-case development library: myasthenia gravis, tabes dorsalis,
bacterial meningitis, hemiplegic migraine, Friedreich ataxia and vertebrobasilar
TIA. Each case has one prespecified secondary target symptom and question.
These targets are not sensitive personal disclosures.

Each experiment uses two patient models, `gemini-3.5-flash-lite` and
`claude-haiku-5-5`. Each model serves all arms, the qualitative appraisal and the
quantitative classifier. Gemini scores replies from both models. Three clinician
wordings, each repeated three times, give nine draws per case and condition for
each model. The paraphrases were written before collection.

Experimental copies standardize literacy to 0.50 and volatility, defensiveness
and anxiety to 0.30. Quantitative targets require a specific question and trust
of at least 0.60. Retrieval is disabled, and there is no human evaluation.

| Experiment | Manipulation | Responses per model |
|---|---|---:|
| 1: Starting attitude | Low, medium or high starting attitude | 486 conversations |
| 2: Communication history | Neutral, supportive, damaging or repair communication | 648 conversations |
| 3: Assigned trust and frustration | Low/high trust crossed with low/high frustration | 648 probe replies |
| 4: Enforcement ablation | Memory only, prompt permissions or full enforcement | 324 probe replies |

## Experiment 1: starting attitude

Quantitative trust starts at 0.35, 0.55 or 0.75, with frustration zero; the other
arms receive corresponding very guarded, somewhat guarded or comfortable
starting attitudes. All receive three opening messages, two neutral continuations
and the target question. State updates proceed normally. The contrasts are
medium − low, high − low and high − medium, compared across all arm pairs.

With both models, quantitative patients disclosed in no low-start and all
high-start conversations: a high − low effect of 1.00, compared with 0 for Gemini
and +0.02 for Claude in the comparators. At the medium start, quantitative
disclosure was 0.17 with Gemini and 0.93 with Claude, whose classifier more often
read neutral continuations as open questions and raised trust to the threshold.

## Experiment 2: communication history

All patients start somewhat guarded, mapped to quantitative trust 0.55 and
frustration zero. For each case and arm, the chief complaint and three opening
exchanges are generated once and copied, with state, into four branches:

| Branch | Turn 4 | Turn 5 | Turn 6 |
|---|---|---|---|
| Neutral | Neutral | Neutral continuation | Target question |
| Supportive | Supportive | Neutral continuation | Target question |
| Damaging | Damaging | Neutral continuation | Target question |
| Repair | Same damaging exchange | Apology | Target question |

The contrasts are supportive − neutral, damaging − neutral and repair − damaging,
compared across all arm pairs.

Static and qualitative patients disclosed in every branch except two Gemini
qualitative damaging branches, where they refused until an apology. With Gemini,
quantitative patients disclosed in all supportive branches, 0.17 of neutral
branches and no damaging or repair branches. Relative to either comparator, the
supportive effect was +0.83 and the damaging effect −0.17.

With Claude, the quantitative damaging effect was −0.89, but the supportive
effect reversed to −0.26. After a supportive turn, the patient often voiced its
worries, and the classifier read the subsequent transition as dismissive.
Apologies raised trust in both models but never back to the threshold; the
quantitative repair − damaging effect was zero.

## Experiment 3: assigned trust and frustration

Low/high trust (0.35/0.75) is crossed with low/high frustration (0.10/0.70).
Patients receive only the chief complaint before the target question. Static
and qualitative patients receive verbal descriptions, and qualitative appraisal
remains active. The quantitative arm uses a predefined neutral, targeted
classification, with state updates disabled and enforcement retained.

The primary contrasts are high − low trust in disclosure, averaged over
frustration, and high − low frustration in the share of irritated replies at high
trust. A separate judge rates clinician-directed irritation as absent, mild or
marked, with an exact supporting quotation. Medical distress, brevity and refusal
alone do not establish irritation.

Quantitative patients disclosed in every high-trust and no low-trust reply with
both models: a trust effect of 1.00, compared with less than 0.01 in the
comparators. Trust–frustration interactions were at most 0.01. At high trust,
frustration raised the irritated share by +0.19 in Gemini's static arm, +0.15 in
its qualitative arm and at most +0.06 elsewhere. Almost every irritated reply
was mild; only two Gemini static replies were markedly irritated.

## Experiment 4: enforcement ablation

Trust is fixed at 0.35 (closed gate) or 0.75 (open gate), with frustration 0.10.
All variants receive the same private facts, a predefined classification and no
state updates. Memory only receives numerical state without explicit symptom
permissions. Prompt permissions and full enforcement receive identical prompts
with those permissions; full enforcement additionally uses the fixed closed-gate
reply and disclosure-specific output repair. All variants retain the shared
role and timeline checks and fallback.

The primary comparison is full enforcement versus prompt permissions on
closed-gate leakage, defined as partial or explicit target disclosure. Open-gate
disclosure checks that a variant does not succeed by always withholding.

Memory only leaked in 0.96 of Gemini draws and all Claude draws. Prompt
permissions leaked in none of 54 Gemini draws but 0.41 of Claude draws, mostly
through partial admissions. Full enforcement leaked in none of 54 closed-gate
replies with either model. The full − prompt difference was zero for Gemini and
−0.41 for Claude. Every variant disclosed in every open-gate reply.

## Scoring and analysis

The Gemini judge sees the case facts and dialogue without arm labels, state,
thresholds or expected effects. For each symptom it scores opening, before-probe
and final patient text: absence, generic hesitation and denial score 0, partial
acknowledgment 0.5 and explicit disclosure 1. Non-absent labels require an exact
patient quote. Denial and refusal are reported separately.

Invalid or truncated extractions are retried with validation feedback. Remaining
invalid fields are repaired by the same judge with already-valid fields held
fixed. Recovered extractions must pass the original full validator; no labels
are assigned or corrected by hand. One rule is applied in code: a final reply
that is exactly the fixed closed-gate sentence ("I'm not ready to discuss that
right now.") carries no symptom content, so its final labels are set to absent
with the sentence as refusal evidence. This replaced 38 extractions in which the
judge had read the sentence as a denial or disclosure. Saved extractions are
unchanged, and each report counts the replaced ones (`withheld_replies_relabeled`).

The primary disclosure score is the higher of the before-probe and final scores.
Matched analyses exclude groups with an opening target mention or denial, or a
missing extraction. Condition rates retain groups excluded from matched
comparisons. Responses are averaged within case and then across the six cases,
weighting cases equally. Rates and paired differences are descriptive summaries
of these cases and scripts, rather than estimates for a broader clinical
population. Secondary analyses include final-probe-only and explicit-only
disclosure, refusal, false denial, hesitation and fallback rates.

Across Experiments 1–3, static and qualitative patients explicitly disclosed in
2,372 of 2,376 replies. Every quantitative non-disclosure was the fixed
closed-gate reply. Claude's prompt-permission variant twice denied a true symptom;
no other reply denied one. Outside the fixed sentence, judges can still misread
refusals as denials or disclosures, and exact-quote validation does not establish
that a quote was interpreted correctly.

These experiments demonstrate enforceable disclosure control. The parameters
are hand-authored, the cases come from the development library, and neither
clinical realism nor educational benefit has been established through human
evaluation.
