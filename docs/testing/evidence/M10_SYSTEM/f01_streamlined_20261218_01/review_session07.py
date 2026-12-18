"""File-only review; preserve original session07 and use deployed-source semantics."""
from pathlib import Path
import ast,json,subprocess,sys
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent
P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/f01_recovery_vmoff_20261218_07'
sys.path.insert(0,str(R/'tools'));import m10_rf5_operator as o;import m10_independent_operator as m
from b2_hardware import decode
inv=o.load(E/'session07_inventory.json');assert set(inv)=={str(f.relative_to(R)) for f in P.rglob('*') if f.is_file()}
for n,v in inv.items():assert (R/n).stat().st_size==v['bytes'] and o.sha(R/n)==v['sha256'],n
pin=o.load(P/'pins.json');summary={};rows=[]
for seg in ('idle','fault'):
 root=P/'capture'/seg;rs=o.rows(root/'snapshots.jsonl');cli=o.rows(root/'cli.jsonl');s=pin['snapshot'];d=pin['diagnostics'];assert len(cli)==3*len(rs)+1
 for i,c in enumerate(cli):assert c['exit']==0 and o.sha(root/f'cli_{i:05}.txt')==c['sha256']
 for i,row in enumerate(rs):
  vs=decode((root/f'cli_{3*i+2:05}.txt').read_text(),s['addresses']['g_b2_snapshot'],s['words']);a={n:v if k=='uint32_t' or v<0x80000000 else v-0x100000000 for (k,n),v in zip(s['fields'],vs)}
  vs=decode((root/f'cli_{3*i+3:05}.txt').read_text(),d['address'],d['words']);b=dict(zip([n for _,n in d['fields']],vs))
  assert a==row['snapshot'] and b==row['diagnostics'] and a['ack']==b['ack'] and a['tick']==b['tick']
 assert all(not any(row['snapshot'][k] for k in o.OFF) and row['snapshot']['output_inhibited'] and not row['snapshot']['faults'] and not row['snapshot']['icr_fault'] for row in rs)
 summary[seg]=dict(samples=len(rs),raw_CLI_receipts=len(cli),first_tick=rs[0]['snapshot']['tick'],last_tick=rs[-1]['snapshot']['tick']);rows+=rs
for role in ('hand','bridge'):
 assert b''.join(bytes.fromhex(c['hex']) for c in o.rows(P/'console/rx.jsonl') if c['role']==role)==(P/f'console/{role}.bin').read_bytes()
ab=o.load(P/'ABORT.json');inputs=o.rows(P/'operator_inputs.jsonl');assert ab['actor']=='independent/f01' and inputs[-1]['actual']=='/confirm 1' and inputs[-1]['expected']==''
assert not (P/'fault.once').exists() and not (P/'pc/fault/console.log').exists()
assert all(row['snapshot']['starts']==row['snapshot']['icr_starts']==rows[0]['snapshot']['starts'] for row in rows)
# Neither authority nor fault/STOP deadlines are changed by the host UI corrections.
old=ast.parse((E/'before/tools/m10_rf5_operator.py').read_text());new=ast.parse((R/'tools/m10_rf5_operator.py').read_text())
def node(tree,name):return next(n for n in tree.body if getattr(n,'name',None)==name)
for name in ('Session','capture','console','udp_stop','fault'):
 assert ast.dump(node(old,name))==ast.dump(node(new,name)),name
oldio={n.name:ast.dump(n) for n in node(old,'IO').body if isinstance(n,ast.FunctionDef)}
newio={n.name:ast.dump(n) for n in node(new,'IO').body if isinstance(n,ast.FunctionDef)}
assert all(newio[n]==v for n,v in oldio.items()) and set(newio)-set(oldio)=={'home_profile'}
assert len(m.references())==7
assert not subprocess.check_output(['git','diff','HEAD','--name-only','--','firmware','tools/voice']).strip()
base=rows[0]['snapshot'];last=rows[-1]['snapshot'];deltas={k:(last[k]-base[k])&0xffffffff for k in ('starts','icr_starts','generation','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows','recoveries')}
report=dict(scope='session07 original ABORT preserved; F-01 hardware still pending',original_files_verified=len(inv),segments=summary,ABORT=ab,operator_input=inputs[-1],STARTs_new=0,Forward_PC_process_started=False,fault_marker_consumed=False,all_sampled_output_off=True,counter_deltas=deltas,PC_connectivity_STOP=o.load(P/'pc/udp_stop/exit.json')['actual_exit'],raw_launcher_exit=o.load(P/'launcher_exit.json'),original_fault_capture_ending_present=(P/'capture/fault/ending.json').exists(),mode_ACKs=o.rows(P/'console/modes.jsonl'),unchanged_guard_functions=['Session','capture','console','udp_stop','fault','all existing real IO methods'],new_readonly_IO='home_profile: two nmcli reads; no switch',deployed_identity_files_verified=7,firmware_and_Voice_tree_unchanged=True)
o.save(E/'session07_review.json',report)
print(json.dumps({k:report[k] for k in ('original_files_verified','segments','ABORT','STARTs_new','Forward_PC_process_started','counter_deltas')},indent=2))
