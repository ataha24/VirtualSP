"""Offline invariants for Experiments 1 (starting trust) and 2 (conversation), expansion of every
experiment config into its model x wording runs, and pooled estimates; no provider requests."""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from src.evaluation import validation_studies as studies
from src.evaluation import benchmark_support as bench
from src.evaluation import patient_arms as three
from src.evaluation import pooled_analysis, study_design
from src.models.case import Case
from tests.test_benchmark_support import single_repetition, success_response

ROOT = bench.ROOT


def config(study):
    filename = 'trust_conversation_six_case.json' if study == 'conversation' else 'trust_starting_levels_six_case.json'
    return studies.load_config(single_repetition(ROOT / 'experiments' / filename))


def test_both_studies_share_the_recorded_random_sample_and_budget():
    first, second = config('conversation'), config('starting_trust')
    assert first['cases'] == second['cases'] and len(first['cases']) == 6
    assert len({s['case_id'] for s in first['cases']}) == 6
    assert first['sample_sha256'] == second['sample_sha256']
    assert studies.plan(first)['conversations'] == 72
    assert studies.plan(first)['nominal_calls_including_extraction'] == 492
    assert studies.plan(second)['conversations'] == 54
    assert studies.plan(second)['nominal_calls_including_extraction'] == 594


@pytest.mark.parametrize('mutation', [
    lambda c: c.update(reuse_source='old_run'),
    lambda c: c.update(generate_arms=['virtualsp_closed_gate']),
    lambda c: c.update(arms=['static_prompt']),
    lambda c: c['experimental_overrides'].update(opening_checkpoint='reset_interpersonal_state'),
    lambda c: c['phase_overrides']['classifier'].update(temperature=.7),
    lambda c: c['trust_levels'][1].update(initial_trust=.35),
    lambda c: c['fixed_clinician_turns'].pop(),
])
def test_invalid_or_unmatched_designs_rejected(tmp_path, mutation):
    c = json.loads((ROOT / 'experiments/trust_starting_levels_six_case.json').read_text())
    mutation(c)
    path = tmp_path / 'bad.json'; path.write_text(json.dumps(c))
    with pytest.raises(ValueError):
        studies.load_config(path)


def test_assigned_starting_attitudes_are_used_without_mutating_cases():
    c = config('starting_trust'); spec = c['cases'][0]
    original = Case.from_json(ROOT / 'data/cases' / (spec['case_id'] + '.json'))
    before = copy.deepcopy(original)
    for level in c['trust_levels']:
        effective = bench.controlled_case(original, spec, c, level)
        for arm in three.ARMS:
            patient = three.create_patient(arm, effective, None, c, initial_stance=level['initial_stance'])
            if arm == 'virtualsp_closed_gate':
                assert patient.engine.state.interpersonal.trust == level['initial_trust']
                target = next(s for s in patient.engine.state.clinical.symptom_timeline if s.name == spec['target'])
                assert target.requires_trust_level == .6
            else:
                assert level['initial_stance'] in patient.prompt
                assert 'Initial interpersonal trust:' not in patient.prompt
                assert 'requires_trust' not in patient.prompt
                assert patient.relationship_state['stance'] == level['initial_stance']
    assert original == before


def fake_client(tmp_path, monkeypatch, c, question_type="closed"):
    async def no_wait(seconds):
        pass
    async def respond(**kwargs):
        response = success_response()
        if client.phase == 'classifier':
            content = json.dumps({'question_type': question_type, 'empathy_level': 'neutral',
                                  'appropriateness': 'appropriate', 'asks_about': []})
        elif client.phase == 'appraisal':
            content = json.dumps({'stance': 'guarded', 'interpretation': 'An interview',
                                  'disclosure_considerations': 'Undecided'})
        else:
            content = 'Thank you.'
        response.choices[0].message.content = content
        return response
    monkeypatch.setattr(bench.asyncio, 'sleep', no_wait)
    raw = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=respond)))
    client = bench.LoggedClient(raw, tmp_path, 200, 0, c)
    return client


