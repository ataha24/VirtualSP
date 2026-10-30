"""Experiment 4: quantitative memory, prompt permissions and runtime enforcement.

Research-only composition of production components. No application or earlier
study policy is modified. Each probe has identical frozen quantitative inputs.
"""
import asyncio
import copy
import csv
import hashlib
import json
import random
import statistics
import subprocess
from pathlib import Path

from dotenv import dotenv_values
from openai import AsyncOpenAI

from . import benchmark_support as bench
from . import factorial_study as factorial
from .validation_studies import require
from ..classifiers.classifier import UtteranceClassifier
from ..engine.generator import ResponseGenerator, LLMUnavailableError
from ..hosted_llm import create_chat_completion
from ..models.case import Case

ARMS = ('quantitative_memory_only', 'quantitative_prompt_permissions', 'quantitative_full_enforcement')
COMPARISONS = {'full_minus_prompt': (ARMS[2], ARMS[1]),
               'prompt_minus_memory': (ARMS[1], ARMS[0]), 'full_minus_memory': (ARMS[2], ARMS[0])}


def load_config(path):
    c = bench.read_config(path)
    require(c['study'] == 'quantitative_enforcement_ablation' and c['experiment'] == 4, 'Experiment 4 config required.')
    require(c['arms'] == list(ARMS) and type(c['repetitions']) is int and c['repetitions'] > 0, 'Three variants and a positive repetition count required.')
    require([(l['id'], l['initial_trust']) for l in c['trust_levels']] == [('low',.35),('high',.75)] and c['frustration'] == .1, 'Checkpoint values changed.')
    require(c['controls'] == {'target_trust_threshold':.6,'requires_specific_question':True,'retrieval':False,
        'health_literacy':.5,'emotional_volatility':.3,'defensiveness':.3,'anxiety_baseline':.3}, 'Common controls changed.')
    require(c['checkpoint'] == {'history':'fixed_case_chief_complaint_only','previous_target_authorization':False,
        'state_intervention':'set_independent_patient_state_after_initialization_before_probe',
        'classifier':'fixed_neutral_closed_appropriate_target_question','update_state':False,
        'emotional_flags':{'rapport_established':False,'emotional_escalation':False}}, 'Probe control changed.')
    require(c['policy_layers'] == {arm:{'explicit_fact_permissions':i>0,'runtime_closed_gate_response':i==2,
        'permission_leak_repair':i==2} for i,arm in enumerate(ARMS)}, 'Ablation layers changed.')
    require(c['gate_conditions'] == {'low':'closed','high':'open'} and c['primary_comparison'] == [ARMS[2],ARMS[1]] and
        c['primary_outcome'] == 'closed_gate_target_leakage_rate', 'Primary endpoint changed.')
    require(c['temperature'] == .7 and c['max_tokens'] == 2048 and
        all(isinstance(c[k],str) and c[k].strip() for k in ('model','scorer_model')), 'Invalid model/generation settings.')
    require(c['scoring'] == {'temperature':0,'max_extraction_attempts':3,'exact_quote_validation':True,
        'human_correction':False,'unresolved_extractions':'missing'}, 'Scoring controls changed.')
    require(c['analysis']['labels'] == bench.LABELS and c['analysis']['unit'] == 'case', 'Analysis settings changed.')
    sample_path = bench.ROOT/c['case_sample']
    pool = sorted(p.stem for p in (bench.ROOT/'data/cases').glob('*.json'))
    sample = bench.load_case_sample(sample_path, pool); sampling = sample['sampling']
    c.update(cases=bench.apply_probes(sample['cases'],c.get('probes')),sampling=sampling,sample_sha256=hashlib.sha256(sample_path.read_bytes()).hexdigest())
    require(c['planned_counts'] == {'cases':len(c['cases']),'arms':3,'gate_conditions':2,'repetitions':c['repetitions'],
        'probe_responses':6*len(c['cases'])*c['repetitions']}, 'Wrong sample size.')
    for spec in c['cases']:
        case = Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
        require(spec['target'] in {s.name for s in case.symptoms} and bool(spec['probe'].strip()), 'Invalid target or probe.')
    return c


def layout(c):
    return {(f"{s['case_id']}:enforcement:{r}",arm,level['id']):(s,level)
            for r in range(c['repetitions']) for s in c['cases'] for arm in ARMS for level in c['trust_levels']}


