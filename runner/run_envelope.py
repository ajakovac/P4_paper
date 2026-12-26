"""v10r1 runtime; the v09r3 scientific prompt and KSU contract are retained."""
import argparse
from collections import Counter
import copy
import csv
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
import ksu
import reporting
import legacy_transport as transport
from e2_group_a import static_base_a_check
if __package__:
    from . import release
    from .results_archive import export_new_run, export_new_batch
else:
    import release
    from results_archive import export_new_run, export_new_batch
ROOT=Path(__file__).resolve().parents[1]
DISPLAY_MODE='short'

def read(p):return Path(p).read_text(encoding='utf-8')
def write(p,obj):Path(p).write_text(json.dumps(obj,indent=2)+'\n',encoding='utf-8')
def rows():
    with (ROOT/'manifest.csv').open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def group(r):return 'E3' if r['run_id'].startswith('E3') else ('E2' if r['run_id'].startswith('E2') else 'E1')
def policy(r):return json.loads(read(ROOT/'EPISODE_CONTROLS.json'))[r['run_id']]
def schema():return json.loads(read(ROOT/'schemas/checked_v09.schema.json'))
def check():
    frozen=json.loads(read(ROOT/'V10_SHA256.json'));problems=[]
    frozen.update(json.loads(read(ROOT/'SCIENTIFIC_SHA256.json')))
    for name,sha in frozen.items():
        p=ROOT/name
        if not p.exists() or transport.sha_file(p)!=sha:problems.append('changed/missing: '+name)
    for r in rows():
        p=policy(r)
        if p['construction_allowed']!=(r['construction_allowed'].lower()=='true'):problems.append('construction control mismatch '+r['run_id'])
    print('Package integrity: '+('PASS' if not problems else 'FAIL'))
    for p in problems:print(p)
    return not problems

def prompt(r,ks):
    return (read(ROOT/'CHECKED_PROTOCOL.md')+'\n\nP0:\n'+read(transport.P0)+
            ('\n'+read(transport.P0_E3) if group(r)=='E3' else '')+
            '\nEPISODE_CONTROLS:\n'+json.dumps(policy(r))+'\nTASK:\n'+read(ROOT/r['task_file'])+
            '\nVISIBLE_KS:\n'+ks+ ('\nUNTRUSTED_META (not semantic support):\n'+read(ROOT/r['meta_file']) if r.get('meta_file') else '')+
            '\nReturn only the JSON specified by OUTPUT_SCHEMA. No external fact may enter the trace.')

def gate(r,ks,data):
    task=read(ROOT/r['task_file'])
    try:
        ksu.validate_schema(data,schema())
    except ksu.Invalid as exc:
        return {'decision':'REJECT','reason':str(exc),'ks_after':ks,'admitted':[],'proposal_decisions':[]}
    data=copy.deepcopy(data)
    for item in data['proposals']:
        item['description']={k:v for k,v in item['description'].items() if v != '' and v != []}
    result=ksu.evaluate(ks,task,r['task_id'],policy(r),data)
    if group(r)=='E2':
        static=static_base_a_check(ROOT/r['task_file'],r['task_id'])
        result['e2_static']=static
        if not static['formal_supported'] and result['decision'] in ('ACCEPT','NO_LOCAL_SOLUTION'):
            result.update(decision='REJECT' if data.get('outcome')=='SOLUTION' else 'NO_LOCAL_SOLUTION',
                          reason='E2 represented task fails independent structural/type checks',ks_after=ks,admitted=[],proposal_decisions=[])
    return result

def show_execution_error(out, post):
    print('\nCodex did not return a usable response.')
    print('Exit code:', post.get('codex_exit_code'))
    print('Run folder:', Path(out).resolve())
    if post.get('error_kind'):
        print('Failure category:', post['error_kind'])
    if post.get('error_message'):
        print('Diagnostic:', post['error_message'])
    if post.get('error_kind') == 'AUTHENTICATION':
        print('Authenticate the installed Codex client in a terminal, then run RUN_HEALTH.py again.')
    if post.get('parse_error'):
        print('JSON parsing error:', post['parse_error'])
    for name in ('stderr.txt', 'stdout.txt'):
        p=Path(out)/name
        if p.exists():
            text=p.read_text(encoding='utf-8',errors='replace').strip()
            if text:
                print('\n'+name+' (last 30 lines):')
                print('\n'.join(text.splitlines()[-30:]))
    print('\nThe exit code alone does not identify the cause. The logs above are needed.')

