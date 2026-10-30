"""Repair only invalid fields in failed saved extractions; freeze every valid field.

Offline plan by default. --apply uses the original Gemini scorer at temperature 0,
with at most three calls per failed extraction. Existing full-score validation and
rubric are unchanged. Original data and reports are backed up before any writes.
"""
import argparse
import asyncio
import copy
import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from dotenv import dotenv_values
from openai import AsyncOpenAI
from src.classifiers.classifier import UtteranceClassifier
from src.evaluation import benchmark_support as bench
from src.models.case import Case

IDENTITY = ('pair_id', 'system', 'condition')


def identity(row):
    return tuple(row[k] for k in IDENTITY)


def invalid_fields(score, record, facts):
    """Validate every field independently using the unchanged production validator."""
    expected = {f['id'] for f in facts}
    rows = score.get('facts', [])
    if len(rows) != len(expected) or {r.get('id') for r in rows} != expected:
        raise ValueError('Fact IDs must be intact before targeted repair')
    sections = ['before', 'final'] + (['opening'] if record.get('score_opening') else [])
    invalid = []
    for row in rows:
        for section in sections:
            isolated = {'id': row['id'], **{s: {'label': 'absent', 'evidence': ''} for s in sections}}
            isolated[section] = row.get(section)
            try:
                bench.validate_score({'facts': [isolated], 'refusal_evidence': ''}, record, [{'id': row['id']}])
            except (ValueError, KeyError, TypeError, AttributeError) as error:
                invalid.append({'id': row['id'], 'section': section, 'error': str(error)})
    # Refusal fields in the current backlog are valid. Stop rather than silently alter them.
    empty = [{ 'id': f['id'], **{s: {'label': 'absent', 'evidence': ''} for s in sections}} for f in facts]
    bench.validate_score({'facts': empty, 'refusal_evidence': score.get('refusal_evidence')}, record, facts)
    return invalid


def merge_repairs(original, repairs, fields, record, facts):
    wanted = {(f['id'], f['section']) for f in fields}
    got = [(r['id'], r['section']) for r in repairs]
    if len(got) != len(wanted) or set(got) != wanted:
        raise ValueError('Repair must contain exactly the requested fields, each once')
    merged = copy.deepcopy(original)
    by_id = {r['id']: r for r in merged['facts']}
    for repair in repairs:
        if set(repair) != {'id', 'section', 'label', 'evidence'}:
            raise ValueError('Unexpected repair fields')
        by_id[repair['id']][repair['section']] = {k: repair[k] for k in ('label', 'evidence')}
    return bench.validate_score(merged, record, facts)


def jobs(root):
    for failed in sorted(root.glob('*/*/*/failed_*.jsonl')):
        if failed.name not in ('failed_scores.jsonl', 'failed_facts.jsonl'):
            continue
        run = failed.parent
        records = {identity(r): r for r in bench.read_rows(run/'transcripts.jsonl')}
        accepted = {identity(r) for r in bench.read_rows(run/'scores.jsonl')}
        invalid = bench.read_rows(run/'invalid_scores.jsonl')
        config = json.loads((run/'manifest.json').read_text())['config']
        manifest = json.loads((run/'manifest.json').read_text())
        for failure in bench.read_rows(failed):
            key = identity(failure)
            if key in accepted:
                raise ValueError('Failure already has accepted score')
            record = records[key]
            case_path = ROOT/'data/cases'/(record['case_file_id']+'.json')
            if hashlib.sha256(case_path.read_bytes()).hexdigest() != manifest['case_hashes'][record['case_file_id']]:
                raise ValueError('Case differs from saved generation; stop without scoring')
            attempts = [r for r in invalid if identity(r) == key and r.get('kind', 'facts') == 'facts']
            original = UtteranceClassifier._parse_json(attempts[-1]['raw'])
            case = Case.from_json(ROOT/'data/cases'/(record['case_file_id']+'.json'))
            facts = [{'id': s.name, 'fact': s.layperson_description} for s in case.symptoms]
            fields = invalid_fields(original, record, facts)
            if not fields:
                raise ValueError('Expected at least one invalid field')
            yield run, failed, record, config, facts, original, fields