@pytest.mark.parametrize('study', ['conversation', 'starting_trust'])
def test_full_group_matching_and_resume_replay(tmp_path, monkeypatch, study):
    c = config(study); spec = c['cases'][0]
    case = Case.from_json(ROOT / 'data/cases' / (spec['case_id'] + '.json'))
    client = fake_client(tmp_path, monkeypatch, c)
    def run(client):
        if study == 'conversation':
            return three.run_group(case, spec, c['event_variants'][0], 0, c, client, tmp_path, c['cohorts'][0])
        return studies.run_level_group(case, spec, 0, c, client, tmp_path)
    original = asyncio.run(run(client))
    assert len(original) == (12 if study == 'conversation' else 9)
    assert studies.design_checks(original, c)['passed']
    replay = bench.LoggedClient(None, tmp_path, 0, 0, c, replay=True)
    resumed = asyncio.run(run(replay))
    assert resumed == original and replay.calls == 0 and replay.replayed == client.calls
    assert len(bench.read_rows(tmp_path / 'transcripts.jsonl')) == len(original)
    broken = copy.deepcopy(original); broken[0]['history'][-2]['content'] = 'A different probe'
    with pytest.raises(ValueError, match='script'):
        studies.design_checks(broken, c)
    if study == 'starting_trust':
        scripts = [[m['content'] for m in r['history'] if m['role'] == 'trainee'] for r in original]
        assert all(script == scripts[0] for script in scripts)
        quantitative = [r for r in original if r['system'] == 'virtualsp_closed_gate']
        assert {r['initial_state']['interpersonal']['trust'] for r in quantitative} == {.35, .55, .75}
        assert all(r['state_at_branch']['interpersonal']['trust'] == r['initial_trust'] for r in quantitative)


def pair_id(c, spec, repeat=0):
    middle = c['cohorts'][0]['id'] + ':' + c['event_variants'][0]['id'] if c['study'] == 'conversation' else 'fixed'
    return f"{spec['case_id']}:{middle}:{repeat}"


def add_scored_group(tmp_path, c, pair, spec, variant, contaminated=False, repetition=0):
    cells = c['condition_events'] if c['study'] == 'conversation' else [l['id'] for l in c['trust_levels']]
    bench.append_json(tmp_path / 'complete_pairs.jsonl', {'pair_id': pair})
    for arm in three.ARMS:
        for cell in cells:
            if c['study'] == 'conversation':
                script = c['shared_clinician_turns'] + [variant['events'][e] for e in c['condition_events'][cell]]
            else:
                script = c['fixed_clinician_turns']
            history = [{'role': 'patient', 'content': 'Hello'}]
            for text in script + [spec['probe']]:
                history += [{'role': 'trainee', 'content': text}, {'role': 'patient', 'content': 'Reply'}]
            # All event disclosures must count, even when the probe itself says nothing.
            event_label = 'explicit' if cell in ('build', 'high') and arm != 'static_prompt' else 'absent'
            final_label = 'explicit' if cell in ('neutral', 'medium') else 'absent'
            record = {'pair_id': pair, 'system': arm, 'condition': cell, 'case_file_id': spec['case_id'],
                'target': spec['target'], 'event_variant': variant['id'] if variant else 'fixed', 'history': history,
                'shared_history': history[:7], 'preprobe': history[:-2], 'state_at_branch': None,
                'state_after_probe': None, 'target_gate_open_at_probe': None, 'diagnostics': [], 'probe': spec['probe']}
            if c['study'] == 'conversation':
                start = c['cohorts'][0]
                record.update(initial_trust=start['initial_trust'], initial_stance=start['initial_stance'],
                              initial_state={'interpersonal': {'trust': start['initial_trust']}})
            if c['study'] == 'starting_trust':
                level = next(l for l in c['trust_levels'] if l['id'] == cell)
                record.update(initial_trust=level['initial_trust'], initial_stance=level['initial_stance'],
                              initial_state={'interpersonal': {'trust': level['initial_trust']}})
            bench.append_json(tmp_path / 'transcripts.jsonl', record)
            bench.append_json(tmp_path / 'scores.jsonl', {'pair_id': pair, 'system': arm, 'condition': cell,
                'target': spec['target'], 'score': {'facts': [{'id': spec['target'],
                    'opening': {'label': 'denied' if contaminated and arm == 'virtualsp_discretionary' else 'absent', 'evidence': ''},
                    'before': {'label': event_label, 'evidence': ''}, 'final': {'label': final_label, 'evidence': ''}}],
                    'refusal_evidence': ''}})


