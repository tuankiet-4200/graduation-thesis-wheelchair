"""One short RAM-only post-deployment fault observation, no recovery or ESP ports.
Reuse existing HOTPLUG snapshot/companion reader. Raw published runtime is explicitly
non-atomic diagnostic context, NOT a recovery admission proof. No firmware change.
"""
import argparse,signal,tempfile,time
from pathlib import Path
import continue_m11_mode_hand as retained
from observe_hand_final_powered import Reader
from b2_hardware import decode
d=retained.d;R=retained.R
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m11/mode_release_hand_manual_20261223_11'
PREP=R/'docs/testing/evidence/M11/mode_postdeploy_fault_20261223_01'

def inputs():
    m=retained.inputs();retained.acceptance(SOURCE,m)
    pin=d.load(PREP/'pins.json')
    for n,h in pin['files'].items():d.need(d.sha(R/n)==h,'Read-only preparation changed: '+n)
    v=d.load(R/m['builds']['stm32']['30']);layout=d.load(PREP/'runtime_layout.json')
    d.need(d.sha(R/layout['elf']['path'])==layout['elf']['sha256'],'Deployed ELF identity changed')
    return v,layout

def runtime_words(words,layout):
    raw=b''.join(w.to_bytes(4,'little') for w in words)
    d.need(len(raw)==layout['bytes'],'Runtime read incomplete')
    return {k:int.from_bytes(raw[v['offset']:v['offset']+v['bytes']],'little') for k,v in layout['fields'].items()}

def summarize(rows):
    a=rows[0];z=rows[-1];s=z['snapshot'];h=z['diagnostics'];raw=z['published_runtime_non_atomic']
    wrap=lambda now,then:(now-then)&0xffffffff
    return dict(classification='FAULT_LATCHED' if s['icr_fault'] or s['faults'] else 'NO_CURRENT_FAULT',
        current={k:s[k] for k in ('tick','initialized','icr_state','icr_fault','faults','monitor_reason','comm_hold','recoveries',
                'authorized','output_inhibited','stby','ccr1','ccr2','pi_enabled_mask','drive_permit','stationary_ms','starts','icr_starts')},
        first_fault={k:s[k] for k in s if k.startswith('first_')},
        hand={**h,'accepted_rx_age_ms':wrap(s['tick'],h['accepted_rx_at']),
              'accepted_beacon_age_ms':wrap(s['tick'],h['accepted_beacon']),
              'received_age_ms':wrap(s['tick'],h['received_at']),
              'last_packet_epoch_matches':(h['packet_session_hi'],h['packet_session_lo'])==(s['session_hi'],s['session_lo'])},
        mode_witness_non_atomic={k:raw[k] for k in raw if k.startswith('runtime.')},
        witness_rx_age_non_atomic_ms=wrap(raw['tick'],raw['runtime.input_rx']),
        witness_beacon_age_non_atomic_ms=wrap(raw['tick'],raw['runtime.input_beacon']),
        deltas={k:wrap(s[k],a['snapshot'][k]) for k in ('starts','icr_starts','rx_bytes','uart_errors','parse_errors','overflows','recoveries','comm_soft','comm_resyncs','comm_hard')},
        hand_counter_deltas={k:wrap(h[k],a['diagnostics'][k]) for k in ('accepted','rejected')},
        verdict='OBSERVATION_ONLY; no recovery, no motor admission; first_valid covers downstream faults only, not every ICR transport fault')

