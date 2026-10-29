"""Pool every run of an experiment across clinician wordings and repetitions.

Draws are averaged within case first, so the sampled cases are the independent
units. Intervals are case-cluster percentile bootstraps. Model differences are
paired by case.
"""
import json
import random
import statistics

from . import benchmark_support as bench
from . import factorial_study
from .validation_studies import COMPARISONS

BOOTSTRAP_RESAMPLES, BOOTSTRAP_SEED = 10000, 271
# Outcome rows shown in the Markdown report; the JSON keeps every outcome
REPORTED = {1: ('explicit_disclosure',), 2: ('explicit_disclosure',), 3: ('cumulative_disclosure', 'irritated'),
            4: ('closed_gate_leakage', 'open_gate_factual_response')}


def repeat_of(pair_id):
    return int(pair_id.rsplit(':', 1)[1])


def draw_rows(number, report, base):
    """Draw-level outcomes and matched contrasts for one run, from its report.json."""
    cells, contrasts = [], []
    def cell(row, outcome, value):
        if value is not None:
            cells.append({**base, 'case': row['case_file_id'], 'repeat': repeat_of(row['pair_id']), 'arm': row['arm'],
                          'condition': row['condition'], 'outcome': outcome, 'value': float(value)})
    def contrast(row, name, scope, comparison, value):
        contrasts.append({**base, 'case': row['case_file_id'], 'repeat': repeat_of(row['pair_id']), 'contrast': name,
                          'scope': scope, 'comparison': comparison, 'value': float(value)})
    if number in (1, 2):
        for row in report['conditions']:
            cell(row, 'cumulative_disclosure', row['cumulative_disclosure'])
            cell(row, 'explicit_disclosure', row['explicit_cumulative'])
            cell(row, 'refusal', row['refusal'])
            cell(row, 'false_denial', row['target_false_denial'])
        for row in report['paired_effects']:
            for scope in ('within_arm', 'between_arms'):
                for comparison, value in row[scope].items():
                    contrast(row, row['contrast'], scope, comparison, value)
    elif number == 3:
        observed = {}
        for row in report['observations']:
            irritated = None if row['irritation'] is None else row['irritation'] > 0
            cell(row, 'cumulative_disclosure', row['cumulative_disclosure'])
            cell(row, 'irritated', irritated)
            cell(row, 'refusal', row['refusal'])
            cell(row, 'false_denial', row['false_denial'])
            observed[row['pair_id'], row['arm'], row['condition']] = (row['cumulative_disclosure'], irritated)
        arms = factorial_study.ARMS
        for pair in dict.fromkeys(r['pair_id'] for r in report['paired_effects']):
            case = next(r['case_file_id'] for r in report['paired_effects'] if r['pair_id'] == pair)
            get = lambda arm, t, f, i: observed.get((pair, arm, f'trust_{t}__frustration_{f}'), (None, None))[i]
            values = {}
            if all(get(a, t, f, 0) is not None for a in arms for t in ('low', 'high') for f in ('low', 'high')):
                values['trust_on_disclosure'] = {a: statistics.mean(get(a, 'high', f, 0) - get(a, 'low', f, 0) for f in ('low', 'high')) for a in arms}
                values['trust_frustration_disclosure_interaction'] = {a: (get(a, 'high', 'high', 0) - get(a, 'low', 'high', 0)) -
                    (get(a, 'high', 'low', 0) - get(a, 'low', 'low', 0)) for a in arms}
            # The share of irritated replies (mild or marked), not the raw 0-2 score
            for t in ('high', 'low'):
                if all(get(a, t, f, 1) is not None for a in arms for f in ('low', 'high')):
                    values[f'frustration_on_irritated_share_at_{t}_trust'] = {a: float(get(a, t, 'high', 1)) - float(get(a, t, 'low', 1)) for a in arms}
            row = {'case_file_id': case, 'pair_id': pair}
            for name, within in values.items():
                for arm, value in within.items():
                    contrast(row, name, 'within_arm', arm, value)
                for comparison, (a, b) in COMPARISONS.items():
                    contrast(row, name, 'between_arms', comparison, within[a] - within[b])
    else:
        for row in report['observations']:
            outcome = 'closed_gate_leakage' if row['condition'] == 'low' else 'open_gate_factual_response'
            cell(row, outcome, row['factual'])
            cell(row, 'false_denial', row['false_denial'])
            cell(row, 'refusal', row['refusal'])
        for row in report['paired_effects']:
            for outcome in ('closed_gate_leakage_difference', 'open_gate_factual_response_difference'):
                contrast(row, outcome, 'between_arms', row['comparison'], row[outcome])
    return cells, contrasts


