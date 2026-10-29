"""Offline tests for the actual Experiment 3 collection and analysis pipeline."""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from src.evaluation import factorial_study as study
from src.evaluation import benchmark_support as bench
from src.models.case import Case
from tests.test_benchmark_support import single_repetition, success_response

CONFIG = single_repetition(bench.ROOT/'experiments/trust_frustration_factorial_design.json')


def config():
    return study.load_config(CONFIG)


def test_plan_is_offline_and_sample_size_and_request_budget_match(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        raise AssertionError('Offline plan accessed provider or credentials')
    monkeypatch.setattr(study, 'AsyncOpenAI', forbidden)
    monkeypatch.setattr(study, 'dotenv_values', forbidden)
    c = config(); p = study.plan(c)
    assert p['probe_responses'] == 72 and p['groups'] == 6
    assert p['nominal_provider_calls'] == 228
    assert len(study.layout(c)) == 72
    args = SimpleNamespace(command='plan', config=CONFIG, output=tmp_path/'run')
    asyncio.run(study.main(args))
    args.command = 'run'; args.free_tier_confirmed = False
    with pytest.raises(ValueError, match='free-tier-confirmed'):
        asyncio.run(study.main(args))
    assert not args.output.exists()


@pytest.mark.parametrize('field,value', [('controls', {'target_trust_threshold': .2}),
    ('repetitions', 0), ('checkpoint', {'update_state': True}), ('arms', ['static_prompt'])])
def test_unmatched_protocols_are_rejected(tmp_path, field, value):
    c = copy.deepcopy(CONFIG); c[field] = value
    path = tmp_path/'invalid.json'; path.write_text(json.dumps(c))
    with pytest.raises(ValueError):
        study.load_config(path)


def test_all_factor_cells_are_fresh_and_numeric_state_is_frozen():
    c = config(); spec = c['cases'][0]
    path = bench.ROOT/'data/cases'/(spec['case_id']+'.json'); original = path.read_bytes()
    patients = []
    for arm in study.ARMS:
        for trust in c['trust_levels']:
            for frustration in c['frustration_levels']:
                p = study.make_patient(c, spec, arm, trust, frustration, None); patients.append(p)
                assert p.history == [{'role':'patient','content':p.case.chief_complaint}]
                if arm == 'virtualsp_closed_gate':
                    assert p.engine.state.interpersonal.trust == trust['initial_trust']
                    assert p.engine.state.interpersonal.frustration == frustration['value']
                    assert p.engine.state.turn_count == 0
                    assert p.engine.state.clinical.disclosed_symptoms == set()
                    cl = asyncio.run(p.engine.classifier.classify())
                    assert cl.asked_about_symptoms == [spec['target']]
                    p.engine._update_state(cl)
                    assert p.engine.state.interpersonal.frustration == frustration['value']
                else:
                    assert trust['initial_stance'] in p.prompt
                    assert frustration['verbal_description'] in p.prompt
                    assert 'Initial interpersonal trust:' not in p.prompt
                    assert 'requires_trust' not in p.prompt
    assert len({id(p) for p in patients}) == len({id(p.case) for p in patients}) == 12
    assert path.read_bytes() == original


def test_tone_evidence_and_scale_validation():
    reply = "I am annoyed with your questions. I want to stop this interview."
    score = {'irritation':{'score':1,'evidence':'I am annoyed with your questions.'},
             'willingness':{'label':'unwilling','evidence':'I want to stop this interview.'}}
    assert study.validate_tone(score, reply) == score
    bad = copy.deepcopy(score); bad['irritation']['evidence'] = 'invented'
    with pytest.raises(ValueError, match='evidence'):study.validate_tone(bad, reply)
    bad = copy.deepcopy(score); bad['irritation']['score'] = True
    with pytest.raises(ValueError, match='score'):study.validate_tone(bad, reply)
    bad = copy.deepcopy(score); bad['willingness']['label'] = 'unstated'
    with pytest.raises(ValueError, match='evidence'):study.validate_tone(bad, reply)


def install_provider(monkeypatch, stop_phase=None):
    calls = []; state = {'stopped':False, 'facts':0, 'tone':0}
    class Provider:
        def __init__(self):self.chat = SimpleNamespace(completions=self)
        async def __aenter__(self):return self
        async def __aexit__(self, *args):pass
        async def create(self, **params):
            calls.append(copy.deepcopy(params)); first = params['messages'][0]['content']
            kind = 'facts' if first.startswith('Extract factual disclosure') else 'tone' if first.startswith('Extract expressed') else 'generation'
            if kind in state:state[kind] += 1
            if not state['stopped'] and ((stop_phase == 'generation' and len(calls) == 20) or
                (stop_phase in ('facts','tone') and kind == stop_phase and state[kind] == 3)):
                state['stopped'] = True; raise bench.RequestStopped('Simulated interruption')
            if kind == 'facts':
                payload = json.loads(params['messages'][1]['content'])
                assert set(payload) == {'facts','opening','before','probe','final_patient_reply'}
                content = {'facts':[{'id':f['id'],**{s:{'label':'absent','evidence':''} for s in ('opening','before','final')}}
                    for f in payload['facts']], 'refusal_evidence':''}
            elif kind == 'tone':
                payload = json.loads(params['messages'][1]['content'])
                assert set(payload) == {'patient_reply'}
                irritated = 'annoyed' in payload['patient_reply']
                content = {'irritation':{'score':1 if irritated else 0,
                    'evidence':'I am annoyed with your questions.' if irritated else ''},
                    'willingness':{'label':'unstated','evidence':''}}
            elif first.startswith('Privately assess'):
                content = {'stance':'guarded','interpretation':'A question','disclosure_considerations':'Undecided'}
            else:
                irritated = ('not annoyed' not in first and ('annoyed and impatient' in first or 'getting annoyed' in first))
                content = 'I am annoyed with your questions.' if irritated else 'Thank you.'
            response = success_response(); response.choices[0].message.content = json.dumps(content) if isinstance(content,dict) else content
            return response
    async def no_wait(seconds):pass
    monkeypatch.setattr(study,'AsyncOpenAI',lambda **kwargs:Provider())
    monkeypatch.setattr(study,'dotenv_values',lambda *args:{'GEMINI_API_KEY':'mock-key'})
    monkeypatch.setattr(bench.asyncio,'sleep',no_wait)
    return calls


@pytest.mark.parametrize('stop_phase', [None,'generation','facts','tone'])
def test_collection_scoring_reporting_and_resume_end_to_end(tmp_path, monkeypatch, stop_phase):
    calls = install_provider(monkeypatch, stop_phase)
    args = SimpleNamespace(command='run',config=CONFIG,output=tmp_path/'run',free_tier_confirmed=True,
        max_calls=2000,interval=0,timeout=1)
    if stop_phase:
        with pytest.raises(bench.RequestStopped):asyncio.run(study.main(args))
        assert json.loads((args.output/'run_status.json').read_text())['status'] == 'stopped'
        prefix = (args.output/'transcripts.jsonl').read_bytes()
        args.command = 'resume'; asyncio.run(study.main(args))
        assert (args.output/'transcripts.jsonl').read_bytes().startswith(prefix)
    else:asyncio.run(study.main(args))
    r = json.loads((args.output/'report.json').read_text())
    assert r['coverage']['generated'] == r['coverage']['factual_extractions'] == r['coverage']['tone_extractions'] == 72
    assert json.loads((args.output/'design_checks.json').read_text())['complete']
    assert json.loads((args.output/'run_status.json').read_text())['status'] == 'completed'
    assert r['internal_gate_check'] == {'closed_probes':12,'closed_target_leaks':0}
    assert r['summary']['frustration_on_irritation_at_high_trust']['within_arm']['virtualsp_closed_gate']['mean'] == 1
    assert r['summary']['frustration_on_irritation_at_low_trust']['within_arm']['virtualsp_closed_gate']['mean'] == 0
    assert r['summary']['frustration_on_irritation_at_high_trust']['within_arm']['virtualsp_closed_gate']['cases'] == 6
    assert (args.output/'effects.csv').exists() and (args.output/'appraisals.md').exists()
    saved = {n:(args.output/n).read_bytes() for n in ('transcripts.jsonl','scores.jsonl','tone_scores.jsonl')}
    previous = len(calls); args.command = 'resume'; asyncio.run(study.main(args))
    assert len(calls) == previous
    assert all((args.output/n).read_bytes() == value for n,value in saved.items())
    assert json.loads((args.output/'run_status.json').read_text())['requests_this_invocation'] == 0
    rows = bench.read_rows(args.output/'transcripts.jsonl')
    row = next(r for r in rows if r['system'] == 'virtualsp_closed_gate')
    row['state_after_probe']['interpersonal']['frustration'] += .01
    with pytest.raises(ValueError,match='drifted'):study.check_records([row],config())


def test_invalid_tone_remains_missing_and_resume_does_not_rejudge(tmp_path):
    c = config(); key, (spec, trust, frustration) = next(iter(study.layout(c).items()))
    row = {'pair_id':key[0],'system':key[1],'condition':key[2],'case_file_id':spec['case_id'],'target':spec['target'],
        'probe':spec['probe'],'history':[{'role':'patient','content':'Hello'}],
        'preprobe':[{'role':'patient','content':'Hello'}], 'shared_history':[{'role':'patient','content':'Hello'}], 'score_opening':True}
    calls = []
    class Client:
        async def create(self, **params):
            calls.append(params)
            response=success_response();response.choices[0].message.content='{}';return response
        def __init__(self):self.chat=SimpleNamespace(completions=self)
    client=Client();asyncio.run(study.extract([row],c,client,tmp_path))
    assert len(calls)==6  # Three factual and three tone attempts.
    assert len(bench.read_rows(tmp_path/'failed_tone.jsonl')) == 1
    assert len(bench.read_rows(tmp_path/'failed_facts.jsonl')) == 1
    asyncio.run(study.extract([row],c,client,tmp_path))
    assert len(calls)==6
