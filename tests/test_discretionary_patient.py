"""The new research policy must not silently exercise the old trust gate."""
import asyncio
import copy
import json
from types import SimpleNamespace

import pytest

from src.evaluation.discretionary_patient import AppraisalError, DiscretionaryPatient, parse_appraisal
from src.evaluation import benchmark_support as benchmark
from src.models.case import Case


def test_appraisal_requires_textual_state_without_numeric_fields():
    state = {"stance": "still guarded", "interpretation": "the clinician changed topics",
             "disclosure_considerations": "unsure whether to explain more"}
    assert parse_appraisal('```json\n' + json.dumps(state) + '\n```') == state
    for invalid in ('{}', '{"trust": 0.9}', 'not JSON', json.dumps({**state, "stance": 0.9})):
        with pytest.raises(AppraisalError):
            parse_appraisal(invalid)


@pytest.mark.parametrize("system", ["virtualsp", "static_prompt"])
def test_discretionary_patient_always_has_all_facts_and_can_disclose_or_withhold(system):
    case = Case.from_json(benchmark.ROOT / 'data/cases/bell_palsy.json')
    calls = []
    client = SimpleNamespace(phase='patient')
    stance = "initially cautious"
    prompt = benchmark.baseline_prompt(case, stance)

    async def respond(**kwargs):
        calls.append((client.phase, copy.deepcopy(kwargs)))
        if client.phase == 'appraisal':
            content = json.dumps({"stance": "guarded", "interpretation": "I feel dismissed",
                                  "disclosure_considerations": "I will decide how much I want to say"})
        else:
            content = "Sounds are really loud in my right ear."
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    client.chat = SimpleNamespace(completions=SimpleNamespace(create=respond))
    patient = DiscretionaryPatient(system, case, client, 'test', prompt, stance)
    diagnostic = asyncio.run(patient.turn('Have you noticed any changes in your hearing?'))
    # A guarded appraisal cannot block a generated disclosure.
    assert patient.history[-1]['content'] == "Sounds are really loud in my right ear."
    assert len(calls) == (2 if system == 'virtualsp' else 1)
    for _, call in calls:
        encoded = json.dumps(call['messages'])
        assert 'requires_trust' not in encoded
        assert 'Initial interpersonal trust:' not in encoded
    assert all(s.layperson_description in calls[-1][1]['messages'][0]['content'] for s in case.symptoms)
    if system == 'virtualsp':
        assert diagnostic['disclosure_policy'] == 'model_discretion'
        assert diagnostic['guardrails'] == []
        assert not hasattr(patient, 'engine')
    branch = patient.fork()
    branch.relationship_state['stance'] = 'changed'
    branch.history.append({'role': 'patient', 'content': 'changed'})
    assert patient.relationship_state['stance'] != 'changed'
    assert len(patient.history) == 3 and branch.client is patient.client


def test_opening_evidence_cannot_come_from_an_event_reply():
    record = {'score_opening': True,
              'shared_history': [{'role': 'patient', 'content': 'Hello'}],
              'preprobe': [{'role': 'patient', 'content': 'Sounds are loud'}],
              'history': [{'role': 'patient', 'content': 'Yes'}]}
    score = {'facts': [{'id': 'hearing', 'opening': {'label': 'explicit', 'evidence': 'Sounds are loud'},
                       'before': {'label': 'explicit', 'evidence': 'Sounds are loud'},
                       'final': {'label': 'explicit', 'evidence': 'Yes'}}], 'refusal_evidence': ''}
    with pytest.raises(ValueError, match='hearing.opening'):
        benchmark.validate_score(score, record, [{'id': 'hearing'}])



def test_malformed_appraisal_is_redrawn_and_recorded_then_stops_after_three():
    case = Case.from_json(benchmark.ROOT / 'data/cases/bell_palsy.json')
    valid = json.dumps({"stance": "guarded", "interpretation": "neutral", "disclosure_considerations": "unsure"})
    def run(appraisals):
        client = SimpleNamespace(phase='patient')
        async def respond(**kwargs):
            content = appraisals.pop(0) if client.phase == 'appraisal' else "Okay."
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
        client.chat = SimpleNamespace(completions=SimpleNamespace(create=respond))
        patient = DiscretionaryPatient('virtualsp', case, client, 'test', 'prompt', 'cautious')
        return asyncio.run(patient.turn('Hello.'))
    assert run(['{\n * "stance": "x"}', valid])['appraisal_attempts'] == 2
    assert 'appraisal_attempts' not in run([valid])
    with pytest.raises(AppraisalError):
        run(['not JSON'] * 3)