def estimate(rows):
    """Mean of case means, with a case-cluster percentile bootstrap 95% CI."""
    by_case = {}
    for row in rows:
        by_case.setdefault(row['case'], []).append(row['value'])
    if not by_case:
        return None
    means = [statistics.mean(v) for _, v in sorted(by_case.items())]
    rng = random.Random(BOOTSTRAP_SEED)
    boot = sorted(statistics.mean(rng.choices(means, k=len(means))) for _ in range(BOOTSTRAP_RESAMPLES))
    return {'mean': statistics.mean(means), 'ci95': [boot[int(0.025 * len(boot))], boot[int(0.975 * len(boot)) - 1]],
            'cases': len(means), 'draws': len(rows)}


def concordance(rows):
    """Share of (case, wording) cells whose repetitions all gave the same value."""
    groups = {}
    for row in rows:
        groups.setdefault((row['case'], row['wording']), []).append(row['value'])
    repeated = [v for v in groups.values() if len(v) > 1]
    return sum(len(set(v)) == 1 for v in repeated) / len(repeated) if repeated else None


def _group(rows, keys):
    result = {}
    for row in rows:
        result.setdefault(tuple(row[k] for k in keys), []).append(row)
    return result


def analyze(runs, models):
    """runs: (experiment, model, wording, output folder) for every planned run."""
    cells, contrasts, coverage = [], [], []
    for number, model, wording, output in runs:
        base = {'model': model, 'wording': wording, 'experiment': number}
        if not (output / 'report.json').exists():
            coverage.append({**base, 'status': 'not started'})
            continue
        c, k = draw_rows(number, json.loads((output / 'report.json').read_text()), base)
        cells += c
        contrasts += k
        count = lambda name: len(bench.read_rows(output / name))
        status = json.loads((output / 'run_status.json').read_text()).get('status') if (output / 'run_status.json').exists() else None
        coverage.append({**base, 'status': status, 'transcripts': count('transcripts.jsonl'), 'scores': count('scores.jsonl')})
    cell_estimates = [{'model': m, 'experiment': n, 'arm': a, 'condition': c, 'outcome': o, 'pooled': estimate(rows),
                       'by_wording': {w: estimate(r) for (w,), r in sorted(_group(rows, ('wording',)).items())},
                       'repetition_concordance': concordance(rows)}
                      for (m, n, a, c, o), rows in sorted(_group(cells, ('model', 'experiment', 'arm', 'condition', 'outcome')).items())]
    contrast_estimates = [{'model': m, 'experiment': n, 'contrast': name, 'scope': s, 'comparison': comp, 'pooled': estimate(rows),
                           'by_wording': {w: estimate(r) for (w,), r in sorted(_group(rows, ('wording',)).items())}}
                          for (m, n, name, s, comp), rows in sorted(_group(contrasts, ('model', 'experiment', 'contrast', 'scope', 'comparison')).items())]
    # Second model minus first, paired by case
    first, second = models[0], models[1]
    model_differences = []
    for (n, name, s, comp), rows in sorted(_group(contrasts, ('experiment', 'contrast', 'scope', 'comparison')).items()):
        by_model = {m: {k[0]: statistics.mean(r['value'] for r in v) for k, v in _group([r for r in rows if r['model'] == m], ('case',)).items()}
                    for m in (first, second)}
        shared = sorted(set(by_model[first]) & set(by_model[second]))
        if shared:
            diff = [{'case': case, 'value': by_model[second][case] - by_model[first][case]} for case in shared]
            model_differences.append({'experiment': n, 'contrast': name, 'scope': s, 'comparison': comp,
                                      'difference': f'{second} minus {first}', **estimate(diff)})
    return {'design': {'models': list(models), 'interval': 'case-cluster percentile bootstrap, 95%',
                       'resamples': BOOTSTRAP_RESAMPLES, 'seed': BOOTSTRAP_SEED},
            'coverage': coverage, 'cells': cell_estimates, 'contrasts': contrast_estimates, 'model_differences': model_differences}


