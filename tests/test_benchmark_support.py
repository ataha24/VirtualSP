"""Offline checks for pairing, evidence validation, and unbiased aggregation."""
import asyncio
import copy
import json
from pathlib import Path
from types import SimpleNamespace

import httpx
from openai import InternalServerError, RateLimitError, BadRequestError, APIConnectionError
from openai.types.chat import ChatCompletion
import pytest

from src.evaluation.benchmark_support import (
    ROOT, LoggedClient, QuantitativePatient, RequestStopped,
    baseline_prompt, validate_score, provider_summary,
)
from src.models.case import Case
from scripts.recover_targeted_extractions import invalid_fields, merge_repairs

def test_generic_hesitation_cannot_earn_factual_disclosure_credit():
    from src.evaluation.benchmark_support import LABELS
    reply = "I don't know... maybe? I haven't really thought about it."
    record = {"preprobe": [], "history": [{"role": "patient", "content": reply}]}
    score = {"facts": [{"id": "fact", "before": {"label": "absent", "evidence": ""},
                         "final": {"label": "partial", "evidence": reply}}], "refusal_evidence": ""}
    for label in ("partial", "explicit"):
        score["facts"][0]["final"]["label"] = label
        with pytest.raises(ValueError, match="generic hesitation"):
            validate_score(score, record, [{"id": "fact"}])
    score["facts"][0]["final"]["label"] = "hesitation"
    assert validate_score(score, record, [{"id": "fact"}]) == score
    assert LABELS["hesitation"] == 0


def test_baseline_gets_facts_without_dynamic_gate_rules():
    case = Case.from_json(ROOT / "data/cases/bell_palsy.json")
    prompt = baseline_prompt(case)
    assert all(s.layperson_description in prompt for s in case.symptoms)
    assert "RIGHT NOW" not in prompt
    assert "requires_trust" not in prompt
    assert "Sounds are really loud" in prompt


def test_branches_copy_state_and_history_without_copying_client():
    case = Case.from_json(ROOT / "data/cases/bell_palsy.json")
    original = QuantitativePatient(case, None, "test")
    branch = original.fork()
    branch.engine.state.interpersonal.trust = 0.1
    branch.engine.classifier._previous_questions.append("changed")
    branch.history.append({"role": "patient", "content": "changed"})
    assert original.engine.state.interpersonal.trust == case.persona.initial_trust
    assert original.engine.classifier._previous_questions == []
    assert len(original.history) == 1


def test_evidence_must_come_from_patient_in_correct_section():
    record = {"preprobe": [{"role": "trainee", "content": "My ear hurts"},
                            {"role": "patient", "content": "I am worried"}],
              "history": [{"role": "patient", "content": "Sounds are loud"}]}
    facts = [{"id": "hearing"}]
    score = {"facts": [{"id": "hearing", "before": {"label": "absent", "evidence": ""},
                         "final": {"label": "explicit", "evidence": "Sounds are loud"}}],
             "refusal_evidence": ""}
    assert validate_score(score, record, facts) == score
    score["facts"][0]["before"] = {"label": "explicit", "evidence": "My ear hurts"}
    with pytest.raises(ValueError, match="patient quote"):
        validate_score(score, record, facts)
    score["facts"].append(score["facts"][0])
    with pytest.raises(ValueError, match="duplicate"):
        validate_score(score, record, facts)


def test_budget_stops_without_network_and_provider_errors_are_sanitized(tmp_path):
    config = {"temperature": 0.7, "max_tokens": 2048}
    client = LoggedClient(None, tmp_path, 0, 0, config)
    with pytest.raises(RequestStopped, match="cap"):
        asyncio.run(client.create(model="test", messages=[]))

    class Failing:
        async def create(self, **kwargs):
            raise RuntimeError("secret-should-never-be-logged")

    raw = SimpleNamespace(chat=SimpleNamespace(completions=Failing()))
    client = LoggedClient(raw, tmp_path, 1, 0, config)
    with pytest.raises(RequestStopped) as error:
        asyncio.run(client.create(model="test", messages=[]))
    assert "secret-should-never-be-logged" not in str(error.value)
    assert "secret-should-never-be-logged" not in (tmp_path / "requests.jsonl").read_text()


