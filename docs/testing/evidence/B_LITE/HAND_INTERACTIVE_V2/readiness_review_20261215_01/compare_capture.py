"""OPERATOR ONLY: VM disconnected, released Neutral throughout. No motion/flash/reset.
One quiet60s interval bracketed by snapshots, then existing polling60s. All raw saved.
"""
from pathlib import Path
import datetime
import json
import sys
import tempfile
import time
R=Path(__file__).resolve().parents[6]
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw
import hand_v2_capture as reader
M=R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/responsiveness_20261214_01/final_manifest.json'
LAYOUT=json.loads(M.read_text())['profiles']['powered']['hand_diagnostics']
STLINK='37FF71064E57343643E71443'


def observe(session,live=False):
    records=[];seconds=60 if live else 10
    def capture(event,out,run):
        s=event['snapshot']
        d=reader.unpack(run(['-r32',hex(LAYOUT['address']),LAYOUT['words']*4]),LAYOUT,s['ack'])
        if d['tick']!=s['tick']:raise RuntimeError('Companion tick mismatch; stop')
        item={'host_utc':event['host_utc'],'snapshot_ack':s['ack'],'diagnostics':d}
        with (out/'hand_diagnostics.jsonl').open('a') as f:f.write(json.dumps(item)+'\n')
        records.append({'host_utc':event['host_utc'],'snapshot':s,'diagnostics':d,'directory':str(out)})
        if any(s[k] for k in ('starts','authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','icr_fault','faults','first_valid')):
            raise RuntimeError('Not released/no-motion/fault-free baseline; release Hand, keep VM OFF, preserve evidence')
        if d['selected']!=1 or d['flags']!=1 or d['command'] or d['intent'] or d['control']:
            raise RuntimeError('HAND released valid Neutral not established; no press/tilt/retry')
        if not live or event['host_elapsed_s']>=seconds-2:return False
        return None
    old=sys.argv
    try:
        sys.argv=['b2_hardware','--capture','--phase','powered','--startup-vm-off-confirmed',
            '--manifest',str(M),'--stlink',STLINK,'--seconds',str(seconds),
            '--interval','0.20','--quiet','--session',str(session)]
        hw.main(on_snapshot=capture)
    finally:sys.argv=old
    if not records:raise RuntimeError('No sample; stop')
    return records


def interval(a,b):
    sa,sb=a['snapshot'],b['snapshot'];da,db=a['diagnostics'],b['diagnostics']
    ticks=(sb['tick']-sa['tick'])&0xffffffff
    if not 0<ticks<0x80000000:raise RuntimeError('Reset/time discontinuity; comparison invalid')
    for k in ('packet_bridge_lo','packet_bridge_hi','packet_hand_lo','packet_hand_hi'):
        if da[k]!=db[k]:raise RuntimeError('Peer boot identity changed; comparison invalid')
    deltas={k:sb[k]-sa[k] for k in ('comm_soft','comm_resyncs','icr_stops','uart_errors','parse_errors','overflows','rx_bytes')}
    deltas.update({k:db[k]-da[k] for k in ('accepted','rejected')})
    if any(v<0 for v in deltas.values()):raise RuntimeError('Counter discontinuity; comparison invalid')
    return {'STM_elapsed_ms':ticks,'host_first_last':[a['host_utc'],b['host_utc']],
        'deltas':deltas,'soft_events_per_STM_minute':deltas['comm_soft']*60000/ticks,
        'source_progressed':deltas['accepted']>0 and deltas['rx_bytes']>0,
        'last_comm_cause':db['comm_cause'],'last_comm_at':db['comm_at'],
        'last_incident_age_at_end_ms':(sb['tick']-db['comm_at'])&0xffffffff,
        'last_wire_STOP_source':db['stop_source'],'last_wire_STOP_at':db['stop_at'],
        'service_gap_max_first_last':[da['service_gap_max'],db['service_gap_max']]}


def main():
    root=R/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/responsiveness/capture_influence'
    root.mkdir(parents=True,exist_ok=True);out=Path(tempfile.mkdtemp(prefix='compare_',dir=root))
    report={'status':'IN PROGRESS','VM':'physically disconnected per operator prerequisite',
        'scope':'No directional gesture or deadman press; no flash/reset/motion command; reads+snapshot request only',
        'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'phases':{}}
    try:
        print('VM PHYSICALLY DISCONNECTED. HAND RELEASED/NEUTRAL throughout. Evidence:',out,flush=True)
        first=observe(out/'before_quiet');report['phases']['before_quiet']=first[-1]
        print('QUIET60s: no SWD calls; do not touch Hand, boards or terminals.',flush=True)
        time.sleep(60)
        quiet=observe(out/'after_quiet');report['phases']['after_quiet']=quiet[-1]
        print('LIVE polling60s: remain released Neutral, VM OFF.',flush=True)
        live=observe(out/'live',live=True);report['phases']['live_first']=live[0];report['phases']['live_last']=live[-1]
        report['quiet']=interval(first[-1],quiet[-1]);report['live']=interval(quiet[-1],live[-1])
        report['status']='COMPLETE diagnostic comparison; not hardware acceptance'
        report['limitations']=[
            'Endpoint snapshots/full identity reads can perturb their boundary; quiet interval includes the final endpoint acquisition. Inspect last comm_at age, not only counter delta.',
            'Cumulative service maximum cannot reconstruct every queue delay; latest cause may hide prior incidents.',
            'Different rates support or weaken capture influence; do not prove a unique RF/Bridge/CPU cause or statistically certify reliability.',
            'source_progressed must be true; absence of events with a silent source is not improved stability.']
        print(json.dumps({'quiet':report['quiet'],'live':report['live']},indent=2),flush=True)
    except BaseException as e:
        report['status']='FAIL/INTERRUPTED: '+(str(e) or type(e).__name__)
        print('STOP: release Hand / keep VM disconnected; no reset/retry loop.',flush=True)
        raise
    finally:
        (out/'comparison.json').write_text(json.dumps(report,indent=2)+'\n')
        print('Evidence:',out,'status:',report['status'],flush=True)


if __name__=='__main__':main()
