"""Plan, collect, report and pool the four validation studies (numbered as in the manuscript).

Each experiment config expands into one run per patient model and clinician
wording (src/evaluation/study_design.py), each with its own output folder.

  python scripts/run_validation_studies.py check
  python scripts/run_validation_studies.py run --free-tier-confirmed
  python scripts/run_validation_studies.py status
  python scripts/run_validation_studies.py report
  python scripts/run_validation_studies.py analyze
  python scripts/run_validation_studies.py publish   # copy records to experiments/results/

plan/check/status/report/analyze/publish are offline. run, resume and score call the
providers, with GEMINI_API_KEY (Gemini patients and every extraction) and
ANTHROPIC_API_KEY (Claude patients) from .env. run starts all selected runs
concurrently: it starts a run fresh, resumes an unfinished folder, and skips a
completed one. --experiment, --model and --wording narrow the selection.
A run is finished when every planned response exists and every extraction was
accepted or recorded as failed; score finishes a run whose generation is done,
and score --retry-failed gives failed extractions one more pass.
"""
import argparse
import asyncio
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.evaluation import benchmark_support as bench
from src.evaluation import enforcement_study, factorial_study, pooled_analysis, study_design, validation_studies
from src.evaluation.anthropic_provider import AnthropicChat

# experiment: (title, module, config, output folder)
STUDIES = {
    1: ('starting trust', validation_studies, 'experiments/trust_starting_levels_six_case.json', '1-starting-trust'),
    2: ('conversation history', validation_studies, 'experiments/trust_conversation_six_case.json', '2-conversation-history'),
    3: ('trust x frustration', factorial_study, 'experiments/trust_frustration_factorial_design.json', '3-trust-frustration'),
    4: ('enforcement ablation', enforcement_study, 'experiments/quantitative_enforcement_ablation_design.json', '4-enforcement-ablation'),
}
PROVIDER_KEYS = {'gemini': 'GEMINI_API_KEY', 'anthropic': 'ANTHROPIC_API_KEY'}
RESULTS = ROOT / 'experiments/results'
# Published per run: responses, accepted extractions, and extractions that failed validation
PUBLISHED = ('transcripts.jsonl', 'scores.jsonl', 'tone_scores.jsonl', 'failed_scores.jsonl', 'failed_facts.jsonl', 'failed_tone.jsonl',
             'rescued_extractions.jsonl', 'targeted_recovery.jsonl')


def run_status(output):
    try:
        return json.loads((output / 'run_status.json').read_text()).get('status')
    except (OSError, ValueError):
        return None


def selected(args):
    """Every planned run matching the filters: (number, title, module, model, wording, config, output)."""
    for number, (title, module, config, folder) in STUDIES.items():
        if args.experiment not in ('all', str(number)):
            continue
        for model, wording, run in study_design.expand(ROOT / config):
            if args.model in ('all', model) and args.wording in ('all', wording):
                yield number, title, module, model, wording, run, args.output_root / model / f'wording_{wording}' / folder


def finished(output, module, config):
    """Every planned response generated and every extraction accepted or recorded as failed."""
    if run_status(output) == 'completed':
        return True
    if run_status(output) != 'partial':
        return False
    planned = module.layout(module.load_config(config)) if hasattr(module, 'layout') else \
        validation_studies.expected_layout(module.load_config(config))
    return len(bench.read_rows(output / 'transcripts.jsonl')) == len(planned)


def nominal_calls(module, config):
    plan = module.plan(config)
    return plan.get('nominal_calls_including_extraction') or plan['nominal_provider_calls']


async def run_one(args, number, title, module, model, wording, config, output):
    label = f'Experiment {number} ({title}) / {model} / wording {wording}'
    command = args.command
    # partial: finished, with extractions that failed validation recorded as missing
    if command == 'run' and finished(output, module, config):
        print(f'== {label}: already {run_status(output)}, skipping', flush=True)
        return label, 'finished'
    if command == 'run' and output.exists():
        command = 'resume'
    if command in ('resume', 'score') and not (output / 'manifest.json').exists():
        print(f'== {label}: no saved run in {output}, skipping', flush=True)
        return label, 'not started'
    cap = args.max_calls or int(1.5 * nominal_calls(module, module.load_config(config))) + 200
    output.parent.mkdir(parents=True, exist_ok=True)
    print(f'== {label}: {command} -> {output} (cap {cap})', flush=True)
    study_args = SimpleNamespace(command=command, config=config, output=output, max_calls=cap,
        interval=args.interval, timeout=args.timeout, free_tier_confirmed=args.free_tier_confirmed,
        retry_failed=args.retry_failed)
    try:
        await module.main(study_args)
    except Exception as error:  # one stopped run must not cancel the others; rerun to resume it
        print(f'== {label} stopped: {type(error).__name__}: {error}', flush=True)
        return label, f'stopped: {error}'
    return label, 'finished' if finished(output, module, config) else run_status(output)