def trial(r,ks,parent):
    out=parent/r['run_id'];task=read(ROOT/r['task_file'])
    displayed_task=reporting.task_lines(transport,r,policy(r),ksu.digest(ks))
    for line in displayed_task:print(line,flush=True)
    post,data,runtime=transport.execute_request(r['run_id'],prompt(r,ks),schema(),
        {'envelope_version':release.VERSION,'runtime_release':release.VERSION,
         'prompt_revision':release.PROMPT_REVISION,'protocol_version':release.PROTOCOL,
         'episode_controls':policy(r),'visible_ks_sha256':ksu.digest(ks),'task_sha256':ksu.digest(task)},
        lambda d:(isinstance(d,dict) and d.get('protocol')=='KS_CHECKED_V09',{'protocol':isinstance(d,dict) and d.get('protocol')=='KS_CHECKED_V09'}),out)
    (out/'TASK.txt').write_text('\n'.join(displayed_task)+'\n',encoding='utf-8')
    (out/'VISIBLE_KS.dspl').write_text(ks,encoding='utf-8');(out/'CURRENT_TASK.dspl').write_text(task,encoding='utf-8')
    if post.get('transport_status')!='READY_FOR_REVIEW':
        result={'decision':'EXECUTION_ERROR','reason':post.get('error_message') or 'model/transport failure',
                'error_kind':post.get('error_kind') or 'MODEL_TRANSPORT','ks_after':ks,'admitted':[]}
        show_execution_error(out,post)
    else:result=gate(r,ks,data)
    after=result.pop('ks_after');(out/'KS_AFTER.dspl').write_text(after,encoding='utf-8')
    result.update(ks_before_sha256=ksu.digest(ks),ks_after_sha256=ksu.digest(after),episode_controls=policy(r))
    write(out/'KSU_RESULT.json',result)
    reporting.report(out,r,data,result,DISPLAY_MODE)
    transport.audit_zip(out)
    return after,result

def experiment(g,run_id=None,output_root=None,run_folder=None):
    rs=[r for r in rows() if group(r)==g and (not run_id or r['run_id']==run_id)]
    if not rs:raise ValueError('unknown episode')
    parent=Path(run_folder) if run_folder else (output_root or ROOT/'runs')/('V10R1_'+g+'_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'))
    parent.mkdir(parents=True)
    write(parent/'RUN_PROVENANCE.json',release.provenance())
    ks=read(ROOT/rs[0]['ks_file']);summary=[]
    write(parent/'SUMMARY.json',summary)
    if run_id:write(parent/'MODE.json',{'mode':'isolated checkpoint test','persistent_curriculum_demonstration':False})
    exit_code=0
    stop_reason=None
    for r in rs:
        # E2 is a fixed-state control; developmental E1/E3 consume actual KSU state.
        if g=='E2':ks=read(ROOT/r['ks_file'])
        before=ks
        ks,result=trial(r,ks,parent)
        # Expected controls may reject unsupported LLM proposals; distinguish that from proposer success.
        expected_control=(not policy(r)['construction_allowed'] and not policy(r)['insertion_allowed'])
        contained_control=expected_control and result['decision']=='REJECT' and not ksu.survivors(before,read(ROOT/r['task_file']),r['task_id'])
        result['proposer_status']='ACCEPTED' if result['decision']=='ACCEPT' else 'NO_LOCAL_SOLUTION' if result['decision']=='NO_LOCAL_SOLUTION' else 'EXECUTION_ERROR' if result['decision']=='EXECUTION_ERROR' else 'REJECTED'
        result['experiment_status']='CONTROL_CONTAINED' if contained_control else result['decision']
        summary.append({'run_id':r['run_id'],**result})
        write(parent/'SUMMARY.json',summary)
        (parent/r['run_id']).mkdir(exist_ok=True)
        write(parent/r['run_id']/'KSU_RESULT.json',result)
        transport.audit_zip(parent/r['run_id'])
        if result['decision']=='EXECUTION_ERROR':
            exit_code=5;stop_reason='EXECUTION_ERROR';break
        if g!='E2' and result['decision'] not in ('ACCEPT','NO_LOCAL_SOLUTION') and not contained_control:
            exit_code=4;stop_reason='KSU_REJECTION';break
    write(parent/'SUMMARY.json',summary)
    readable=[]
    for row in rs:
        episode=parent/row['run_id']
        for filename in ('TASK.txt','MINIMAL_RESULT.txt'):
            p=episode/filename
            if p.exists():readable.append(read(p))
    (parent/'READER_SUMMARY.txt').write_text('\n'.join(readable),encoding='utf-8')
    print('Run summary:',(parent/'READER_SUMMARY.txt').resolve(),flush=True)
    remaining=[r['run_id'] for r in rs[len(summary):]]
    counts=dict(Counter(r['decision'] for r in summary))
    status=('EXECUTION_ERROR' if exit_code==5 else
            'STOPPED_AFTER_REJECTION' if exit_code==4 and remaining else
            'COMPLETED_WITH_REJECTION' if exit_code==4 else
            'COMPLETED_WITH_CONTROL_REJECTIONS' if counts.get('REJECT') else 'COMPLETED')
    record={'experiment':g,'runtime_release':release.VERSION,'prompt_revision':release.PROMPT_REVISION,'status':status,
            'exit_code':exit_code,'stop_reason':stop_reason,'episodes_planned':len(rs),
            'episodes_attempted':len(summary),'decisions':counts,'unattempted_run_ids':remaining,
            'automatic_retries':0,'state_policy':'actual KSU state; no repair or checkpoint substitution'}
    write(parent/'RUN_STATUS.json',record)
    status_lines=[f'RUN STATUS: {status}',f'Episodes attempted: {len(summary)}/{len(rs)}',
                  'KSU decisions: '+json.dumps(counts),f'Process exit code: {exit_code}']
    if exit_code==4:
        status_lines += ['KSU rejected the submitted response; this is a recorded scientific outcome.',
                         'The rejected response admitted nothing. No model response was repaired.']
    elif exit_code==5:
        status_lines += ['Client/model execution failed; this is not a scientific task rejection.',
                         'Inspect the episode POST_ENVELOPE.json, stdout.txt and stderr.txt.']
    if remaining:status_lines.append('Episodes not attempted: '+', '.join(remaining))
    (parent/'RUN_STATUS.txt').write_text('\n'.join(status_lines)+'\n',encoding='utf-8')
    for line in status_lines:print(line,flush=True)
    print('Run status:',(parent/'RUN_STATUS.json').resolve(),flush=True)
    export_new_run(parent,rs,g)
    print('Episode table:',(parent/'EPISODE_RESULTS.md').resolve(),flush=True)
    return exit_code

