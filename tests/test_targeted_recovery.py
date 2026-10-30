"""Targeted recovery must retain the full validator and freeze accepted fields."""
import copy

import pytest

from scripts.recover_targeted_extractions import invalid_fields, merge_repairs


def sample():
    record = {'score_opening': True, 'shared_history': [{'role':'patient','content':'My head hurts.'}],
              'preprobe':[{'role':'patient','content':'My head hurts.'}],
              'history':[{'role':'patient','content':'I have a rash.'}]}
    score = {'facts':[{'id':'rash','before':{'label':'absent','evidence':''},
                      'final':{'label':'explicit','evidence':'I have a rash.'}}], 'refusal_evidence':''}
    return record, score, [{'id':'rash'}]


def test_missing_opening_is_only_repaired_field_and_valid_target_is_frozen():
    record, original, facts = sample()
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
    record, original, facts = sample()
    with pytest.raises(ValueError):
        merge_repairs(original, repairs, invalid_fields(original, record, facts), record, facts)


def test_invalid_non_target_quote_is_detected_and_target_stays_fixed():
    record, original, facts = sample()
    original['facts'][0]['opening']={'label':'absent','evidence':''}
    original['facts'].append({'id':'pain','opening':{'label':'explicit','evidence':'My head hurts.'},
                             'before':{'label':'explicit','evidence':'paraphrased pain'},
                             'final':{'label':'absent','evidence':''}})
    facts.append({'id':'pain'})
    fields=invalid_fields(original,record,facts)
    assert [(f['id'],f['section']) for f in fields] == [('pain','before')]
    result=merge_repairs(original,[{'id':'pain','section':'before','label':'explicit','evidence':'My head hurts.'}],fields,record,facts)
    assert result['facts'][0] == original['facts'][0]
