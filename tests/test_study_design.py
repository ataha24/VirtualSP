"""Expansion of each experiment config into its model x wording runs, and pooled estimates."""
import json

import pytest

from src.evaluation import benchmark_support as bench
from src.evaluation import pooled_analysis, study_design, validation_studies
from tests.test_benchmark_support import single_repetition

CONFIGS = ['trust_starting_levels_six_case', 'trust_conversation_six_case',
           'trust_frustration_factorial_design', 'quantitative_enforcement_ablation_design']


@pytest.mark.parametrize('name', CONFIGS)
def test_each_config_expands_to_one_run_per_model_and_wording(name):
    base = json.loads((bench.ROOT / 'experiments' / f'{name}.json').read_text())
    runs = list(study_design.expand(bench.ROOT / 'experiments' / f'{name}.json'))
    assert [(m, w) for m, w, _ in runs] == [(m, w) for m in base['models'] for w in base['wordings']['ids']]
    for model, wording, run in runs:
        assert run['model'] == model and run['run']['wording'] == wording
        assert 'models' not in run and 'wordings' not in run
        assert run['protocol_version'].endswith(f'-{model}-wording-{wording}')
    first = runs[0][2]
    original = {c['case_id']: c['probe'] for c in json.loads((bench.ROOT / base['case_sample']).read_text())['cases']}
    assert first['probes'] == original  # wording a is the original script
    assert runs[1][2]['probes'] != original


def test_claude_runs_carry_their_provider_and_token_ceilings():
    runs = {(m, w): c for m, w, c in study_design.expand(bench.ROOT / 'experiments/trust_conversation_six_case.json')}
    claude, gemini = runs['claude-haiku-5-5', 'b'], runs['gemini-3.5-flash-lite', 'b']
    assert claude['run']['provider'] == 'anthropic' and gemini['run']['provider'] == 'gemini'
    assert claude['phase_overrides']['classifier'] == {'temperature': 0.1, 'max_tokens': 4096}
    assert gemini['phase_overrides'] == {'classifier': {'temperature': 0.1, 'max_tokens': 1024}}
    assert claude['event_variants'][0]['id'] == 'wording_b'
    validation_studies.load_config(claude)


def test_config_must_hold_its_first_wording(tmp_path):
    c = json.loads((bench.ROOT / 'experiments/trust_conversation_six_case.json').read_text())
    c['shared_clinician_turns'][0] = 'Hi.'
    with pytest.raises(ValueError, match='first wording'):
        list(study_design.expand(c))


def test_single_repetition_helper_still_loads():
    validation_studies.load_config(single_repetition(bench.ROOT / 'experiments/trust_starting_levels_six_case.json'))


def test_pooled_estimate_averages_draws_within_case_first():
    rows = [{'case': 'a', 'value': 1.0}] * 8 + [{'case': 'b', 'value': 0.0}]
    estimate = pooled_analysis.estimate(rows)
    assert estimate == {'mean': 0.5, 'cases': 2, 'draws': 9}
    rows = [{'case': c, 'value': 1.0} for c in 'abcdef']
    assert pooled_analysis.estimate(rows) == {'mean': 1.0, 'cases': 6, 'draws': 6}
    assert pooled_analysis.estimate([]) is None


def test_pooled_report_exports_only_descriptive_estimates(tmp_path):
    estimate = pooled_analysis.estimate([{'case': 'a', 'value': 1.0}, {'case': 'b', 'value': 0.0}])
    result = {'design': {'models': ['first', 'second'], 'summary': 'descriptive mean of case means; equal case weights'},
              'coverage': [{'experiment': 1, 'model': 'first', 'wording': 'a', 'status': 'completed'}],
              'cells': [{'model': 'first', 'experiment': 1, 'arm': 'static_prompt', 'condition': 'low',
                         'outcome': 'explicit_disclosure', 'pooled': estimate, 'by_wording': {'a': estimate},
                         'repetition_concordance': 1.0}], 'contrasts': [], 'model_differences': []}
    pooled_analysis.write(result, tmp_path, {1: 'starting trust'})
    assert json.loads((tmp_path / 'pooled_report.json').read_text()) == result
    report = (tmp_path / 'pooled_report.md').read_text()
    assert 'equal weight' in report
    assert '| 0.50 | 0.50 |' in report
    assert 'bootstrap' not in report and '95%' not in report and 'ci95' not in report
