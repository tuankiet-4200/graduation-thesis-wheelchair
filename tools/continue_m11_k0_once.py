"""Reviewed pre-ACTION abort continuation. Epoch is revocable, not a boot ID.
No software K0/reset/ESP access; one operator press only after fresh RAM gates.
Preserve the original verifier and both historical captures unchanged.
"""
import contextlib,json
import verify_m11_k0_once as old
d=old.d;R=old.R;read=old.read
SOURCE=old.OUT
PREP=R/'docs/testing/evidence/M11/mode_k0_continue_20261223_02'
OUT=SOURCE.with_name('mode_k0_recovery_20261223_02')
epoch=lambda s:(s['session_hi']<<32)|s['session_lo']

def exact_proof(s,h,baseline_h):
    d.need(old.released(s,h) and h['seq']==s['sequence'] and h['received_beacon']==h['accepted_beacon'],
           'Current accepted/released proof mismatch or stale; no K0')
    for k in ('packet_bridge_hi','packet_bridge_lo','packet_hand_hi','packet_hand_lo'):
        d.need(h[k]==baseline_h[k] and (h['packet_bridge_hi']|h['packet_bridge_lo']) and
               (h['packet_hand_hi']|h['packet_hand_lo']),'Hand/Bridge identity changed; no K0')

def check_current(s,h,baseline):
    b=baseline['snapshot'];bh=baseline['diagnostics']
    d.need(s['initialized']==1 and s['profile']==2 and old.inhibited(s) and s['feedback_valid']==1 and
           s['stationary_ms']>=200 and s['speed_left_millirpm']==s['speed_right_millirpm']==0,
           'Current output/stationary state unsafe; no K0')
    exact_proof(s,h,bh)
    # A healthy current controller needs NO K0, even if a prior latch has gone.
    # This is not a declaration of historical continuity or powered admission.
    if s['icr_fault']==s['faults']==s['monitor_reason']==0 and s['icr_state'] in (0,1):
        d.need(s['starts']==s['icr_starts']==0,'Unexpected historical START; no recovery action')
        return 'ALREADY_IDLE_NO_K0_NEEDED'
    d.need(s['icr_state']==3 and s['icr_fault']==2 and s['faults']==s['monitor_reason']==0,
           'Different/nonreviewed fault; no K0')
    d.need(0<((s['tick']-b['tick'])&0xffffffff)<0x80000000 and
           0<((s['sample_id']-b['sample_id'])&0xffffffff)<0x80000000 and
           0<((s['rx_bytes']-b['rx_bytes'])&0xffffffff)<0x80000000,
           'Tick/sample/RX continuity missing; possible reboot, no K0')
    for k in ('starts','icr_starts','recoveries','uart_errors','parse_errors','overflows','comm_hard'):
        d.need(s[k]==b[k],'Protected counter changed: '+k+'; no K0')
    for k in (k for k in b if k.startswith('first_')):d.need(s[k]==b[k],'First cause changed; no K0')
    ed=epoch(s)-epoch(b);stops=(s['icr_stops']-b['icr_stops'])&0xffffffff
    d.need(0<=stops<0x80000000 and (ed==0 or ed>0 and ed==stops),
           'Epoch change not accounted for by reviewed STOP progression; no K0')
    return 'RECOVERABLE_TRANSPORT_WITH_CURRENT_PROOF'

def inputs():
    v,layout=read.inputs();pin=d.load(PREP/'pins.json')
    for n,h in pin['files'].items():d.need(d.sha(R/n)==h,'Reviewed recovery/source changed: '+n)
    d.need(d.load(SOURCE/'exit.json')['actual_exit']==1 and
           'Central epoch/boot changed' in d.load(SOURCE/'ABORT.json')['error'] and
           not (SOURCE/'operator_k0.json').exists(),'Prior attempt did not stop before K0')
    return v,layout,d.load(SOURCE/'before_k0.json')

def main():
    v,layout,baseline=inputs();d.need(not OUT.exists(),'Fresh continuation already consumed; no retry')
    print('VM RỜI/cutoff OFF; Hand có nguồn/Neutral đã lưu/deadman THẢ. APK chỉ xem trạng thái. Không Listening/mode/STOP/BOOT/EN/RESET.',flush=True)
    d.need(input('Enter cho phép kiểm current RAM; CHƯA bấm K0: ')== '', 'No read/recovery preparation authorization')
    OUT.mkdir();d.save(OUT/'pins.json',dict(helper_sha256=d.sha(__file__),reviewed_before=str((SOURCE/'before_k0.json').relative_to(R)),host_K0_reset_sent=False))
    reader=read.Reader(OUT,v['snapshot'],v['hand_diagnostics']);code=1
    try:
        d.save(OUT/'usb_before.json',d.Hardware().preflight('stm32'))
        uid=tuple(old.decode(reader.cli(['-r32','0x1FFF7A10',12]),0x1FFF7A10,3));d.need(uid==read.retained.mode.f.STM_UID,'Wrong STM32 UID')
        s,h=reader.sample();d.save(OUT/'before_k0.json',dict(snapshot=s,diagnostics=h));decision=check_current(s,h,baseline)
        d.save(OUT/'current_review.json',dict(decision=decision,epoch=hex(epoch(s)),epoch_delta=epoch(s)-epoch(baseline['snapshot']),STOP_delta=(s['icr_stops']-baseline['snapshot']['icr_stops'])&0xffffffff))
        if decision=='ALREADY_IDLE_NO_K0_NEEDED':
            d.save(OUT/'recovery_review.json',dict(status=decision,physical_K0_requested=False,powered_admission=False));code=0
            print('PASS — hiện IDLE/READY, fault0/output-off/START0/proof fresh. KHÔNG bấm K0.',flush=True)
        else:
            print('VERIFIED — current identity/proof/stationary/output-off, transport latch.\nACTION — bấm/thả K0 nối PE4 trên STM32 ĐÚNG MỘT LẦN; không phải RESET/NRST. Giữ deadman THẢ.',flush=True)
            d.need(input('Sau khi đã bấm/thả K0 một lần, Enter; không bấm lại: ')== '', 'No physical K0 attestation; stop, no retry')
            d.save(OUT/'operator_k0.json',dict(utc=d.UTC(),attested_physical_presses=1,VM='DISCONNECTED',host_K0_sent=False))
            with (OUT/'read_console.txt').open('x') as log,contextlib.redirect_stdout(log):
                rc=read.collect(OUT,v,layout,reader,lambda:d.Hardware().preflight('stm32'))
            d.need(rc==0,'Post-K0 capture incomplete; no retry')
            rows=[json.loads(x) for x in (OUT/'runtime_pairs.jsonl').read_text().splitlines()]
            verdict=old.check_after(rows,s);exact_proof(rows[-1]['snapshot'],rows[-1]['diagnostics'],h)
            d.save(OUT/'recovery_review.json',verdict);code=0
            print('PASS — recovery+1, FAULT0, IDLE/READY, output OFF, START0, epoch retired, released proof fresh. VM giữ RỜI.',flush=True)
    except BaseException as exc:
        d.latch(OUT,'K0_CONTINUATION',type(exc).__name__+': '+str(exc));print('ABORT — không K0 thêm/reset: '+str(exc),flush=True)
    finally:
        d.save(OUT/'exit.json',dict(actual_exit=code));print('Evidence:',OUT,flush=True)
    return code

if __name__=='__main__':raise SystemExit(main())
