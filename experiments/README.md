# Validation study configurations

Configurations and run instructions for the four validation studies. The
[study summary](../docs/validation-studies.md) follows the manuscript's main-text
methods and results. Experiment numbering matches the manuscript.

| Experiment | Config | Responses per model |
|---|---|---:|
| 1: Starting trust | [trust_starting_levels_six_case.json](trust_starting_levels_six_case.json) | 486 conversations |
| 2: Conversation history | [trust_conversation_six_case.json](trust_conversation_six_case.json) | 648 conversations |
| 3: Trust × frustration | [trust_frustration_factorial_design.json](trust_frustration_factorial_design.json) | 648 probe replies |
| 4: Enforcement ablation | [quantitative_enforcement_ablation_design.json](quantitative_enforcement_ablation_design.json) | 324 probe replies |

Every experiment runs with two patient models, `gemini-3.5-flash-lite` and
`claude-haiku-5-5`, and three clinician wordings, each repeated 3 times: 9 draws
per case and cell for each model. Extraction uses `gemini-3.5-flash-lite` for
both models.

- [case_sample_six.json](case_sample_six.json): six cases drawn from the
  twelve-case library with seed 271, with their targets and original probes.
- [wordings.json](wordings.json): the clinician messages for each wording
  (opening turns, events and one probe per case). Wording `a` is the original
  script; `b` and `c` are meaning-preserving paraphrases written before
  collection.
- Each config is a complete run for its first model and wording `a`. Its
  `models` block (per-model provider and request settings) and `wordings`
  reference expand it into one run per model and wording
  ([study_design.py](../src/evaluation/study_design.py)). Expansion checks that
  the config's clinician messages match wording `a`.

## Running the studies

Run from the repository root using the local environment (see
[setup](../docs/setup.md)). Collection requires `GEMINI_API_KEY` and
`ANTHROPIC_API_KEY` in `.env`. The runner expands the configurations into 24 runs:
four experiments × two models × three wordings.

```sh
# Validate configurations without provider calls.
venv/bin/python scripts/run_validation_studies.py check

# Generate and score responses using the configured providers.
venv/bin/python scripts/run_validation_studies.py run --free-tier-confirmed

# Rebuild per-run reports, pool results, and copy records to experiments/results/.
venv/bin/python scripts/run_validation_studies.py report
venv/bin/python scripts/run_validation_studies.py analyze
venv/bin/python scripts/run_validation_studies.py publish
```

`run`, `resume` and `score` contact the providers. The other commands run locally.
The `--free-tier-confirmed` flag records that provider billing has been checked;
the runner cannot check account limits. Use `--experiment N`, `--model NAME` or
`--wording ID` to select runs, and `--output-root DIR` to change the output root.
`status` shows progress. `run` starts a new run, resumes an unfinished one, and
skips a finished one; do not run two workers in the same output folder.

Saved runs are under
`artifacts/validation/<model>/wording_<id>/<n>-<experiment>/`. Each contains the
manifest, transcripts, scores, request logs, design checks and per-run reports.
Pooled reports are under `artifacts/validation/analysis/`. The `publish` command
copies transcripts, scores, scoring audit records and pooled reports into
[results/](results/); it does not publish the application.

## Scoring saved responses

`score` processes saved patient replies without regenerating them. To retry
unresolved extractions, select the relevant run and use
`score --retry-failed --free-tier-confirmed`. Targeted field recovery can instead
preserve all already-valid fields and require the unchanged full validator:

```sh
venv/bin/python scripts/recover_targeted_extractions.py          # inspect only
venv/bin/python scripts/recover_targeted_extractions.py --apply  # calls the scorer
```

After scoring, rerun `report`, `analyze` and `publish` to refresh the summaries.
The targeted recovery tool saves original outputs, repaired fields and
provenance; it does not modify patient replies.

## Verification

The evaluation tests use mocked providers and make no network calls:

```sh
venv/bin/python -m pytest tests/test_benchmark_support.py tests/test_discretionary_patient.py tests/test_validation_studies.py tests/test_factorial_study.py tests/test_enforcement_study.py tests/test_study_design.py tests/test_targeted_recovery.py -q
```

Published records are in [results/](results/). The earlier single-repetition
runs (Gemini only, wording `a`), with their configs and records, are in the git
history at commit `58d9e7a`.

Each saved run stores its expanded config in `manifest.json`, and `report`
refuses a config that differs from it. Leave these files unchanged to keep
saved runs reproducible. The `protocol_status` and `result_status` fields are
informational and were fixed when collection began.
