"""Regression coverage for study discovery through real conversation turns."""

import json
from types import SimpleNamespace

import pytest

from src.classifiers.classifier import UtteranceClassifier
from src.engine.engine import DialogueEngine
from src.models.case import Case
from src.study_requests import matching_studies, unspecified_request


@pytest.mark.parametrize('message,expected', [
    ('Order MRI brain', ['MRI Brain', 'MRI Brain (DWI Sequence)']),
    ('Order CBC and BMP', ['CBC', 'BMP']),
    ('Check complete blood count and basic metabolic panel', ['CBC', 'BMP']),
    ('Order labs', []),
    ('Get blood work', []),
    ('Get imaging', []),
    ('Check glucose', []),
    ('Order CTA head and neck', ['CTA Head/Neck']),
    ('Order CT angiography', ['CTA Head/Neck']),
    ('Order CT', ['CT Head (non-contrast)']),
    ('Order coagulation studies', ['Coagulation']),
    ('Check INR and cholesterol', ['Coagulation', 'Lipid Panel']),
    ('Order CBC labs', ['CBC']),
    ('Send a CMP', ['BMP']),
    ('Get a gen chem and a chem 7', ['BMP']),
    ('Check a chem panel and electrolytes', ['BMP']),
    ('Order a comprehensive metabolic panel', ['BMP']),
    ('Order chem7 and CBC', ['CBC', 'BMP']),
    ('Draw a blood test', []),
    ('Send some bloods', []),
    ('Did you study chemistry?', []),
    ('Get an MRI scan', ['MRI Brain', 'MRI Brain (DWI Sequence)']),
    ('Get a CT chest', []),
    ('Show the MRIs', ['MRI Brain', 'MRI Brain (DWI Sequence)']),
    ('I am a doctor. Does it affect your vision?', []),
    ('', []),
])
def test_brainstem_requests(message, expected):
    case = Case.from_json('data/cases/brainstem_stroke.json')
    assert matching_studies(message, case.available_studies) == expected


@pytest.mark.parametrize('case_id,message,expected', [
    ('tia_vertebrobasilar', 'Order an MRA', ['MRA Head and Neck']),
    ('guillain_barre', 'Order a lumbar puncture', ['Cerebrospinal Fluid (CSF) Analysis']),
    ('myasthenia_gravis', 'Check acetylcholine receptor antibodies', ['AChR Antibody Panel', 'AChR Antibodies']),
    ('seizure_new_onset', 'Get an EEG', ['Electroencephalogram (EEG)']),
    ('friedrich_ataxia', 'Get an ECG', ['12-Lead EKG', '12-Lead Electrocardiogram (EKG)']),
    ('tabes_dorsalis', 'Check RPR', ['Syphilis Serology (Serum and CSF)']),
])
def test_case_specific_aliases(case_id, message, expected):
    case = Case.from_json(f'data/cases/{case_id}.json')
    assert matching_studies(message, case.available_studies) == expected


class PlainGenerator:
    async def generate(self, **kwargs):
        return 'Okay.', []


@pytest.mark.asyncio
async def test_multiple_requests_persist_and_notify_only_once():
    engine = DialogueEngine(UtteranceClassifier(), PlainGenerator(), rag_enabled=False)
    engine.initialize_session(Case.from_json('data/cases/brainstem_stroke.json'))
    first = await engine.process_turn('Order CBC and BMP')
    assert first.discovered_studies == ['CBC', 'BMP']
    assert first.discovered_study == 'CBC'  # Existing clients keep the first result.
    assert engine.state.clinical.discovered_studies == {'CBC', 'BMP'}
    repeat = await engine.process_turn('Order CBC and BMP')
    assert repeat.discovered_studies == []
    assert repeat.discovered_study is None
    unavailable = await engine.process_turn('Check glucose')
    assert unavailable.discovered_studies == []
    assert engine.state.clinical.discovered_studies == {'CBC', 'BMP'}


@pytest.mark.asyncio
@pytest.mark.parametrize('message,expected', [
    ('Check glucose', 'glucose'),
    ('Order CTA head and neck', 'CTA'),
    ('Order coagulation studies', 'coagulation'),
    ('Get an MRI scan', 'MRI'),
    ('Order CT angiography', 'CTA'),
])
async def test_classifier_and_discovery_share_aliases(message, expected):
    result = await UtteranceClassifier().classify(message)
    assert result.is_imaging_request
    assert result.requested_imaging_type == expected


def test_anatomical_scopes_for_multiple_modalities():
    available = {'imaging': [{'name': name} for name in (
        'CT Head', 'CT Chest', 'MRI Brain', 'MRI Lumbar Spine',
    )]}
    assert matching_studies('Order CT chest and MRI brain', available) == ['CT Chest', 'MRI Brain']