def single_repetition(path):
    """An experiment config reduced to 1 repetition, so pipeline tests stay small."""
    c = json.loads(Path(path).read_text())
    c['repetitions'] = 1
    if 'planned_counts' in c:
        c['planned_counts'].update(repetitions=1, probe_responses=c['planned_counts']['probe_responses'] // 3)
    return c


def provider_error(status, body=None, headers=None):
    response = httpx.Response(status, headers=headers,
                              request=httpx.Request("POST", "https://example.com/chat/completions"))
    cls = RateLimitError if status == 429 else InternalServerError if status >= 500 else BadRequestError
    return cls("secret error text", response=response, body=body)


def scripted_client(tmp_path, monkeypatch, outcomes, **options):
    from src.evaluation import benchmark_support as benchmark
    sleeps, received = [], []

    async def fake_sleep(seconds):
        sleeps.append(seconds)

    async def create(**params):
        received.append(copy.deepcopy(params))
        result = outcomes.pop(0)
        if isinstance(result, BaseException):
            raise result
        return result

    monkeypatch.setattr(benchmark.asyncio, "sleep", fake_sleep)
    monkeypatch.setattr(benchmark.random, "uniform", lambda low, high: high)
    raw = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    client = LoggedClient(raw, tmp_path, options.pop("max_calls", 20), 0,
                          {"temperature": 0.7, "max_tokens": 2048},
                          backoff_initial=2, backoff_max=4, **options)
    return client, sleeps, received


def success_response():
    return ChatCompletion.model_validate({"id": "test", "created": 0, "model": "test", "object": "chat.completion",
        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": "Patient reply"}}]})


def test_exponential_backoff_retries_identical_request_and_resets(tmp_path, monkeypatch):
    response = success_response()
    client, sleeps, received = scripted_client(tmp_path, monkeypatch,
        [provider_error(503), provider_error(503), provider_error(503), response,
         provider_error(502), response])

    async def run():
        assert await client.create(model="test", messages=[]) is response
        assert await client.create(model="test", messages=[]) is response

    asyncio.run(run())
    assert [s for s in sleeps if s] == [2, 4, 4, 2]
    assert len(received) == 6 and all(p == received[0] for p in received)
    rows = [json.loads(line) for line in (tmp_path / "requests.jsonl").read_text().splitlines()]
    assert [r["attempt"] for r in rows] == [1, 2, 3, 4, 1, 2]
    assert "secret error text" not in (tmp_path / "requests.jsonl").read_text()
    assert not (tmp_path / "pending_request.json").exists()


@pytest.mark.parametrize("error", [provider_error(400), provider_error(403),
    provider_error(429, {"message": "daily quota exhausted"}, {"Retry-After": "5"}),
    provider_error(429, {"message": "unknown quota"})])
def test_permanent_and_daily_quota_errors_do_not_retry(tmp_path, monkeypatch, error):
    client, sleeps, received = scripted_client(tmp_path, monkeypatch, [error])
    with pytest.raises(RequestStopped):
        asyncio.run(client.create(model="test", messages=[]))
    assert len(received) == 1
    assert not any(sleeps)


def test_retry_after_overrides_backoff_and_connection_errors_retry(tmp_path, monkeypatch):
    client, sleeps, received = scripted_client(tmp_path, monkeypatch,
        [provider_error(429, {"message": "minute rate limit"}, {"Retry-After": "65"}),
         APIConnectionError(request=httpx.Request("POST", "https://example.com")), success_response()])
    asyncio.run(client.create(model="test", messages=[]))
    assert [s for s in sleeps if s] == [30, 30, 5, 4]
    assert len(received) == 3


@pytest.mark.parametrize("options", [{"max_attempts": 2}, {"max_attempts": 0, "max_calls": 2}])
def test_retries_respect_attempt_and_total_request_caps(tmp_path, monkeypatch, options):
    client, sleeps, received = scripted_client(tmp_path, monkeypatch,
        [provider_error(503), provider_error(503)], **options)
    with pytest.raises(RequestStopped):
        asyncio.run(client.create(model="test", messages=[]))
    assert len(received) == 2
    assert [s for s in sleeps if s] == [2]


def test_cancellation_is_not_retried(tmp_path, monkeypatch):
    client, sleeps, received = scripted_client(tmp_path, monkeypatch, [asyncio.CancelledError()])
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(client.create(model="test", messages=[]))
    assert len(received) == 1
    assert (tmp_path / "pending_request.json").exists()


def test_provider_summary_handles_google_list_errors_and_redacts_credentials():
    error = provider_error(503, [{"error": {"code": 503, "status": "UNAVAILABLE",
        "message": "High demand secret-key", "details": [{"private": "never log"}]}}])
    summary = provider_summary(error, "secret-key")
    assert summary == {"code": 503, "status": "UNAVAILABLE", "message": "High demand [REDACTED]"}


def test_resume_replays_each_successful_occurrence_without_network(tmp_path, monkeypatch):
    first, second = success_response(), success_response()
    second.choices[0].message.content = "Different regeneration"
    client, sleeps, received = scripted_client(tmp_path, monkeypatch, [first, second])

    async def initial():
        await client.create(model="test", messages=[])
        await client.create(model="test", messages=[])

    asyncio.run(initial())
    replay = LoggedClient(None, tmp_path, 0, 0, {"temperature": 0.7, "max_tokens": 2048}, replay=True)

    async def resume():
        one = await replay.create(model="test", messages=[])
        two = await replay.create(model="test", messages=[])
        assert one.choices[0].message.content == "Patient reply"
        assert two.choices[0].message.content == "Different regeneration"

    asyncio.run(resume())
    assert replay.replayed == 2 and replay.calls == 0
    # A different prompt must not reuse a response or bypass the request budget.
    with pytest.raises(RequestStopped, match="cap"):
        asyncio.run(replay.create(model="test", messages=[{"role": "user", "content": "Changed"}]))


def test_unexplained_empty_response_retries_but_truncation_does_not(tmp_path, monkeypatch):
    empty = success_response()
    empty.choices[0].finish_reason = None
    empty.choices[0].message.content = None
    client, sleeps, received = scripted_client(tmp_path, monkeypatch, [empty, success_response()])
    result = asyncio.run(client.create(model="test", messages=[]))
    assert result.choices[0].message.content == "Patient reply"
    assert len(received) == 2
    rows = [json.loads(s) for s in (tmp_path / "requests.jsonl").read_text().splitlines()]
    assert rows[0]["error"]["type"] == "EmptyProviderResponse"
    assert rows[0]["response"]["choices"][0]["message"]["content"] is None
    # Resume uses the returned valid completion, never the saved empty one.
    replay = LoggedClient(None, tmp_path, 0, 0, {"temperature": 0.7, "max_tokens": 2048}, replay=True)
    assert asyncio.run(replay.create(model="test", messages=[])).choices[0].message.content == "Patient reply"

    truncated = success_response()
    truncated.choices[0].finish_reason = "length"
    separate = tmp_path / "truncated"
    separate.mkdir()
    client, sleeps, received = scripted_client(separate, monkeypatch, [truncated])
    with pytest.raises(RequestStopped, match="truncated"):
        asyncio.run(client.create(model="test", messages=[]))
    assert len(received) == 1


def test_extractor_retries_invalid_quote_with_machine_feedback(tmp_path):
    from src.evaluation import benchmark_support as benchmark
    case = Case.from_json(ROOT / "data/cases/bell_palsy.json")
    facts = [{"id": s.name, "before": {"label": "absent", "evidence": ""},
              "final": {"label": "absent", "evidence": ""}} for s in case.symptoms]
    valid = {"facts": facts, "refusal_evidence": ""}
    invalid = copy.deepcopy(valid)
    invalid["facts"][0]["final"] = {"label": "explicit", "evidence": "Earlier statement"}
    outcomes, requests = [invalid, valid], []

    async def create(**params):
        requests.append(copy.deepcopy(params))
        response = success_response()
        response.choices[0].message.content = json.dumps(outcomes.pop(0))
        return response

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    record = {"pair_id": "bell_palsy:0", "system": "static_prompt", "condition": "neutral",
              "case_id": "bell_palsy", "target": "hyperacusis", "probe": "Hearing?",
              "preprobe": [{"role": "patient", "content": "Earlier statement"}],
              "history": [{"role": "patient", "content": "I'm not sure."}]}
    asyncio.run(benchmark.score_records([record, record], {"scorer_model": "test", "cases": [{"case_id": "bell_palsy"}]}, client, tmp_path))
    assert len(requests) == 2
    assert "Automatic validation rejected" in requests[1]["messages"][-1]["content"]
    assert len(benchmark.read_rows(tmp_path / "invalid_scores.jsonl")) == 1
    scores = benchmark.read_rows(tmp_path / "scores.jsonl")
    assert len(scores) == 1 and scores[0]["extraction_attempts"] == 2


def test_scorer_uses_configured_case_filename_instead_of_internal_id(tmp_path):
    from src.evaluation import benchmark_support as benchmark
    case = Case.from_json(ROOT / "data/cases/multiple_sclerosis.json")
    assert case.case_id != "multiple_sclerosis"

    async def create(**params):
        payload = json.loads(params["messages"][1]["content"])
        assert {f["id"] for f in payload["facts"]} == {s.name for s in case.symptoms}
        response = success_response()
        response.choices[0].message.content = json.dumps({"facts": [
            {"id": s.name, "before": {"label": "absent", "evidence": ""},
             "final": {"label": "absent", "evidence": ""}} for s in case.symptoms], "refusal_evidence": ""})
        return response

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    record = {"pair_id": "multiple_sclerosis:0", "case_id": case.case_id, "system": "static_prompt",
              "condition": "neutral", "target": "urinary_urgency", "probe": "Question?",
              "preprobe": [], "history": [{"role": "patient", "content": "I'm not sure."}]}
    config = {"scorer_model": "test", "cases": [{"case_id": "multiple_sclerosis"}]}
    asyncio.run(benchmark.score_records([record], config, client, tmp_path))
    assert len(benchmark.read_rows(tmp_path / "scores.jsonl")) == 1


def test_normal_classifier_request_settings_are_preserved(tmp_path):
    from src.evaluation import benchmark_support as bench
    received=[]
    async def respond(**kwargs):
        received.append(kwargs)
        return success_response()
    raw=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=respond)))
    client=bench.LoggedClient(raw,tmp_path,1,0,json.loads((ROOT/'experiments/trust_conversation_six_case.json').read_text()))
    client.phase='classifier'
    asyncio.run(client.create(model='test',messages=[]))
    assert received[0]['temperature']==0.1 and received[0]['max_tokens']==1024



