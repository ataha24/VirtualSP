"""Plan, collect or report the four validation studies (numbered as in the manuscript).

  python scripts/run_validation_studies.py check
  python scripts/run_validation_studies.py run --free-tier-confirmed
  python scripts/run_validation_studies.py report
  python scripts/run_validation_studies.py resume --experiment 3 --free-tier-confirmed

plan/check/report are offline. run, resume and score call Gemini with GEMINI_API_KEY from .env.
run starts a study fresh, resumes an unfinished folder, and skips a completed one.
"""
import argparse
import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.evaluation import benchmark_support as bench
from src.evaluation import enforcement_study, factorial_study, validation_studies
from src.evaluation.discretionary_patient import AppraisalError

# experiment: (title, module, config, output folder, call cap)
STUDIES = {
    1: ('starting trust', validation_studies, 'experiments/trust_starting_levels_six_case.json', 'starting-trust-six-case', 2000),
    2: ('conversation history', validation_studies, 'experiments/trust_conversation_six_case.json', 'conversation-six-case', 2000),
    3: ('trust x frustration', factorial_study, 'experiments/trust_frustration_factorial_design.json', 'trust-frustration-six-case', 2000),
    4: ('enforcement ablation', enforcement_study, 'experiments/quantitative_enforcement_ablation_design.json', 'enforcement-six-case', 500),
}


def run_status(output):
    try:
        return json.loads((output / 'run_status.json').read_text()).get('status')
    except (OSError, ValueError):
        return None


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['plan', 'check', 'run', 'resume', 'score', 'report'])
    parser.add_argument('--experiment', choices=['1', '2', '3', '4', 'all'], default='all')
    parser.add_argument('--output-root', type=Path, default=ROOT / 'artifacts')
    parser.add_argument('--max-calls', type=int, help='Per-study provider call cap (default 2000; 500 for Experiment 4).')
    parser.add_argument('--interval', type=float, default=13)
    parser.add_argument('--timeout', type=float, default=120)
    parser.add_argument('--free-tier-confirmed', action='store_true')
    args = parser.parse_args()
    if (args.max_calls is not None and args.max_calls < 1) or args.interval < 0 or args.timeout <= 0:
        parser.error('Invalid call cap, interval or timeout.')
    selected = STUDIES if args.experiment == 'all' else {int(args.experiment): STUDIES[int(args.experiment)]}

    for number, (title, module, config, folder, cap) in selected.items():
        output = args.output_root / folder
        command = args.command
        if command == 'run' and run_status(output) == 'completed':
            print(f'== Experiment {number}: {title} already completed in {output}, skipping')
            continue
        if command == 'run' and output.exists():
            command = 'resume'
        if command in ('report', 'resume', 'score') and not (output / 'manifest.json').exists():
            print(f'== Experiment {number}: {title}: no saved run in {output}, skipping')
            continue
        print(f'== Experiment {number}: {title}: {command}' + ('' if command in ('plan', 'check') else f' -> {output}'), flush=True)
        study_args = SimpleNamespace(command=command, config=ROOT / config, output=output,
            max_calls=args.max_calls or cap, interval=args.interval, timeout=args.timeout,
            free_tier_confirmed=args.free_tier_confirmed)
        try:
            asyncio.run(module.main(study_args))
        except (bench.RequestStopped, AppraisalError, ValueError) as error:
            parser.exit(2, f'Experiment {number} stopped: {error}\n')


if __name__ == '__main__':
    main()