def test_api_returns_all_results_and_restores_discovery(monkeypatch):
    from fastapi.testclient import TestClient
    from src.api import main as api

    monkeypatch.setattr(api, 'engine_for', lambda *args, **kwargs: DialogueEngine(
        UtteranceClassifier(), PlainGenerator(), rag_enabled=False,
    ))
    client = TestClient(api.app)
    start = client.post('/api/session/start', json={'case_id': 'brainstem_stroke'})
    assert start.status_code == 200
    token = start.json()['session']
    initial = client.post('/api/session/studies', json={'session': token})
    assert initial.json() == {'labs': [], 'imaging': []}
    turn = client.post('/api/session/turn', json={
        'session': token, 'trainee_utterance': 'Order CBC and BMP',
    })
    assert turn.status_code == 200
    assert turn.json()['discovered_studies'] == ['CBC', 'BMP']
    assert turn.json()['discovered_study'] == 'CBC'
    studies = client.post('/api/session/studies', json={'session': turn.json()['session']})
    assert studies.status_code == 200
    assert [study['name'] for study in studies.json()['labs']] == ['CBC', 'BMP']
    assert studies.json()['imaging'] == []


@pytest.mark.parametrize('message,expected', [
    ('Order labs', 'labs'), ('Can we get some bloodwork?', 'labs'), ('Get imaging', 'imaging'),
    ('Order CBC labs', None), ('Get an MRI scan', None), ('Order a CBC and a scan', 'imaging'), ('Hello', None),
])
def test_generic_request_names_its_category_without_ordering(message, expected):
    assert unspecified_request(message) == expected


def llm_classifier(monkeypatch, reply):
    """An LLM classifier whose model returns reply; the prompts it sends are collected."""
    prompts = []
    async def create(client, **params):
        prompts.append(params['messages'][0]['content'])
        content = json.dumps({'question_type': 'closed', 'empathy_level': 'neutral',
                              'appropriateness': 'appropriate', 'asks_about': [], **reply})
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])
    monkeypatch.setattr('src.classifiers.classifier.create_chat_completion', create)
    return UtteranceClassifier(llm_client=object(), provider='openai', model='test'), prompts


@pytest.mark.asyncio
async def test_llm_judges_study_orders_and_unknown_names_are_dropped(monkeypatch):
    classifier, prompts = llm_classifier(monkeypatch, {'requests_studies': ['BMP', 'PET scan'],
                                                       'unspecified_study_request': 'imaging'})
    result = await classifier.classify("Let's check your sodium and get some imaging",
                                       available_studies={'labs': ['CBC', 'BMP'], 'imaging': ['MRI Brain']})
    assert result.requested_studies == ['BMP'] and result.unspecified_study_request == 'imaging'
    assert 'Labs: CBC; BMP' in prompts[0] and 'Imaging: MRI Brain' in prompts[0]


@pytest.mark.asyncio
async def test_prompt_without_studies_is_unchanged(monkeypatch):
    classifier, prompts = llm_classifier(monkeypatch, {'requests_studies': ['CBC']})
    result = await classifier.classify('Order a CBC', symptom_topics={'rash': 'a rash'})
    assert 'requests_studies' not in prompts[0] and 'Studies available' not in prompts[0]
    assert prompts[0] == UtteranceClassifier.CLASSIFICATION_PROMPT.format(
        context='', patient_last_statement='', trainee_utterance='Order a CBC', symptom_topics='- rash: a rash')
    assert result.requested_studies is None and result.requested_imaging_type == 'CBC'


@pytest.mark.asyncio
async def test_engine_orders_only_what_the_llm_judged_ordered(monkeypatch):
    classifier, _ = llm_classifier(monkeypatch, {'requests_studies': [], 'unspecified_study_request': None})
    engine = DialogueEngine(classifier, PlainGenerator(), rag_enabled=False)
    engine.initialize_session(Case.from_json('data/cases/brainstem_stroke.json'))
    result = await engine.process_turn('My brother had a CT last year')  # a mention, not an order
    assert result.discovered_studies == [] and result.unspecified_study_request is None


@pytest.mark.asyncio
async def test_generic_request_without_llm_asks_which_test():
    engine = DialogueEngine(UtteranceClassifier(), PlainGenerator(), rag_enabled=False)
    engine.initialize_session(Case.from_json('data/cases/brainstem_stroke.json'))
    result = await engine.process_turn('Can we order some labs?')
    assert result.discovered_studies == [] and result.unspecified_study_request == 'labs'
