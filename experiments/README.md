# Validation study configurations

Configurations for the four validation studies. Methods, results and run
instructions are in [validation-studies.md](../docs/validation-studies.md).
Numbering matches the manuscript.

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

`scripts/run_validation_studies.py` checks, runs, reports and pools all 24 runs
(narrow with `--experiment N`, `--model NAME` or `--wording ID`):

```sh
venv/bin/python scripts/run_validation_studies.py check
venv/bin/python scripts/run_validation_studies.py run --free-tier-confirmed
venv/bin/python scripts/run_validation_studies.py analyze
```

Published records are in [results/](results/). The earlier single-repetition
runs (Gemini only, wording `a`), with their configs and records, are in the git
history at commit `58d9e7a`.

Each saved run stores its expanded config in `manifest.json`, and `report`
refuses a config that differs from it. Leave these files unchanged to keep
saved runs reproducible. The `protocol_status` and `result_status` fields are
informational and were fixed when collection began.
