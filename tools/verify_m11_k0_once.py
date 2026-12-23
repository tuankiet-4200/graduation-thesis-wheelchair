"""Operator presses K0 once; existing RAM reader verifies recovery, never sends it.
No serial, MODE, ARM, START, reset, flash, retry or automatic recovery.
"""
import contextlib,json
import read_m11_mode_fault as read
from b2_hardware import decode
d=read.d;R=read.R
SOURCE=R/'docs/testing/evidence/B_LITE/hardware/m11/mode_postdeploy_fault_yjepajbe'
OUT=SOURCE.with_name('mode_k0_recovery_20261223_01')
PREP=R/'docs/testing/evidence/M11/mode_k0_recovery_20261223_01'

def inhibited(s):
    return s['output_inhibited']==1 and all(s[k]==0 for k in ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit','command','intent'))

def released(s,h):
    return (h['selected']==1 and h['released']==h['accepted_live']==1 and h['control']==h['command']==0 and
            (h['flags']&7)==1 and (h['packet_session_hi'],h['packet_session_lo'])==(s['session_hi'],s['session_lo']) and
            ((s['tick']-h['accepted_rx_at'])&0xffffffff)<=40 and ((s['tick']-h['accepted_beacon'])&0xffffffff)<=120)

def check_before(s,h,b):
    d.need(s['initialized']==1 and s['profile']==2 and s['icr_fault']==2 and s['faults']==s['monitor_reason']==0 and inhibited(s),'Different fault/output state; do not press K0')
    d.need(s['feedback_valid']==1 and s['stationary_ms']>=200 and s['speed_left_millirpm']==s['speed_right_millirpm']==0,'Not stationary; do not press K0')
    d.need(released(s,h),'Current released Hand recovery proof missing/stale; no K0')
    d.need((s['session_hi'],s['session_lo'])==(b['session_hi'],b['session_lo']) and 0<((s['tick']-b['tick'])&0xffffffff)<0x80000000,'Central epoch/boot changed; review before K0')
    for k in ('starts','icr_starts','recoveries','uart_errors','parse_errors','overflows','comm_hard'):
        d.need(s[k]==b[k],'Counter changed before recovery: '+k+'; no K0')

def check_after(rows,b):
    for row in rows:
        s=row['snapshot']
        d.need(s['initialized']==1 and s['profile']==2 and s['icr_state'] in (0,1) and s['icr_fault']==s['faults']==s['monitor_reason']==0 and inhibited(s),'Fault/output not safely recovered; no second K0')
        d.need(s['feedback_valid']==1 and s['stationary_ms']>=200 and s['speed_left_millirpm']==s['speed_right_millirpm']==0,'Stationary feedback missing')
        d.need(s['recoveries']==b['recoveries']+1,'Expected exactly one successful K0; no retry')
        d.need((s['session_hi'],s['session_lo'])!=(b['session_hi'],b['session_lo']) and 0<((s['tick']-b['tick'])&0xffffffff)<0x80000000,'Missing epoch retirement or central reboot')
        for k in ('starts','icr_starts','uart_errors','parse_errors','overflows','comm_hard'):
            d.need(s[k]==b[k],'New START/communication error: '+k)
        for k in (k for k in b if k.startswith('first_')):d.need(s[k]==b[k],'First fault changed: '+k)
    a,z=rows[0],rows[-1]
    d.need(released(z['snapshot'],z['diagnostics']),'Fresh released Hand proof not restored')
    d.need(0<((z['diagnostics']['accepted']-a['diagnostics']['accepted'])&0xffffffff)<0x80000000,'No accepted proof progression')
    return dict(status='K0_RECOVERY_OUTPUT_OFF_ZERO_START_RELEASED_PROOF_PASS',recoveries_delta=1,START_delta=0,
                mode_witness_observed_non_atomic=z['published_runtime_non_atomic']['runtime.input_seen']==1,
                powered_admission=False)

def main():
    v,layout=read.inputs();pins=d.load(PREP/'pins.json')
    for name,h in pins['files'].items():d.need(d.sha(R/name)==h,'Recovery preparation/source changed: '+name)
    result=d.load(SOURCE/'result.json');d.need(result['actual_exit']==0 and result['mock_only'] is False,'Real baseline required')
    baseline=json.loads((SOURCE/'snapshots.jsonl').read_text().splitlines()[-1])['snapshot']
    d.need(not OUT.exists(),'Recovery session already consumed; no repeated K0')
    print('VM RỜI/cutoff OFF. Giữ Hand có nguồn/Neutral đã lưu/deadman THẢ. APK chỉ xem trạng thái; không Listening/mode/STOP. Không BOOT/EN/RESET.',flush=True)
    d.need(input('Enter xác nhận VM rời, cho phép kiểm RAM trước một K0 thủ công: ')== '', 'No recovery preparation authorization')
    OUT.mkdir();d.save(OUT/'pins.json',dict(source=str(SOURCE.relative_to(R)),helper_sha256=d.sha(__file__),hardware_recovery_command_sent=False))
    reader=read.Reader(OUT,v['snapshot'],v['hand_diagnostics']);code=1
    try:
        d.save(OUT/'usb_before.json',d.Hardware().preflight('stm32'))
        uid=tuple(decode(reader.cli(['-r32','0x1FFF7A10',12]),0x1FFF7A10,3));d.need(uid==read.retained.mode.f.STM_UID,'Wrong STM32 UID')
        s,h=reader.sample();d.save(OUT/'before_k0.json',dict(snapshot=s,diagnostics=h));check_before(s,h,baseline)
        print('VERIFIED — current transport latch +fresh released proof +stationary/output-off, no new errors.\nACTION — bấm/thả K0 (PE4) trên STM32 ĐÚNG MỘT LẦN; không phải RESET/NRST. Giữ deadman THẢ.',flush=True)
        d.need(input('Sau khi đã bấm/thả K0 một lần, Enter để kiểm kết quả; không bấm lại: ')== '', 'No physical K0 attestation; no retry')
        d.save(OUT/'operator_k0.json',dict(utc=d.UTC(),attested_physical_presses=1,VM='DISCONNECTED',host_K0_sent=False))
        with (OUT/'read_console.txt').open('x') as log,contextlib.redirect_stdout(log):
            rc=read.collect(OUT,v,layout,reader,lambda:d.Hardware().preflight('stm32'))
        d.need(rc==0,'Post-K0 capture incomplete; preserve evidence, no retry')
        rows=[json.loads(x) for x in (OUT/'runtime_pairs.jsonl').read_text().splitlines()]
        verdict=check_after(rows,s);d.save(OUT/'recovery_review.json',verdict);code=0
        print('PASS — K0 recovery +1, FAULT0, IDLE/READY, output OFF, START0, fresh released proof. VM giữ RỜI.',flush=True)
        print('Mode witness (RAM non-atomic):',verdict['mode_witness_observed_non_atomic'],'; chưa cấp phép powered.',flush=True)
    except BaseException as exc:
        d.latch(OUT,'K0_REVIEW',type(exc).__name__+': '+str(exc));print('ABORT — không bấm K0 lại/reset: '+str(exc),flush=True)
    finally:
        d.save(OUT/'exit.json',dict(actual_exit=code));print('Evidence:',OUT,flush=True)
    return code

if __name__=='__main__':raise SystemExit(main())