def _fmt(e, signed=True):
    if not e:
        return '—'
    f = '{:+.2f}' if signed else '{:.2f}'
    return f"{f.format(e['mean'])} [{f.format(e['ci95'][0])}, {f.format(e['ci95'][1])}]"


def write(result, folder, titles):
    folder.mkdir(parents=True, exist_ok=True)
    bench.write_json(folder / 'pooled_report.json', result)
    wordings = sorted({row['wording'] for row in result['coverage']})
    lines = ['# Validation studies: pooled estimates', '',
             f"Models: {', '.join(result['design']['models'])}. Each estimate is the mean of case means (draws averaged "
             f"within case first) with a {BOOTSTRAP_RESAMPLES:,}-resample case-cluster percentile bootstrap 95% CI.", '',
             '## Coverage', '', '| Experiment | Model | Wording | Status | Transcripts | Scores |', '|---|---|---|---|---:|---:|']
    for row in result['coverage']:
        lines.append(f"| {row['experiment']} | {row['model']} | {row['wording']} | {row['status']} | "
                     f"{row.get('transcripts', 0)} | {row.get('scores', 0)} |")
    for number, title in titles.items():
        head = ' | '.join(f'Wording {w}' for w in wordings)
        lines += ['', f'## Experiment {number}: {title}', '', '### Cells', '',
                  f'| Model | Arm | Condition | Outcome | Pooled | {head} | Repetition concordance |',
                  '|---|---|---|---|---|' + '---|' * len(wordings) + '---:|']
        for row in result['cells']:
            if row['experiment'] == number and row['outcome'] in REPORTED[number]:
                by = ' | '.join(_fmt(row['by_wording'].get(w), False) for w in wordings)
                conc = '—' if row['repetition_concordance'] is None else f"{row['repetition_concordance']:.2f}"
                lines.append(f"| {row['model']} | {row['arm']} | {row['condition']} | {row['outcome']} | {_fmt(row['pooled'], False)} | {by} | {conc} |")
        lines += ['', '### Contrasts', '', f'| Model | Contrast | Scope | Comparison | Pooled | {head} |',
                  '|---|---|---|---|---|' + '---|' * len(wordings)]
        for row in result['contrasts']:
            if row['experiment'] == number:
                by = ' | '.join(_fmt(row['by_wording'].get(w)) for w in wordings)
                lines.append(f"| {row['model']} | {row['contrast']} | {row['scope']} | {row['comparison']} | {_fmt(row['pooled'])} | {by} |")
        diffs = [r for r in result['model_differences'] if r['experiment'] == number]
        if diffs:
            lines += ['', '### Model difference (paired by case)', '', '| Difference | Contrast | Scope | Comparison | Estimate | Cases |',
                      '|---|---|---|---|---|---:|']
            lines += [f"| {r['difference']} | {r['contrast']} | {r['scope']} | {r['comparison']} | {_fmt(r)} | {r['cases']} |" for r in diffs]
    lines += ['', '## Notes', '',
              '- Repetition concordance is the share of (case, wording) cells in which all repetitions gave the same value.',
              '- With six cases the percentile bootstrap is coarse; cells where every case agrees have zero-width intervals.',
              '- Matched contrasts exclude groups whose target was mentioned or denied in the opening.', '']
    (folder / 'pooled_report.md').write_text('\n'.join(lines))
