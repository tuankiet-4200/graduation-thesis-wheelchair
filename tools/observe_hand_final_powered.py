"""Passive operator observation only: Hand RX + existing frozen RAM instrumentation.

No MODE/ARM/START/STOP/K0, network, flash readback, reset or automatic next trial.
The operator controls all motion and motor power. Ending capture does not stop motors.
"""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile
import time
import hand_final_acceptance as acceptance
import deploy_m10_hand_final as final
from b2_hardware import decode, safe_snapshot
from capture_b_lite_hand import parse
from m10_rf5_console_init import open_console, BOOT, FATAL
from m10_rf5_serial_rx import clean, bad_bytes

d=final.d;R=final.R
REVIEW=R/'docs/testing/evidence/M10_HAND_FINAL/vmoff_closeout_20261221_01'
REVIEW_SHA='48358ae0e9a70b08a11731b094576b8e371a218258ae010946bf031c14aefcbf'


def inputs():
    acceptance.validate()
    d.need(d.sha(REVIEW/'review.json')==REVIEW_SHA,'VM-OFF closeout changed')
    record=d.load(REVIEW/'review.json')
    d.need(d.sha(REVIEW/'raw_inventory.json')==record['raw_inventory_sha256'],'VM-OFF inventory changed')
    for name,item in d.load(REVIEW/'raw_inventory.json').items():
        q=R/name
        d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'VM-OFF raw evidence changed')
    m,_=final.checks()
    return d.load(R/m['builds']['powered']['verification_path'])


class Reader:
    """Unchanged HOTPLUG/request/ACK contract, compact raw CLI journal, no flash IO."""
    def __init__(self,out,layout,diagnostics):
        self.out=out;self.layout=layout;self.diagnostics=diagnostics;self.request=None
    def cli(self,args):
        argv=[str(d.programmer()),'-c','port=SWD','sn='+d.SN,'mode=HOTPLUG','freq=4000',*map(str,args)]
        started=time.monotonic();raw=b'';code=124
        try:
            q=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5)
            raw=q.stdout;code=q.returncode
        except subprocess.TimeoutExpired as exc:
            raw=exc.output or b''
        d.append(self.out/'cli.jsonl',dict(utc=d.UTC(),argv=argv,actual_exit=code,
                 elapsed_s=time.monotonic()-started,raw_hex=raw.hex()))
        d.need(code==0,'Snapshot CLI failed; release deadman/CUT VM; no retry')
        text=raw.decode(errors='replace');d.stm_identity(text);return text
    def sample(self):
        a=self.layout['addresses']
        if self.request is None:
            self.request=decode(self.cli(['-r32',hex(a['g_b2_snapshot_request']),4]),a['g_b2_snapshot_request'],1)[0]
        self.request=(self.request+1)&0xffffffff or 1
        self.cli(['-w32',hex(a['g_b2_snapshot_request']),hex(self.request)])
        for _ in range(4):
            words=decode(self.cli(['-r32',hex(a['g_b2_snapshot']),self.layout['words']*4]),a['g_b2_snapshot'],self.layout['words'])
            s={name:v if kind=='uint32_t' or v<0x80000000 else v-0x100000000
               for (kind,name),v in zip(self.layout['fields'],words)}
            if s['ack']==self.request:break
            time.sleep(.02)
        d.need(s['ack']==self.request,'Snapshot ACK missing')
        info=self.diagnostics
        values=decode(self.cli(['-r32',hex(info['address']),info['words']*4]),info['address'],info['words'])
        h=dict(zip((name for _,name in info['fields']),values))
        d.need(h['ack']==s['ack'] and h['version']==info['version'],'Hand companion version/ACK mismatch')
        return s,h


def off(s):
    return s['icr_state'] in (0,1) and s['output_inhibited']==1 and all(s[k]==0 for k in
        ('authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit','faults','icr_fault'))


def released_hand_proof(s,h):
    """Same frozen receipt: current accepted HAND packet, not just RX activity.

    VALID establishes live input validity, not a measured Neutral angle. The
    operator keeps Neutral; Hand's existing fresh-press qualification remains.
    """
    return (off(s) and not s['comm_hold'] and s['command']==s['intent']==0 and
            h['selected']==1 and h['accepted_live']==h['released']==1 and
            h['control']==h['command']==0 and h['flags']==1 and
            bool(h['packet_hand_hi']|h['packet_hand_lo']) and
            bool(h['packet_bridge_hi']|h['packet_bridge_lo']) and
            h['seq']==s['sequence'] and h['received_beacon']==h['accepted_beacon'] and
            (h['packet_session_hi'],h['packet_session_lo'])==(s['session_hi'],s['session_lo']) and
            ((s['tick']-h['accepted_rx_at'])&0xffffffff)<200 and
            ((s['tick']-h['accepted_beacon'])&0xffffffff)<160)


