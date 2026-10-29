# Validation study configurations

Configurations for the four completed validation studies. Methods, results and
run instructions are in [validation-studies.md](../docs/validation-studies.md).
Numbering matches the manuscript.

| Experiment | Config | Responses |
|---|---|---:|
| 1: Starting trust | [trust_starting_levels_six_case.json](trust_starting_levels_six_case.json) | 54 conversations |
| 2: Conversation history | [trust_conversation_six_case.json](trust_conversation_six_case.json) | 72 conversations |
| 3: Trust × frustration | [trust_frustration_factorial_design.json](trust_frustration_factorial_design.json) | 72 probe replies |
| 4: Enforcement ablation | [quantitative_enforcement_ablation_design.json](quantitative_enforcement_ablation_design.json) | 36 probe replies |

All four read the shared case sample [case_sample_six.json](case_sample_six.json):
six cases drawn from the twelve-case library with seed 271.

`scripts/run_validation_studies.py` checks, runs or reports all four (add
`--experiment N` for one):

```sh
venv/bin/python scripts/run_validation_studies.py check
venv/bin/python scripts/run_validation_studies.py run --free-tier-confirmed
venv/bin/python scripts/run_validation_studies.py report
```

Records from the completed runs are in [results/](results/).

Each saved run stores its config in `manifest.json`, and `report` refuses a
config that differs from it. Leave these files unchanged to keep saved runs
reproducible. The `protocol_status` and `result_status` fields are
informational and were fixed when collection began.