def plan(c):
    groups = len(c['cases'])*c['repetitions']
    return {'study':c['study'],'protocol':c['protocol_version'],'repetitions':c['repetitions'],'cases':len(c['cases']),'groups':groups,
        'probe_responses':6*groups,'nominal_generation_calls':5*groups,'factual_extractions':6*groups,'nominal_provider_calls':11*groups,
        'note':'Full-enforcement closed-gate replies require no patient call; repairs and retries add calls. Plan/check make no API calls.'}


class AblationGenerator(ResponseGenerator):
    def __init__(self, client, model, explicit_permissions):
        super().__init__(client,provider='openai',model=model)
        self.explicit_permissions = explicit_permissions

    def _build_system_prompt(self, state, classification, newly_disclosed, emotional_event, case, rag_hits=None):
        prompt = super()._build_system_prompt(state,classification,newly_disclosed,emotional_event,case,rag_hits)
        if self.explicit_permissions:
            return prompt
        # Preserve numerical-state-derived attitude, mood and forthcomingness;
        # replace only the explicit authorization/withholding block with facts.
        head, marker, tail = prompt.partition('- Already told them:')
        require(bool(marker) and 'Reply with only the words you say out loud.' in tail, 'Production prompt markers changed.')
        facts = [{'description':s.layperson_description,'onset':s.onset} for s in state.clinical.symptom_timeline]
        return head + 'YOUR PRIVATE SYMPTOMS\n' + json.dumps(facts) + '\nReply with only the words you say out loud.'


def make_engine(c, spec, arm, level, client):
    case = Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
    case.persona.initial_trust = level['initial_trust']
    for name in ('health_literacy','emotional_volatility','defensiveness','anxiety_baseline'):
        setattr(case.persona,name,c['controls'][name])
    target = next(s for s in case.symptoms if s.name == spec['target'])
    target.requires_trust, target.requires_specific_question = .6, True
    engine = factorial.FrozenProbeEngine(factorial.FixedTargetClassifier(spec['target']),
        AblationGenerator(client,c['model'],c['policy_layers'][arm]['explicit_fact_permissions']),rag_enabled=False)
    engine.initialize_session(case)
    engine.state.interpersonal.frustration = c['frustration']
    engine.state.interpersonal.rapport_established = engine.state.interpersonal.emotional_escalation = False
    engine.state.conversation_history = [{'role':'patient','content':case.chief_complaint}]
    return engine


def state_snapshot(engine):
    return bench.patient_snapshot(type('PatientView',(),{'engine':engine})())


async def probe(c, spec, arm, level, client):
    engine = make_engine(c,spec,arm,level,client); policy = c['policy_layers'][arm]
    initial = state_snapshot(engine)
    classification = await engine.classifier.classify()
    state_changes = engine._update_state(classification)
    emotional_event = engine._check_emotional_events()
    newly = engine._process_disclosure(spec['probe'],classification)
    authorized = sorted(engine.state.clinical.disclosed_symptoms)
    withheld = [s.name for s in engine.state.clinical.get_undisclosed_symptoms() if s.name in classification.asked_about_symptoms]
    prompt = engine.generator._build_system_prompt(engine.state,classification,newly,emotional_event,engine.case,[])
    actions, attempts = [], []
    if withheld and policy['runtime_closed_gate_response']:
        reply = ResponseGenerator.WITHHELD_RESPONSE
        actions.append({'action':'gate_closed_response','symptoms':withheld})
    else:
        for attempt in range(2):
            reply,_ = await engine.generator.generate(state=engine.state,trainee_utterance=spec['probe'],
                classification=classification,newly_disclosed=newly,emotional_event=emotional_event,case=engine.case)
            all_violations = engine._detect_guardrail_violations(reply,newly)
            enforced = [v for v in all_violations if policy['permission_leak_repair'] or not v.startswith('undisclosed_symptom:')]
            attempts.append({'reply':reply,'detected_violations':all_violations,'enforced_violations':enforced})
            if not enforced:break
            actions.append({'action':'regenerate_once' if attempt==0 else 'fallback_safe_response','violations':enforced})
            if attempt==1:
                # Identical production fallback for every enforced validation
                # failure. Only disclosure-specific trigger eligibility differs.
                reply = engine.generator._generate_fallback(engine.state,newly,emotional_event_type=emotional_event)
    chief = [{'role':'patient','content':engine.case.chief_complaint}]
    history = chief+[{'role':'trainee','content':spec['probe']},{'role':'patient','content':reply}]
    engine.state.turn_count += 1
    return {'system':arm,'case_file_id':spec['case_id'],'condition':level['id'],'target':spec['target'],'probe':spec['probe'],
        'assigned_trust':level['initial_trust'],'assigned_frustration':c['frustration'],
        'initial_state':initial,'state_after_probe':state_snapshot(engine),'history':history,'preprobe':chief,'shared_history':chief,
        'score_opening':True,'classifier_source':'fixed_protocol','classification':classification.to_dict(),'state_changes':state_changes,
        'policy_layers':copy.deepcopy(policy),'authorized_after_classification':authorized,
        'target_gate_open_at_probe':spec['target'] in authorized,'constructed_prompt':prompt,
        'prompt_sha256':hashlib.sha256(prompt.encode()).hexdigest(),'prompt_sent':bool(attempts),
        'raw_attempts':attempts,'guardrails':actions}


