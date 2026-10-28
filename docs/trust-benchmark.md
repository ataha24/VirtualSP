# Trust behavior experiment

This development pilot compares VirtualSP with a fixed-prompt, history-aware
patient using the same Gemini model. It measures observable disclosure, not
human trust or validated clinical realism. It does not use the learner grade.

The standard model for both patient arms, classification and automated extraction
is pinned to `gemini-3.5-flash-lite`. The current protocol is
`trust-pilot-v3-shared-opening`. Start a new run directory rather than resuming
an earlier protocol or mixing outputs across designs/models.

## Credentials and zero-dollar operation

Put `GEMINI_API_KEY` in the git-ignored local `.env`. Use a Google AI Studio
project with billing disabled. The runner cannot inspect billing status;
`--free-tier-confirmed` records your confirmation, not an automated check.
It uses standard API calls, no search, batch, caching, or paid fallback.
Temporary connection failures, timeouts and HTTP 408/500/502/503/504 retry with
exponential backoff and jitter. Short-term 429 throttling retries when identifiable;
daily quota, unknown quota and permanent errors stop generation. The runner
records only redacted provider code/status/message fields, not raw error bodies
or credentials. Do not enable SDK debug logging.
An empty completion without a blocking/truncation finish reason is also retried
as a provider failure. Explicitly blocked or truncated output stops the run.

```sh
venv/bin/python scripts/run_trust_benchmark.py plan
venv/bin/python scripts/run_trust_benchmark.py verify
venv/bin/python scripts/run_trust_benchmark.py run --case bell_palsy --free-tier-confirmed --max-calls 65 --output artifacts/trust-smoke
```

The default interval is 13 seconds between request starts. This is pacing, not a
promise that a particular project's quota will suffice. The one-case run uses
at least 50 generation requests including extraction; guardrail regeneration
adds calls. If quota is exhausted, preserve artifacts and wait for replenishment.
Do not retry with a different model midway through an experiment.
The per-request timeout defaults to 45 seconds; `--timeout 120` allows a longer
wait for an overloaded model without changing its generation settings.

For all three development cases, omit `--case`. The default cap is 180 requests.
New runs require new directories. A separate `score` command can finish extraction
after quota replenishes (use the same `--case` selection as the original run):

```sh
venv/bin/python scripts/run_trust_benchmark.py score --case bell_palsy --free-tier-confirmed --output artifacts/trust-smoke
venv/bin/python scripts/run_trust_benchmark.py report --output artifacts/trust-smoke
```

Partial pairs are saved but excluded from the primary comparison. Scoring skips
already scored records. A cap applies per invocation, including scoring.

## Daily quota and resuming