async def collect(args, runs):
    providers = {run[5]['run']['provider'] for run in runs}
    env = dotenv_values(ROOT / '.env')
    for provider in providers | {'gemini'}:  # extraction always uses Gemini
        if not env.get(PROVIDER_KEYS[provider]):
            raise SystemExit(f'{PROVIDER_KEYS[provider]} missing from .env; credentials not displayed.')
    claude = None
    if 'anthropic' in providers:
        claude = AnthropicChat(env['ANTHROPIC_API_KEY'], args.timeout)
        bench.PROVIDER_CLIENTS.update({run[3]: claude for run in runs if run[5]['run']['provider'] == 'anthropic'})
    try:
        return await asyncio.gather(*(run_one(args, *run) for run in runs))
    finally:
        if claude:
            await claude.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['plan', 'check', 'run', 'resume', 'score', 'status', 'report', 'analyze', 'publish'])
    parser.add_argument('--experiment', choices=['1', '2', '3', '4', 'all'], default='all')
    parser.add_argument('--model', default='all', help='One patient model from the configs, or all.')
    parser.add_argument('--wording', default='all', help='One clinician wording id (a, b, c), or all.')
    parser.add_argument('--output-root', type=Path, default=ROOT / 'artifacts/validation')
    parser.add_argument('--max-calls', type=int, help='Per-run provider call cap (default 1.5x nominal + 200).')
    parser.add_argument('--interval', type=float, default=0, help='Seconds between requests within a run (13 suits a Gemini free tier).')
    parser.add_argument('--timeout', type=float, default=180)
    parser.add_argument('--free-tier-confirmed', action='store_true')
    parser.add_argument('--retry-failed', action='store_true',
                        help='With score: attempt extractions that previously failed validation once more.')
    args = parser.parse_args()
    if (args.max_calls is not None and args.max_calls < 1) or args.interval < 0 or args.timeout <= 0:
        parser.error('Invalid call cap, interval or timeout.')
    runs = list(selected(args))
    if not runs:
        parser.error('No planned run matches the filters.')

    if args.command in ('plan', 'check'):
        total = 0
        for number, title, module, model, wording, config, output in runs:
            calls = nominal_calls(module, module.load_config(config))
            total += calls
            print(f'Experiment {number} ({title}) / {model} / wording {wording}: {calls} nominal calls')
        print(f'{len(runs)} runs, {total} nominal calls (retries and regeneration add more)')
        return
    if args.command == 'status':
        for number, title, module, model, wording, config, output in runs:
            count = lambda name: len(bench.read_rows(output / name))
            state = (f"{run_status(output)}: {count('transcripts.jsonl')} transcripts, {count('scores.jsonl')} scores"
                     if (output / 'manifest.json').exists() else 'not started')
            print(f'Experiment {number} / {model} / wording {wording}: {state}')
        return
    if args.command == 'report':
        for number, title, module, model, wording, config, output in runs:
            if (output / 'manifest.json').exists():
                saved = json.loads((output / 'manifest.json').read_text())['config']
                if not bench.same_config(saved, module.load_config(config)):
                    parser.exit(2, f'{output}: config differs from saved run.\n')
                module.summarize(output)
        print(f'Rebuilt reports under {args.output_root}')
        return
    if args.command == 'analyze':
        models = list(dict.fromkeys(run[3] for run in runs))
        if len(models) != 2:
            parser.error('analyze compares exactly two patient models.')
        result = pooled_analysis.analyze([(run[0], run[3], run[4], run[6]) for run in runs], models)
        titles = {n: STUDIES[n][0] for n in dict.fromkeys(run[0] for run in runs)}
        pooled_analysis.write(result, args.output_root / 'analysis', titles)
        print(f"Wrote {args.output_root / 'analysis/pooled_report.md'}")
        return

    if args.command == 'publish':
        unfinished = [run[6] for run in runs if not finished(run[6], run[2], run[5])]
        if unfinished:
            parser.exit(2, f'{len(unfinished)} runs are not finished; publish only complete records.\n')
        for number, title, module, model, wording, config, output in runs:
            target = RESULTS / STUDIES[number][3] / model / f'wording_{wording}'
            target.mkdir(parents=True, exist_ok=True)
            for name in PUBLISHED:
                if (output / name).exists():
                    shutil.copyfile(output / name, target / name)
        for name in ('pooled_report.md', 'pooled_report.json'):
            if (args.output_root / 'analysis' / name).exists():
                shutil.copyfile(args.output_root / 'analysis' / name, RESULTS / name)
        print(f'Published {len(runs)} runs to {RESULTS.relative_to(ROOT)}')
        return

    if not args.free_tier_confirmed:
        parser.error('Provider calls require --free-tier-confirmed after checking billing; plan/check/status/report/analyze are offline.')
    results = asyncio.run(collect(args, runs))
    for label, status in results:
        print(f'{label}: {status}')
    if any(status not in ('completed', 'finished') for _, status in results):
        parser.exit(2, 'Some runs are not complete; rerun the same command to resume them.\n')


if __name__ == '__main__':
    main()