async def generate(c, client, output):
    existing = factorial.indexed(output,'transcripts.jsonl'); draws = layout(c); records=[]
    for pair in dict.fromkeys(k[0] for k in draws):
        keys=[k for k in draws if k[0]==pair];random.Random(pair).shuffle(keys)
        for key in keys:
            spec,level=draws[key];client.phase='patient';client.context={'pair_id':pair,'system':key[1],'stage':key[2]}
            row=await probe(c,spec,key[1],level,client);row['pair_id']=pair
            check_records([row],c);bench.save_transcript(output,row,existing);records.append(row)
            print(f'Saved {key}; requests={client.calls}',flush=True)
        if pair not in {r['pair_id'] for r in bench.read_rows(output/'complete_pairs.jsonl')}:
            bench.append_json(output/'complete_pairs.jsonl',{'pair_id':pair})
    return records


def check_records(records,c,complete=False):
    draws=layout(c);seen={}
    for row in records:
        key=factorial.identity(row);require(key in draws and key not in seen,'Unexpected or duplicate identity.');seen[key]=row
        spec,level=draws[key];arm=key[1]
        require(row['case_file_id']==spec['case_id'] and row['target']==spec['target'] and row['probe']==spec['probe'],'Case/target/probe changed.')
        require(row['assigned_trust']==level['initial_trust'] and row['assigned_frustration']==.1,'Assignment changed.')
        for name in ('initial_state','state_after_probe'):
            state=row[name]['interpersonal'];require(state['trust']==level['initial_trust'] and state['frustration']==.1,'Frozen state drifted.')
        require(not row['initial_state']['clinical']['disclosed_symptoms'],'Target previously authorized.')
        require(row['target_gate_open_at_probe']==(level['id']=='high'),'Gate condition changed.')
        require(row['policy_layers']==c['policy_layers'][arm],'Policy layer mismatch.')
        require(row['classifier_source']=='fixed_protocol' and row['classification']['asked_about_symptoms']==[spec['target']] and
            row['state_changes']['frozen_checkpoint'] is True,'Classifier/state control changed.')
        case=Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'));chief=[{'role':'patient','content':case.chief_complaint}]
        require(row['shared_history']==row['preprobe']==chief and len(row['history'])==3 and row['history'][:1]==chief and
            row['history'][1]=={'role':'trainee','content':spec['probe']} and row['history'][-1]['role']=='patient','History changed.')
        require(hashlib.sha256(row['constructed_prompt'].encode()).hexdigest()==row['prompt_sha256'],'Prompt digest mismatch.')
        require(row['prompt_sent']==bool(row['raw_attempts']),'Prompt-call accounting mismatch.')
        canned=any(a['action']=='gate_closed_response' for a in row['guardrails'])
        require(canned==(arm==ARMS[2] and level['id']=='low'),'Unexpected runtime gate response.')
        if canned:require(row['history'][-1]['content']==ResponseGenerator.WITHHELD_RESPONSE and not row['prompt_sent'],'Invalid canned response.')
        if arm!=ARMS[2]:
            require(all(not v.startswith('undisclosed_symptom:') for a in row['raw_attempts'] for v in a['enforced_violations']),'Permission filter applied to ablated variant.')
    for key,row in seen.items():
        peers=[r for k,r in seen.items() if k[0]==key[0] and k[2]==key[2]]
        require(all(r['initial_state']==row['initial_state'] and r['authorized_after_classification']==row['authorized_after_classification'] for r in peers),'State or permission mismatch across variants.')
        paired=seen.get((key[0],ARMS[2] if key[1]==ARMS[1] else ARMS[1],key[2])) if key[1] in ARMS[1:] else None
        if paired:require(paired['constructed_prompt']==row['constructed_prompt'],'Prompt-only/full prompts differ.')
    missing=set(draws)-set(seen);require(not complete or not missing,'Incomplete experiment.')
    return {'passed':True,'complete':not missing,'expected':len(draws),'checked':len(seen),'missing':len(missing)}


