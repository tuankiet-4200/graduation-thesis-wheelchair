"""Operator-only approved deployment then ONE passive-control 30s observation.
--check is file/API-only. No serial console, control UDP client, ARM/START/MODE/K0.
Only diagnostic OBS1/Bn/Dn datagrams and the existing SWD snapshot request word.
"""
import argparse
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import pwd
import re
import select
import signal
import socket
import struct
import subprocess
import sys
import time
import traceback

import deploy_voice_path_diag as deploy
from b2_hardware import decode
from m10_rf5_nm_powersave import require_disabled
from voice_campaign.recorder import RecorderLifecycle

R = deploy.R
BUILD = R / 'docs/testing/evidence/M10_VOICE_PATH_DIAG/build_20261220_01'
FILTER = 'udp and host 192.168.4.1 and (port 8765 or port 8766)'
CAPTURE_BUDGET = 75
ENDPOINT = ('192.168.4.1', 8766)
RETAINED_BRIDGE = R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_diag_bridge_recover_20261221_01'
RETAINED_BRIDGE_INVENTORY_SHA = '989434f485d55e07dedafc6b2725ad6c700dff73ef3b0a546582a90c81d8168d'
RETAINED_STM_SESSION = R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_path_diag_stm32_observe_20261221_01'
RETAINED_STM_INVENTORY_SHA = '1f24d65f3cffbf68d9b602e7ac422d3acfe38400f077fbecf4a4b80ae52e816e'
# Actual deployed ICR enum: IDLE0, READY1, RUNNING2, FAULT3. READY alone
# is not motion authorization; physical/output/fault guards remain mandatory.
NONMOVING_STATES = (0, 1)
REVIEWED_FILES = {
    'tools/deploy_voice_path_diag.py': '9202ccf2e251d010f995a1ceabea26d1bb94b2d2761b49f8de67d92ed85c0ef0',
    'docs/testing/evidence/M10_VOICE_PATH_DIAG/build_20261220_01/powered/verification.json': '966d320a768d8c5f1397f37bc3c5eddaa98f52a290af45f175dc69c96b8699e8',
    'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/pcap_records.py': '21c77b8ee4e663b07bea46f796ab76ce666dad018c12ce57193df8c7bfb0e61d',
}
need, save, sha = deploy.dep.need, deploy.dep.save, deploy.dep.sha
append = deploy.dep.append


def fields(name):
    text = (R / 'firmware/common/icr/voice_path_diag.h').read_text()
    part = next(body for body, kind in re.findall(r'typedef struct \{(.*?)\} (\w+);', text, re.S) if kind == name)
    return [n.strip() for row in re.findall(r'uint32_t ([^;]+);', part) for n in row.split(',')]


def check():
    m = deploy.checks()
    for name, digest in REVIEWED_FILES.items():
        need(sha(R/name) == digest, 'Reviewed helper/layout changed: '+name)
    header = 'firmware/common/icr/voice_path_diag.h'
    need(sha(R/header) == m['source_sha256'][header], 'Diagnostic field layout changed')
    deploy.api_checks(m)
    v = deploy.dep.load(BUILD / 'powered/verification.json')
    need(v['status'] == 'PASS' and v['snapshot']['words'] == len(v['snapshot']['fields']), 'Invalid build layout')
    need(len(fields('vpd_stm32_t')) * 4 == m['diagnostic_RAM']['powered']['RAM_observation']['bytes'], 'Diagnostic layout mismatch')
    return m, v