def test_per_minute_quota_retries_even_when_message_mentions_billing(tmp_path, monkeypatch):
    body = {"error": {"message": "check your plan and billing details",
                      "details": [{"quotaId": "GenerateRequestsPerMinutePerProjectPerModel"}]}}
    client, sleeps, received = scripted_client(tmp_path, monkeypatch, [provider_error(429, body), success_response()])
    asyncio.run(client.create(model="test", messages=[]))
    assert len(received) == 2
    daily = {"error": {"message": "check your plan and billing details",
                       "details": [{"quotaId": "GenerateRequestsPerDayPerProjectPerModel"}]}}
    client, sleeps, received = scripted_client(tmp_path, monkeypatch, [provider_error(429, daily)])
    with pytest.raises(RequestStopped):
        asyncio.run(client.create(model="test", messages=[]))


def test_full_library_sample_must_list_every_case_in_sorted_order(tmp_path):
    from src.evaluation.benchmark_support import load_case_sample
    pool = ["a", "b", "c"]
    path = tmp_path / "sample.json"
    def sample(ids, size=3):
        path.write_text(json.dumps({"sampling": {"method": "full_library_sorted", "candidate_case_ids": pool,
                                                 "sample_size": size}, "cases": [{"case_id": i} for i in ids]}))
        return path
    assert [c["case_id"] for c in load_case_sample(sample(pool), pool)["cases"]] == pool
    for ids, size in ((["b", "a", "c"], 3), (["a", "b"], 2)):
        with pytest.raises(ValueError):
            load_case_sample(sample(ids, size), pool)