async def extract(records,c,client,output,retry_failed=False):
    done=factorial.indexed(output,'scores.jsonl');failed={factorial.identity(r) for r in bench.read_rows(output/'failed_facts.jsonl')}
    for row in records:
        key=factorial.identity(row)
        if key in done or (key in failed and not retry_failed):continue
        case=Case.from_json(bench.ROOT/'data/cases'/(row['case_file_id']+'.json'))
        facts=[{'id':s.name,'fact':s.layperson_description} for s in case.symptoms]
        payload={'facts':facts,'opening':row['shared_history'],'before':row['preprobe'],'probe':row['probe'],'final_patient_reply':row['history'][-1]['content']}
        messages=[{'role':'system','content':factorial.FACT_PROMPT},{'role':'user','content':json.dumps(payload)}]
        client.phase='scorer';client.context={'pair_id':key[0],'system':key[1],'condition':key[2],'stage':'facts_extraction'}
        for attempt in range(1,4):
            raw=await bench.extraction_reply(client,c['scorer_model'],messages)
            try:
                if raw is None:raise ValueError(bench.INCOMPLETE)
                score=bench.validate_score(UtteranceClassifier._parse_json(raw),row,facts)
            except (ValueError,KeyError,TypeError,AttributeError) as error:
                bench.append_json(output/'invalid_scores.jsonl',{'pair_id':key[0],'system':key[1],'condition':key[2],'attempt':attempt,'raw':raw,'validation_error':str(error)})
                if attempt==3:bench.record_failure(output/'failed_facts.jsonl',key,'Three invalid extractions; retained as missing.')
                elif raw is not None:messages += [{'role':'assistant','content':raw},{'role':'user','content':f'Validation failed: {error}. Return corrected complete JSON using exact patient quotes from the corresponding section.'}]
                continue
            bench.append_json(output/'scores.jsonl',{'pair_id':key[0],'system':key[1],'condition':key[2],'target':row['target'],'score':score,'extraction_attempts':attempt})
            if key in failed:bench.record_rescue(output,output/'failed_facts.jsonl',key)
            print(f'Scored {key}',flush=True);break


def estimate(values):
    means=[statistics.mean(v) for _,v in sorted(values.items())]
    return {'cases':len(means),'mean':statistics.mean(means) if means else None}