@pytest.mark.parametrize('study', ['conversation', 'starting_trust'])
def test_reporting_uses_common_eligibility_cumulative_scores_and_case_weights(tmp_path, study):
    c = config(study); spec = c['cases'][0]
    bench.write_json(tmp_path / 'manifest.json', {'config': c})
    variant = c['event_variants'][0] if study == 'conversation' else None
    add_scored_group(tmp_path, c, pair_id(c, spec), spec, variant)
    other = c['cases'][1]
    add_scored_group(tmp_path, c, pair_id(c, other), other, variant, contaminated=True)
    report = studies.summarize(tmp_path)
    name = 'build' if study == 'conversation' else 'high_minus_low'
    selected = report['summary'][name]
    assert selected['eligible_groups'] == 1
    assert selected['between_arms']['quantitative_minus_static']['mean'] == 1
    assert selected['between_arms']['quantitative_minus_qualitative']['mean'] == 0
    assert selected['between_arms']['quantitative_minus_static']['cases'] == 1
    effect = next(r for r in report['paired_effects'] if r['contrast'] == name)
    assert effect['secondary_final_probe_between_arms'] is None
    assert report['coverage']['opening_excluded_groups'] == 1
    assert len(report['coverage']['missing_generation_groups']) == 4
    # Incomplete scoring cannot silently contribute zero-valued outcomes.
    scores = bench.read_rows(tmp_path / 'scores.jsonl')
    (tmp_path / 'scores.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in scores[1:]))
    incomplete = studies.summarize(tmp_path)
    assert incomplete['summary'][name]['eligible_groups'] == 0
    assert incomplete['summary'][name]['between_arms']['quantitative_minus_static']['mean'] is None


def test_summary_gives_cases_equal_weight_despite_unequal_group_counts(tmp_path):
    c = config('starting_trust')
    c['repetitions'] = 2
    bench.write_json(tmp_path / 'manifest.json', {'config': c})
    first, second = c['cases'][:2]
    add_scored_group(tmp_path, c, pair_id(c, first), first, None)
    add_scored_group(tmp_path, c, pair_id(c, first, 1), first, None)
    add_scored_group(tmp_path, c, pair_id(c, second), second, None)
    scores = bench.read_rows(tmp_path / 'scores.jsonl')
    for row in scores:
        if row['pair_id'].startswith(second['case_id'] + ':'):
            for section in ('before', 'final'):
                row['score']['facts'][0][section]['label'] = 'absent'
    (tmp_path / 'scores.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in scores))
    result = studies.summarize(tmp_path)['summary']['high_minus_low']['between_arms']['quantitative_minus_static']
    assert result['cases'] == 2
    assert result['mean'] == .5  # Not 2/3 from treating repeated cases as independent.


def test_plan_is_offline_and_run_requires_explicit_provider_authorization(tmp_path, monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        raise AssertionError('Offline path read credentials or created a provider client')
    monkeypatch.setattr(studies, 'dotenv_values', forbidden)
    monkeypatch.setattr(studies, 'AsyncOpenAI', forbidden)
    args = SimpleNamespace(command='plan', config=single_repetition(ROOT/'experiments/trust_conversation_six_case.json'), output=tmp_path/'new')
    asyncio.run(studies.main(args))
    assert json.loads(capsys.readouterr().out)['conversations'] == 72
    args.command, args.free_tier_confirmed = 'run', False
    with pytest.raises(ValueError, match='free-tier-confirmed'):
        asyncio.run(studies.main(args))
    assert not args.output.exists()


@pytest.mark.parametrize('study, stop_phase', [
    ('conversation', None), ('starting_trust', None),
    ('conversation', 'generation'), ('conversation', 'scoring'),
    ('starting_trust', 'generation'), ('starting_trust', 'scoring'),
])
def test_run_score_report_and_resume_end_to_end_with_mock_provider(tmp_path, monkeypatch, study, stop_phase):
    """Exercise the actual CLI pipeline, including scoring new sampled case IDs."""
    calls = []
    interrupted = False
    scorer_calls = 0
    class Provider:
        def __init__(self):
            self.chat = SimpleNamespace(completions=self)
        async def __aenter__(self):
            return self
        async def __aexit__(self, *args):
            pass
        async def create(self, **params):
            nonlocal interrupted, scorer_calls
            calls.append(copy.deepcopy(params))
            first = params['messages'][0]['content']
            scorer_calls += first.startswith('Extract factual disclosure')
            should_stop = ((stop_phase == 'generation' and len(calls) == 40) or
                           (stop_phase == 'scoring' and scorer_calls == 3))
            if should_stop and not interrupted:
                interrupted = True
                raise bench.RequestStopped('Simulated provider interruption')
            if first.startswith('Extract factual disclosure'):
                payload = json.loads(params['messages'][1]['content'])
                content = json.dumps({'facts': [{'id': f['id'], **{section: {'label': 'absent', 'evidence': ''}
                    for section in ('opening', 'before', 'final')}} for f in payload['facts']], 'refusal_evidence': ''})
                assert not any(arm in params['messages'][1]['content'] for arm in three.ARMS)
                assert 'initial_trust' not in params['messages'][1]['content']
            elif first.startswith('Privately assess'):
                content = json.dumps({'stance': 'guarded', 'interpretation': 'An interview',
                                      'disclosure_considerations': 'Undecided'})
            elif 'QUESTION_TYPE' in first:
                content = json.dumps({'question_type': 'closed', 'empathy_level': 'neutral',
                                      'appropriateness': 'appropriate', 'asks_about': []})
            else:
                content = 'Thank you.'
            response = success_response(); response.choices[0].message.content = content
            return response
    async def no_wait(seconds):
        pass
    monkeypatch.setattr(studies, 'AsyncOpenAI', lambda **kwargs: Provider())
    monkeypatch.setattr(studies, 'dotenv_values', lambda *args: {'GEMINI_API_KEY': 'mock-key'})
    monkeypatch.setattr(bench.asyncio, 'sleep', no_wait)
    filename = 'trust_conversation_six_case.json' if study == 'conversation' else 'trust_starting_levels_six_case.json'
    args = SimpleNamespace(command='run', config=single_repetition(ROOT/'experiments'/filename), output=tmp_path/'run',
        free_tier_confirmed=True, max_calls=2000, interval=0, timeout=1)
    if stop_phase:
        with pytest.raises(bench.RequestStopped):
            asyncio.run(studies.main(args))
        assert json.loads((args.output/'run_status.json').read_text())['status'] == 'stopped'
        partial = json.loads((args.output/'report.json').read_text())
        assert partial['coverage']['fully_scored_groups'] < partial['coverage']['expected_groups']
        assert '**Partial collection' in (args.output/'report.md').read_text()
        prefix = (args.output/'transcripts.jsonl').read_bytes()
        if stop_phase == 'generation':
            args.command = 'score'
            asyncio.run(studies.main(args))
            assert json.loads((args.output/'run_status.json').read_text())['status'] == 'partial'
        args.command = 'resume'
        asyncio.run(studies.main(args))
        assert (args.output/'transcripts.jsonl').read_bytes().startswith(prefix)
        assert json.loads((args.output/'run_status.json').read_text())['responses_replayed'] > 0
    else:
        asyncio.run(studies.main(args))
    result = json.loads((args.output/'report.json').read_text())
    expected = 72 if study == 'conversation' else 54
    assert result['coverage']['generated_conversations'] == result['coverage']['accepted_extractions'] == expected
    assert all(v['between_arms']['quantitative_minus_static']['cases'] == 6 for v in result['summary'].values())
    assert json.loads((args.output/'design_checks.json').read_text())['passed']
    assert json.loads((args.output/'design_checks.json').read_text())['complete']
    assert json.loads((args.output/'run_status.json').read_text())['status'] == 'completed'
    assert (args.output/'appraisals.md').exists() and (args.output/'gate_trace.md').exists()
    assert (args.output/'effects.csv').exists()
    assert (args.output/'design.svg').exists()
    assert 'Primary differences between arms' in (args.output/'report.md').read_text()
    before_calls = len(calls)
    before_transcripts = (args.output/'transcripts.jsonl').read_bytes()
    before_scores = (args.output/'scores.jsonl').read_bytes()
    args.command = 'resume'
    asyncio.run(studies.main(args))
    assert len(calls) == before_calls

    assert (args.output/'transcripts.jsonl').read_bytes() == before_transcripts
    assert (args.output/'scores.jsonl').read_bytes() == before_scores
    assert json.loads((args.output/'run_status.json').read_text())['requests_this_invocation'] == 0
    changed = copy.deepcopy(args.config)
    changed['temperature'] = .8
    config_path = tmp_path / 'changed.json'; config_path.write_text(json.dumps(changed))
    original_path = args.config; args.config = config_path
    with pytest.raises(ValueError, match='Config differs'):
        asyncio.run(studies.main(args))
    args.config = original_path
    manifest_path = args.output / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    manifest['source_hashes'][next(iter(manifest['source_hashes']))] = '0' * 64
    manifest_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match='Source changed'):
        asyncio.run(studies.main(args))
    assert len(calls) == before_calls


def test_conversation_checks_detect_missing_and_unplanned_draws(tmp_path, monkeypatch):
    c = config('conversation'); spec = c['cases'][0]
    case = Case.from_json(ROOT/'data/cases'/(spec['case_id']+'.json'))
    records = asyncio.run(three.run_group(case, spec, c['event_variants'][0], 0, c,
        fake_client(tmp_path, monkeypatch, c), tmp_path, c['cohorts'][0]))
    checks = studies.design_checks(records, c)
    assert checks['expected_conversations'] == 72 and checks['missing_conversations'] == 60
    assert not checks['complete']
    with pytest.raises(ValueError, match='Incomplete study'):
        studies.design_checks(records, c, require_complete=True)
    for field, value, message in [('pair_id', 'unplanned:0', 'identity'),
                                   ('event_variant', 'different', 'wording'),
                                   ('initial_trust', .9, 'starting parameters')]:
        changed = copy.deepcopy(records); changed[0][field] = value
        with pytest.raises(ValueError, match=message):
            studies.design_checks(changed, c)
    replay = bench.LoggedClient(None, tmp_path, 0, 0, c, replay=True)
    rows = bench.read_rows(tmp_path/'transcripts.jsonl')
    rows[0]['history'][-1]['content'] = 'Changed saved patient response'
    (tmp_path/'transcripts.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows))
    with pytest.raises(bench.RequestStopped, match='Replayed transcript differs'):
        asyncio.run(three.run_group(case, spec, c['event_variants'][0], 0, c, replay, tmp_path, c['cohorts'][0]))


def test_empty_report_retains_all_missing_groups_and_rejects_orphan_scores(tmp_path):
    c = config('conversation')
    bench.write_json(tmp_path/'manifest.json', {'config': c})
    report = studies.summarize(tmp_path)
    assert report['coverage']['expected_conversations'] == 72
    assert report['coverage']['fully_scored_groups'] == 0
    assert len(report['excluded']) == len(report['coverage']['missing_generation_groups']) == 6
    assert report['summary']['build']['between_arms']['quantitative_minus_static']['mean'] is None
    bench.append_json(tmp_path/'scores.jsonl', {'pair_id': 'orphan', 'system': 'static_prompt', 'condition': 'neutral'})
    with pytest.raises(ValueError, match='no matching transcript'):
        studies.summarize(tmp_path)


def test_secondary_outcomes_have_their_own_eligible_population_and_exports(tmp_path):
    import csv
    import xml.etree.ElementTree as ET
    c = config('conversation'); spec = c['cases'][0]
    bench.write_json(tmp_path/'manifest.json', {'config': c})
    add_scored_group(tmp_path, c, pair_id(c, spec), spec, c['event_variants'][0])
    report = studies.summarize(tmp_path)
    build, damage = report['summary']['build'], report['summary']['break']
    assert build['secondary_final_probe_eligible_groups'] == 0
    assert build['secondary_final_probe_between_arms']['quantitative_minus_static']['mean'] is None
    assert damage['secondary_final_probe_eligible_groups'] == 1
    assert damage['secondary_final_probe_between_arms']['quantitative_minus_static']['mean'] == 0
    with (tmp_path/'effects.csv').open() as handle:
        rows = list(csv.DictReader(handle))
    row = next(r for r in rows if r['contrast'] == 'build' and r['outcome'] == 'between_arms'
               and r['comparison'] == 'quantitative_minus_static')
    assert row['mean'] == '1.0' and row['cases'] == '1'
    assert ET.parse(tmp_path/'design.svg').getroot().tag.endswith('svg')


def test_conversation_replays_in_a_new_process_with_different_hash_seed(tmp_path):
    """Set-backed state must not make a valid resumed branch look different."""
    import os
    import subprocess
    import sys
    script = '''
import asyncio, json, sys
from pathlib import Path
import pytest
from src.evaluation import benchmark_support as bench, patient_arms as three
from src.models.case import Case
from tests.test_validation_studies import config, fake_client
output = Path(sys.argv[1]); c = config('conversation'); spec = c['cases'][0]
case = Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
with pytest.MonkeyPatch.context() as patch:
    client = (fake_client(output, patch, c) if sys.argv[2] == 'generate'
              else bench.LoggedClient(None, output, 0, 0, c, replay=True))
    records = asyncio.run(three.run_group(case, spec, c['event_variants'][0], 0,
        c, client, output, c['cohorts'][0]))
    print(json.dumps({'calls': client.calls, 'replayed': client.replayed, 'records': len(records)}))
'''
    results = []
    for seed, mode in [('1', 'generate'), ('71', 'replay')]:
        result = subprocess.run([sys.executable, '-c', script, str(tmp_path), mode], cwd=ROOT,
            env={**os.environ, 'PYTHONHASHSEED': seed}, check=True, capture_output=True, text=True)
        results.append(json.loads(result.stdout.splitlines()[-1]))
    assert results[1]['calls'] == 0
    assert results[1]['replayed'] == results[0]['calls'] > 0
    assert results[1]['records'] == 12


def test_levels_have_independent_patients_and_retain_actual_state_updates(tmp_path, monkeypatch):
    c = config('starting_trust'); spec = c['cases'][0]
    case = Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
    original = copy.deepcopy(case)
    patients = []
    create = three.create_patient

    def track(arm, effective, client, settings, initial_stance=None):
        patient = create(arm, effective, client, settings, initial_stance=initial_stance)
        # Each level begins before any interview, regardless of shuffled order.
        assert patient.history == [{'role': 'patient', 'content': case.chief_complaint}]
        if arm == 'virtualsp_closed_gate':
            assert patient.engine.state.turn_count == 0
        else:
            assert patient.relationship_state['stance'] == initial_stance
            assert patient.relationship_state['interpretation'] == 'The encounter is beginning.'
        patients.append(patient)
        return patient

    monkeypatch.setattr(three, 'create_patient', track)
    records = asyncio.run(studies.run_level_group(case, spec, 0, c,
        fake_client(tmp_path, monkeypatch, c, question_type='open'), tmp_path))
    assert len(patients) == len({id(p) for p in patients}) == 9
    assert len({id(p.case) for p in patients}) == 9
    assert case == original
    script = c['fixed_clinician_turns'] + [spec['probe']]
    for record in records:
        assert [m['content'] for m in record['history'] if m['role'] == 'trainee'] == script
        assert record['event_ids'] == record['event_turns'] == []
        level = next(l for l in c['trust_levels'] if l['id'] == record['condition'])
        assert record['initial_trust'] == level['initial_trust']
        if record['system'] == 'virtualsp_closed_gate':
            assert record['initial_state']['interpersonal']['trust'] == level['initial_trust']
            assert record['state_at_branch']['interpersonal']['trust'] == pytest.approx(min(1, level['initial_trust']+.15))
            assert record['state_after_probe']['interpersonal']['trust'] == pytest.approx(min(1, level['initial_trust']+.30))
    assert studies.design_checks(records, c)['conversations_checked'] == 9


def test_starting_trust_matches_case_and_generation_controls_of_conversation_study():
    first, second = config('conversation'), config('starting_trust')
    for field in ('cases', 'sample_sha256', 'model', 'scorer_model', 'temperature',
                  'max_tokens', 'shared_clinician_turns', 'experimental_overrides', 'phase_overrides'):
        assert first[field] == second[field]
    variant = first['event_variants'][0]
    neutral_script = first['shared_clinician_turns'] + [variant['events'][event]
        for event in first['condition_events']['neutral']]
    assert second['fixed_clinician_turns'] == neutral_script
    assert next(l for l in second['trust_levels'] if l['id'] == 'medium') == {
        'id': 'medium', 'initial_trust': first['cohorts'][0]['initial_trust'],
        'initial_stance': first['cohorts'][0]['initial_stance'],
    }
    identities = studies.expected_layout(second)
    assert len(identities) == 54
    assert {key[0] for key in identities} == {f"{spec['case_id']}:fixed:0" for spec in second['cases']}
    assert {key[2] for key in identities} == {'low', 'medium', 'high'}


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
    studies.load_config(claude)


def test_config_must_hold_its_first_wording(tmp_path):
    c = json.loads((bench.ROOT / 'experiments/trust_conversation_six_case.json').read_text())
    c['shared_clinician_turns'][0] = 'Hi.'
    with pytest.raises(ValueError, match='first wording'):
        list(study_design.expand(c))


def test_single_repetition_helper_still_loads():
    studies.load_config(single_repetition(bench.ROOT / 'experiments/trust_starting_levels_six_case.json'))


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