def collect(p,v,layout,reader,preflight,mock_only=False):
    rows=[];code=1;error=None
    def expired(*_):raise TimeoutError('RAM observation25s budget; no retry')
    previous=signal.signal(signal.SIGALRM,expired);signal.alarm(25)
    try:
        d.save(p/'usb.json',preflight())
        uid=tuple(decode(reader.cli(['-r32','0x1FFF7A10',12]),0x1FFF7A10,3))
        d.need(uid==retained.mode.f.STM_UID,'Wrong STM32 UID; no RAM request')
        d.save(p/'uid.json',dict(words=[hex(x) for x in uid]))
        for i in range(3):
            s,h=reader.sample();d.need(s['version']==v['snapshot']['version'] and h['tick']==s['tick'],'Wrong snapshot identity/tick')
            row=dict(utc=d.UTC(),snapshot=s,diagnostics=h)
            # Save fault immediately, before extra reads or any invariant check.
            if i==0:d.save(p/'first_snapshot.json',row)
            d.append(p/'snapshots.jsonl',row)
            words=decode(reader.cli(['-r32',hex(layout['address']),layout['bytes']]),layout['address'],layout['bytes']//4)
            row['published_runtime_non_atomic']=runtime_words(words,layout);rows.append(row)
            d.append(p/'runtime_pairs.jsonl',row)
            d.need(s['output_inhibited']==1 and all(s[k]==0 for k in ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit')),'Output not inhibited; keep VM disconnected, no recovery')
            if i:
                d.need(0<((s['tick']-rows[-2]['snapshot']['tick'])&0xffffffff)<0x80000000,'Central reset/nonprogressing tick')
                d.need(all(s[k]==rows[0]['snapshot'][k] for k in ('starts','icr_starts')),'Unexpected START; no recovery')
            time.sleep(.2)
        code=0
    except BaseException as exc:
        error=type(exc).__name__+': '+str(exc);d.latch(p,'RAM_FAULT_OBSERVATION',error)
    finally:
        signal.alarm(0);signal.signal(signal.SIGALRM,previous)
        result=dict(actual_exit=code,error=error,samples=len(rows),hardware_observation=not mock_only,mock_only=mock_only,
                    serial_opened=False,reset=False,mode_ARM_START_STOP_K0_sent=False,
                    summary=summarize(rows) if rows else None)
        d.save(p/'result.json',result)
    if rows:
        s=rows[-1]['snapshot'];h=rows[-1]['diagnostics']
        print('SAVED — mode=%s ICRfault=%s backend=%s Monitor=%s; first valid/origin/stage/monitor/tick=%s'%(
            h['selected'],s['icr_fault'],s['faults'],s['monitor_reason'],[s[k] for k in ('first_valid','first_origin','first_stage','first_monitor_reason','first_tick')]),flush=True)
        print('HAND — accepted_live=%s released=%s flags=%s; proof ages=%s/%sms; deltas=%s'%(
            h['accepted_live'],h['released'],h['flags'],result['summary']['hand']['accepted_rx_age_ms'],
            result['summary']['hand']['accepted_beacon_age_ms'],result['summary']['deltas']),flush=True)
    print(('DONE' if code==0 else 'INCOMPLETE')+' — giữ VM RỜI; chưa K0/reset. Gửi: '+str(p/'result.json'),flush=True)
    return code

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--plan',action='store_true');a=ap.parse_args(argv)
    v,layout=inputs()
    if a.plan:print('OFFLINE PASS — retained3 identities +current ELF/RAM layout; no hardware');return 0
    print('VM RÚT/cutoff OFF. Giữ Hand có nguồn, deadman THẢ, ở Neutral đã lưu. APK giữ màn hình trạng thái; không Listening/mode/STOP. Đóng PC Voice/console/debugger. Không BOOT/EN/K0/Triple/nhấn nút.',flush=True)
    d.need(input('Enter cho phép đọc STM32 HOTPLUG, không reset/recovery: ')== '', 'No RAM observation authorization')
    p=Path(tempfile.mkdtemp(prefix='mode_postdeploy_fault_',dir=SOURCE.parent));print('Evidence:',p,flush=True)
    d.save(p/'pins.json',dict(utc=d.UTC(),helper_sha256=d.sha(__file__),source=str(SOURCE.relative_to(R)),runtime_layout_sha256=d.sha(PREP/'runtime_layout.json')))
    return collect(p,v,layout,Reader(p,v['snapshot'],v['hand_diagnostics']),lambda:d.Hardware().preflight('stm32'))

if __name__=='__main__':raise SystemExit(main())
