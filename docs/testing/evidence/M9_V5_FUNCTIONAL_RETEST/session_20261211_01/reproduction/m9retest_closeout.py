from pathlib import Path
import json,hashlib,datetime,subprocess,shutil,re,struct,csv
r=Path.cwd();e=r/'docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01'
def dump(n,v):(e/n).write_text(json.dumps(v,indent=2,ensure_ascii=False)+'\n')
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
v=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());protected=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/protected_artifacts.json').read_text())
for n,s in v['source_sha256'].items():assert h(r/n)==s,n
for n,s in protected.items():assert h(r/n)==s,n
for a in v['build']['artifacts']:assert h(r/a['path'])==a['sha256']
assert h(e/'current_readback.bin')=='c0a9654444fa925e8bdf9f8fb8fc7efae7d72bbaddd727ccacb36fdfe89be6ea'
a=json.loads((e/'baseline_02.json').read_text());b=json.loads((e/'after_ACK_final.json').read_text());rows=[json.loads(l) for l in (e/'observer/samples.jsonl').read_text().splitlines()];assert len(rows)==203 and not (e/'observer/alert.json').exists()
for d in rows:
 assert d['state']==d['core_state']==5 and d['grant_phase']==d['command']==0
 assert d['epoch']==a['app']['epoch'] and not d['active_faults']
 assert d['inhibited']==1 and all(d[x]==0 for x in ['armed','motor_enabled','left','right','permit'])
 assert d['uart']['hal_errors']==a['uart']['hal_errors'] and d['uart']['recoveries']==a['uart']['recoveries']
 assert d['runtime']['time_faults']==d['grant']['backlog_events']==d['uart']['overflow']==0
idx=next(i for i,d in enumerate(rows) if d['ack']['presses']);window=rows[max(0,idx-3):idx+5];dump('ACK_window_samples.json',window)
sy={x[3]:int(x[0],16) for l in (e/'V5_symbols.txt').read_text().splitlines() if len(x:=l.split())==4};ctx=sy['control_context'];basis=[]
for d in rows[idx-1:idx+2]:
 text=(e/'observer'/f"{d['i']:05d}.txt").read_text();text=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',text);mem={}
 for l in text.splitlines():
  m=re.match(r'0x([0-9A-Fa-f]+)\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$',l.strip())
  if m:
   for i,w in enumerate(m[2].split()):
    for k,x in enumerate(struct.pack('<I',int(w,16))):mem[int(m[1],16)+4*i+k]=x
 def u(a):return struct.unpack('<I',bytes(mem[a+i] for i in range(4)))[0]
 core=ctx+368*d['selected_bank'];neutral=u(core+348);at=u(ctx+2000)
 basis.append({'raw':f"observer/{d['i']:05d}.txt",'host_utc':d['host_utc'],'tick_ms':d['tick_ms'],'ACK_presses':d['ack']['presses'],'ACK_releases':d['ack']['releases'],'neutral_at':neutral,'neutral_age_vs_app_tick_ms':(d['tick_ms']-neutral)&0xffffffff,'ack_basis_at':at,'basis_age_vs_app_tick_ms':(d['tick_ms']-at)&0xffffffff,'ack_basis_valid':mem[ctx+1998],'ack_pending':mem[ctx+1997],'batch_restricted':mem[ctx+1993]})
dump('ACK_basis_observations.json',{'samples':basis,'interpretation':'First held sample shows neutral/basis age176ms >80ms. Before-edge and released samples are fresh. Samples are500ms apart/live non-atomic and fields may come from later batches; not the actual press timestamp or a captured rejection reason. Do not claim proven stale-edge root cause.'})
changes=[];last=None
for d in rows:
 sig=tuple(d[k] for k in ['state','reason','grant_phase','command','armed'])+(d['ack']['presses'],d['ack']['releases'],d['ack']['delivered'])
 if sig!=last:changes.append(d);last=sig
 with_dummy=None
