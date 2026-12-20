"""ONE operator ACTIVE diagnostic. Reuse existing mic/capture supervisor + BT.
No firmware/device access in prepare/check/tests. Hardware run is operator-only.
No observer8766, ROM connection, reset, flash, automatic confirm or retry.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import re
import select
import subprocess
import os
import sys
import time

import run_voice_feedback_once as base
import run_voice_path_diag_once as ram
from bridge_first_incident import Collector,ANSI
from m10_rf5_console_init import open_console
from m10_rf5_serial_rx import serial_settings,bad_bytes

R=base.R
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_active_first_stop_20261221_01'
LAST_OBSERVER_RX=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_observe_only_20261221_01/observation/observer_rx.jsonl'


def schema():
    text=(R/'firmware/esp32_bridge/main/bridge_trace.h').read_text()
    body=text.split('#define BT_FIELDS(X)',1)[1].split('#define BT_DECLARE',1)[0]
    return dict(version=0x42540101,fields=re.findall(r'X\((\w+)\)',body))


class Hardware(base.Hardware):
    def __init__(self,p):
        self.p=p;self.port=None;self.collector=Collector(schema());self.carry=b''
        self.armed=False;self.mode_ack=False;self.accepted=False;self.in_cleanup=False
        self.waiting='';self.arm_result=None;self.latest_mode=None;self.trace_failure=None
        self.arm_at=None;self.warned=False
        self.power_ready=False;self.pending_id=None;self.confirm_forwarded=False
        self.boot_identity=None;self.boot_ready=False
        self.strict_console=False
    def poll(self):
        if self.port is None:return
        for _ in range(2):
            raw=self.port.read(4096)
            if not raw:break
            with (self.p/'console/bridge.bin').open('ab') as f:f.write(raw)
            base.append(self.p/'console/rx.jsonl',dict(utc=base.utc(),monotonic_s=self.now(),hex=raw.hex()))
            base.need((self.p/'console/bridge.bin').stat().st_size<=2*1024*1024,'Console evidence bound exceeded')
            if (self.armed or self.strict_console) and bad_bytes(raw):raise RuntimeError('Corrupt Bridge RX after admission; cut VM, preserve trace')
            self.carry+=raw
            while b'\n' in self.carry:
                line,self.carry=self.carry.split(b'\n',1);text=ANSI.sub('',line.decode(errors='replace'))
                base.append(self.p/'console/lines.jsonl',dict(monotonic_s=self.now(),text=text))
                boot=re.search(r'B_LITE_BRIDGE wire3 boot=([0-9a-fA-F]{16})',text)
                if boot:self.boot_identity=int(boot[1],16)
                if 'BT_READY export=1' in text:self.boot_ready=True
                if (self.armed or self.strict_console) and re.search(r'rst:0x|Guru Meditation|Brownout|Rebooting|abort\(\)',text):
                    raise RuntimeError('Bridge reset/panic after arm; cut VM; no retry')
                if (self.armed or self.strict_console) and not self.warned and re.search(r'UART_RECOVERY|FIRST_FAULT',text):
                    self.warned=True;print('ABORT — UART/fault event: CẮT VM NGAY. Đang giữ first-stop trace; không thêm lệnh.',flush=True)
                if self.waiting=='trace arm':
                    m=re.search(r'BT_ARM result=(\d+) at=(\d+)',text)
                    if m:self.arm_result=int(m[1]);self.arm_at=int(m[2]);self.armed=self.arm_result==1
                if self.waiting=='mode voice' and 'MODE_RESULT' in text:
                    self.latest_mode=text
                    base.need(re.search(r'outcome=10 selected=4 state=0\b',text),'Actual VOICE mode ACK rejected')
                    self.mode_ack=True
                if self.collector.line(text):
                    if not (self.p/'console/first_incident.json').exists():
                        base.save(self.p/'console/first_incident.json',self.collector.record)
                        base.save(self.p/'console/trace_receipt.json',dict(utc=base.utc(),host_monotonic_s=self.now(),checksum_verified=True,source='IMMUTABLE FIRST EVENT; do not overwrite'))
                        print('VERIFIED — first-stop trace đã đóng băng/lưu checksum.',flush=True)
        self.check_trace()
    def check_trace(self):
        if self.collector.done and not self.in_cleanup:
            record=self.collector.record
            # Never manufacture a movement just to obtain an ACTIVE trace.
            if not self.accepted and record['voice_phase'] not in (3,4):
                raise RuntimeError('First restrictive event before confirmed movement; VM OFF, no START/retry')
            if self.accepted and record['reason']!=7:
                raise RuntimeError('First restrictive event reason='+str(record['reason'])+'; CUT VM; trace retained, no retry')
    def sleep(self,seconds):
        end=self.now()+seconds
        while self.now()<end:
            self.poll();self.forward_input();time.sleep(min(.01,max(0,end-self.now())))
    def forward_input(self):
        # Parent owns power attestations; only later, genuinely manual keyboard
        # lines are passed to the unchanged PC app. Nothing auto-confirms.
        if not self.power_ready or not hasattr(self,'voice') or self.in_cleanup:return
        if not select.select([sys.stdin],[],[],0)[0]:return
        line=sys.stdin.readline();base.need(line!='','EOF cannot authorize movement')
        command=line.strip()
        if command.startswith('/confirm'):
            expected=None if self.pending_id is None else '/confirm '+str(self.pending_id)
            if self.confirm_forwarded or command!=expected:
                print('WAIT — chỉ /confirm ID Forward hiện tại một lần; /stop hoặc /quit để dừng.',flush=True);return
            self.confirm_forwarded=True
        elif command not in ('/stop','/quit'):
            print('Chỉ nói Forward rồi /confirm ID; /stop hoặc /quit luôn sẵn có.',flush=True);return
        base.append(self.p/'setup/manual_input.jsonl',dict(utc=base.utc(),monotonic_s=self.now(),line=command))
        self.voice.stdin.write(command+'\n');self.voice.stdin.flush()
    def start_voice(self,p):
        self.voice=subprocess.Popen(['bash',str(R/'tools/voice/scripts/run_device_mic.sh')],cwd=R,
            stdin=subprocess.PIPE,text=True,bufsize=1,
            env={**os.environ,'VOICE_PYTHON':sys.executable,'VOICE_LOG_DIR':str(p/'pc')})
        return self.voice
    def send_console(self,command):
        base.need(command in ('trace arm','mode voice'),'Unexpected console command')
        wire=('\n'+command+'\n').encode();self.waiting=command
        sent=self.port.write(wire);self.port.flush()
        base.append(self.p/'console/tx.jsonl',dict(utc=base.utc(),host_monotonic_s=self.now(),command=command,bytes=sent,hex=wire.hex()))
        base.need(sent==len(wire),'Partial console write; no retry')
    def wait(self,predicate,seconds,message):
        end=self.now()+seconds
        while not predicate():
            base.need(self.now()<end,message);self.poll();time.sleep(.01)
    def sample(self,name):
        result=ram.Hardware().sample(self.p/'stm',name,self.manifest,self.build)
        self.poll();return result
    def current_network(self):
        from voice_control.network_preflight import inspect
        return inspect()
    def network_path_ready(self,p):
        # Non-control IP/neighbor proof before the first UDP control deadline.
        # A serial-open boot can restart the AP after an earlier Wi-Fi PASS.
        self.command(['ping','-n','-c','1','-W','1','192.168.4.1'],p)
    def released_proof(self,name):
        """Same frozen snapshot ACK, existing Hand companion RAM; no new firmware."""
        sample=self.sample(name);layout=self.build['hand_diagnostics'];out=self.p/'stm'/name
        with contextlib.redirect_stdout(io.StringIO()):
            text=ram.deploy.dep.Hardware().cli(['-r32',hex(layout['address']),str(layout['words']*4)],out,4,5)
        words=ram.decode(text,layout['address'],layout['words'])
        proof={n:x for (_,n),x in zip(layout['fields'],words)}
        base.save(out/'hand_proof.json',proof)
        ram.safe(sample);s=sample['snapshot'];d=sample['diagnostic']
        matched=(proof['version']==layout['version'] and proof['ack']==s['ack'] and proof['selected']==1 and d['mode']==1 and s['icr_state']==1 and
            proof['accepted_live']==1 and proof['released']==1 and proof['flags']==1 and proof['command']==0 and proof['intent']==0 and
            (proof['packet_session_hi'],proof['packet_session_lo'])==(s['session_hi'],s['session_lo']) and
            0<=((s['tick']-proof['accepted_rx_at'])&0xffffffff)<200 and
            0<=((s['tick']-proof['accepted_beacon'])&0xffffffff)<160 and proof['source_age']<=40)
        if self.boot_identity is not None:
            matched=matched and ((proof['packet_bridge_hi']<<32)|proof['packet_bridge_lo'])==self.boot_identity
        return sample,proof,bool(matched)
    def post_open_ready(self):
        # Bound unchanged: readiness is evidence-driven, not a bigger fixed delay.
        # Two post-open actual release proofs must advance on the same epoch/peer.
        end=self.now()+30;previous=None;index=0
        while self.now()<end:
            self.poll()
            sample,proof,matched=self.released_proof('post_open_'+str(index));index+=1
            if matched and previous:
                old_s,old_p=previous
                if (sample['snapshot']['session_hi'],sample['snapshot']['session_lo'],proof['packet_bridge_hi'],proof['packet_bridge_lo'])==(old_s['snapshot']['session_hi'],old_s['snapshot']['session_lo'],old_p['packet_bridge_hi'],old_p['packet_bridge_lo']) and proof['accepted']>old_p['accepted'] and proof['seq']>old_p['seq']:
                    self.before=sample
                    print('VERIFIED — fresh post-open released HAND proof progressing; one trace arm follows.',flush=True)
                    return
            previous=(sample,proof) if matched else None
            self.sleep(.08)
        raise RuntimeError('No fresh post-open released Hand/Bridge readiness in30s; no arm/reset/reopen')
    def verified_firmware(self,p):
        self.manifest,self.build=ram.check()
        base.save(p/'setup/retained_bridge.json',ram.retained_bridge(self.manifest))
        base.save(p/'setup/retained_stm32.json',ram.retained_stm32(self.manifest))
    def preflight(self,p):
        self.verified_firmware(p)
        base.save(p/'setup/bridge_usb.json',ram.deploy.dep.Hardware().preflight('bridge'))
        base.save(p/'setup/stm32_usb.json',ram.deploy.dep.Hardware().preflight('stm32'))
        # Privileges may be checked early, but Wi-Fi admission must follow the
        # console-open boot/readiness boundary, never precede it.
        network=ram.Hardware();network.privileges()
        self.before=self.sample('before_setup');ram.safe(self.before)
        # READY is established by progressing post-open proof below, not by a
        # potentially transitional sample immediately after application boot.
        self.port=open_console('bridge');self.port.write_timeout=1
        base.save(p/'console/open.json',dict(connection=self.port.m10_connection_setup,settings=serial_settings(self.port)))
        # A USB open can coincide with boot. Never reuse pre-open READY proof.
        self.post_open_ready()
        current=self.current_network();base.save(p/'setup/network_existing.json',current)
        # An observed boot invalidates the pre-existing AP association/DHCP
        # receipt even if NetworkManager has not yet noticed the disconnect.
        interface=current['interface'] if current['status']=='PASS' and self.boot_identity is None else network.network(p/'setup')
        self.network_path_ready(p)
        self.send_console('trace arm')
        self.wait(lambda:self.arm_result is not None,3,'No diagnostic BT_ARM receipt')
        base.need(self.arm_result==1,'BT_ARM rejected/already used; no reset/re-arm')
        # A pre-admission boot is logged/requalified on the same descriptor;
        # post-arm reset remains fatal above. No reset is issued by this helper.
        self.send_console('mode voice')
        self.wait(lambda:self.mode_ack,3,'No actual central VOICE ACK')
        self.waiting=''
        self.sleep(.05)
        # MODE intentionally revokes/increments the central epoch. Establish
        # the baseline AFTER its actual ACK, never compare epochs across MODE.
        self.admitted=self.sample('after_MODE_ACK');ram.safe(self.admitted)
        base.need(self.admitted['diagnostic']['mode']==4 and all(self.admitted['snapshot'][n]==self.before['snapshot'][n] for n in ('starts','icr_starts')),'Unexpected mode/START during setup')
        print('VERIFIED — first-stop armed +actual VOICE ACK; VM vẫn RỜI.',flush=True)
        return dict(interface=interface,connection='wheelchair-b-lite',SSID='wheelchair-b-lite',profile_powersave='disable',runtime_powersave='Power save: off',actual_mode_receipt=self.latest_mode)
    def ready_gate(self,p):
        self.ask('ACTION — microphone READY, VM vẫn rời. Bánh nâng/cố định, không người; cutoff trong tầm tay. Cutoff OFF→nối VM→ON, kiểm bánh đứng yên. Enter xác nhận để kiểm powered idle; ABORT nếu bất thường.')
        self.powered=self.sample('powered_idle');ram.safe(self.powered,self.admitted)
        base.need(self.powered['diagnostic']['mode']==4,'Central not VOICE at powered idle')
        self.discard_input();self.power_ready=True
        print('VERIFIED — powered idle/output-off. BÂY GIỜ nói Forward, /confirm ID đúng MỘT lần, rồi nói Stop ngay khi quay.',flush=True)
    def event(self,event,p):
        if event['event']=='PENDING_CONFIRMATION':self.pending_id=event.get('pending_id',1)
        if event['event'] in ('PENDING_CANCELLED','CONFIRMATION_EXPIRED','STOP','FAIL_CLOSED','UNCERTAIN'):self.pending_id=None
        if event['event']=='CONFIRM_RESULT':
            response=event.get('response') or {}
            if response.get('authority')=='ACCEPTED':
                self.accepted=True
                self.sample('after_START_receipt') # Label is request timing, not assertion sample still ACTIVE.
        self.poll()
    def close_handles(self):
        self.in_cleanup=True
        try:
            if self.port is not None:
                end=self.now()+2
                while self.now()<end and not self.collector.done:self.poll();time.sleep(.01)
                self.sample('after_run')
                self.poll()
                if not self.collector.done:self.trace_failure='No complete first-stop trace; retain partial bytes, do not rearm/reset'
        except BaseException as exc:self.trace_failure=type(exc).__name__+': '+str(exc)
        finally:
            if self.port is not None:self.port.close();self.port=None
            if hasattr(self,'voice') and getattr(self.voice,'stdin',None):self.voice.stdin.close()
            super().close_handles()


def prepare(p):
    # Files only. Match the exact approved deployed artifacts, not a new build.
    m,b=ram.check();ram.retained_bridge(m);ram.retained_stm32(m)
    p.mkdir(parents=True,exist_ok=False)
    for name in ('pc','network','setup','console','stm'):(p/name).mkdir()
    files=[Path(__file__),Path(base.__file__),Path(ram.__file__),R/'tools/bridge_first_incident.py',R/'tools/m10_rf5_console_init.py',R/'tools/m10_rf5_serial_rx.py',R/'tools/voice/scripts/run_device_mic.sh',R/'tools/voice/demo.env',base.PCAP_SOURCE,LAST_OBSERVER_RX]
    files+=list((R/'tools/voice/voice_control').glob('*.py'))
    files+=list((R/'tools/voice_campaign').glob('*.py'))
    files += [R/n for n in m['source_sha256'] if n.startswith(('firmware/esp32_bridge/main/','firmware/common/icr/'))]
    ext=[Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/build/bin/whisper-cli'),Path('/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/models/ggml-tiny.en.bin')]
    base.save(p/'pins.json',dict(budget_s=base.BUDGET,planned_STARTs=1,files={str(f.relative_to(R)):base.sha(f) for f in files},external_files={str(f):base.sha(f) for f in ext},scope='ONE ACTIVE FIRST-STOP; no observer/retry',deployed_manifest_sha256=ram.deploy.M_SHA,trace_schema=schema()))


def main():
    global SESSION
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check',action='store_true')
    ap.add_argument('--session',type=Path,default=SESSION)
    a=ap.parse_args();SESSION=a.session.resolve()
    if a.check:base.check(SESSION);print('FILE-ONLY ACTIVE preparation PASS; no device access.');return
    base.check(SESSION)
    base.need(not any((SESSION/n).exists() for n in ['active.once','run.once','ABORT.json','result.json']),'Attempt consumed; no IO/retry')
    (SESSION/'active.once').write_text(base.utc()+'\n')
    hw=Hardware(SESSION)
    code=base.run(SESSION,hw)
    if hw.trace_failure:
        ram.deploy.dep.latch(SESSION,'trace',hw.trace_failure);code=2
    if code:
        # Console arming/mode selection may already have occurred in preflight,
        # even if the legacy capture marker was not yet reached. Retain ABORT.
        ram.deploy.dep.latch(SESSION,'active diagnostic','Supervisor exit '+str(code)+'; see raw first incident, setup/blocked.jsonl and result.json')
    base.save(SESSION/'active_trace_result.json',dict(actual_exit=code,trace_complete=hw.collector.done,trace_failure=hw.trace_failure,offline_causal_review='REQUIRED; no automatic firmware correction',no_automatic_retry=True))
    base.save(SESSION/'inventory.json',{str(f.relative_to(SESSION)):base.sha(f) for f in SESSION.rglob('*') if f.is_file() and f.name!='inventory.json'})
    raise SystemExit(code)


if __name__=='__main__':
    sys.path.insert(0,str(R/'tools/voice'));main()