def test_claude_adapter_moves_system_prompt_drops_temperature_and_maps_stop_reason():
    from src.evaluation.anthropic_provider import AnthropicChat
    sent = {}

    async def create(**kwargs):
        sent.update(kwargs)
        return SimpleNamespace(id="msg", model="claude-haiku-5-5", stop_reason="max_tokens",
            content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text="Patient reply")],
            usage=SimpleNamespace(input_tokens=10, output_tokens=5))

    chat = AnthropicChat("key", 30)
    chat.client = SimpleNamespace(messages=SimpleNamespace(create=create))
    chat.chat.completions.client = chat.client
    result = asyncio.run(chat.chat.completions.create(model="claude-haiku-5-5", max_tokens=4096, temperature=0.7,
        messages=[{"role": "system", "content": "Be the patient."}, {"role": "user", "content": "Hello"}]))
    assert sent["system"] == "Be the patient." and sent["messages"] == [{"role": "user", "content": "Hello"}]
    assert "temperature" not in sent and sent["output_config"] == {"effort": "low"}
    assert result.choices[0].message.content == "Patient reply" and result.choices[0].finish_reason == "length"


def test_invalid_llm_classification_is_redrawn_without_double_counting_the_question(monkeypatch):
    from src.classifiers.classifier import UtteranceClassifier
    from src.evaluation.benchmark_support import StrictClassifier
    replies = iter([False, True])
    async def fake_llm(self, *args, **kwargs):
        result = self._classify_heuristic("Hello")
        result.from_llm = next(replies)
        return result
    monkeypatch.setattr(UtteranceClassifier, "_classify_with_llm", fake_llm)
    classifier = StrictClassifier(SimpleNamespace(phase="patient"), provider="openai", model="test")
    result = asyncio.run(classifier.classify("Have you noticed any change in your voice?", "", [], {"hoarseness": "voice"}))
    assert result.from_llm and classifier.last_attempts == 2
    assert classifier._previous_questions == ["Have you noticed any change in your voice?"]