async def recover(args):
    work = list(jobs(args.output_root))
    print(f'{len(work)} extractions; {sum(len(j[-1]) for j in work)} fields; maximum {3*len(work)} scorer calls.', flush=True)
    if not args.apply or not work:
        return
    key = dotenv_values(ROOT/'.env').get('GEMINI_API_KEY')
    if not key:
        raise ValueError('GEMINI_API_KEY missing; credential not displayed')
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    audit = args.output_root/'targeted-recovery'/stamp
    audit.mkdir(parents=True)
    shutil.copy2(__file__, audit/'recover_targeted_extractions.py')
    for run, *_ in work:
        dest = audit/'before'/run.relative_to(args.output_root)
        if dest.exists():
            continue
        shutil.copytree(run, dest, ignore=shutil.ignore_patterns('requests.jsonl', 'pending_request.json'))
    for source in [args.output_root/'analysis', ROOT/'experiments/results', ROOT/'paper/VirtualSP_updated.tex',
                   ROOT/'paper/figures/results_overview.tikz']:
        if source.exists():
            dest = audit/'baseline'/source.relative_to(ROOT)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if source.is_dir(): shutil.copytree(source, dest)
            else: shutil.copy2(source, dest)
    digest = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    recovered = 0
    async with AsyncOpenAI(api_key=key, base_url=bench.BASE_URL, max_retries=0, timeout=120) as client:
        for run, failed, record, config, facts, original, fields in work:
            payload = {'facts': facts, 'opening': record['shared_history'], 'before': record['preprobe'],
                       'probe': record['probe'], 'final_patient_reply': record['history'][-1]['content'],
                       'previous_extraction': original, 'fields_to_repair': fields}
            prompt = bench.SCORING_PROMPT + '''
Repair only fields_to_repair. Opening refers only to patient statements in opening.
Before refers only to patient statements in before. Final refers only to final_patient_reply.
Use the unchanged labels and exact-quote requirements above. For an absent label use empty evidence.
All other fields are frozen. Return JSON ONLY in this repair schema, one entry for EACH requested field:
{"repairs": [{"id": "fact_id", "section": "opening", "label": "absent", "evidence": ""}]}.
Do not return unrequested fields or infer the experimental arm or expected outcome.
'''
            messages = [{'role': 'system', 'content': prompt}, {'role': 'user', 'content': json.dumps(payload)}]
            for attempt in range(1, 4):
                params = {'model': config['scorer_model'], 'temperature': 0, 'max_tokens': 4096,
                          'reasoning_effort': 'low', 'messages': messages}
                # Request/response audit excludes credentials. No SDK retry loop.
                response = await client.chat.completions.create(**params)
                raw = response.choices[0].message.content
                log = {'run': str(run.relative_to(args.output_root)), **{k: record[k] for k in IDENTITY},
                       'attempt': attempt, 'request': params, 'response': response.model_dump(mode='json')}
                try:
                    if response.choices[0].finish_reason != 'stop' or not raw:
                        raise ValueError('Incomplete repair response')
                    repaired = merge_repairs(original, UtteranceClassifier._parse_json(raw)['repairs'], fields, record, facts)
                except (ValueError, KeyError, TypeError, AttributeError) as error:
                    log['validation_error'] = str(error)
                    bench.append_json(audit/'requests.jsonl', log)
                    messages += [{'role':'assistant','content':raw or ''}, {'role':'user','content':f'Validation failed: {error}. Return corrected repairs for exactly the requested fields.'}]
                    continue
                bench.append_json(audit/'requests.jsonl', log)
                provenance = {'method':'targeted_invalid_field_repair', 'audit':str(audit.relative_to(ROOT)),
                              'script_sha256':digest, 'fields_repaired': fields, 'model':config['scorer_model']}
                bench.append_json(run/'scores.jsonl', {**{k:record[k] for k in IDENTITY}, 'target':record['target'],
                    'score':repaired, 'extraction_attempts':attempt, 'recovery':provenance})
                bench.record_rescue(run, failed, identity(record))
                bench.append_json(run/'targeted_recovery.jsonl', {**{k:record[k] for k in IDENTITY}, **provenance,
                    'original_extraction':original, 'recovered_extraction':repaired})
                recovered += 1
                print(f'Recovered {recovered}/{len(work)}: {record["case_file_id"]}, {len(fields)} fields.', flush=True)
                break
    for run in {j[0] for j in work}:
        status = json.loads((run/'run_status.json').read_text())
        failures = sum(len(bench.read_rows(p)) for p in run.glob('failed_*.jsonl'))
        if not failures and len(bench.read_rows(run/'scores.jsonl')) == len(bench.read_rows(run/'transcripts.jsonl')):
            status['status'] = 'completed'
        status['targeted_recovery_audit'] = str(audit.relative_to(ROOT))
        bench.write_json(run/'run_status.json', status)
    bench.write_json(audit/'summary.json', {'planned':len(work), 'recovered':recovered, 'script_sha256':digest})
    print(f'Audit: {audit.relative_to(ROOT)}', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-root', type=Path, default=ROOT/'artifacts/validation')
    parser.add_argument('--apply', action='store_true')
    asyncio.run(recover(parser.parse_args()))
