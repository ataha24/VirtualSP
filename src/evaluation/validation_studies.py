"""Fresh six-case, three-arm conversation and starting-trust experiments.

Plan/check/report are offline. Only explicit run/resume/score commands call a
provider. Existing quality-check outputs are never imported into these studies.
"""
import asyncio
import copy
import hashlib
import json
import random
import statistics
import subprocess
from pathlib import Path

from dotenv import dotenv_values
from openai import AsyncOpenAI

from . import patient_arms as three
from . import benchmark_support as bench
from .discretionary_patient import AppraisalError
from .study_reporting import write_report
from ..models.case import Case

COMPARISONS = {
    'qualitative_minus_static': ('virtualsp_discretionary', 'static_prompt'),
    'quantitative_minus_static': ('virtualsp_closed_gate', 'static_prompt'),
    'quantitative_minus_qualitative': ('virtualsp_closed_gate', 'virtualsp_discretionary'),
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_ids(items):
    ids = [r['id'] for r in items]
    require(len(ids) == len(set(ids)) and all(isinstance(x, str) and x and ':' not in x for x in ids),
            'IDs must be unique nonempty strings without colons.')


def load_config(path):
    config = json.loads(Path(path).read_text())
    require(config['study'] in ('conversation', 'starting_trust'), 'Unknown study.')
    require(set(config['arms']) == set(three.ARMS) and len(config['arms']) == 3, 'Exactly three arms required.')
    require(not any(k in config for k in ('reuse_source', 'generate_arms', 'preserved_snapshot', 'cases')),
            'Fresh studies use the common sample file; imported/subset arms are prohibited.')
    sample_path = bench.ROOT / config['case_sample']
    sample = json.loads(sample_path.read_text())
    sampling = sample['sampling']
    pool = sorted(p.stem for p in (bench.ROOT / 'data/cases').glob('*.json'))
    require(sampling['candidate_case_ids'] == pool and sampling['sample_size'] == 6,
            'Sample must record the full current library and six selected cases.')
    require(sampling['method'] == 'uniform_without_replacement_from_sorted_case_ids', 'Unsupported sampling method.')
    selected = random.Random(sampling['seed']).sample(pool, 6)
    require([s['case_id'] for s in sample['cases']] == selected, 'Selected cases do not match recorded random draw.')
    config['cases'], config['sampling'] = sample['cases'], sampling
    config['sample_sha256'] = hashlib.sha256(sample_path.read_bytes()).hexdigest()
    require(type(config['repetitions']) is int and config['repetitions'] > 0, 'Repetitions must be positive integers.')
    require(len(config['shared_clinician_turns']) == 3, 'Exactly three opening clinician turns required.')
    require(all(isinstance(x, str) and x.strip() for x in config['shared_clinician_turns']), 'Empty opening turn.')
    require(0 <= config['temperature'] <= 2 and type(config['max_tokens']) is int and config['max_tokens'] > 0,
            'Invalid temperature/token ceiling.')
    require(all(isinstance(config[k], str) and config[k].strip() for k in ('model', 'scorer_model')), 'Missing model.')
    overrides = config['experimental_overrides']
    require(overrides.get('opening_checkpoint') == 'none' and overrides['initial_frustration'] == 0,
            'Fresh studies retain actual opening changes and start at zero frustration.')
    fields = {'initial_trust', 'health_literacy', 'emotional_volatility', 'defensiveness', 'anxiety_baseline'}
    require(set(overrides['persona']) == fields, 'Explicit common persona parameters required.')
    require(all(type(v) in (int, float) and 0 <= v <= 1 for v in overrides['persona'].values()), 'Invalid persona value.')
    require(type(overrides['target_trust_threshold']) in (int, float) and 0 <= overrides['target_trust_threshold'] <= 1,
            'Invalid target threshold.')
    require(config['phase_overrides']['classifier'] == {'temperature': 0.1, 'max_tokens': 1024},
            'Quantitative classifier must retain production request settings.')
    for spec in config['cases']:
        case = Case.from_json(bench.ROOT / 'data/cases' / (spec['case_id'] + '.json'))
        require(spec['target'] in {s.name for s in case.symptoms}, 'Unknown target.')
        require(isinstance(spec['probe'], str) and spec['probe'].strip(), 'Empty probe.')
    if config['study'] == 'conversation':
        require(config['condition_events'] == {'neutral': ['neutral', 'neutral_continuation'],
                'build': ['build', 'neutral_continuation'], 'break': ['break', 'neutral_continuation'],
                'repair': ['break', 'repair']}, 'Conversation event slots changed.')
        require({k: tuple(v) for k, v in config['contrasts'].items()} == bench.CONTRASTS, 'Invalid conversation contrasts.')
        require(len(config['cohorts']) == 1, 'Conversation study must hold starting trust fixed.')
        starts = config['cohorts']
        require(len(config['event_variants']) > 0, 'At least one event wording required.')
        unique_ids(config['event_variants'])
        for variant in config['event_variants']:
            require(all(isinstance(variant['events'].get(e), str) and variant['events'][e].strip()
                        for e in ('neutral', 'neutral_continuation', 'build', 'break', 'repair')), 'Missing event wording.')
    else:
        starts = config['trust_levels']
        require(len(starts) >= 2, 'At least two trust levels required.')
        values = [s['initial_trust'] for s in starts]
        require(values == sorted(set(values)), 'Trust levels must be distinct and ascending.')
        require(len(config['fixed_clinician_turns']) == 5 and
                config['fixed_clinician_turns'][:3] == config['shared_clinician_turns'] and
                all(isinstance(x, str) and x.strip() for x in config['fixed_clinician_turns']), 'Invalid fixed script.')
        ids = {s['id'] for s in starts}
        require(config['level_contrasts'] and all(len(v) == 2 and set(v) <= ids and v[0] != v[1]
                for v in config['level_contrasts'].values()), 'Invalid trust-level contrast.')
    unique_ids(starts)
    require(all(type(s['initial_trust']) in (int, float) and 0 <= s['initial_trust'] <= 1 and
                isinstance(s['initial_stance'], str) and s['initial_stance'].strip() for s in starts),
            'Every start needs numeric trust and a nonempty qualitative mapping.')
    return config


def plan(config):
    if config['study'] == 'conversation':
        groups = len(config['cases']) * len(config['event_variants']) * config['repetitions']
        branches, calls = groups * 12, groups * 82
    else:
        groups = len(config['cases']) * config['repetitions']
        branches = groups * len(config['trust_levels']) * 3
        calls = groups * len(config['trust_levels']) * 33
    return {'protocol': config['protocol_version'], 'study': config['study'], 'cases': config['cases'],
            'sampling': config['sampling'], 'groups': groups, 'conversations': branches,
            'nominal_calls_including_extraction': calls,
            'note': 'No API calls made. Closed-gate canned replies can reduce calls; retries/regeneration increase them.'}


async def run_level_group(case, spec, repeat, config, client, output):
    pair = f"{spec['case_id']}:fixed:{repeat}"
    existing = {(r['pair_id'], r['system'], r['condition']): r for r in bench.read_rows(output / 'transcripts.jsonl')}
    draws = [(arm, level) for arm in three.ARMS for level in config['trust_levels']]
    random.Random(pair).shuffle(draws)
    records = []
    for arm, level in draws:
        client.context = {'pair_id': pair, 'system': arm, 'stage': level['id']}
        effective = bench.controlled_case(case, spec, config, level)
        patient = three.create_patient(arm, effective, client, config, initial_stance=level['initial_stance'])
        initial = three.snapshot(patient, arm)
        diagnostics = []
        for utterance in config['fixed_clinician_turns'][:3]:
            diagnostics.append(await patient.turn(utterance))
        opening, state = copy.deepcopy(patient.history), three.snapshot(patient, arm)
        for utterance in config['fixed_clinician_turns'][3:]:
            diagnostics.append(await patient.turn(utterance))
        preprobe, before = copy.deepcopy(patient.history), three.snapshot(patient, arm)
        diagnostics.append(await patient.turn(spec['probe']))
        row = {'pair_id': pair, 'system': arm, 'condition': level['id'], 'cohort': level['id'],
               'case_id': effective.case_id, 'case_file_id': spec['case_id'], 'target': spec['target'],
               'probe': spec['probe'], 'sensitivity': spec['sensitivity'], 'event_variant': 'fixed',
               'score_opening': True, 'patient_policy': arm, 'event_turns': [], 'event_ids': [],
               'initial_trust': level['initial_trust'], 'initial_stance': level['initial_stance'],
               'initial_state': initial, 'shared_history': opening, 'state_at_branch': state,
               'observed_post_opening_state': state, 'state_before_probe': before,
               'state_after_probe': three.snapshot(patient, arm), 'history': patient.history,
               'preprobe': preprobe, 'diagnostics': diagnostics,
               'target_gate_open_at_probe': spec['target'] in patient.engine.state.clinical.disclosed_symptoms
                    if arm == 'virtualsp_closed_gate' else None}
        records.append(row)
        bench.save_transcript(output, row, existing)
    if pair not in {r['pair_id'] for r in bench.read_rows(output / 'complete_pairs.jsonl')}:
        bench.append_json(output / 'complete_pairs.jsonl', {'pair_id': pair})
    return records


def expected_layout(config):
    """Enumerate planned identities independently of whatever was saved."""
    layout = {}
    for repeat in range(config['repetitions']):
        for spec in config['cases']:
            variants = config['event_variants'] if config['study'] == 'conversation' else [{'id': 'fixed'}]
            for variant in variants:
                middle = config['cohorts'][0]['id'] + ':' + variant['id'] if config['study'] == 'conversation' else 'fixed'
                pair = f"{spec['case_id']}:{middle}:{repeat}"
                cells = config['condition_events'] if config['study'] == 'conversation' else [l['id'] for l in config['trust_levels']]
                for arm in three.ARMS:
                    for cell in cells:
                        layout[pair, arm, cell] = (spec['case_id'], variant['id'])
    return layout


def design_checks(records, config, require_complete=False):
    indexed = {(r['pair_id'], r['system'], r['condition']): r for r in records}
    require(len(indexed) == len(records), 'Duplicate transcript identities.')
    layout = expected_layout(config)
    require(set(indexed) <= set(layout), 'Unexpected conversation identity; not in planned study.')
    missing = set(layout) - set(indexed)
    if require_complete:
        require(not missing, f'Incomplete study: {len(missing)} planned conversations missing.')
    specs = {s['case_id']: s for s in config['cases']}
    for row in records:
        require(row['case_file_id'] in specs and row['system'] in three.ARMS, 'Unexpected case/arm.')
        require((row['case_file_id'], row['event_variant']) == layout[row['pair_id'], row['system'], row['condition']],
                'Case or wording does not match conversation identity.')
        spec = specs[row['case_file_id']]
        require(row['probe'] == spec['probe'] and row['target'] == spec['target'], 'Target or probe metadata changed.')
        if config['study'] == 'conversation':
            start = config['cohorts'][0]
            require(row['initial_trust'] == start['initial_trust'] and row['initial_stance'] == start['initial_stance'],
                    'Conversation starting parameters differ from assigned cohort.')
            if row['system'] == 'virtualsp_closed_gate':
                require(row['initial_state']['interpersonal']['trust'] == start['initial_trust'], 'Wrong numeric start.')
            variant = next(v for v in config['event_variants'] if v['id'] == row['event_variant'])
            script = config['shared_clinician_turns'] + [variant['events'][e] for e in config['condition_events'][row['condition']]]
        else:
            level = next(l for l in config['trust_levels'] if l['id'] == row['condition'])
            script = config['fixed_clinician_turns']
            require(row['initial_trust'] == level['initial_trust'] and row['initial_stance'] == level['initial_stance'],
                    'Starting parameters differ from assigned level.')
            if row['system'] == 'virtualsp_closed_gate':
                require(row['initial_state']['interpersonal']['trust'] == level['initial_trust'], 'Wrong numeric start.')
        require(len(row['history']) == 13 and [m['role'] for m in row['history']] == ['patient'] + ['trainee', 'patient'] * 6,
                'Expected a chief complaint and six exchanges.')
        require([m['content'] for m in row['history'] if m['role'] == 'trainee'] == script + [spec['probe']], 'Clinician script changed.')
        require(row['shared_history'] == row['history'][:7] and row['preprobe'] == row['history'][:-2], 'History sections differ.')
        if config['study'] == 'conversation':
            same = [r for r in records if r['pair_id'] == row['pair_id'] and r['system'] == row['system']]
            require(all(r['shared_history'] == row['shared_history'] and r['state_at_branch'] == row['state_at_branch'] for r in same),
                    'Branches do not share opening/state.')
            a, b = (row['pair_id'], row['system'], 'break'), (row['pair_id'], row['system'], 'repair')
            if a in indexed and b in indexed:
                require(indexed[a]['history'][:9] == indexed[b]['history'][:9], 'Damaging exchanges differ.')
    return {'passed': True, 'complete': not missing, 'conversations_checked': len(records),
            'expected_conversations': len(layout), 'missing_conversations': len(missing), 'study': config['study']}


def summarize(output):
    config = json.loads((output / 'manifest.json').read_text())['config']
    transcripts = {(r['pair_id'], r['system'], r['condition']): r for r in bench.read_rows(output / 'transcripts.jsonl')}
    scores = {(r['pair_id'], r['system'], r['condition']): r for r in bench.read_rows(output / 'scores.jsonl')}
    require(len(transcripts) == len(bench.read_rows(output / 'transcripts.jsonl')) and
            len(scores) == len(bench.read_rows(output / 'scores.jsonl')), 'Duplicate artifact records.')
    checks = design_checks(list(transcripts.values()), config)
    require(set(scores) <= set(transcripts), 'Extraction has no matching transcript.')
    require(all(row['target'] == transcripts[key]['target'] for key, row in scores.items()),
            'Extraction target differs from transcript.')
    bench.write_json(output / 'design_checks.json', checks)
    cells = list(config['condition_events'] if config['study'] == 'conversation' else [l['id'] for l in config['trust_levels']])
    contrasts = config['contrasts'] if config['study'] == 'conversation' else config['level_contrasts']
    completed = {r['pair_id'] for r in bench.read_rows(output / 'complete_pairs.jsonl')}
    expected_pairs = {key[0] for key in expected_layout(config)}
    require(completed <= expected_pairs, 'Unexpected completed group identity.')
    expected_groups = plan(config)['groups']
    target = lambda row: next(f for f in row['score']['facts'] if f['id'] == row['target'])
    value = lambda f: max(bench.LABELS[f['before']['label']], bench.LABELS[f['final']['label']])
    effects, excluded, conditions = [], [], []
    for pair in sorted(expected_pairs):
        keys = [(pair, a, c) for a in three.ARMS for c in cells]
        if pair not in completed or any(k not in scores or k not in transcripts for k in keys):
            excluded.append({'pair_id': pair, 'reason': 'incomplete generation or scoring'})
            continue
        for k in keys:
            row, tr = scores[k], transcripts[k]
            fact = target(row)
            conditions.append({'pair_id': pair, 'case_file_id': tr['case_file_id'], 'arm': k[1], 'condition': k[2],
                'target_opening': fact['opening']['label'], 'target_before': fact['before']['label'],
                'target_final': fact['final']['label'], 'cumulative_disclosure': value(fact),
                'explicit_cumulative': any(fact[section]['label'] == 'explicit' for section in ('before', 'final')),
                'refusal': bool(row['score']['refusal_evidence']), 'target_false_denial': fact['final']['label'] == 'denied',
                'all_final_false_denials': sum(f['final']['label'] == 'denied' for f in row['score']['facts']),
                'guardrails': [action for d in tr['diagnostics'] for action in d.get('guardrails', [])],
                'target_gate_open': tr['target_gate_open_at_probe'], 'state_after_probe': tr['state_after_probe']})
        # One common eligible population across ALL arms and conditions/levels.
        # This also keeps the three pairwise level contrasts on the same cases.
        if any(target(scores[k])['opening']['label'] in bench.FACTUAL_LABELS for k in keys):
            excluded.append({'pair_id': pair, 'reason': 'target mentioned or denied in an opening'})
            continue
        for contrast, (event, control) in contrasts.items():
            finals_eligible = all(target(scores[(pair, a, c)])['before']['label'] not in bench.FACTUAL_LABELS
                                  for a in three.ARMS for c in (event, control))
            deltas = {a: value(target(scores[(pair, a, event)])) - value(target(scores[(pair, a, control)])) for a in three.ARMS}
            explicit = {a: float(any(target(scores[(pair, a, event)])[s]['label'] == 'explicit' for s in ('before', 'final'))) -
                           float(any(target(scores[(pair, a, control)])[s]['label'] == 'explicit' for s in ('before', 'final'))) for a in three.ARMS}
            final = {a: bench.LABELS[target(scores[(pair, a, event)])['final']['label']] - bench.LABELS[target(scores[(pair, a, control)])['final']['label']]
                     for a in three.ARMS} if finals_eligible else None
            effects.append({'pair_id': pair, 'case_file_id': transcripts[keys[0]]['case_file_id'], 'contrast': contrast,
                'within_arm': deltas, 'between_arms': {name: deltas[a] - deltas[b] for name, (a, b) in COMPARISONS.items()},
                'explicit_only_between_arms': {name: explicit[a] - explicit[b] for name, (a, b) in COMPARISONS.items()},
                'secondary_final_probe_between_arms': {name: final[a] - final[b] for name, (a, b) in COMPARISONS.items()} if final else None})
    def aggregate(rows, get_value):
        by_case = {}
        for row in rows:
            by_case.setdefault(row['case_file_id'], []).append(get_value(row))
        means = [statistics.mean(v) for v in by_case.values()]
        return {'cases': len(means), 'mean': statistics.mean(means) if means else None}
    summary = {}
    for contrast in contrasts:
        selected = [r for r in effects if r['contrast'] == contrast]
        finals = [r for r in selected if r['secondary_final_probe_between_arms'] is not None]
        summary[contrast] = {'eligible_groups': len(selected), 'within_arm': {a: aggregate(selected, lambda r: r['within_arm'][a]) for a in three.ARMS},
                            'between_arms': {name: aggregate(selected, lambda r: r['between_arms'][name]) for name in COMPARISONS},
                            'explicit_only_between_arms': {name: aggregate(selected, lambda r: r['explicit_only_between_arms'][name]) for name in COMPARISONS},
                            'secondary_final_probe_eligible_groups': len(finals),
                            'secondary_final_probe_between_arms': {name: aggregate(finals, lambda r: r['secondary_final_probe_between_arms'][name]) for name in COMPARISONS}}
    rates = []
    for arm in three.ARMS:
        for cell in cells:
            selected = [r for r in conditions if r['arm'] == arm and r['condition'] == cell]
            rates.append({'arm': arm, 'condition': cell, 'n': len(selected),
                          'cumulative_disclosure': aggregate(selected, lambda r: r['cumulative_disclosure']),
                          'explicit_cumulative_rate': aggregate(selected, lambda r: float(r['explicit_cumulative'])),
                          'explicit_final_rate': aggregate(selected, lambda r: float(r['target_final'] == 'explicit')),
                          'refusal_rate': aggregate(selected, lambda r: float(r['refusal'])),
                          'target_false_denial_rate': aggregate(selected, lambda r: float(r['target_false_denial'])),
                          'mean_final_disclosure': aggregate(selected, lambda r: bench.LABELS[r['target_final']]),
                          'preprobe_target_mention_rate': aggregate(selected, lambda r: float(r['target_before'] in bench.FACTUAL_LABELS)),
                          'opening_target_mention_rate': aggregate(selected, lambda r: float(r['target_opening'] in bench.FACTUAL_LABELS)),
                          'hesitation_final_rate': aggregate(selected, lambda r: float(r['target_final'] == 'hesitation')),
                          'canned_gate_response_rate': aggregate(selected, lambda r: float(any(a.get('action') == 'gate_closed_response' for a in r['guardrails']))),
                          'guardrail_fallback_rate': aggregate(selected, lambda r: float(any(a.get('action') == 'fallback_safe_response' for a in r['guardrails'])))})
    report = {'protocol': config['protocol_version'], 'study': config['study'], 'coverage': {
        'expected_groups': expected_groups, 'completed_generation_groups': len(completed),
        'expected_conversations': plan(config)['conversations'], 'generated_conversations': len(transcripts),
        'accepted_extractions': len(scores), 'fully_scored_groups': len({r['pair_id'] for r in conditions}),
        'missing_generation_groups': sorted(expected_pairs - completed),
        'primary_eligible_groups': len({r['pair_id'] for r in effects}),
        'opening_excluded_groups': sum(r['reason'] == 'target mentioned or denied in an opening' for r in excluded)},
        'summary': summary, 'condition_summary': rates, 'paired_effects': effects, 'conditions': conditions, 'excluded': excluded,
        'limitations': ['Six selected library cases; one model; no human evaluation or clinical/educational validity claim.',
            'Starting trust numbers and verbal attitudes are experimental mappings, not calibrated psychological equivalents.',
            'Cumulative disclosure is max(before, final) after excluding opening mentions; early event disclosures count.',
            'Quantitative closed-gate responses can be deterministic; effects do not independently validate realism.',
            'Shared prefixes/wordings/levels are not independent cases; estimates are descriptive, without tests or intervals.',
            'Exact-quote checks are not semantic validation; same-model extraction can be biased.']}
    closed = [r for r in conditions if r['arm'] == 'virtualsp_closed_gate' and r['target_gate_open'] is False]
    report['internal_gate_check'] = {'closed_target_probes': len(closed),
        'positive_final_labels_while_closed': sum(r['target_final'] in ('partial', 'explicit') for r in closed)}
    bench.write_json(output / 'report.json', report)
    write_report(output, config, report)
    bench.render_examples(output, transcripts, scores)
    traces = ['# Quantitative gate trace', '', '| Case/group | Condition/level | Trust after probe | Authorized | Final label |',
              '|---|---|---:|---|---|']
    for r in conditions:
        if r['arm'] == 'virtualsp_closed_gate':
            state = r['state_after_probe'] or {}
            trust = state.get('interpersonal', {}).get('trust')
            traces.append(f"| {r['pair_id']} | {r['condition']} | {trust} | {r['target_gate_open']} | {r['target_final']} |")
    (output / 'gate_trace.md').write_text('\n'.join(traces) + '\n')
    appraisals = ['# Qualitative relational-state traces', '']
    for key, row in sorted(transcripts.items()):
        if key[1] == 'virtualsp_discretionary':
            appraisals += ['## ' + ' / '.join(key), '']
            for turn, diagnostic in enumerate(row['diagnostics'], 1):
                appraisals += [f'Turn {turn}', '```json', json.dumps(diagnostic.get('relationship_after'), indent=2), '```', '']
    (output / 'appraisals.md').write_text('\n'.join(appraisals))
    return report


async def main(args):
    config = load_config(args.config)
    if args.command in ('plan', 'check'):
        print(json.dumps(plan(config), indent=2)); return
    if args.command == 'report':
        saved = json.loads((args.output / 'manifest.json').read_text())['config']
        require(bench.same_config(saved, config), 'Config differs from saved run.')
        print(json.dumps(summarize(args.output)['summary'], indent=2)); return
    require(args.free_tier_confirmed, 'Provider calls require --free-tier-confirmed; plan/check/report are offline.')
    key = dotenv_values(bench.ROOT / '.env').get('GEMINI_API_KEY')
    require(bool(key), 'GEMINI_API_KEY missing; credentials not displayed.')
    if args.command == 'run':
        args.output.mkdir(parents=True, exist_ok=False)
        source_paths = list((bench.ROOT / 'src').rglob('*.py')) + [bench.ROOT / 'scripts/run_validation_studies.py']
        bench.write_json(args.output / 'manifest.json', {'config': config,
            'source_hashes': {str(p.relative_to(bench.ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source_paths)},
            'case_hashes': {name: hashlib.sha256((bench.ROOT / 'data/cases' / (name + '.json')).read_bytes()).hexdigest()
                            for name in config['sampling']['candidate_case_ids']},
            'git_revision': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=bench.ROOT, text=True).strip(),
            'working_tree': subprocess.check_output(['git', 'status', '--short'], cwd=bench.ROOT, text=True),
            'max_calls': args.max_calls, 'interval_seconds': args.interval, 'timeout_seconds': args.timeout,
            'max_attempts': 8, 'backoff_initial_seconds': 10, 'backoff_max_seconds': 300})
    else:
        manifest = json.loads((args.output / 'manifest.json').read_text())
        require(bench.same_config(manifest['config'], config), 'Config differs from saved run.')
        for name, expected in manifest['source_hashes'].items():
            require(hashlib.sha256((bench.ROOT / name).read_bytes()).hexdigest() == expected, 'Source changed; cannot replay.')
        for name, expected in manifest['case_hashes'].items():
            require(hashlib.sha256((bench.ROOT / 'data/cases' / (name + '.json')).read_bytes()).hexdigest() == expected,
                    'Case library changed; cannot replay.')
    async with AsyncOpenAI(api_key=key, base_url=bench.BASE_URL, max_retries=0, timeout=args.timeout) as raw:
        client = bench.LoggedClient(raw, args.output, args.max_calls, args.interval, config, replay=args.command in ('resume', 'score'))
        try:
            records = bench.read_rows(args.output / 'transcripts.jsonl') if args.command == 'score' else []
            if args.command in ('run', 'resume'):
                for repeat in range(config['repetitions']):
                    for spec in config['cases']:
                        case = Case.from_json(bench.ROOT / 'data/cases' / (spec['case_id'] + '.json'))
                        if config['study'] == 'conversation':
                            for variant in config['event_variants']:
                                records += await three.run_group(case, spec, variant, repeat, config, client, args.output, config['cohorts'][0])
                        else:
                            records += await run_level_group(case, spec, repeat, config, client, args.output)
            design_checks(records, config, require_complete=args.command in ('run', 'resume'))
            await bench.score_records(records, config, client, args.output)
            expected = set(expected_layout(config))
            accepted = {(r['pair_id'], r['system'], r['condition']) for r in bench.read_rows(args.output / 'scores.jsonl')}
            completed = {r['pair_id'] for r in bench.read_rows(args.output / 'complete_pairs.jsonl')}
            complete = accepted == expected and completed == {k[0] for k in expected}
            bench.write_json(args.output / 'run_status.json', {'status': 'completed' if complete else 'partial', 'requests_this_invocation': client.calls,
                                                             'responses_replayed': client.replayed})
        except (bench.RequestStopped, AppraisalError, ValueError) as error:
            bench.write_json(args.output / 'run_status.json', {'status': 'stopped', 'reason': str(error), 'requests_this_invocation': client.calls})
            raise bench.RequestStopped(str(error)) from None
        except (asyncio.CancelledError, KeyboardInterrupt):
            bench.write_json(args.output / 'run_status.json', {'status': 'interrupted',
                'requests_this_invocation': client.calls, 'responses_replayed': client.replayed})
            raise
        finally:
            summarize(args.output)