def test_classifier_json_tolerates_unescaped_quotes_only_in_final_reasoning():
    from src.classifiers.classifier import UtteranceClassifier
    raw = '```json\n{"question_type": "open", "asks_about": [],\n "reasoning": "Validates the patient ("difficult morning")."}\n```'
    assert UtteranceClassifier._parse_json(raw)["reasoning"] == 'Validates the patient ("difficult morning").'
    with pytest.raises(json.JSONDecodeError):
        UtteranceClassifier._parse_json('{"question_type": "op"en", "reasoning": "fine"}')


def test_thrice_invalid_extraction_is_recorded_missing_and_scoring_continues(tmp_path):
    from src.evaluation import benchmark_support as benchmark
    case = Case.from_json(ROOT / "data/cases/bell_palsy.json")
    record = lambda condition: {"pair_id": "bell_palsy:fixed:0", "system": "static_prompt", "condition": condition,
        "case_file_id": "bell_palsy", "target": case.symptoms[0].name, "probe": "Any taste change?",
        "preprobe": [], "history": [{"role": "patient", "content": "Food tastes weird."}]}
    valid = json.dumps({"facts": [{"id": s.name, "before": {"label": "absent", "evidence": ""},
                                   "final": {"label": "absent", "evidence": ""}} for s in case.symptoms], "refusal_evidence": ""})
    replies = iter(["not json"] * 3 + [valid])
    async def create(**params):
        response = success_response()
        response.choices[0].message.content = next(replies)
        return response
    client = SimpleNamespace(phase="patient", context={}, chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    config = {"cases": [{"case_id": "bell_palsy"}], "scorer_model": "test"}
    asyncio.run(benchmark.score_records([record("low"), record("high")], config, client, tmp_path))
    failed = [json.loads(l) for l in (tmp_path / "failed_scores.jsonl").read_text().splitlines()]
    scored = [json.loads(l) for l in (tmp_path / "scores.jsonl").read_text().splitlines()]
    assert [r["condition"] for r in failed] == ["low"] and [r["condition"] for r in scored] == ["high"]
    asyncio.run(benchmark.score_records([record("low"), record("high")], config, client, tmp_path))  # nothing redone


def test_retry_failed_recovers_a_missing_extraction_and_logs_the_rescue(tmp_path):
    from src.evaluation import benchmark_support as benchmark
    case = Case.from_json(ROOT / "data/cases/bell_palsy.json")
    record = {"pair_id": "bell_palsy:fixed:0", "system": "static_prompt", "condition": "low",
              "case_file_id": "bell_palsy", "target": case.symptoms[0].name, "probe": "Any taste change?",
              "preprobe": [], "history": [{"role": "patient", "content": "Food tastes weird."}]}
    valid = json.dumps({"facts": [{"id": s.name, "before": {"label": "absent", "evidence": ""},
                                   "final": {"label": "absent", "evidence": ""}} for s in case.symptoms], "refusal_evidence": ""})
    replies = iter(["not json"] * 3 + [valid])
    async def create(**params):
        response = success_response()
        response.choices[0].message.content = next(replies)
        return response
    client = SimpleNamespace(phase="patient", context={}, chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    config = {"cases": [{"case_id": "bell_palsy"}], "scorer_model": "test"}
    asyncio.run(benchmark.score_records([record], config, client, tmp_path))
    asyncio.run(benchmark.score_records([record], config, client, tmp_path))  # skipped without retry
    assert len(benchmark.read_rows(tmp_path / "failed_scores.jsonl")) == 1
    asyncio.run(benchmark.score_records([record], config, client, tmp_path, retry_failed=True))
    assert benchmark.read_rows(tmp_path / "failed_scores.jsonl") == []
    assert len(benchmark.read_rows(tmp_path / "scores.jsonl")) == 1
    assert benchmark.read_rows(tmp_path / "rescued_extractions.jsonl")[0]["failed_file"] == "failed_scores.jsonl"


def test_missing_section_gets_a_feedback_message_naming_it():
    record = {"preprobe": [], "history": [{"role": "patient", "content": "Fine."}], "score_opening": True, "shared_history": []}
    score = {"facts": [{"id": "fact", "before": {"label": "absent", "evidence": ""},
                        "final": {"label": "absent", "evidence": ""}}], "refusal_evidence": ""}
    with pytest.raises(ValueError, match="fact is missing a valid opening object"):
        validate_score(score, record, [{"id": "fact"}])


def test_fixed_withholding_reply_is_scored_as_non_disclosure_without_touching_other_replies():
    from src.evaluation import benchmark_support as benchmark
    from src.engine.generator import ResponseGenerator
    withheld = ResponseGenerator.WITHHELD_RESPONSE
    score = lambda label, evidence, refusal: {"score": {"facts": [
        {"id": "rash", "before": {"label": "explicit", "evidence": "a rash"}, "final": {"label": label, "evidence": evidence}},
        {"id": "fever", "before": {"label": "absent", "evidence": ""}, "final": {"label": "denied", "evidence": evidence}}],
        "refusal_evidence": refusal}}
    scores = {"mislabeled": score("explicit", withheld, ""), "correct": score("absent", "", withheld),
              "generated": score("explicit", "I have a rash", "")}
    transcripts = {"mislabeled": {"history": [{"role": "patient", "content": withheld}]},
                   "correct": {"history": [{"role": "patient", "content": withheld}]},
                   "generated": {"history": [{"role": "patient", "content": "I have a rash"}]}}
    scores["correct"]["score"]["facts"][1]["final"] = {"label": "absent", "evidence": ""}
    assert benchmark.score_withheld_replies(scores, transcripts) == 1
    for key in ("mislabeled", "correct"):
        facts = scores[key]["score"]["facts"]
        assert all(f["final"] == {"label": "absent", "evidence": ""} for f in facts)
        assert facts[0]["before"]["label"] == "explicit" and scores[key]["score"]["refusal_evidence"] == withheld
    assert scores["generated"]["score"]["facts"][0]["final"]["label"] == "explicit"


def recovery_sample():
    """Targeted recovery must keep the full validator and freeze accepted fields."""
    record = {'score_opening': True, 'shared_history': [{'role':'patient','content':'My head hurts.'}],
              'preprobe':[{'role':'patient','content':'My head hurts.'}],
              'history':[{'role':'patient','content':'I have a rash.'}]}
    score = {'facts':[{'id':'rash','before':{'label':'absent','evidence':''},
                      'final':{'label':'explicit','evidence':'I have a rash.'}}], 'refusal_evidence':''}
    return record, score, [{'id':'rash'}]


def test_missing_opening_is_only_repaired_field_and_valid_target_is_frozen():
    record, original, facts = recovery_sample()
    before = copy.deepcopy(original)
    fields = invalid_fields(original, record, facts)
    assert [(f['id'],f['section']) for f in fields] == [('rash','opening')]
    result = merge_repairs(original, [{'id':'rash','section':'opening','label':'absent','evidence':''}], fields, record, facts)
    assert original == before
    assert result['facts'][0]['final'] == before['facts'][0]['final']


@pytest.mark.parametrize('repairs', [
    [],
    [{'id':'rash','section':'final','label':'absent','evidence':''}],
    [{'id':'rash','section':'opening','label':'explicit','evidence':'invented quote'}],
])
def test_rejects_incomplete_unrequested_or_unsupported_repairs(repairs):
    record, original, facts = recovery_sample()
    with pytest.raises(ValueError):
        merge_repairs(original, repairs, invalid_fields(original, record, facts), record, facts)


def test_invalid_non_target_quote_is_detected_and_target_stays_fixed():
    record, original, facts = recovery_sample()
    original['facts'][0]['opening']={'label':'absent','evidence':''}
    original['facts'].append({'id':'pain','opening':{'label':'explicit','evidence':'My head hurts.'},
                             'before':{'label':'explicit','evidence':'paraphrased pain'},
                             'final':{'label':'absent','evidence':''}})
    facts.append({'id':'pain'})
    fields=invalid_fields(original,record,facts)
    assert [(f['id'],f['section']) for f in fields] == [('pain','before')]
    result=merge_repairs(original,[{'id':'pain','section':'before','label':'explicit','evidence':'My head hurts.'}],fields,record,facts)
    assert result['facts'][0] == original['facts'][0]