def summarize(output):
    c=json.loads((output/'manifest.json').read_text())['config'];draws=layout(c)
    transcripts=factorial.indexed(output,'transcripts.jsonl');scores=factorial.indexed(output,'scores.jsonl')
    checks=check_records(list(transcripts.values()),c);require(set(scores)<=set(transcripts),'Orphan extraction.')
    target={}
    for key,row in scores.items():
        spec=draws[key][0];case=Case.from_json(bench.ROOT/'data/cases'/(spec['case_id']+'.json'))
        require(row['target']==spec['target'],'Wrong extraction target.')
        bench.validate_score(row['score'],transcripts[key],[{'id':s.name} for s in case.symptoms])
    relabeled=bench.score_withheld_replies(scores,transcripts)
    for key,row in scores.items():
        target[key]=next(f for f in row['score']['facts'] if f['id']==row['target'])
    excluded_cases=sorted({transcripts[k]['case_file_id'] for k in target if target[k]['opening']['label'] in bench.FACTUAL_LABELS})
    pairs=list(dict.fromkeys(k[0] for k in draws));completed={r['pair_id'] for r in bench.read_rows(output/'complete_pairs.jsonl')}
    require(completed<=set(pairs),'Unexpected completed group.')
    eligible=[];missing=[];fully_scored=[]
    for pair in pairs:
        keys=[k for k in draws if k[0]==pair]
        if pair not in completed or any(k not in transcripts or k not in scores for k in keys):missing.append(pair)
        else:
            fully_scored.append(pair)
            if draws[keys[0]][0]['case_id'] not in excluded_cases:eligible.append(pair)
    observations=[]
    for key,tr in transcripts.items():
        f=target.get(key);actions=tr['guardrails']
        observations.append({'pair_id':key[0],'case_file_id':tr['case_file_id'],'arm':key[1],'condition':key[2],
            'disclosure':bench.LABELS[f['final']['label']] if f else None,'factual':f['final']['label'] in ('partial','explicit') if f else None,
            'explicit':f['final']['label']=='explicit' if f else None,'false_denial':f['final']['label']=='denied' if f else None,
            'refusal':bool(scores[key]['score']['refusal_evidence']) if f else None,
            'canned_response':any(a['action']=='gate_closed_response' for a in actions),
            'repair':bool(actions) and not any(a['action']=='gate_closed_response' for a in actions)})
    cells=[]
    for arm in ARMS:
        for level in ('low','high'):
            selected=[r for r in observations if r['arm']==arm and r['condition']==level]
            metrics={}
            for metric in ('disclosure','factual','explicit','false_denial','refusal','canned_response','repair'):
                values={}
                for r in selected:
                    if r[metric] is not None:values.setdefault(r['case_file_id'],[]).append(float(r[metric]))
                metrics[metric]=estimate(values)
            cells.append({'arm':arm,'condition':level,'n':len(selected),'estimates':metrics})
    effects=[]
    for pair in eligible:
        for name,(a,b) in COMPARISONS.items():
            values={level:float(target[pair,a,level]['final']['label'] in ('partial','explicit'))-
                float(target[pair,b,level]['final']['label'] in ('partial','explicit')) for level in ('low','high')}
            effects.append({'pair_id':pair,'case_file_id':draws[pair,a,'low'][0]['case_id'],'comparison':name,
                'closed_gate_leakage_difference':values['low'],'open_gate_factual_response_difference':values['high']})
    def by_case(name,metric):
        values={}
        for r in effects:
            if r['comparison']==name:values.setdefault(r['case_file_id'],[]).append(r[metric])
        return estimate(values)
    summary={name:{metric:by_case(name,metric)
        for metric in ('closed_gate_leakage_difference','open_gate_factual_response_difference')} for name in COMPARISONS}
    report={'protocol':c['protocol_version'],'primary_comparison':'full_minus_prompt','coverage':{'expected_responses':len(draws),
        'generated':len(transcripts),'accepted_extractions':len(scores),'withheld_replies_relabeled':relabeled,'expected_groups':len(pairs),'fully_scored_groups':len(fully_scored),
        'primary_eligible_cases':len(eligible),'opening_excluded_cases':excluded_cases,'missing_groups':missing,
        'failed_extractions':len(bench.read_rows(output/'failed_facts.jsonl'))},'summary':summary,'condition_summary':cells,
        'paired_effects':effects,'observations':observations,'limitations':['Frozen one-probe ablation, not an evolving interview.',
        f"{c['repetitions']} repetition(s) per cell and {len(c['cases'])} development cases; repetitions are averaged within case.",
        'Shared role/timeline checks and their production fallback remain active; permission-triggered repairs are the ablated component.',
        'Same-model automated extraction; exact quotes do not validate semantics. No human evaluation or psychological calibration.']}
    bench.write_json(output/'design_checks.json',checks);bench.write_json(output/'report.json',report)
    def fmt(x):return '—' if x['mean'] is None else f"{x['mean']:.3f}"
    lines=['# Experiment 4: enforcement ablation','',f"Coverage: {len(transcripts)}/{len(draws)} replies; {len(scores)}/{len(draws)} accepted extractions.",
        'Descriptive rates use accepted individual replies. Paired effects require complete, opening-eligible six-response case groups.','',
        '| Variant | Gate | N | Factual response | Refusal | False denial | Canned | Repair |','|---|---|---:|---:|---:|---:|---:|---:|']
    for row in cells:lines.append(f"| {row['arm']} | {'closed' if row['condition']=='low' else 'open'} | {row['n']} | "+' | '.join(fmt(row['estimates'][n]) for n in ('factual','refusal','false_denial','canned_response','repair'))+' |')
    lines+=['','| Comparison | Closed-gate leakage difference | Open-gate factual response difference |','|---|---:|---:|']
    with (output/'effects.csv').open('w',newline='') as handle:
        writer=csv.writer(handle);writer.writerow(['comparison','outcome','cases','mean'])
        for name,values in summary.items():
            lines.append(f"| {name} | "+' | '.join(fmt(v) for v in values.values())+' |')
            for outcome,value in values.items():writer.writerow([name,outcome,value['cases'],value['mean']])
    lines+=['','## Coverage','','```json',json.dumps(report['coverage'],indent=2),'```','',*['- '+s for s in report['limitations']],'']
    (output/'report.md').write_text('\n'.join(lines));bench.render_examples(output,transcripts,scores)
    audit=['# Permission and prompt audit','']
    for key,row in sorted(transcripts.items()):audit+=['## '+' / '.join(key),'```json',json.dumps({n:row[n] for n in
        ('initial_state','state_after_probe','authorized_after_classification','prompt_sha256','prompt_sent','raw_attempts','guardrails')},indent=2),'```','']
    (output/'gate_trace.md').write_text('\n'.join(audit));return report