def binding_only(v):
    """Existing RAM reader only. Physical mode selection belongs to the operator."""
    print('VM RÚT/cutoff OFF, bánh đứng yên; đóng Voice/console/debugger. Hand thả/Neutral.\n'
          'Chỉ đọc RAM qua HOTPLUG; không mở serial/reset/UDP/ARM/START.\n'
          'Nếu central đang VOICE: bạn sẽ Triple Click đúng một lần sang HAND khi có cue.',flush=True)
    d.need(input('Enter xác nhận VM rời và cho phép chuyển mode vật lý nếu cần: ')== '',
           'No VM-OFF/mode authorization')
    p=Path(tempfile.mkdtemp(prefix='hand_binding_restore_',dir=acceptance.SESSION.parent))
    d.save(p/'pins.json',dict(acceptance_SHA256=acceptance.RECORD_SHA,helper_SHA256=d.sha(__file__),
                            snapshot=v['snapshot'],hand_diagnostics=v['hand_diagnostics']))
    print('Evidence:',p,flush=True)
    status='NOT_COMPLETED';code=1;initial=None;previous=None;last=None
    reader=Reader(p,v['snapshot'],v['hand_diagnostics']);observer=Observe(v['snapshot']['version'])
    try:
        d.save(p/'usb.json',final.Hardware().preflight('stm32'))
        started=time.monotonic()
        while time.monotonic()-started<30:
            s,h=reader.sample();last=dict(snapshot=s,diagnostics=h)
            d.append(p/'snapshots.jsonl',dict(utc=d.UTC(),**last))
            d.need(time.monotonic()-started<30,'Binding observation budget30s expired; no retry')
            d.need(off(s) and s['stationary_ms']>=200 and s['command']==s['intent']==0 and
                   s['speed_right_millirpm']==s['speed_left_millirpm']==0,
                   'Need healthy stationary/output-off; keep VM disconnected')
            for message in observer.feed(s,h):print(message,flush=True)
            if initial is None:
                initial=s.copy()
                d.need(h['selected'] in (1,4),'Need actual central HAND or VOICE; no automatic MODE')
                print('ACTION — '+('Triple Click MỘT LẦN trên Hand cố định để chọn HAND; rồi thả/Neutral.'
                      if h['selected']==4 else 'Central đã HAND. Giữ thả/Neutral; không click hay nghiêng.'),flush=True)
            d.need(all(s[k]==initial[k] for k in
                       ('starts','icr_starts','uart_errors','parse_errors','overflows','comm_hard')),
                   'New START/communication error during VM-OFF recovery; stop for review')
            if released_hand_proof(s,h):
                if previous:
                    _,old_h=previous
                    same=all(h[k]==old_h[k] for k in ('packet_hand_hi','packet_hand_lo','packet_bridge_hi',
                             'packet_bridge_lo','packet_session_hi','packet_session_lo'))
                    progress=all(0<((h[k]-old_h[k])&0xffffffff)<0x80000000 for k in ('accepted','seq'))
                    if same and progress:
                        status='FRESH_ACCEPTED_HAND_BINDING_OUTPUT_OFF_PASS';code=0
                        print('PASS — actual central HAND +2 fresh accepted released proofs; binding current.\n'
                              'Output OFF, faults0, START delta0. VM vẫn RÚT. Chưa powered PASS.',flush=True)
                        break
                previous=(s,h)
            else:previous=None
            time.sleep(.25)
        d.need(code==0,'No fresh accepted HAND binding within30s; no retry')
    except BaseException as exc:
        status=type(exc).__name__+': '+str(exc);d.latch(p,'binding_observer',status)
        print('ABORT — giữ VM RÚT; không retry/reset. '+status,flush=True)
    finally:
        d.save(p/'result.json',dict(status=status,actual_exit=code,application_host_TX=0,
                                   initial=initial,last=last,ended_utc=d.UTC()))
        print('Evidence:',p,flush=True)
    return code


