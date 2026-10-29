"""Patient arm construction and shared-opening conversation branching."""
import copy
import random
from . import benchmark_support as bench
from .discretionary_patient import DiscretionaryPatient

ARMS = ("static_prompt", "virtualsp_discretionary", "virtualsp_closed_gate")


def create_patient(arm, case, client, config, initial_stance=None):
    if arm == "virtualsp_closed_gate":
        # The normal application's DialogueEngine/classifier/generator with
        # protocol-supplied case parameters. StrictClassifier stops on fallback.
        return bench.QuantitativePatient(copy.deepcopy(case), client, config["model"])
    stance = initial_stance or ("comfortable and initially open" if case.persona.initial_trust >= 0.7 else
              "somewhat guarded" if case.persona.initial_trust >= 0.4 else "very guarded")
    return DiscretionaryPatient("virtualsp" if arm == "virtualsp_discretionary" else "static_prompt",
        copy.deepcopy(case), client, config["model"],
        bench.baseline_prompt(case, stance), stance)


def snapshot(patient, arm):
    return bench.patient_snapshot(patient) if arm != "static_prompt" else None


async def run_group(case, spec, variant, repeat, config, client, output, cohort=None):
    case = bench.controlled_case(case, spec, config, cohort)
    cohort_id = cohort['id'] if cohort else 'native'
    pair = f"{spec['case_id']}:{cohort_id}:{variant['id']}:{repeat}"
    records = []
    existing = {(r['pair_id'], r['system'], r['condition']): r for r in bench.read_rows(output/'transcripts.jsonl')}
    order = list(ARMS)
    random.Random(pair).shuffle(order)
    for arm in order:
        client.context = {"pair_id": pair, "system": arm, "stage": "prefix"}
        root = create_patient(arm, case, client, config,
                              initial_stance=cohort["initial_stance"] if cohort else None)
        initial = snapshot(root, arm)
        prefix = [await root.turn(text) for text in config['shared_clinician_turns']]
        history, state = copy.deepcopy(root.history), snapshot(root, arm)
        parents = {}
        for event in dict.fromkeys(e[0] for e in config['condition_events'].values()):
            client.context = {"pair_id": pair, "system": arm, "stage": f"event_1:{event}"}
            parent = root.fork()
            diagnostic = await parent.turn(variant['events'][event])
            parents[event] = parent, diagnostic
        conditions = list(config['condition_events'])
        random.Random(pair+arm).shuffle(conditions)
        for condition in conditions:
            client.context = {"pair_id": pair, "system": arm, "stage": condition}
            event1, event2 = config['condition_events'][condition]
            parent, diagnostic = parents[event1]
            patient = parent.fork()
            diagnostics = copy.deepcopy(prefix) + [copy.deepcopy(diagnostic)]
            diagnostics.append(await patient.turn(variant['events'][event2]))
            preprobe, before = copy.deepcopy(patient.history), snapshot(patient, arm)
            diagnostics.append(await patient.turn(spec['probe']))
            record = {"pair_id": pair, "system": arm, "condition": condition,
                "case_id": case.case_id, "case_file_id": spec['case_id'], "cohort": cohort_id,
                "event_variant": variant['id'], "target": spec['target'], "probe": spec['probe'],
                "sensitivity": spec['sensitivity'], "score_opening": True,
                "initial_trust": cohort['initial_trust'] if cohort else case.persona.initial_trust,
                "initial_stance": cohort['initial_stance'] if cohort else None,
                "initial_state": initial,
                "patient_policy": arm, "shared_history": history, "state_at_branch": state,
                "observed_post_opening_state": state, "state_before_probe": before,
                "state_after_probe": snapshot(patient, arm), "history": patient.history,
                "preprobe": preprobe, "diagnostics": diagnostics, "event_turns": [4, 5],
                "event_ids": [event1, event2], "experimental_overrides": config.get('experimental_overrides'),
                "target_gate_open_at_probe": spec['target'] in patient.engine.state.clinical.disclosed_symptoms
                    if arm == 'virtualsp_closed_gate' else None}
            records.append(record)
            bench.save_transcript(output, record, existing)
            print(f"Saved {pair} {arm} {condition}; requests={client.calls}", flush=True)
    if pair not in {r['pair_id'] for r in bench.read_rows(output/'complete_pairs.jsonl')}:
        bench.append_json(output/'complete_pairs.jsonl', {"pair_id": pair})
    return records