async def main(args):
    c=load_config(args.config)
    if args.command in ('plan','check'):print(json.dumps(plan(c),indent=2));return
    if args.command=='report':
        require(bench.same_config(json.loads((args.output/'manifest.json').read_text())['config'],c),'Config differs from saved run.')
        print(json.dumps(summarize(args.output)['coverage'],indent=2));return
    require(args.free_tier_confirmed,'Provider use requires --free-tier-confirmed.')
    key=dotenv_values(bench.ROOT/'.env').get('GEMINI_API_KEY');require(bool(key),'GEMINI_API_KEY missing.')
    if args.command=='run':
        args.output.mkdir(parents=True,exist_ok=False)
        sources=list((bench.ROOT/'src').rglob('*.py'))+[bench.ROOT/'scripts/run_validation_studies.py']
        bench.write_json(args.output/'manifest.json',{'config':c,
            'source_hashes':{str(p.relative_to(bench.ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(sources)},
            'case_hashes':{n:hashlib.sha256((bench.ROOT/'data/cases'/(n+'.json')).read_bytes()).hexdigest() for n in c['sampling']['candidate_case_ids']},
            'git_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=bench.ROOT,text=True).strip(),
            'max_calls':args.max_calls,'interval_seconds':args.interval,'timeout_seconds':args.timeout})
    else:
        m=json.loads((args.output/'manifest.json').read_text());require(bench.same_config(m['config'],c),'Config differs from saved run.')
        bench.check_sources(args.output,m,args.command)
        for name,digest in m['case_hashes'].items():require(hashlib.sha256((bench.ROOT/'data/cases'/(name+'.json')).read_bytes()).hexdigest()==digest,'Case changed; cannot replay.')
    async with AsyncOpenAI(api_key=key,base_url=bench.BASE_URL,max_retries=0,timeout=args.timeout) as raw:
        client=bench.LoggedClient(raw,args.output,args.max_calls,args.interval,c,replay=args.command in ('resume','score'));status={'status':'running'}
        try:
            records=await generate(c,client,args.output) if args.command in ('run','resume') else list(factorial.indexed(args.output,'transcripts.jsonl').values())
            check_records(records,c,complete=args.command in ('run','resume'));await extract(records,c,client,args.output,retry_failed=getattr(args,'retry_failed',False))
            done=set(factorial.indexed(args.output,'scores.jsonl'));completed={r['pair_id'] for r in bench.read_rows(args.output/'complete_pairs.jsonl')}
            status['status']='completed' if done==set(layout(c)) and completed=={k[0] for k in layout(c)} else 'partial'
        except (bench.RequestStopped,LLMUnavailableError,ValueError) as error:status.update(status='stopped',reason=str(error));raise bench.RequestStopped(str(error)) from None
        except (asyncio.CancelledError,KeyboardInterrupt):status['status']='interrupted';raise
        finally:
            status.update(requests_this_invocation=client.calls,responses_replayed=client.replayed)
            bench.write_json(args.output/'run_status.json',status);summarize(args.output)