class Observe:
    def __init__(self,version):self.version=version;self.previous=None;self.key=None;self.first_seen=0;self.long_seen=set();self.selected=None
    def feed(self,s,h):
        d.need(not safe_snapshot(s,'powered',self.version),'Output/profile/authority invariant failed')
        d.need(s['initialized']==s['feedback_valid']==1 and not (s['faults'] or s['icr_fault']),
               'Central fault/feedback invalid')
        messages=[]
        if h['selected']!=self.selected:
            if self.selected is not None:
                d.need(off(s) and s['stationary_ms']>=200,'Mode changed without output-off/stationary proof')
            messages.append('CENTRAL MODE — '+{1:'HAND',4:'VOICE'}.get(h['selected'],str(h['selected'])))
            self.selected=h['selected']
        if self.previous:
            old=self.previous
            d.need(0<((s['tick']-old['tick'])&0xffffffff)<0x80000000,'Central tick reset/not progressing')
            for k in ('comm_hard','uart_errors','parse_errors','overflows'):
                d.need(s[k]==old[k],'New '+k+'; CUT VM, no automatic restart')
            if old['drive_permit'] or s['drive_permit']:
                d.need(s['comm_soft']==old['comm_soft'],'Active communication expiry; CUT VM')
        active=s['drive_permit']==1
        key=tuple(s[k] for k in ('session_hi','session_lo','intent','generation','starts','icr_starts','start_ms','command')) if active else None
        if key!=self.key:
            d.need(not (key and self.key),'START/generation changed without observed output-off; CUT VM')
            self.first_seen=s['tick']
            reason={3:'STOPPED',4:'COMPLETED',5:'TIMEOUT',6:'AUTH_LOST'}.get(s['motion_reason'],str(s['motion_reason']))
            messages.append('ACTIVE' if active else 'OUTPUT OFF reason='+reason+' — chờ bánh dừng, thả/Neutral trước lệnh mới')
        if active:
            d.need(s['authorized']==1 and s['pi_enabled_mask']==3 and s['stby']==1,'Active supervision/output missing')
            if h['selected']==1:
                d.need(h['accepted_live']==1 and (h['packet_session_hi'],h['packet_session_lo'])==(s['session_hi'],s['session_lo']) and
                       ((s['tick']-h['accepted_rx_at'])&0xffffffff)<200 and
                       ((s['tick']-h['accepted_beacon'])&0xffffffff)<160,'Active HAND proof not fresh')
                # Companion .released is r->released: retained release/rearm
                # qualification, NOT current button level. Active ICR requires
                # that latch to remain true; current VALID/ENABLE/PRESS is flags7.
                d.need(h['control']==1 and h['released']==1 and h['flags']==7 and
                       h['command']==s['command'],'Active HAND control mismatch')
                elapsed=(s['tick']-s['start_ms'])&0xffffffff
                observed=(s['tick']-self.first_seen)&0xffffffff
                if s['command'] in (1,2) and 35000<=elapsed<0x80000000 and 35000<=observed<0x80000000 and key not in self.long_seen:
                    self.long_seen.add(key)
                    messages.append('35s CÙNG START/generation — NHẢ DEADMAN NGAY; giữ tư thế để quan sát STOP')
        self.previous=s.copy();self.key=key
        return messages


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--verify-local',action='store_true')
    ap.add_argument('--binding-only',action='store_true',help='VM-OFF RAM-only recovery check; no serial or motion')
    ap.add_argument('--seconds',type=float,default=300)
    a=ap.parse_args(argv);v=inputs()
    d.need(10<=a.seconds<=300,'Observation budget 10..300s; no runtime deadline change')
    if a.verify_local:print('OFFLINE PASS — accepted deployment +VM-OFF closeout/layout; no hardware.');return 0
    if a.binding_only:return binding_only(v)
    print('VM RỜI/cutoff OFF; kê chắc/bánh nâng/không người, cutoff trong tầm tay. Hand thả/Neutral.\n'
          'Chỉ quan sát, không phát lệnh. Cấp VM chỉ SAU ADMISSION PASS và tự kiểm bánh đứng yên.',flush=True)
    d.need(input('Enter xác nhận điều kiện trên và cho phép mở Hand RX/SWD quan sát: ')== '', 'No observation authorization')
    p=Path(tempfile.mkdtemp(prefix='hand_final_powered_',dir=acceptance.SESSION.parent))
    d.save(p/'pins.json',dict(acceptance_SHA256=acceptance.RECORD_SHA,vmoff_review_SHA256=REVIEW_SHA,
                            helper_SHA256=d.sha(__file__),snapshot=v['snapshot'],hand_diagnostics=v['hand_diagnostics']))
    port=None;code=0;status='OBSERVATION_BUDGET_COMPLETE_ONLY';buf=b'';row=None;row_at=0;ready=False;last=0;warned=False;started=time.monotonic()
    observer=Observe(v['snapshot']['version']);reader=Reader(p,v['snapshot'],v['hand_diagnostics'])
    print('Evidence:',p,flush=True)
    try:
        io=final.Hardware()
        d.save(p/'usb.json',{role:io.preflight(role) for role in ('hand','stm32')})
        port=open_console('hand');d.save(p/'serial_settings.json',dict(settings=port.get_settings(),setup=port.m10_connection_setup))
        while time.monotonic()-started<a.seconds:
            raw=port.read(16384)
            if raw:
                with (p/'hand.bin').open('ab') as output:output.write(raw)
                d.append(p/'hand_rx.jsonl',dict(utc=d.UTC(),monotonic_s=time.monotonic(),hex=raw.hex()))
                d.need(not ready or not bad_bytes(raw),'Hand corrupt RX after admission; CUT VM')
                buf+=raw
                while b'\n' in buf:
                    line,buf=buf.split(b'\n',1);text=clean(line)
                    d.need(not ready or not (BOOT.search(text) or FATAL.search(text)),'Hand reset/fault after admission; CUT VM')
                    parsed=parse(text)
                    if parsed:row=parsed;row_at=time.monotonic()
                    if 'hand_mode' in text and ('REQUEST' in text or 'RESULT' in text):print(text,flush=True)
                if len(buf)>65536:buf=b'' # Raw retained; no verdict from partial startup lines.
            s,h=reader.sample();now=time.monotonic()
            d.append(p/'snapshots.jsonl',dict(utc=d.UTC(),monotonic_s=now,snapshot=s,diagnostics=h,hand_row=row,hand_row_age_s=now-row_at))
            d.need(ready or off(s),'Unexpected output/authority before admission; keep VM disconnected')
            for message in observer.feed(s,h):print(message,flush=True)
            if not ready:
                released=off(s) and s['command']==s['intent']==0 and h['selected']==1 and h['released']==1 and h['control']==h['command']==0 and h['accepted_live']==1 and not s['comm_hold'] and s['stationary_ms']>=200
                fresh=(h['packet_session_hi'],h['packet_session_lo'])==(s['session_hi'],s['session_lo']) and ((s['tick']-h['accepted_rx_at'])&0xffffffff)<200 and ((s['tick']-h['accepted_beacon'])&0xffffffff)<160
                if released and fresh and row and now-row_at<=1 and row['state']=='NEUTRAL' and row['cal']==1 and not row['need_neutral'] and row.get('raw')==1:
                    ready=True
                    print('ADMISSION PASS — actual central HAND, fresh released proof, output-off/stationary, cal1.\n'
                          'ACTION — bạn tự nối VM với cutoff OFF, bật cutoff, kiểm powered idle bánh đứng yên trước khi nhấn.',flush=True)
                d.need(ready or now-started<30,'Readiness not established within30s; VM must stay disconnected')
            else:d.need(row and now-row_at<=2,'Hand RX telemetry stale; CUT VM')
            if now-last>=5:
                last=now;angle='' if not row else f" pitch={row['pitch_rel']} roll={row['roll_rel']} {row['state']}"
                print(f"STATUS mode={h['selected']} cmd={s['command']} START={s['starts']}/{s['icr_starts']} gen={s['generation']} "
                      f"motion={s['motion_state']} R/L={s['target_right_millirpm']}/{s['target_left_millirpm']} "
                      f"permit={s['drive_permit']} monitor={s['monitor_state']}/{s['monitor_reason']}{angle}; còn {max(0,int(a.seconds-(now-started)))}s",flush=True)
            if not warned and now-started>=a.seconds-45:
                warned=True;print('WAIT — còn dưới45s capture: KHÔNG bắt đầu sustained test mới; hoàn tất STOP, cắt VM.',flush=True)
            time.sleep(.25)
    except KeyboardInterrupt:code=130;status='INTENTIONAL_OPERATOR_CLOSURE'
    except BaseException as exc:
        code=1;status=type(exc).__name__+': '+str(exc);d.latch(p,'observer',status)
        print('ABORT — NHẢ DEADMAN, CẮT/RÚT VM NGAY. Không retry/re-arm. '+status,flush=True)
    finally:
        if port is not None:port.close()
        d.save(p/'result.json',dict(status=status,actual_exit=code,application_host_TX=0,hardware_acceptance='REQUIRES_OFFLINE_REVIEW_AND_OPERATOR_OBSERVATIONS',
                                  observed_35s_keys=[list(k) for k in observer.long_seen],ended_utc=d.UTC()))
        print('KẾT THÚC OBSERVER — phải NHẢ NÚT/CẮT VM; kết thúc capture không tự dừng motor. Evidence:',p,flush=True)
    return code


if __name__=='__main__':raise SystemExit(main())
