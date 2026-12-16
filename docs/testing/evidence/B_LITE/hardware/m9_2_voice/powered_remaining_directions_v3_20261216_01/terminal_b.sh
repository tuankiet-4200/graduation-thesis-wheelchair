#!/usr/bin/env bash
set -e
cd /home/kietnt/Projects/graduation-thesis-wheelchair
/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -u - <<'PYB'
from pathlib import Path
import json,os,sys,time
import serial
p=Path('docs/testing/evidence/B_LITE/hardware/m9_2_voice/powered_remaining_directions_v3_20261216_01');sys.path.insert(0,str(p))
from session_support import ConsoleGuard,StopSession,latch,preack_summary,save,utc
assert (p/'home_ready.json').is_file() and (p/'usb_preflight.json').is_file(),'Run C0 USB/source preflight first'
assert not (p/'ABORT.json').exists(),'Preflight/session aborted; no open/retry'
with (p/'console_once.json').open('x') as f:json.dump({'host_utc':utc()},f)
s=serial.Serial(port=None,baudrate=115200,timeout=0,exclusive=True)
s.dtr=False;s.rts=False;s.port='/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0'
g=ConsoleGuard();sent=None;heartbeat=0
try:
    s.open();opened=time.monotonic()
    with (p/'console.log').open('xb') as raw, (p/'console_rx.jsonl').open('x') as times:
        print('VM OFF. One console open; readiness5s; one VOICE request. Keep B open.',flush=True)
        while True:
            if (p/'ABORT.json').exists():raise StopSession('Another terminal latched ABORT')
            data=s.read(4096);now=time.monotonic()
            if data:
                offset=raw.tell();raw.write(data);raw.flush()
                times.write(json.dumps({'host_utc':utc(),'offset':offset,'bytes':len(data),'after_ACK':g.ack is not None})+'\n');times.flush()
                print(data.decode(errors='replace'),end='',flush=True)
                ack=g.feed(data)
                if ack:
                    with (p/'mode_results.jsonl').open('x') as f:f.write(json.dumps(ack)+'\n')
                    before=(p/'console.log').read_bytes()[:g.ack_end]
                    (p/'startup_through_ack.bin').write_bytes(before)
                    save(p/'startup_pre_ack_summary.json',preack_summary(before))
                    save(p/'ack_boundary.json',{'raw_byte_offset_after_ACK':g.ack_end,'host_utc':utc()})
                    print('\nFRESH ACTUAL VOICE ACK PASS. Startup anomalies saved separately. Keep B open.',flush=True)
            if sent is None and now-opened>=5:
                g.command_sent();wire=b'\nmode voice\n';sent=now;n=s.write(wire);s.flush()
                save(p/'local_tx.json',{'host_utc':utc(),'bytes':n,'hex':wire.hex(),'command':'mode voice'})
                if n!=len(wire):raise StopSession('Partial mode command; no retry')
            if sent is not None and g.ack is None and now-sent>5:raise StopSession('No actual VOICE ACK within5s; no retry')
            if now-heartbeat>=.25:
                save(p/'console_live.json',{'host_utc':utc(),'ACK':g.ack is not None});heartbeat=now
            time.sleep(.02)
except KeyboardInterrupt:
    if not (p/'operator_finished.json').exists():latch(p,'B','Console interrupted before completed procedure')
except BaseException as exc:
    latch(p,'B',str(exc));save(p/'console_error.json',{'host_utc':utc(),'error':str(exc)});raise
finally:
    s.close()
    if not (p/'startup_through_ack.bin').exists() and (p/'console.log').exists():
        before=(p/'console.log').read_bytes()[:g.ack_end];(p/'startup_through_ack.bin').write_bytes(before)
        save(p/'startup_pre_ack_summary.json',preack_summary(before))
    save(p/'console_ended.json',{'host_utc':utc(),'ACK':g.ack is not None})
PYB