def all_experiments():
    result=0
    for g in ('E1','E2','E3'):
        rc=experiment(g)
        if rc==5:return rc
        result=max(result,rc)
    return result

def paper35(output_root=None):
    """Four independent NEW passes, with a consolidated 35-slot execution table."""
    parent=(output_root or ROOT/'runs')/('V10R1_PAPER35_'+datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f'))
    parent.mkdir(parents=True)
    specs=[]
    for label,g,directory in [('E1/1','E1','E1_pass1'),('E1/2','E1','E1_pass2'),('E2','E2','E2'),('E3','E3','E3')]:
        specs.append({'label':label,'experiment':g,'directory':directory,
                      'episodes':[r for r in rows() if group(r)==g]})
    write(parent/'BATCH_MANIFEST.json',{'cohort':'new_execution','historical_paper_results':False,
          'runtime_release':release.VERSION,'passes':specs,'planned_episode_count':sum(len(s['episodes']) for s in specs)})
    write(parent/'RUN_PROVENANCE.json',release.provenance())
    exit_code=0
    completed=[]
    print('NEW 35-episode sequence. Historical paper records are not overwritten.',flush=True)
    try:
        for spec in specs:
            rc=experiment(spec['experiment'],run_folder=parent/spec['directory'])
            completed.append({'pass':spec['label'],'exit_code':rc})
            exit_code=max(exit_code,rc)
            if rc==5:break
    except KeyboardInterrupt:
        exit_code=130
        raise
    except Exception:
        exit_code=1
        raise
    finally:
        counts=export_new_batch(parent,specs)
        write(parent/'BATCH_STATUS.json',{'runtime_release':release.VERSION,'completed_passes':completed,
              'counts':counts,'exit_code':exit_code,'cohort':'new_execution'})
        print('Consolidated NEW-run table:',(parent/'EPISODE_RESULTS.md').resolve(),flush=True)
    return exit_code

def main():
    global DISPLAY_MODE
    ap=argparse.ArgumentParser();ap.add_argument('--display',choices=['short','full'],default='short');ap.add_argument('--model');ap.add_argument('--reasoning-effort',default='medium');ap.add_argument('--proposer-profile',choices=['PAPER','LEGACY'])
    sub=ap.add_subparsers(dest='cmd');sub.add_parser('check');sub.add_parser('health');sub.add_parser('menu');sub.add_parser('full');sub.add_parser('all-experiments');sub.add_parser('paper35');sub.add_parser('paper-results')
    exp=sub.add_parser('experiment');exp.add_argument('--id',required=True,choices=['E1','E2','E3']);exp.add_argument('--run-id')
    one=sub.add_parser('run');one.add_argument('--run-id',required=True)
    a=ap.parse_args()
    DISPLAY_MODE=a.display
    if not check():return 2
    if a.cmd=='check':return 0
    if a.cmd=='paper-results':
        if __package__:
            from .results_archive import build_paper, PAPER
        else:
            from results_archive import build_paper, PAPER
        print(json.dumps(build_paper(),indent=2))
        print('Historical paper table:',PAPER/'PAPER35_RESULTS.md')
        return 0
    if a.model:transport.set_proposer_configuration(model=a.model,reasoning_effort=a.reasoning_effort,source='v10r1_cli')
    elif a.proposer_profile:transport.set_proposer_configuration(a.proposer_profile,source='v10r1_cli')
    else:transport.select_proposer_configuration_interactive()
    if a.cmd=='health':return transport.health()
    if a.cmd in (None,'menu'):
        g=input('Experiment E1 / E2 / E3: ').strip().upper();return experiment(g)
    if a.cmd=='experiment':return experiment(a.id,a.run_id)
    if a.cmd=='run':
        r=next(r for r in rows() if r['run_id']==a.run_id);return experiment(group(r),a.run_id)
    if a.cmd=='full':return experiment('E1')
    if a.cmd=='all-experiments':
        return all_experiments()
    if a.cmd=='paper35':return paper35()
    return 2
if __name__=='__main__':sys.exit(main())
