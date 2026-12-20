"""Actual PCM/VAD/ASR worker + owner, simulated capture clock/transport/operator.
Never starts capture_worker/arecord, opens UDP or accesses firmware/hardware.
"""
from pathlib import Path
import json,sys,time
from queue import Empty
R=Path(__file__).resolve().parents[5];E=Path(__file__).parent
sys.path[:0]=[str(R/'tools/voice'),str(R/'tools/voice/tests')]
from voice_control.interactive_audio import Workers
from voice_control.interactive import Interactive
from test_interactive import Client
from test_vad_indoor import replay
CLI='/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/build/bin/whisper-cli'
MODEL='/home/kietnt/Projects/voice-whisper-deps/whisper.cpp/models/ggml-tiny.en.bin'
def main():
 _,clips,_=replay();assert len(clips)==8
 w=Workers(CLI,MODEL) # Corrected4-thread default, original2s timeout.
 asr=w.processes[1];w.processes=[asr] # Capture process NEVER starts.
 asr.start();reports=[];calls=[];app=None;results=[];code=1;error=None
 try:
  deadline=time.monotonic()+3
  while not w.signals.asr_deadline.value:
   assert time.monotonic()<deadline;time.sleep(.005)
  w.signals.calibrated.set();w.signals.capture_tick.value=time.monotonic()
  app=Interactive(w,lambda:Client(time.monotonic,calls),reports.append)
  def poll():
   w.signals.capture_tick.value=time.monotonic() # Synthetic healthy capture; no mic.
   app.poll();assert not app.failed,w.diagnostics()
  def wait_until(end):
   while time.monotonic()<end:poll();time.sleep(.005)
  for seq,i in enumerate([0,4,1,2,6,3,7],1):
   c=clips[i];duration=len(c['pcm'])/32000;start=time.monotonic()
   wait_until(start+duration+.30) # Realistic bounded backlog, timestamps never renewed.
   clip={**c,'sequence':seq,'started':start,'ended':start+duration};w.clips.put_nowait(clip)
   end=time.monotonic()+2.5
   while True:
    poll()
    try:value=w.results.get_nowait();break
    except Empty:assert time.monotonic()<end;time.sleep(.005)
   arrival=time.monotonic();poll();before=len(calls);app.recognition(value)
   row=dict(clip=i,text=value['text'],asr_s=value['asr_s'],queue_delay_s=value['asr_started']-value['ended'],owner_delay_s=arrival-value['asr_completed'],audio_age_s=arrival-value['ended'],complete=value['complete'],end_reason=value['end_reason'],injected_capture_backlog_s=.30)
   if i in [0,1,2,3]:
    expected=['FORWARD','BACKWARD','TURN_LEFT','TURN_RIGHT'][i]
    assert app.session.pending is not None and app.session.pending.intent.name==expected
    assert len(calls)==before # Speech alone never ARM/START.
    app.key(f'/confirm {app.session.pending_id}',time.monotonic()) # Simulated MANUAL key.
    assert app.client is not None and app.client.active
    row.update(intent=expected,explicit_confirmation=True)
    if i==1:
     w.signals.stop();poll() # Keyboard STOP only to finish Backward mock.
   else:
    assert app.client is None and app.session.pending is None
    assert reports[-1]['event']!='FAIL_CLOSED'
    assert any(r.get('event')=='STOP' and r.get('confirmed') for r in reports)
    row.update(intent='STOP',priority_mailbox_confirmed=True)
   results.append(row);(E/'pipeline_progress.json').write_text(json.dumps(results,indent=2)+'\n')
  assert w.signals.asr_timeout_serial.value==0
  assert sum(k=='START' for k,t in calls)==4
  code=0
 except BaseException as exc:error=type(exc).__name__+': '+str(exc)
 finally:
  if app:app.close()
  d=w.close()
  record=dict(scope='Offline real retained PCM/VAD/ASR/owner; fake capture heartbeat, fake transport and manual confirmations',capture_worker_started=False,UDP_or_hardware=False,actual_exit=code,error=error,rows=results,calls=calls,reports=reports,worker_diagnostics=d)
  (E/'offline_pipeline.json').write_text(json.dumps(record,indent=2)+'\n')
 print('Pipeline',code,error,flush=True);return code
if __name__=='__main__':raise SystemExit(main())
