"""One retained-firmware continuation. No flash/readback/reset; one confirmed Forward.
File-only prepare/check; real operation is manually executed by the operator.
"""
import argparse
import contextlib
import io
from pathlib import Path
import re
import sys
import time
import run_voice_operational_once as deployed

active=deployed.active;b=deployed.base;ram=active.ram;R=b.R
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_operational_continue_20261221_01'


def retained():
    m=deployed.inputs();deployed.recovery.api(m)
    record=deployed.identity(deployed.SESSION,m)
    manifest,layout=ram.check();stm=ram.retained_stm32(manifest)
    # Verify the original raw session without refreshing its consumed source pins.
    inventory=b.json.loads((deployed.SESSION/'inventory.json').read_text())
    b.need(all(b.sha(deployed.SESSION/n)==h for n,h in inventory.items()),'Original session evidence changed')
    return manifest,layout,record,stm


def advanced(new,old):return 0<((new-old)&0xffffffff)<0x80000000


class Hardware(active.Hardware):
    def __init__(self,p):
        super().__init__(p)
        self.trace_reuse={};self.admission_done=False
        self.trace_before_admission=None;self.awaiting_power=False;self.power_approved=False
    def verified_firmware(self,p):
        self.manifest,self.build,bridge,stm=retained()
        b.save(p/'setup/current_bridge.json',bridge);b.save(p/'setup/retained_stm32.json',stm)
    def post_open_ready(self):
        end=self.now()+30;previous=None;i=0
        while self.now()<end:
            self.poll()
            sample,proof,hand_ready=self.released_proof('post_open_'+str(i));i+=1
            s=sample['snapshot'];d=sample['diagnostic'];mode=d['mode']
            # HAND requires actual calibrated/released source proof. An already
            # selected VOICE must not be blocked by an intentionally retired
            # HAND proof; progressing Bridge->STM RX and STATUS precede fresh
            # correlated MODE_RESULT and UDP STOP below. No authorization yet.
            ready=hand_ready if mode==1 else mode==4
            # Do not promote clean central samples while an observed boot or
            # queued startup serial bytes are still being acquired.
            ready=ready and not getattr(self.port,'in_waiting',0) and (self.boot_identity is None or self.boot_ready)
            if ready and previous:
                old=previous['snapshot'];od=previous['diagnostic']
                stable=(s['session_hi'],s['session_lo'],mode)==(old['session_hi'],old['session_lo'],od['mode'])
                errors=all(s[n]==old[n] for n in ('uart_errors','parse_errors','overflows','comm_hard'))
                if stable and errors and advanced(s['tick'],old['tick']) and advanced(d['status_done'],od['status_done']) and advanced(s['rx_bytes'],old['rx_bytes']):
                    self.before=sample;self.ready_mode=mode;self.strict_console=True
                    print('VERIFIED — post-open central/output-off +UART/STATUS progressing; '+('released HAND proof.' if mode==1 else 'VOICE already selected; old HAND proof grants nothing.'),flush=True)
                    return
            previous=sample if ready else None
            self.sleep(.08)
        raise RuntimeError('No fresh post-open Bridge/central readiness in30s; VM OFF, no reset/reopen')
    def inspect_trace(self):
        # The deployed firmware has no read-only trace-state command. Never
        # pretend that sending trace arm is a query. Exported records are actual
        # state; old receipts prove used=true only if the boot is unchanged.
        rows=[b.json.loads(s) for s in (deployed.SESSION/'console/lines.jsonl').read_text().splitlines()]
        old_boot=next(int(re.search(r'boot=([0-9a-f]{16})',r['text'])[1],16) for r in reversed(rows) if 'B_LITE_BRIDGE wire3 boot=' in r['text'])
        old_arm=any('BT_ARM result=1 ' in r['text'] for r in rows)
        lines=[b.json.loads(s)['text'] for s in (self.p/'console/lines.jsonl').read_text().splitlines()] if (self.p/'console/lines.jsonl').exists() else []
        if self.collector.done:
            state='CAPTURED_EXISTING';self.trace_before_admission=dict(self.collector.record)
        elif self.boot_identity==old_boot and old_arm:state='SAME_BOOT_ARMED_ONCE; FROZEN_STATE_NOT_EXPOSED'
        elif self.boot_identity is not None and self.boot_identity!=old_boot:
            state='BOOT_CHANGED; PRIOR_ARM_INVALID; CURRENT_STATE_NOT_EXPOSED'
        else:state='STATE_NOT_EXPOSED; NO_ARM'
        self.trace_reuse=dict(state=state,previous_boot=f'{old_boot:016x}',observed_boot=None if self.boot_identity is None else f'{self.boot_identity:016x}',query_command_available=False,automatic_reset=False)
        # No supported read-only query exposes used/armed/frozen. A different
        # boot log alone cannot prove that no other arm ever occurred. Thus
        # this continuation NEVER sends trace arm, including on a new boot.
        print('TRACE — '+state+'; không arm/re-arm/reset. Thu thụ động; trạng thái không đọc được không được gọi là ARMED PASS.',flush=True)
        b.save(self.p/'console/trace_state.json',self.trace_reuse)
    def check_trace(self):
        if not self.collector.done or self.in_cleanup:return
        if not self.admission_done:
            # A previously captured immutable record remains historical evidence,
            # not a fabricated new restrictive event in this continuation.
            self.trace_before_admission=dict(self.collector.record);return
        if self.trace_before_admission is not None:return
        super().check_trace()
    def preflight(self,p):
        self.verified_firmware(p)
        b.save(p/'setup/bridge_usb.json',ram.deploy.dep.Hardware().preflight('bridge'))
        b.save(p/'setup/stm32_usb.json',ram.deploy.dep.Hardware().preflight('stm32'))
        network=ram.Hardware();network.privileges()
        self.before=self.sample('before_setup');ram.safe(self.before)
        self.port=active.open_console('bridge');self.port.write_timeout=1
        b.save(p/'console/open.json',dict(connection=self.port.m10_connection_setup,settings=active.serial_settings(self.port)))
        self.post_open_ready()
        current=self.current_network();b.save(p/'setup/network_existing.json',current)
        interface=current['interface'] if current['status']=='PASS' and self.boot_identity is None else network.network(p/'setup')
        self.network_path_ready(p)
        self.inspect_trace()
        before_mode=self.sample('before_MODE_request');ram.safe(before_mode,self.before)
        self.send_console('mode voice')
        self.wait(lambda:self.mode_ack,3,'No actual central VOICE ACK')
        self.waiting='';self.admitted=self.sample('after_MODE_ACK');ram.safe(self.admitted)
        s=self.admitted['snapshot'];old=before_mode['snapshot']
        epoch=(s['session_hi']<<32)|s['session_lo'];prior=(old['session_hi']<<32)|old['session_lo']
        ack=re.search(r'session=([0-9a-fA-F]{16})',self.latest_mode or '')
        b.need(ack and int(ack[1],16)==epoch and epoch==prior+1,'MODE ACK/actual new central epoch mismatch')
        b.need(self.admitted['diagnostic']['mode']==4 and all(s[n]==old[n] for n in ('starts','icr_starts')),'Wrong mode/unexpected START during admission')
        self.admission_done=True
        # A read-only fresh network check precedes capture/STOP, after all opens.
        net=b.Hardware.preflight(self,p);net['actual_mode_receipt']=self.latest_mode
        print('VERIFIED — fresh actual VOICE ACK +post-open network/IP readiness; VM vẫn RỜI.',flush=True)
        return net
    def live_gate_guard(self):
        self.poll()
        if not self.awaiting_power:return
        b.need(self.voice.poll() is None,'Voice exited before power admission; keep/cut VM OFF')
        b.need(self.capture_process.poll() is None,'Capture ended before power admission; keep/cut VM OFF')
        path=self.p/'pc/voice_events.jsonl'
        if path.exists():
            b.need(path.stat().st_size<=1048576,'Voice event bound exceeded')
            text=path.read_text();policy=b.FirstAbnormality()
            # Only complete records are evidence; partial last line is rechecked.
            for line in text[:text.rfind('\n')+1].splitlines():
                event=b.json.loads(line)
                if event['event']!='CONFIRMATION_REJECTED':policy.feed(event)
                b.need(event['event'] not in ('PENDING_CONFIRMATION','CONFIRM_RESULT'),'Premature movement input before powered-idle PASS; no START authorization')
    def ask(self,text):
        # Parent ask polls console; include child/capture readiness while waiting
        # for the explicit pre-connection power authorization and physical setup.
        if not self.awaiting_power:return super().ask(text)
        print(text,flush=True);end=self.now()+120
        while self.now()<end:
            self.live_gate_guard()
            if not b.selectors_wait(sys.stdin,min(.2,end-self.now())):continue
            line=sys.stdin.readline();b.need(line!='','EOF is not authorization')
            if line.strip()=='':self.live_gate_guard();return
            if line.strip()=='/stop':
                self.voice.stdin.write('/stop\n');self.voice.stdin.flush()
                raise RuntimeError('Operator STOP before power admission; cut VM, no START')
            b.need(line.strip().upper()!='ABORT','Operator ABORT')
            print('Chỉ Enter để đồng ý; ABORT để dừng. Không /confirm ở bước nguồn.',flush=True)
        raise RuntimeError('Operator attestation120s expired; no authorization')
    def ready_gate(self,p):
        self.awaiting_power=True
        try:
            self.live_gate_guard()
            fresh=self.sample('before_VM_permission');ram.safe(fresh,self.admitted)
            b.need(fresh['diagnostic']['mode']==4,'Not VOICE before VM permission')
            self.ask('ACTION REQUIRED — mic READY, STOP/pcap PASS. VM VẪN RỜI. Bánh nâng/cố định, không người, cutoff trong tầm tay. Enter để CHO PHÉP bước nối VM; ABORT để dừng.')
            b.save(p/'VM_connection_approval.json',dict(utc=b.utc(),monotonic_s=self.now(),explicit_operator_approval=True,VM_still_disconnected_operator_attested=True))
            self.power_approved=True
            self.ask('ACTION — đã được phép: cutoff OFF → nối VM → ON. Bánh phải đứng yên. Enter khi đã xong; bất thường: CẮT/RÚT VM ngay, ABORT.')
            self.live_gate_guard();self.powered=self.sample('powered_idle');ram.safe(self.powered,self.admitted)
            b.need(self.powered['diagnostic']['mode']==4,'Not VOICE at powered idle')
            self.live_gate_guard()
            self.discard_input();self.power_ready=True
            print('PASS — POWERED IDLE. BÂY GIỜ nói Forward → /confirm ID MỘT lần → nói Stop NGAY khi bánh quay.',flush=True)
        finally:self.awaiting_power=False
    def close_handles(self):
        super().close_handles()
        # Diagnostic coverage is separate from functional/control safety. Never
        # call an unavailable/historical trace a new capture or reset to improve it.
        if self.trace_failure and self.trace_failure.startswith('No complete first-stop trace'):
            self.trace_reuse['coverage']='NO_COMPLETE_EXPORT; cause remains unproven'
            self.trace_failure=None
        self.trace_reuse.update(complete_export=self.collector.done,historical_before_admission=self.trace_before_admission is not None)
        b.save(self.p/'console/trace_coverage.json',self.trace_reuse)
        tail=self.p/'stm/after_run/sample.json'
        if tail.exists() and hasattr(self,'admitted'):
            try:
                ending=b.json.loads(tail.read_text());ram.safe(ending)
                b.need(ending['diagnostic']['mode']==4,'Ending mode not VOICE')
                expected=int(self.accepted)
                b.need(all(((ending['snapshot'][n]-self.admitted['snapshot'][n])&0xffffffff)==expected for n in ('starts','icr_starts')),'Unexpected central START count')
                b.save(self.p/'ending_output_off.json',dict(utc=b.utc(),actual_central_START_delta=expected,output_off=True,mode=4))
            except BaseException as exc:self.trace_failure=self.trace_failure or 'Ending guard: '+str(exc)


