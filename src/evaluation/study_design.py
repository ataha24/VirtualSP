"""Expand an experiment config into one run per patient model and clinician wording.

Each experiment config is itself a complete run definition (its first model and
wording "a"), plus a `models` block and a `wordings` reference. Expansion swaps
in the model, its request settings, and the wording's clinician messages, so
every run is checked and resumed by the unchanged study module.
"""
import copy
import json

from . import benchmark_support as bench


def wordings(config):
    spec = config['wordings']
    texts = json.loads((bench.ROOT / spec['file']).read_text())['wordings']
    return {w: texts[w] for w in spec['ids']}


def _apply_wording(c, text):
    opening = list(text['opening'])
    events = dict(text['events'])
    if c['study'] in ('starting_trust', 'conversation'):
        c['shared_clinician_turns'] = opening
    if c['study'] == 'starting_trust':
        c['fixed_clinician_turns'] = opening + [events['neutral'], events['neutral_continuation']]
    if c['study'] == 'conversation':
        c['event_variants'] = [{'id': f"wording_{c['run']['wording']}", 'events': events}]
    c['probes'] = dict(text['probes'])


def expand(config):
    """Yield (model, wording, run config) for every model and wording in the design."""
    base = bench.read_config(config)
    texts = wordings(base)
    first = texts[base['wordings']['ids'][0]]
    # The base config must already hold the first wording, so the file reads as a real run.
    reference = {'run': {'wording': base['wordings']['ids'][0]}, 'study': base['study'],
                 **{k: base[k] for k in ('shared_clinician_turns', 'fixed_clinician_turns', 'event_variants') if k in base}}
    expected = copy.deepcopy(reference)
    _apply_wording(expected, first)
    expected.pop('probes')
    if expected['study'] == 'conversation':
        expected['event_variants'][0]['id'] = base['event_variants'][0]['id']
    if expected != reference:
        raise ValueError('Config clinician messages differ from its first wording in wordings.json.')
    for model, settings in base['models'].items():
        for wording, text in texts.items():
            c = copy.deepcopy(base)
            for key in ('models', 'wordings'):
                c.pop(key)
            c['model'] = model
            c['run'] = {'model': model, 'wording': wording, 'provider': settings['provider']}
            overrides = c.setdefault('phase_overrides', {})
            for phase, values in settings.get('phase_overrides', {}).items():
                overrides[phase] = {**overrides.get(phase, {}), **values}
            if not overrides:
                c.pop('phase_overrides')
            c['protocol_version'] = f"{base['protocol_version']}-{model}-wording-{wording}"
            _apply_wording(c, text)
            yield model, wording, c
