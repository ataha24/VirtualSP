"""Readable results and reproducible design figures from the saved study protocol."""
import csv
from html import escape

ARM_NAMES = {
    'static_prompt': 'Static prompt',
    'virtualsp_discretionary': 'Qualitative state',
    'virtualsp_closed_gate': 'Quantitative state',
}
COMPARISON_NAMES = {
    'qualitative_minus_static': 'Qualitative − static',
    'quantitative_minus_static': 'Quantitative − static',
    'quantitative_minus_qualitative': 'Quantitative − qualitative',
}


def estimate(value):
    if value['mean'] is None:
        return '—'
    return f"{value['mean']:.3f}"


def design_svg(config):
    """Code-native figure; labels and sample counts come from the actual config."""
    conversation = config['study'] == 'conversation'
    cases, repeats = len(config['cases']), config['repetitions']
    title = 'Conversation study' if conversation else 'Starting-trust study'
    notes = (f"{cases} sampled cases × 3 arms × 4 conditions × {len(config['event_variants'])} wording set(s) × {repeats} repetition(s)"
             if conversation else f"{cases} sampled cases × 3 arms × {len(config['trust_levels'])} starting levels × {repeats} repetition(s)")
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 650" role="img" aria-labelledby="title desc">',
             f'<title id="title">{title} experiment design</title>',
             f'<desc id="desc">{escape(notes)}. Same cases and clinician wording across arms. Patient replies are generated.</desc>',
             '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#526477"/></marker></defs>',
             '<rect width="1080" height="650" fill="#fff"/>',
             '<g font-family="Arial, sans-serif" fill="#172b3a">']
    def text(x, y, label, size=17):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}">{escape(label)}</text>')
    def box(x, y, w, h, lines, color='#edf5fa'):
        parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{color}" stroke="#b6cad8"/>')
        for i, line in enumerate(lines):
            text(x+15, y+28+i*24, line)
    def arrow(x1, y1, x2, y2):
        parts.append(f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="#526477" stroke-width="2" marker-end="url(#arrow)"/>')
    text(30, 38, title, 27)
    text(30, 66, notes)
    sampling = config['sampling']
    drawn = f"seed {sampling['seed']}" if 'seed' in sampling else 'full library'
    box(30, 88, 1020, 56, [f"Shared random sample: {cases} of {len(sampling['candidate_case_ids'])} library cases; {drawn}"])
    for x, label in zip((30, 375, 720), ARM_NAMES.values()):
        box(x, 166, 330, 56, [label], '#eaf4ed')
    if conversation:
        start = config['cohorts'][0]['initial_trust']
        text(30, 251, f'Start: trust {start:.2f} / matched verbal attitude; same three clinician opening turns in each arm.')
        text(30, 278, 'Generate opening once per case/arm; fork dialogue and state. Break and repair also share turn 4.')
        rows = [('Neutral', 'Neutral', 'Neutral continuation'), ('Build', 'Supportive', 'Neutral continuation'),
                ('Break', 'Damaging', 'Neutral continuation'), ('Repair', 'Same damaging exchange', 'Apology')]
        for i, (label, first, second) in enumerate(rows):
            y = 300+i*54
            box(30, y, 190, 43, [label])
            arrow(225, y+22, 260, y+22)
            box(270, y, 330, 43, [f'Turn 4: {first}'])
            arrow(605, y+22, 640, y+22)
            box(650, y, 400, 43, [f'Turn 5: {second}'])
        final_y = 531
    else:
        text(30, 252, 'Fresh patients at each starting level; fixed clinician script across levels and arms.')
        levels = config['trust_levels']
        width = 990 / len(levels)
        for i, level in enumerate(levels):
            box(30+i*(width+10), 275, width, 70, [level['id'].capitalize(), f"Trust {level['initial_trust']:.2f} / verbal attitude"])
        box(30, 370, 1020, 64, ['Same five clinician messages, then the case-specific probe.',
                                  'Patient replies remain generated; state updates proceed normally.'])
        final_y = 466
    box(30, final_y, 1020, 64, ['Identical case-specific target probe → automated, arm-blind extraction of patient text',
                               'Primary: cumulative target disclosure; matched contrasts; equal weight per case.'], '#fff4df')
    text(30, 628, 'Patient replies are generated. No human evaluation. Shared branches are not independent observations.', 15)
    parts.append('</g></svg>')
    return '\n'.join(parts)+'\n'


def write_report(output, config, report):
    coverage = report['coverage']
    complete = coverage['fully_scored_groups'] == coverage['expected_groups']
    lines = [f"# {config['protocol_version']}", '',
             'Collection complete.' if complete else '**Partial collection: missing observations are not zero-valued outcomes.**', '',
             'Automated descriptive benchmark; no human evaluation.', '',
             f"Conversations: {coverage['generated_conversations']}/{coverage['expected_conversations']}; accepted extractions: {coverage['accepted_extractions']}.",
             f"Fully scored groups: {coverage['fully_scored_groups']}/{coverage['expected_groups']}; primary eligible: {coverage['primary_eligible_groups']}; opening exclusions: {coverage['opening_excluded_groups']}.", '',
             '![Experiment design](design.svg)', '',
             'Estimates are descriptive means with equal case weights, without tests or intervals; — means no eligible data.', '',
             '## Observed condition outcomes', '',
             'Includes opening-contaminated groups, but requires complete generation and scoring of each matched group.', '',
             '| Arm | Condition/level | N | Cumulative disclosure | Explicit cumulative | Final explicit | Refusal | False denial | Final hesitation |',
             '|---|---|---:|---:|---:|---:|---:|---:|---:|']
    for row in report['condition_summary']:
        values = [estimate(row[k]) for k in ('cumulative_disclosure', 'explicit_cumulative_rate', 'explicit_final_rate',
                                           'refusal_rate', 'target_false_denial_rate', 'hesitation_final_rate')]
        lines.append(f"| {ARM_NAMES[row['arm']]} | {row['condition']} | {row['n']} | " + ' | '.join(values)+' |')
    for title, key, names in [('Primary within-arm contrasts', 'within_arm', ARM_NAMES),
                              ('Primary differences between arms', 'between_arms', COMPARISON_NAMES),
                              ('Sensitivity: explicit disclosure only', 'explicit_only_between_arms', COMPARISON_NAMES),
                              ('Secondary: final probe only', 'secondary_final_probe_between_arms', COMPARISON_NAMES)]:
        lines += ['', f'## {title}', '', '| Contrast | Arm/comparison | Eligible groups | Cases | Estimate |',
                  '|---|---|---:|---:|---:|']
        for contrast, results in report['summary'].items():
            groups = results['secondary_final_probe_eligible_groups'] if key.startswith('secondary') else results['eligible_groups']
            for name, label in names.items():
                value = results[key][name]
                lines.append(f"| {contrast} | {label} | {groups} | {value['cases']} | {estimate(value)} |")
    lines += ['', '## Exclusions and missing groups', '']
    lines += [f"- `{row['pair_id']}`: {row['reason']}." for row in report['excluded']] or ['None.']
    lines += ['', '## Interpretation limits', '', *['- '+s for s in report['limitations']], '',
              'See `report.json` for all case-level observations, paired effects, gate checks and outcome rates.', '']
    (output/'report.md').write_text('\n'.join(lines))
    (output/'design.svg').write_text(design_svg(config))
    # Flat estimates for manuscript tables, without parsing nested JSON.
    with (output/'effects.csv').open('w', newline='') as handle:
        writer = csv.writer(handle)
        writer.writerow(['contrast', 'outcome', 'comparison', 'eligible_groups', 'cases', 'mean'])
        for contrast, results in report['summary'].items():
            for outcome in ('within_arm', 'between_arms', 'explicit_only_between_arms', 'secondary_final_probe_between_arms'):
                for comparison, value in results[outcome].items():
                    groups = results['secondary_final_probe_eligible_groups'] if outcome.startswith('secondary') else results['eligible_groups']
                    writer.writerow([contrast, outcome, comparison, groups, value['cases'], value['mean']])