def prepare(p):
    retained();p.mkdir(parents=True,exist_ok=False)
    for n in ('pc','setup','network','console','stm'):(p/n).mkdir()
    old=b.json.loads((deployed.SESSION/'pins.json').read_text())
    files={n:b.sha(R/n) for n in old['files']}
    files[str(Path(__file__).relative_to(R))]=b.sha(Path(__file__))
    files[str((deployed.SESSION/'inventory.json').relative_to(R))]=b.sha(deployed.SESSION/'inventory.json')
    b.save(p/'pins.json',dict(budget_s=b.BUDGET,planned_STARTs=1,files=files,external_files=old['external_files'],scope='RETAINED firmware; one Forward/spoken STOP; no programming/reset; diagnostic trace limits explicit'))


def run(p,hw=None):
    b.check(p);retained()
    b.need(not any((p/n).exists() for n in ('continue.once','run.once','ABORT.json','result.json','exit.json')),'Attempt consumed; no IO/retry')
    with (p/'continue.once').open('x') as f:f.write(b.utc()+'\n')
    hw=hw or Hardware(p);code=b.run(p,hw)
    if hw.trace_failure:
        ram.deploy.dep.latch(p,'trace/cleanup',hw.trace_failure);code=2
    if code:ram.deploy.dep.latch(p,'continuation','Supervisor failed; no retry; see original result/setup/console/network')
    b.save(p/'exit.json',dict(actual_exit=code,utc=b.utc(),deployed_bridge_SHA256=deployed.APP_SHA,no_flash_or_readback=True,trace_coverage=hw.trace_reuse))
    b.save(p/'inventory.json',{str(f.relative_to(p)):b.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
    return code


if __name__=='__main__':
    sys.path.insert(0,str(R/'tools/voice'))
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--prepare',action='store_true');ap.add_argument('--check',action='store_true');a=ap.parse_args()
    if a.prepare:prepare(SESSION)
    if a.prepare or a.check:b.check(SESSION);retained();print('FILE/API PASS — no hardware access; retained firmware only.')
    else:raise SystemExit(run(SESSION))
