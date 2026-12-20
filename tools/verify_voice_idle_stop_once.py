"""One non-actuating STOP check on retained deployment. No serial/flash/MODE/ARM/START.
Preparation/check are file-only. Actual run requires separate operator approval.
"""
import argparse
import json
from pathlib import Path
import re
import sys
import time
import run_voice_operational_once as deployed
b=deployed.base;ram=deployed.active.ram
SESSION=b.R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_idle_stop_verify_20261221_01'


def retained():
    m=deployed.inputs();deployed.recovery.api(m)
    identity=deployed.identity(deployed.SESSION,m)
    old,layout=ram.check();ram.retained_stm32(old)
    return old,layout,identity


def prepare(p):
    retained();p.mkdir(parents=True,exist_ok=False)
    for n in ('setup','network','stm'):(p/n).mkdir()
    files=[Path(__file__),Path(b.__file__),Path(deployed.__file__),Path(ram.__file__),b.R/'tools/voice/voice_control/udp_transport.py',b.R/'tools/voice/voice_control/device_session.py',b.R/'tools/voice/voice_control/network_preflight.py']
    b.save(p/'pins.json',dict(planned_STARTs=0,UDP_requests='one STOP, restrictive CLOSE on client disposal',files={str(f.relative_to(b.R)):b.sha(f) for f in files},deployment_inventory_sha256=b.sha(deployed.SESSION/'inventory.json')))


def check(p):
    pins=json.loads((p/'pins.json').read_text());b.need(pins['planned_STARTs']==0,'Wrong scope')
    for n,h in pins['files'].items():b.need(b.sha(b.R/n)==h,'Changed verification source: '+n)
    b.need(b.sha(deployed.SESSION/'inventory.json')==pins['deployment_inventory_sha256'],'Original session inventory changed')
    return retained()


class Hardware(b.Hardware):
    def admission(self,p,m,layout):
        b.save(p/'setup/stm32_usb.json',ram.deploy.dep.Hardware().preflight('stm32'))
        network=ram.Hardware();network.privileges();interface=network.network(p/'setup')
        self.command(['ping','-n','-c','1','-W','1','192.168.4.1'],p)
        return interface
    def sample(self,p,name,m,layout):return ram.Hardware().sample(p/'stm',name,m,layout)


def run(p,hw=None):
    m,layout,identity=check(p)
    b.need(not any((p/n).exists() for n in ('verify.once','ABORT.json','result.json')),'Attempt consumed; no IO/retry')
    hw=hw or Hardware();capture=life=None;error=None;before=None;reply=None;recorder=None
    try:
        hw.ask('VM RỜI/cutoff OFF suốt lượt. Giữ Hand thả/Neutral, không chuyển mode. Enter cho phép một kiểm UDP STOP; KHÔNG nạp/reset/serial/mic/START.')
        with (p/'verify.once').open('x') as f:f.write(b.utc()+'\n')
        b.save(p/'setup/retained_bridge.json',identity)
        interface=hw.admission(p,m,layout)
        before=hw.sample(p,'before',m,layout);ram.safe(before)
        b.need(before['diagnostic']['mode']==4,'Need actual current VOICE; no automatic MODE command')
        life=b.RecorderLifecycle(clock=hw.now,budget_s=b.BUDGET,emit=lambda e:b.append(p/'network/recorder_events.jsonl',e))
        capture,pid=hw.start_capture(p,interface);life.bind_pid(pid,capture)
        end=hw.now()+7
        while not hw.capture_ready(p,interface):
            b.need(capture.poll() is None and hw.now()<end,'Capture not ready');hw.sleep(.05)
        b.need(capture.poll() is None,'Recorder ended before STOP; no control request')
        b.append(p/'network/clock_anchors.jsonl',hw.anchor())
        reply=hw.udp_stop(p) # One original150ms exchange; close emits only restrictive CLOSE.
        b.need(reply['status']=='ACK' and reply['authority']=='STOPPED' and reply['state']=='IDLE' and reply['mode']=='VOICE' and reply['active']==0 and reply['token']=='','Actual central VOICE/STOPPED/IDLE required')
        end=hw.now()+1
        while True:
            try:proof=b.verify_connectivity(p,reply);break
            except (RuntimeError,ValueError):
                b.need(capture.poll() is None and hw.now()<end,'UDP request/ACK absent from pcap');hw.sleep(.02)
        b.save(p/'network/connectivity_capture.json',proof)
    except BaseException as exc:error=type(exc).__name__+': '+str(exc)
    finally:
        if before is not None:
            try:
                after=hw.sample(p,'after',m,layout);ram.safe(after,before)
                b.need(after['diagnostic']['mode']==4,'Mode changed during verification')
            except BaseException as exc:error=error or 'After snapshot: '+str(exc)
        if capture is not None:
            try:
                if capture.poll() is None:life.request_stop(reason='operator',send_interrupt=hw.interrupt_capture)
                actual=capture.wait(timeout=4)
                meta,packets=b.pcap.read_pcap(p/'network/traffic.pcap')
                log=(p/'network/tcpdump.stderr.log').read_text();drops=re.search(r'(\d+) packets dropped by kernel',log)
                recorder=life.finish(actual,closed=actual is not None,packet_file_complete=True,kernel_drops=int(drops[1]) if drops else None)
                b.save(p/'network/recorder_end.json',recorder);b.save(p/'network/packet_inventory.json',dict(meta=meta,sha256=b.sha(p/'network/traffic.pcap')))
                b.need(recorder['classification']['capture_ok'],'Recorder not complete/normal-provenance')
            except BaseException as exc:error=error or 'Capture cleanup: '+str(exc)
        elif getattr(hw,'capture_process',None) is not None:
            proc=hw.capture_process
            try:proc.terminate();actual=proc.wait(timeout=4)
            except BaseException:actual=proc.poll()
            b.save(p/'network/unbound_capture_end.json',dict(actual_exit=actual,reason='Owned PID handshake failure; independent120s bound retained'))
        hw.close_handles()
    if error:b.save(p/'ABORT.json',dict(utc=b.utc(),reason=error))
    b.save(p/'result.json',dict(utc=b.utc(),classification='ABORT' if error else 'IDLE_STOP_VERIFIED_ONLY',error=error,planned_STARTs=0,reply=reply,no_microphone=True,no_serial_open=True,no_firmware_deployment=True))
    b.save(p/'inventory.json',{str(f.relative_to(p)):b.sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'})
    print(('ABORT — VM vẫn RỜI; không retry. '+error if error else 'PASS — idle STOP +pcap +output-off; KHÔNG chứng minh ACTIVE feedback.')+'\nEvidence: '+str(p),flush=True)
    return 2 if error else 0


if __name__=='__main__':
    sys.path.insert(0,str(b.R/'tools/voice'))
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--prepare',action='store_true');parser.add_argument('--check',action='store_true');a=parser.parse_args()
    if a.prepare:prepare(SESSION)
    if a.prepare or a.check:check(SESSION);print('FILE ONLY PASS; hardware run requires separate approval.')
    else:raise SystemExit(run(SESSION))
