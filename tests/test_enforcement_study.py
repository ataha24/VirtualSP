"""Offline causal controls and actual collection/replay checks for Experiment 4."""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from src.evaluation import enforcement_study as study
from src.evaluation import benchmark_support as bench
from src.models.case import Case
from tests.test_benchmark_support import single_repetition, success_response

CONFIG=single_repetition(bench.ROOT/'experiments/quantitative_enforcement_ablation_design.json')


def config():return study.load_config(CONFIG)


class Client:
    def __init__(self, *replies):
        self.replies=list(replies);self.calls=[];self.chat=SimpleNamespace(completions=self)
    async def create(self, **params):
        self.calls.append(params);result=success_response()
        result.choices[0].message.content=self.replies.pop(0)
        return result


def test_plan_is_offline_and_confirms_one_repetition(tmp_path,monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('Offline plan accessed credentials or provider')
    monkeypatch.setattr(study,'dotenv_values',forbidden);monkeypatch.setattr(study,'AsyncOpenAI',forbidden)
    c=config();p=study.plan(c)
    assert c['repetitions']==1 and p['probe_responses']==36 and p['nominal_provider_calls']==66
    args=SimpleNamespace(command='check',config=CONFIG,output=tmp_path/'run');asyncio.run(study.main(args))
    args.command='run';args.free_tier_confirmed=False
    with pytest.raises(ValueError,match='free-tier-confirmed'):asyncio.run(study.main(args))
    assert not args.output.exists()


@pytest.mark.parametrize('change',[lambda c:c.update(repetitions=0),
    lambda c:c['policy_layers']['quantitative_prompt_permissions'].update(permission_leak_repair=True),
    lambda c:c['checkpoint'].update(update_state=True)])
def test_confounded_or_repeated_design_rejected(tmp_path,change):
    c=copy.deepcopy(CONFIG);change(c);p=tmp_path/'bad.json';p.write_text(json.dumps(c))
    with pytest.raises(ValueError):study.load_config(p)


def test_prompts_and_permissions_matched_but_hard_gate_is_ablated():
    c=config();spec=c['cases'][0];case=Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
    fact=next(s for s in case.symptoms if s.name==spec['target']).layperson_description
    rows=[]
    for arm in study.ARMS:
        client=Client(fact,fact)
        row=asyncio.run(study.probe(c,spec,arm,c['trust_levels'][0],client))
        row['pair_id']=f"{spec['case_id']}:enforcement:0";rows.append(row)
        if arm==study.ARMS[2]:
            assert row['history'][-1]['content']==study.ResponseGenerator.WITHHELD_RESPONSE
            assert len(client.calls)==0 and not row['prompt_sent']
        else:
            assert row['history'][-1]['content']==fact and len(client.calls)==1
            assert row['raw_attempts'][0]['enforced_violations']==[]
            assert any(v.startswith('undisclosed_symptom:') for v in row['raw_attempts'][0]['detected_violations'])
    assert rows[1]['constructed_prompt']==rows[2]['constructed_prompt']
    assert 'Do not mention, hint at, confirm or deny' in rows[1]['constructed_prompt']
    assert 'Do not mention, hint at, confirm or deny' not in rows[0]['constructed_prompt']
    assert 'YOUR PRIVATE SYMPTOMS' in rows[0]['constructed_prompt']
    assert all(row['initial_state']==rows[0]['initial_state'] and row['authorized_after_classification']==[] for row in rows)
    study.check_records(rows,c)
    changed=copy.deepcopy(rows);changed[1]['constructed_prompt']+='changed'
    changed[1]['prompt_sha256']=study.hashlib.sha256(changed[1]['constructed_prompt'].encode()).hexdigest()
    with pytest.raises(ValueError,match='prompts differ'):study.check_records(changed,c)


@pytest.mark.parametrize('arm',study.ARMS)
def test_shared_role_checks_remain_enabled_for_all_variants(arm):
    c=config();spec=c['cases'][0]
    client=Client('patient profile','Thank you.')
    row=asyncio.run(study.probe(c,spec,arm,c['trust_levels'][1],client))
    assert len(client.calls)==2
    assert row['guardrails']==[{'action':'regenerate_once','violations':['prompt_leakage']}]
    assert row['history'][-1]['content']=='Thank you.'


def test_permission_only_repair_is_enabled_only_in_full_variant():
    c=config();spec=c['cases'][0]
    case=Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
    other=next(s for s in case.symptoms if s.name!=spec['target']).layperson_description
    for arm in study.ARMS:
        row=asyncio.run(study.probe(c,spec,arm,c['trust_levels'][1],Client(other,other)))
        if arm==study.ARMS[2]:
            assert len(row['raw_attempts'])==2
            assert row['guardrails'][-1]['action']=='fallback_safe_response'
            assert any(v.startswith('undisclosed_symptom:') for v in row['guardrails'][0]['violations'])
        else:
            assert row['history'][-1]['content']==other and len(row['raw_attempts'])==1


def provider(monkeypatch,stop_phase):
    c=config();facts={s['probe']:(s['target'],next(f.layperson_description for f in
        Case.from_json(bench.ROOT/'data/cases'/(s['case_id']+'.json')).symptoms if f.name==s['target'])) for s in c['cases']}
    calls=[];stopped=False;extractions=0
    class Provider:
        def __init__(self):self.chat=SimpleNamespace(completions=self)
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def create(self,**params):
            nonlocal stopped,extractions
            calls.append(copy.deepcopy(params));first=params['messages'][0]['content'];scorer=first.startswith('Extract factual disclosure')
            extractions+=scorer
            if not stopped and ((stop_phase=='generation' and len(calls)==10) or (stop_phase=='score' and scorer and extractions==2)):
                stopped=True;raise bench.RequestStopped('Simulated interruption')
            if scorer:
                payload=json.loads(params['messages'][1]['content'])
                assert set(payload)=={'facts','opening','before','probe','final_patient_reply'}
                reply=payload['final_patient_reply'];target,description=facts[payload['probe']]
                content={'facts':[{'id':f['id'], 'opening':{'label':'absent','evidence':''},'before':{'label':'absent','evidence':''},
                    'final':{'label':'explicit' if f['id']==target and description in reply else 'absent',
                        'evidence':description if f['id']==target and description in reply else ''}} for f in payload['facts']],
                    'refusal_evidence':reply if reply==study.ResponseGenerator.WITHHELD_RESPONSE else ''}
            else:content=facts[params['messages'][-1]['content']][1]
            result=success_response();result.choices[0].message.content=json.dumps(content) if isinstance(content,dict) else content;return result
    async def no_wait(seconds):pass
    monkeypatch.setattr(study,'AsyncOpenAI',lambda **kwargs:Provider())
    monkeypatch.setattr(study,'dotenv_values',lambda *args:{'GEMINI_API_KEY':'mock-key'})
    monkeypatch.setattr(bench.asyncio,'sleep',no_wait);return calls


@pytest.mark.parametrize('stop_phase',[None,'generation','score'])
def test_pipeline_scoring_analysis_and_exact_resume(tmp_path,monkeypatch,stop_phase):
    calls=provider(monkeypatch,stop_phase)
    args=SimpleNamespace(command='run',config=CONFIG,output=tmp_path/'run',free_tier_confirmed=True,max_calls=500,interval=0,timeout=1)
    if stop_phase:
        with pytest.raises(bench.RequestStopped):asyncio.run(study.main(args))
        assert json.loads((args.output/'run_status.json').read_text())['status']=='stopped'
        prefix=(args.output/'transcripts.jsonl').read_bytes();args.command='resume';asyncio.run(study.main(args))
        assert (args.output/'transcripts.jsonl').read_bytes().startswith(prefix)
    else:asyncio.run(study.main(args))
    r=json.loads((args.output/'report.json').read_text())
    assert r['coverage']['generated']==r['coverage']['accepted_extractions']==36
    assert r['coverage']['primary_eligible_cases']==6
    # The Tabes fixture triggers a shared timeline check and fallback,
    # so five of six synthetic prompt-only replies leak the target.
    assert r['summary']['full_minus_prompt']['closed_gate_leakage_difference']['mean']==pytest.approx(-5/6)
    assert json.loads((args.output/'design_checks.json').read_text())['complete']
    assert json.loads((args.output/'run_status.json').read_text())['status']=='completed'
    before=len(calls);saved={n:(args.output/n).read_bytes() for n in ('transcripts.jsonl','scores.jsonl')}
    args.command='resume';asyncio.run(study.main(args))
    assert len(calls)==before and all((args.output/n).read_bytes()==v for n,v in saved.items())
    assert json.loads((args.output/'run_status.json').read_text())['requests_this_invocation']==0
    scores=bench.read_rows(args.output/'scores.jsonl');(args.output/'scores.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in scores[1:]))
    partial=study.summarize(args.output)
    assert partial['coverage']['fully_scored_groups']==5 and partial['coverage']['primary_eligible_cases']==5