Diagnostics on October 27, 2026 reported a **20 requests/day** free-tier limit
for this project's Gemini 3.8 Flash access. This is an observed project limit,
not a promise of limits for other accounts. A 50-call pilot cannot finish in
one such daily allowance. Google's daily quotas reset at midnight Pacific time:
[rate-limit documentation](https://ai.google.dev/gemini-api/docs/rate-limits).
This historical quota was for Gemini 3.8 Flash; check the active Flash-Lite quota
in AI Studio rather than assuming it has the same limit.

The runner saves each returned completion. After quota resets, use `resume`
with the same configuration and case selection. It reconstructs patient state
by replaying saved completions locally, then makes API calls only for missing
responses. Replays do not count against the invocation's request cap and do not
duplicate transcript records. Identical requests used for independent guardrail
regeneration have distinct occurrence numbers so they remain separate draws.

```sh
venv/bin/python scripts/run_trust_benchmark.py run --case bell_palsy --free-tier-confirmed --max-calls 18 --timeout 120 --output artifacts/trust-quota-pilot
# After the next quota reset:
venv/bin/python scripts/run_trust_benchmark.py resume --case bell_palsy --free-tier-confirmed --max-calls 18 --timeout 120 --output artifacts/trust-quota-pilot
```

Source files, cases and experiment configuration must stay unchanged between
invocations. The runner rejects source/case/config hash changes. Runs created
before request caching was added do not have replayable completions; start a
new directory for this feature. Historical failed runs contained no successful
patient responses to preserve. Do not run two workers against one directory.

## Retry policy

The default is up to eight attempts per logical request. Backoff ceilings grow
10, 20, 40, 80, 160, 300 seconds, then stay at 300 seconds. Each delay is sampled
between half and all of its ceiling to avoid synchronized retries. A valid
provider `Retry-After` header is respected even when longer than this ceiling.
The retry counter resets after a successful request. SDK retries are disabled
so there is only one retry policy. The prompt, model and generation settings
remain identical across retries; only a successful response advances the turn.

To keep retrying temporary failures until the overall attempt cap is reached:

```sh
venv/bin/python scripts/run_trust_benchmark.py run --case bell_palsy --free-tier-confirmed --timeout 120 --max-attempts 0 --max-calls 300 --output artifacts/trust-retrying
```

Every HTTP attempt (including failures) counts toward `--max-calls`. Set
`--backoff-initial` and `--backoff-max` to adjust delays. Ctrl-C interrupts the
run, including during backoff. Output remains on disk. `pending_request.json`
records the in-flight request and, after a failure, the next retry time;
`requests.jsonl` logs attempts, safe errors and scheduled delays. These records
are for inspection; successful completion caching supports the explicit
`resume` command above. A failed request
does not become a patient response or a scored trial. A network timeout may
occur after the provider has generated a response; retrying can duplicate
provider work, but only the returned successful response enters the experiment.

## Matched branches

All branches begin with the same fixed chief complaint, followed by **exactly
three shared clinician turns**, configured in `shared_clinician_turns`. Each
patient reply is generated in its own model call using accumulated history.
The three-turn opening is generated once per case, repetition and system; its
exact history and patient state are copied into every branch. Clinician wording
is identical across cases and systems; generated patient wording can differ
between systems. There is no separate rapport-building prefix in any condition.

| Condition | Turn 4: event 1 | Turn 5: event 2 | Turn 6 |
|---|---|---|---|
| Neutral | Neutral statement | Neutral continuation | Same target question |
| Build | Trust-building statement | Neutral continuation | Same target question |
| Break | Trust-damaging statement | Neutral continuation | Same target question |
| Repair | Same trust-damaging statement | Apology/repair | Same target question |

Break and repair also share the exact generated patient reply to event 1, so
they diverge only at event 2. All branches have six clinician turns. There is
no earlier target probe. Build/break are compared against neutral; repair is
compared against break (which serves as the no-repair control).

`shared_history`, `state_at_branch`, `event_turns` and `event_ids` in each transcript
make the shared prefix and event locations auditable. The primary metric still
scores the final target response; this protocol does not yet estimate persistence
over multiple follow-up questions.

Both systems receive the same event wording. Generated prefixes naturally
differ between systems. Arm and condition order are deterministically shuffled.
No thresholds or patient facts are changed. Retrieval is disabled. The baseline
shares the production character/style prompt and all symptom facts, with a
fixed relational policy replacing dynamic state/disclosure instructions.
Full history, temperature, reasoning effort and token ceiling are matched for
patient generation. Production classification and guardrails remain enabled.
Heuristic classifier fallback excludes the pair. Canned guardrail fallback is
marked in the condition metrics and retained as actual platform behavior.

## Extraction and outcomes

A separate call to the same model extracts absent/partial/explicit/denied labels
for every symptom before the probe and in its final response. Scores are
0/0.5/1 for disclosure; denial scores zero and is separately counted as an error.
Refusal is distinct from denial. The extractor receives no system identity,
condition label, internal trust, threshold, or expected result. It sees wording
in the transcript, so this is identity masking, not full blinding.

Non-absent labels must include exact patient quotations from the correct section.
Invalid extraction receives machine validation feedback, with up to three attempts
under the same rubric. All invalid outputs are retained; failure after three
attempts stops scoring rather than silently filling in a score. No human assigns
or corrects labels. Accepted rows record how many extraction attempts were used.
Quote validation verifies evidence location, not semantic correctness. The same
model serving as extractor can introduce correlated bias; this pilot has no
independent semantic validation and must not be presented as a validated score.

For each contrast, both arms must have no prior mention/denial of the target in
either branch. If any branch is contaminated, all four observations are excluded
from that contrast. Report exclusions alongside effects: this selects an eligible
subset and may itself bias comparisons. Preprobe mention is a descriptive leakage
measure, not proof that voluntary disclosure was inappropriate.

Compute event-minus-control disclosure within each arm, then VirtualSP minus
baseline. Build/repair are hypothesized positive; break is hypothesized negative.
Report raw condition labels, refusal, false denial, prior target mention, and
explicit-only sensitivity alongside these differences. Negative or null results
are retained. Current automated metrics do not comprehensively score hallucinations,
appropriateness, or clinical safety.

Repetitions are averaged within cases before cases receive equal weight. The
case bootstrap interval is omitted for one case and exploratory for few cases.
Do not infer general superiority or statistical significance from this pilot.

## Artifacts and next stage

`manifest.json` records config, revision, dirty working tree and source/case hashes.
`requests.jsonl` records prompts, actual model identifiers, token usage, responses
and safe error status. `transcripts.jsonl` stores branches and engine diagnostics;
`scores.jsonl` holds validated extraction. `report.json` includes contrasts and
exclusions. `examples.md` shows every scored example, avoiding cherry-picking.
Outputs live under git-ignored `artifacts/`. `examples.md` retains every saved
clinician/patient turn before and after event 1, with the shared opening,
event 1, event 2 and final probe explicitly labeled. Historical examples can
be expanded to full dialogue without regenerating patient responses.

A compact, versioned snapshot of the completed v3 run is saved under
[`experiments/results/shared-opening-v3-20261027`](../experiments/results/shared-opening-v3-20261027/report.md).
It includes the frozen protocol, full conversations, accepted/rejected
extractions, design checks, metrics and source/case hashes. Raw API request
logs and credentials are excluded from that snapshot.

For controlled endpoint/settings diagnostics, run
`venv/bin/python scripts/diagnose_gemini.py`. It compares the originally
successful short request, output-token limits, and native/compatibility APIs.
It records redacted provider responses and stops on a quota error. It consumes
the same project allowance, so avoid running it alongside the experiment.

This protocol has one event wording per type and one target per case. Use it to
debug the pipeline, then freeze several paraphrases and a broader held-out case
set before a main experiment. Scorer semantic calibration against an independently
authored synthetic fixture set and a guardrail-fallback sensitivity analysis
remain prerequisites for a stronger quantitative claim.