def retained_bridge(manifest):
    """Files only: reuse completed recovery, NEVER open/re-read the Bridge."""
    import recover_voice_diag_bridge as recovery
    recovery.checks()  # Includes preservation of the original failed deployment.
    inventory = RETAINED_BRIDGE/'inventory.json'
    need(sha(inventory)==RETAINED_BRIDGE_INVENTORY_SHA,'Retained Bridge inventory changed')
    entries=deploy.dep.load(inventory)
    need({str(f.relative_to(RETAINED_BRIDGE)) for f in RETAINED_BRIDGE.rglob('*') if f.is_file()}==set(entries)|{'inventory.json'},'Retained Bridge file set changed')
    for name,digest in entries.items():need(sha(RETAINED_BRIDGE/name)==digest,'Recovery evidence changed: '+name)
    need(not (RETAINED_BRIDGE/'ABORT.json').exists() and deploy.dep.load(RETAINED_BRIDGE/'exit.json')['actual_exit']==0,'Bridge recovery not PASS')
    result=deploy.dep.load(RETAINED_BRIDGE/'result.json');pins=deploy.dep.load(RETAINED_BRIDGE/'pins.json')
    usb=deploy.dep.load(RETAINED_BRIDGE/'usb_preflight.json')
    need(pins['manifest_sha256']==deploy.M_SHA and pins['helper_sha256']==sha(recovery.__file__),'Recovery provenance mismatch')
    need(result['status']=='BRIDGE_DIAGNOSTIC_APPLICATION_IDENTITY_PASS' and result['MAC']==deploy.dep.MAC['bridge'] and result['write_verification_returned'] and result['application_reset_requested'],'Missing Bridge verification/reset receipt')
    need(usb['expected_by_path']==deploy.dep.PORT['bridge'] and usb['fuser_exit']==1,'Recovery USB identity mismatch')
    image=manifest['images']['bridge'][0];record=result['readbacks'][image['offset']];dest=Path(record['path'])
    need(dest.resolve().is_relative_to(RETAINED_BRIDGE.resolve()) and dest.stat().st_size==image['bytes'] and record['bytes']==image['bytes'] and record['sha256']==image['sha256'] and sha(dest)==image['sha256'] and dest.read_bytes()==(R/image['path']).read_bytes(),'Retained full Bridge identity mismatch')
    return dict(scope='RETAINED RECOVERY FILE VERIFICATION; NO BRIDGE DEVICE ACCESS',session=str(RETAINED_BRIDGE),manifest_sha256=deploy.M_SHA,inventory_sha256=RETAINED_BRIDGE_INVENTORY_SHA,MAC=result['MAC'],application_sha256=image['sha256'],application_bytes=image['bytes'])


def retained_stm32(manifest):
    """Retain actual STM deployment PASS separately from its later host ABORT."""
    p=RETAINED_STM_SESSION;inventory=p/'inventory.json'
    need(sha(inventory)==RETAINED_STM_INVENTORY_SHA,'Retained STM inventory changed')
    entries=deploy.dep.load(inventory)
    need({str(f.relative_to(p)) for f in p.rglob('*') if f.is_file()}==set(entries)|{'inventory.json'},'Retained STM session file set changed')
    for name,digest in entries.items():need(sha(p/name)==digest,'Original STM/ABORT evidence changed: '+name)
    need((p/'ABORT.json').exists() and deploy.dep.load(p/'observation/result.json')['status']=='ABORT','Original observation ABORT missing')
    need(not (p/'observation/window.json').exists() and not (p/'observation/traffic.pcap').exists(),'Earlier observation may already have started; stop for review')
    need(deploy.dep.load(p/'deployment/exit.json')['actual_exit']==0 and deploy.dep.load(p/'deployment/result.json')['status']=='RETAINED_BRIDGE_PLUS_STM32_IDENTITY_PASS','Retained deployment not PASS')
    result=deploy.dep.load(p/'deployment/stm32/result.json');image=manifest['images']['stm32'][0]
    record=result['readbacks'][image['offset']];dest=Path(record['path'])
    need(result['status']=='PASS' and result['write_returned'] and dest.resolve().is_relative_to((p/'deployment/stm32').resolve()),'Missing STM verification/provenance')
    need(record['bytes']==image['bytes'] and dest.stat().st_size==image['bytes'] and record['sha256']==image['sha256'] and sha(dest)==image['sha256'] and dest.read_bytes()==(R/image['path']).read_bytes(),'Retained STM full readback mismatch')
    return dict(scope='RETAINED STM FILE VERIFICATION; NO DEVICE FLASH READBACK',session=str(p),inventory_sha256=RETAINED_STM_INVENTORY_SHA,application_sha256=image['sha256'],application_bytes=image['bytes'])


