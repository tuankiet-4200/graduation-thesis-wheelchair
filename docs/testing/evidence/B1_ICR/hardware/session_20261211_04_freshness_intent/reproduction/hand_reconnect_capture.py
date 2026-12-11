from pathlib import Path
import json,datetime,subprocess,sys,time
E=Path(__file__).resolve().parent.parent
port=Path(json.loads((E/'board_identities.json').read_text())['esp32']['hand']['port']);events=[]
def event(kind):
 events.append({'kind':kind,'host_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'host_monotonic':time.monotonic()});(E/'hand_disconnect_reconnect_events.json').write_text(json.dumps(events,indent=2)+'\n');print(kind,flush=True)
end=time.monotonic()+240
event('armed_waiting_for_Hand_USB_disappearance')
while port.exists() and time.monotonic()<end:time.sleep(.05)
if port.exists():raise SystemExit('No disconnect observed in240s')
event('Hand_USB_disappeared')
while not port.exists() and time.monotonic()<end:time.sleep(.05)
if not port.exists():raise SystemExit('No reconnect observed in240s')
event('Hand_USB_reappeared');time.sleep(.1)
subprocess.run([sys.executable,E/'reproduction/serial_capture.py','hand','hand_reconnect'],check=True)