dump('state_changes.json',changes)
with (e/'timeline.csv').open('w') as f:
 fields=['i','host_utc','tick_ms','state','reason','epoch','command','grant_phase','have_neutral','armed','inhibited','ACK_presses','ACK_releases','ACK_delivered','REPORT','GRANT','HAL','recovery','TIMEBASE','backlog','DWT_over_max'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
 for d in rows:w.writerow({**{k:d[k] for k in fields if k in d},'ACK_presses':d['ack']['presses'],'ACK_releases':d['ack']['releases'],'ACK_delivered':d['ack']['delivered'],'REPORT':d['grant']['reports_staged'],'GRANT':d['grant']['completions'],'HAL':d['uart']['hal_errors'],'recovery':d['uart']['recoveries'],'TIMEBASE':d['runtime']['time_faults'],'backlog':d['grant']['backlog_events'],'DWT_over_max':d['runtime']['DWT_over_max']})
serial={}
for n in ['hand_01','bridge_01']:
 meta=json.loads((e/'serial'/(n+'.meta.json')).read_text());assert meta['ended_at_utc'] and not meta['intentional_reset'];lines=[json.loads(l) for l in (e/'serial'/(n+'.lines.jsonl')).read_text().splitlines()];serial[n]={'meta':meta,'identity':[x for x in lines if any(y in x['line'] for y in ['ELF file SHA256','STA=','REAL GESTURE + GPIO27'])],'last_application':[x for x in lines if any(y in x['line'] for y in ['CONTROL_INPUT','hand_m9:','bridge_m41:'])][-10:]}
dump('serial_analysis.json',serial)
delta={'firmware_ms':b['app']['tick_ms']-a['app']['tick_ms'],'REPORT_staged':b['grant']['reports_staged']-a['grant']['reports_staged'],'GRANT_completed':b['grant']['completions']-a['grant']['completions'],'HAL_notifications':b['uart']['hal_errors']-a['uart']['hal_errors'],'recoveries':b['uart']['recoveries']-a['uart']['recoveries'],'TX_failures':b['uart']['tx_fail']-a['uart']['tx_fail'],'REPORT_rejected':b['grant']['reports_rejected']-a['grant']['reports_rejected'],'epoch_unchanged':b['app']['epoch']==a['app']['epoch']};dump('functional_delta.json',delta)
summary={'verdict':'FUNCTIONAL RETEST FAIL — one physical K0 press/release delivered, no committed ACK recovery/ARM_GATE observed; stopped without retry','firmware':v['build']['artifacts'],'readback_sha256':h(e/'current_readback.bin'),'baseline':json.loads((e/'baseline_result.json').read_text()),'physical_K0':{'result':'PASS','presses':b['ack']['presses'],'releases':b['ack']['releases'],'API_level_deliveries':b['ack']['delivered'],'rejected_context':b['ack']['rejected_context'],'first_observed_pressed_tick':rows[idx]['tick_ms'],'first_observed_released_tick':next(x['tick_ms'] for x in rows if x['ack']['releases'])},'authorization_ACK':{'result':'FAIL / NOT ACHIEVED on this attempt','observed_state':5,'observed_reason':15,'observed_phase':0,'epoch':b['app']['epoch'],'samples':len(rows),'scope':'203 sparse live snapshots; no WAIT_NEUTRAL/ARM_GATE observed, epoch unchanged. API delivery is not M2 authorization acceptance. Short-lived candidate cannot be excluded.'},'not_run':['physical_ARM_EDGE','RUN','FORWARD','BACKWARD','TURN_LEFT','TURN_RIGHT','physical_release_to_STOP','Neutral_to_STOP','link_loss_timeout','reconnect_no_auto_resume'],'communication_delta':delta,'final_app':b['app'],'final_timing':b['runtime'],'final_uart':b['uart'],'root_assessment':'Not confirmed. Source requires fresh ACK basis/recovery guards and atomic commit. First held sample basis age176ms suggests eligibility timing, not a captured edge/rejection reason. Candidate cancellation/closure and measurement effects unproven. No new UART recovery/TIMEBASE/backlog; do not blame D2/WB/RX slice.','operations':{'firmware_edits':0,'builds':0,'flashes':0,'explicit_resets':0,'V6':False,'K0_attempts':1,'Hand_press_attempts':0},'limitations':['500ms HOTPLUG observer is live/non-atomic, may perturb execution; exact debounced edge timestamp unavailable','K0 delivered count confirms API path only; no dedicated ACK accepted/rejected-reason trace','No physical output/STOP latency or powered motor acceptance','DWT over-max is observation only under approved VM-OFF decision; historical Test A FAIL unchanged'],'remaining_open':['ACK authorization/commit blocker','full functional direction/STOP/reconnect verification','D2','startup framing limitation','DWT timing limitation','MOTOR-STARTUP-01'],'next_step':'One separate software-only ACK eligibility/clean-cut/commit review using this evidence and existing host tests; no implementation begun here.'}
assert summary['physical_K0']['presses']==summary['physical_K0']['releases']==1 and summary['physical_K0']['API_level_deliveries']==2
dump('summary.json',summary);dump('preservation.json',{'source_inputs_unchanged':len(v['source_sha256']),'protected_files_unchanged':len(protected),'historical_profiles':23,'source_sha256':v['source_sha256'],'old_archive_logs':[p.name for p in sorted(e.glob('preserve_*.txt'))]})
for n in ['prepare','run','serial','snapshot','observer','closeout']:
 p=Path('/tmp/m9retest_'+n+'.py');shutil.copy2(p,e/'reproduction'/p.name)
(e/'reproduction/README.md').write_text('Exact host helpers used in this authorized V5 VM-OFF retest. Device access only; no firmware build/flash/source edit. Do not replay without separate hardware authorization. Only ../verify.py is offline.\n')
commands=[{'source':p.name,**json.loads(p.read_text())} for p in sorted(e.glob('*.command.json'))]+[{'source':n+'.json',**{k:d[k] for k in ['host_utc','command','elapsed_s','observation']}} for n in ['baseline_01','baseline_02','after_ACK_final'] for d in [json.loads((e/(n+'.json')).read_text())]];commands.append({'source':'observer/meta.json',**json.loads((e/'observer/meta.json').read_text())});dump('actual_commands.json',commands)
(e/'git_status_after.txt').write_text(subprocess.check_output(['git','status','--short'],text=True));assert not subprocess.check_output(['git','diff','--cached','--name-only'],text=True)
print('Closeout prepared',len(rows),'samples,',delta,'ACK1/1/API2;203 allFAULT/PROBE; source/artifacts preserved')