def read_pcap(path):
    # Reuse historical strict pcap reader twice, without editing historical files.
    source = R / 'docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_turns_feedback_once_20261216_01/pcap_records.py'
    def load(name):
        spec = importlib.util.spec_from_file_location(name, source)
        module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
        return module
    control, obs, reader = (load(n) for n in ('diag_control_frames', 'diag_observer_frames', 'diag_pcap_reader'))
    obs.PORT = 8766
    def frame(raw):
        try: return control.frame(raw)
        except ValueError as exc:
            if str(exc) != 'Endpoint filter mismatch': raise
            return obs.frame(raw)
    reader.frame = frame
    return reader.read_pcap(path)


class Hardware:
    now = staticmethod(time.monotonic)
    sleep = staticmethod(time.sleep)
    def command(self, argv, p, timeout=10):
        try:
            q = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, env={**os.environ, 'LC_ALL': 'C'})
        except subprocess.TimeoutExpired as exc:
            text = lambda v: v.decode(errors='replace') if isinstance(v,bytes) else v
            append(p/'commands.jsonl',dict(utc=deploy.dep.UTC(),argv=argv,actual_exit=None,supervisor_timeout=True,timeout_s=timeout,stdout=text(exc.stdout),stderr=text(exc.stderr)))
            raise
        append(p / 'commands.jsonl', dict(utc=deploy.dep.UTC(),argv=argv,actual_exit=q.returncode,stdout=q.stdout,stderr=q.stderr))
        need(q.returncode == 0, 'Host setup failed; see commands.jsonl')
        return q.stdout.strip()
    def privileges(self):
        need(os.getuid() != 0, 'Run as normal user, not sudo')
        print('WAIT — sudo chỉ cho capture và Wi-Fi power-save; nhập mật khẩu nếu hỏi.', flush=True)
        q = subprocess.run(['/usr/bin/sudo', '-v'], timeout=120)
        need(q.returncode == 0, 'sudo authorization failed')
        q = subprocess.run(['/usr/bin/sudo', '-n', '--', '/bin/sh', '-c', 'true'], timeout=5)
        need(q.returncode == 0, 'Noninteractive sudo unavailable')
    def deployment(self, p):
        child = subprocess.Popen([sys.executable, '-B', '-u', str(R / 'tools/deploy_voice_path_diag.py'), 'deploy', '--session', str(p)])
        try: code = child.wait()
        except KeyboardInterrupt:
            # Same terminal group already delivered INT; let the owned helper
            # preserve its partial readback/status. Never reconnect or retry.
            try: child.wait(timeout=6)
            except subprocess.TimeoutExpired: child.terminate(); child.wait(timeout=3)
            raise
        need(code == 0, 'Deployment failed; no observation or retry')
    def stm32_only(self,p,manifest,bridge):
        need(input('ACTION — VM RỜI, ST-Link đúng board; Enter cho phép nạp STM32 duy nhất: ')== '', 'Physical authorization missing')
        p.mkdir(parents=True,exist_ok=False);out=p/'stm32';out.mkdir()
        save(p/'retained_bridge.json',bridge)
        hw=deploy.dep.Hardware()
        state=dict(status='INCOMPLETE',readbacks={},write_may_have_occurred=False)
        code=0
        class Tee:
            def __init__(self,log):self.log=log
            def write(self,text):self.log.write(text);self.log.flush();sys.__stdout__.write(text);sys.__stdout__.flush();return len(text)
            def flush(self):self.log.flush();sys.__stdout__.flush()
        def deadline(_sig,_frame):raise TimeoutError('STM32-only deployment90s budget; no retry')
        old=signal.signal(signal.SIGALRM,deadline);signal.alarm(90)
        try:
            with (p/'deployment.log').open('x') as log,contextlib.redirect_stdout(Tee(log)),contextlib.redirect_stderr(Tee(log)):
                save(out/'usb_preflight.json',hw.preflight('stm32'))
                deploy.dep.once(p/'stm32.once',dict(utc=deploy.dep.UTC(),Bridge='RETAINED; DO NOT ACCESS',VM='PHYSICALLY DISCONNECTED ATTESTED'))
                deploy.dep.run_stm(p,out,hw,manifest,state)
                state['status']='PASS'
                save(p/'result.json',dict(status='RETAINED_BRIDGE_PLUS_STM32_IDENTITY_PASS',rollback=False,retained_bridge=bridge))
        except BaseException as exc:
            code=130 if isinstance(exc,KeyboardInterrupt) else 1
            deploy.dep.latch(p,'STM32-only',type(exc).__name__+': '+str(exc));raise
        finally:
            signal.alarm(0);signal.signal(signal.SIGALRM,old)
            save(out/'result.json',state);save(p/'exit.json',dict(actual_exit=code,utc=deploy.dep.UTC()))
    def network(self, p):
        rows = self.command(['nmcli', '-t', '-f', 'DEVICE,TYPE', 'device', 'status'], p)
        interfaces = [line.split(':')[0] for line in rows.splitlines() if line.endswith(':wifi')]
        need(len(interfaces) == 1 and re.fullmatch(r'[A-Za-z0-9_.:-]+', interfaces[0]), 'Require one unambiguous Wi-Fi interface')
        interface = interfaces[0]
        self.command(['nmcli', 'connection', 'modify', 'id', 'wheelchair-b-lite', '802-11-wireless.powersave', '2'], p)
        self.command(['nmcli', 'connection', 'up', 'id', 'wheelchair-b-lite', 'ifname', interface], p, 30)
        self.command(['/usr/bin/sudo', '-n', '--', 'iw', 'dev', interface, 'set', 'power_save', 'off'], p)
        from voice_control.network_preflight import inspect
        net = inspect()
        save(p / 'network.json', net)
        need(net['status'] == 'PASS' and net['interface'] == interface, 'Require actual SoftAP/profile/runtime powersave OFF')
        return interface
    def sample(self, p, name, manifest, build):
        hw = deploy.dep.Hardware()
        index = 0
        out = p / name; out.mkdir()
        def cli(args):
            nonlocal index
            with contextlib.redirect_stdout(io.StringIO()): text = hw.cli(args, out, index, 5)
            index += 1
            deploy.dep.stm_identity(text)
            return text
        layout = build['snapshot']; a = layout['addresses']
        request = decode(cli(['-r32', hex(a['g_b2_snapshot_request']), '4']), a['g_b2_snapshot_request'], 1)[0]
        request = ((request + 1) & 0xffffffff) or 1
        cli(['-w32', hex(a['g_b2_snapshot_request']), hex(request)])
        raw = decode(cli(['-r32', hex(a['g_b2_snapshot']), str(layout['words'] * 4)]), a['g_b2_snapshot'], layout['words'])
        snapshot = {n: x if t == 'uint32_t' or x < 0x80000000 else x - 0x100000000 for (t, n), x in zip(layout['fields'], raw)}
        need(snapshot['ack'] == request and snapshot['version'] == layout['version'], 'Fresh snapshot handshake mismatch; no retry')
        d = manifest['diagnostic_RAM']['powered']['RAM_observation']; address = int(d['address'], 16)
        words = decode(cli(['-r32', hex(address), str(d['bytes'])]), address, d['bytes'] // 4)
        diag = dict(zip(fields('vpd_stm32_t'), words))
        need(diag['magic'] == 0x56504431 and diag['words'] * 4 == d['bytes'], 'Wrong diagnostic RAM/image')
        result = dict(host_monotonic_s=self.now(),snapshot=snapshot,diagnostic=diag)
        save(out / 'sample.json', result)
        return result
    def start_capture(self, p, interface):
        user = pwd.getpwuid(os.getuid()).pw_name
        argv = ['/usr/bin/sudo', '-n', '--', '/bin/sh', '-c', 'printf "%s\\n" "$$"; exec "$@"', 'voice-path-capture',
                '/usr/bin/timeout', '--foreground', '--signal=INT', '--kill-after=3', str(CAPTURE_BUDGET), '/usr/bin/tcpdump',
                '-Z', user, '-p', '-n', '-i', interface, '--time-stamp-type=host', '--time-stamp-precision=micro',
                '-s', '0', '-U', '-c', '10000', '-w', str(p / 'traffic.pcap'), FILTER]
        save(p / 'capture_spec.json', dict(argv=argv,budget_s=CAPTURE_BUDGET,filter=FILTER))
        self.log = (p / 'tcpdump.stderr.log').open('xb')
        self.capture = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=self.log, start_new_session=False)
        os.set_blocking(self.capture.stdout.fileno(), False)
        data = b''; end = self.now() + 5
        while b'\n' not in data and self.now() < end:
            if select.select([self.capture.stdout], [], [], .1)[0]:
                part = os.read(self.capture.stdout.fileno(), 64)
                if not part: break
                data += part
        line = data.split(b'\n', 1)[0].strip()
        need(b'\n' in data and line.isdigit() and int(line) > 1, 'Capture PID handshake failed')
        end = self.now() + 5
        while not ((p / 'traffic.pcap').exists() and ('listening on ' + interface) in (p / 'tcpdump.stderr.log').read_text(errors='replace')):
            need(self.capture.poll() is None and self.now() < end, 'Capture not ready')
            self.sleep(.05)
        return self.capture, int(line)
    def observer_socket(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.connect(ENDPOINT); sock.setblocking(False)
        return sock
    def receive(self, sock, timeout):
        if select.select([sock], [], [], max(0, timeout))[0]: return sock.recv(2048)
        return None
    def interrupt(self, pid):
        return subprocess.run(['/usr/bin/sudo', '-n', '--', '/bin/kill', '-INT', str(pid)], capture_output=True, timeout=3)
    def close(self):
        if hasattr(self, 'log'): self.log.close()
        if hasattr(self, 'capture') and self.capture.stdout: self.capture.stdout.close()


def safe(sample, before=None):
    s = sample['snapshot']; d = sample['diagnostic']
    need(s['profile'] == 2 and s['initialized'] and not s['faults'] and not s['icr_fault'], 'Unexpected profile/init/fault')
    need(s['icr_state'] in NONMOVING_STATES, 'Central not IDLE/READY: icr_state='+str(s['icr_state']))
    outputs={n:s[n] for n in ['authorized','stby','ccr1','ccr2','pi_enabled_mask','drive_permit']}
    need(s['output_inhibited']==1 and not any(outputs.values()),'Not inhibited/output-off: '+str(dict(output_inhibited=s['output_inhibited'],**outputs)))
    need(s['command']==0,'Unexpected nonzero command in nonmoving snapshot')
    if before:
        b = before['snapshot']; old = before['diagnostic']
        need(0 < ((s['tick'] - b['tick']) & 0xffffffff) < 60000, 'Central reset/invalid tick interval')
        need((s['session_hi'], s['session_lo']) == (b['session_hi'], b['session_lo']), 'Central session changed')
        need(all(s[n] == b[n] for n in ['starts','icr_starts']), 'Unexpected START')
        need(all(s[n] == b[n] for n in ['uart_errors','parse_errors','overflows','comm_hard']), 'New central communication error')
        need(d['status_done'] > old['status_done'], 'No actual STATUS TX completion progress')


def observe(p, hw, manifest, build):
    need(not any((p / n).exists() for n in ['observe.once','ABORT.json','result.json']), 'Observation already attempted; no IO/retry')
    (p / 'observe.once').write_text(deploy.dep.UTC() + '\n')
    sock = capture = life = None; failure = None; records = []; pages = {}; recorder = None
    try:
        interface = hw.network(p)
        before = hw.sample(p, 'before', manifest, build); safe(before)
        life = RecorderLifecycle(clock=hw.now, budget_s=CAPTURE_BUDGET, emit=lambda e: append(p / 'recorder_events.jsonl', e))
        capture, pid = hw.start_capture(p, interface); life.bind_pid(pid, capture)
        sock = hw.observer_socket()
        start = hw.now(); sock.send(b'OBS1')  # Exactly one subscription, no retransmission.
        save(p / 'window.json', dict(start_monotonic_s=start,deadline_monotonic_s=start+30,seconds=30,control_requests=0))
        last_rx = start
        def receive(timeout):
            nonlocal last_rx
            need(capture.poll() is None, 'Recorder ended unexpectedly')
            raw = hw.receive(sock, timeout)
            if raw is None: return
            received = hw.now(); row = json.loads(raw)
            append(p / 'observer_rx.jsonl', dict(host_monotonic_s=received,payload_hex=raw.hex(),json=row))
            need(row.get('kind') == 'OBSERVATION_ONLY', 'Unexpected observer schema')
            if 'bank' in row:
                need(row['bank'] in ('B','D') and type(row.get('page')) is int and isinstance(row.get('words'),list), 'Invalid snapshot page')
                pages[(row['bank'], row['page'])] = row['words']; return
            need(row.get('state') in NONMOVING_STATES and row.get('fault') == 0 and row.get('cmd')==0, 'Not nonmoving IDLE/READY or fault/command in genuine STATUS')
            central_epoch = f"{before['snapshot']['session_hi']:08x}{before['snapshot']['session_lo']:08x}"
            need(row['epoch'].lower() == central_epoch, 'Observer epoch does not match actual central snapshot')
            need(((row['ms'] - row['rx_ms']) & 0xffffffff) < 120, 'Stale observer STATUS')
            if records:
                old = records[-1]['json']
                need(row['epoch'] == old['epoch'] and row['q'] > old['q'], 'Observer epoch/reset/replay')
                need(0 < ((row['beacon'] - old['beacon']) & 0xffffffff) < 60000, 'STATUS beacon not progressing')
            records.append(dict(host_monotonic_s=received,json=row)); last_rx = received
        def bank(name):
            count = (len(fields('vpd_bridge_t')) + 7) // 8
            for page in range(count):
                sock.send((name + str(page)).encode())
                end = hw.now() + .4
                while (name, page) not in pages:
                    need(hw.now() < end, 'Diagnostic page missing; no retry')
                    receive(min(.05, end - hw.now()))
            values = sum((pages[(name,i)] for i in range(count)), [])
            need(len(values) == len(fields('vpd_bridge_t')), 'Incomplete diagnostic RAM bank')
            result = dict(zip(fields('vpd_bridge_t'), values))
            need(result['magic'] == 0x56504431 and result['words'] == len(values), 'Wrong Bridge diagnostic image/layout')
            save(p / ('bridge_' + name + '.json'), result)
            return result
        while not records:
            need(hw.now() - start < 1, 'No genuine STATUS after single OBS1')
            receive(.05)
        baseline = bank('B')
        print('VERIFIED — nonmoving IDLE/READY, output-off. WAIT 30s: giữ Hand nhả/Neutral, VM RỜI; không bấm/nói/gõ lệnh.', flush=True)
        while hw.now() < start + 30:
            receive(min(.05, start + 30 - hw.now()))
            # Observation abort only; does not alter the existing PC148ms control guard.
            need(hw.now() - last_rx < 1, 'Observer silence >=1s; stop observation, no retry')
        final = bank('D')  # D0 freezes the observer only; control unchanged.
        after = hw.sample(p, 'after', manifest, build); safe(after, before)
        for name in ['parse_error','line_error','control_error','observer_error']:
            need(final[name] == baseline[name], 'Bridge counter increased: ' + name)
        need(final['status_rx'] > baseline['status_rx'], 'Bridge STATUS RX did not progress')
        need(final['control_send'] == baseline['control_send'], 'Unexpected control UDP reply during observation')
        window = [row for row in records if row['host_monotonic_s'] <= start+30]
        gaps = [(b['host_monotonic_s'] - a['host_monotonic_s']) * 1000 for a,b in zip(window,window[1:])]
        save(p / 'observation_summary.json', dict(seconds=30,host_received_STATUS=len(window),host_gap_max_ms=max(gaps,default=0),host_gap_mean_ms=sum(gaps)/len(gaps) if gaps else None,
             host_gaps_over_control148ms=sum(x>=148 for x in gaps),zero_START=True,control_requests=0,
             central_icr_state_before_after=[before['snapshot']['icr_state'],after['snapshot']['icr_state']],nonmoving_state_names={'0':'ICR_IDLE','1':'ICR_READY'},
             STM_STATUS_completions_delta=after['diagnostic']['status_done']-before['diagnostic']['status_done'],
             Bridge_STATUS_RX_delta=final['status_rx']-baseline['status_rx'],
             central_counter_deltas={n:after['snapshot'][n]-before['snapshot'][n] for n in ['starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows']},
             STM_maxima_before_after={n:[before['diagnostic'].get(n),after['diagnostic'].get(n)] for n in ['status_begin_gap_max','status_done_gap_max','tx_duration_max','main_gap_max','hal_error']},
             Bridge_maxima_before_after={n:[baseline[n],final[n]] for n in ['status_gap_max','loop_gap_max','uart_pending_max','event_depth_max','rf_call_max']},
             boundaries='Idle STM TX completion / Bridge UART parser / observer UDP host reception only',
             ACTIVE_only='NOT VERIFIED: session eligibility, KEEP publisher/proof, CONTINUING send, PC active clock, motor load',
             root_cause='Not established by an idle PASS'))
    except BaseException as exc:
        failure = type(exc).__name__ + ': ' + str(exc)
        deploy.dep.latch(p, 'observation', failure)
        raise
    finally:
        if sock is not None: sock.close()
        if capture is not None and life is not None:
            if capture.poll() is None: life.request_stop(reason='operator', send_interrupt=hw.interrupt)
            try: actual = capture.wait(timeout=5)
            except subprocess.TimeoutExpired: actual = capture.poll()
            text = (p / 'tcpdump.stderr.log').read_text(errors='replace')
            drops = re.search(r'(\d+) packets dropped by kernel', text)
            complete = False
            try:
                meta, packets = read_pcap(p / 'traffic.pcap'); complete = True
                save(p / 'packet_inventory.json', dict(meta=meta,sha256=sha(p/'traffic.pcap'),packets=packets))
                need(not any(x['src_port']==8765 or x['dst_port']==8765 for x in packets), 'Unexpected UDP control traffic in pcap')
            except Exception as exc:
                failure = failure or 'Packet evidence: ' + str(exc)
            recorder = life.finish(actual,closed=actual is not None,packet_file_complete=complete,kernel_drops=int(drops[1]) if drops else None,prior_failure=failure)
            save(p / 'recorder_end.json', recorder)
            if not recorder['classification']['capture_ok']:
                failure = failure or 'Recorder: ' + recorder['classification']['reason']
        elif hasattr(hw, 'capture'):
            # PID handshake failed: do not signal an unidentified root child.
            # Its independent75s timeout remains armed; no observation starts.
            save(p / 'unbound_recorder.json', dict(actual_exit=hw.capture.poll(),independent_timeout_s=CAPTURE_BUDGET))
        hw.close()
        if failure: deploy.dep.latch(p, 'observation', failure)
        save(p / 'result.json', dict(status='ABORT' if failure else 'IDLE_OBSERVATION_COMPLETE',reason=failure,VM='Operator attested disconnected; no connection requested',ACTIVE_functional_verdict='NOT TESTED'))
    need(failure is None, failure or '')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--session', type=Path)
    modes=ap.add_mutually_exclusive_group()
    modes.add_argument('--resume-stm32',action='store_true',help='Reuse verified Bridge recovery; only deploy STM32, then existing observation')
    modes.add_argument('--observe-only',action='store_true',help='Both deployments verified: NO deployment/reset/readback; only existing30s observation')
    a = ap.parse_args(); manifest, build = check()
    bridge=retained_bridge(manifest) if (a.resume_stm32 or a.observe_only) else None
    stm=retained_stm32(manifest) if a.observe_only else None
    if a.check:
        print('OFFLINE PASS — pinned firmware/rollback/API/layout'+('; BOTH retained identities, observation ONLY' if a.observe_only else '; retained Bridge recovery, STM32 only' if a.resume_stm32 else '')+'; then one30s observer, zero control requests. No device access.')
        return
    need(a.session is not None, 'Fresh session required')
    p = a.session.resolve(); p.mkdir(parents=True,exist_ok=False)
    save(p / 'pins.json',dict(manifest_sha256=deploy.M_SHA,launcher_sha256=sha(__file__),deployment_helper_sha256=sha(deploy.__file__),planned_STARTs=0,observation_seconds=30,resume_stm32=a.resume_stm32,observe_only=a.observe_only,retained_bridge=bridge,retained_stm32=stm))
    hw = Hardware(); code = 0
    try:
        print('[1/3] ACTION — VM RỜI suốt lượt; Hand released/Neutral; đóng Voice/serial/SWD owners. Không đổi dây/nguồn.',flush=True)
        hw.privileges()
        if a.observe_only:
            need(input('ACTION — VM RỜI suốt lượt, Hand nhả/Neutral; Enter cho phép chỉ quan sát: ')== '', 'Physical VM-OFF attestation missing')
            print('VERIFIED — hai firmware giữ nguyên; không nạp/reset/đọc lại flash.',flush=True)
        elif a.resume_stm32:
            print('VERIFIED — retained Bridge full identity. Không mở serial/đọc flash/nạp Bridge.',flush=True)
            hw.stm32_only(p/'deployment',manifest,bridge)
        else:hw.deployment(p / 'deployment')
        print('[2/3] VERIFIED — firmware identities PASS. Tự nối SoftAP; không thao tác Hand.',flush=True)
        obs = p / 'observation'; obs.mkdir()
        # No extra flash readback; verify newly produced deployment receipts/files.
        if not a.observe_only:
            result = deploy.dep.load(p / 'deployment/result.json')
            expected='RETAINED_BRIDGE_PLUS_STM32_IDENTITY_PASS' if a.resume_stm32 else 'TWO_APPLICATION_IDENTITIES_PASS'
            need(result['status'] == expected and not result['rollback'], 'Wrong deployment ending')
        roles=[] if a.observe_only else ['stm32'] if a.resume_stm32 else list(manifest['images'])
        for role in roles:
            images=manifest['images'][role]
            receipt = deploy.dep.load(p / ('deployment/' + role + '/result.json'))
            need(receipt['status'] == 'PASS', 'Deployment role not PASS')
            for image in images:
                dest = Path(receipt['readbacks'][image['offset']]['path'])
                need(dest.resolve().is_relative_to((p/'deployment'/role).resolve()) and sha(dest)==image['sha256'], 'Deployment readback provenance mismatch')
        if a.resume_stm32:retained_bridge(manifest)  # Files only, no repeated Bridge readback.
        observe(obs,hw,manifest,build)
        print('[3/3] COMPLETE — một observation idle30s, zero START. Giữ VM RỜI; active-feedback defect chưa kết luận.',flush=True)
    except BaseException as exc:
        code = 130 if isinstance(exc,KeyboardInterrupt) else 1
        deploy.dep.latch(p,'launcher',type(exc).__name__+': '+str(exc));traceback.print_exc()
        print('ABORT — giữ VM RỜI, không chạy lại hoặc đổi session để retry.',flush=True)
    finally:
        save(p/'exit.json',dict(actual_exit=code,utc=deploy.dep.UTC()))
        inventory={str(f.relative_to(p)):sha(f) for f in p.rglob('*') if f.is_file() and f.name!='inventory.json'}
        save(p/'inventory.json',inventory)
    print('Evidence:',p,flush=True)
    raise SystemExit(code)


if __name__ == '__main__':
    sys.path.insert(0,str(R/'tools/voice'))
    main()
