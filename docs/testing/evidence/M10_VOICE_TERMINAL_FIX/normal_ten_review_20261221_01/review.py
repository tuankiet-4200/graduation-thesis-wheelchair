"""Read-only retained normal-session correlation. No devices/UDP/microphone."""
from pathlib import Path
import collections,json,hashlib,statistics
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

def events(name):return [json.loads(s) for s in (R/'docs/testing/evidence/B_LITE/hardware/m10_rf5'/name/'voice_events.jsonl').read_text().splitlines()]

def no_START_mode_rejection(end):
    # Proposal classifier characterization ONLY, not imported by Voice runtime.
    r=end.get('last_response') or {};tr=end.get('request_trace') or []
    return (end.get('state')=='REJECTED' and len(tr)==1 and tr[0].get('type')=='ARM' and tr[0].get('request')==1 and
        r.get('request')==1 and r.get('status')=='REJECT' and r.get('authority')=='REJECTED' and r.get('reason')=='WRONG_MODE' and
        r.get('mode')=='HAND' and r.get('state')=='IDLE' and r.get('active')==0 and r.get('token')=='')

def correlate(name):
    p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5'/name;es=events(name);out=[];intent=None
    for i,e in enumerate(es):
        if e['event']=='PENDING_CONFIRMATION':intent=e['command']['intent']
        if e['event']!='CONFIRM_RESULT':continue
        end=next(v for v in es[i+1:] if v['event']=='TRANSPORT_END');tr=end.get('request_trace',[])
        arm=[v for v in tr if v['type']=='ARM'];starts=[v for v in tr if v['type']=='START'];stops=[v for v in tr if v['type']=='STOP'];keeps=[v for v in tr if v['type']=='KEEP']
        r=e.get('response') or {};terminal=end.get('last_response') or {}
        v=dict(confirmation=len(out)+1,intent=intent,response=r,outcome=end['state'],terminal=terminal,ARM_count=len(arm),START_count=len(starts),KEEP_count=len(keeps),STOP_count=len(stops),feedback=end.get('feedback_diagnostics'),feedback_clock=end.get('feedback_clock'))
        if starts:
            assert len(starts)==len(arm)==1 and arm[0]['request']==1 and starts[0]['request']==2
            assert r['authority']=='ACCEPTED' and r['mode']=='VOICE' and r['state']=='ACTIVE'
            assert not arm[0]['sent_token'] and starts[0]['sent_token']==r['token'] and r['active']==2
            assert terminal['session']==r['session'];v['START_RTT_ms']=starts[0]['rtt_ms']
            v['START_send_monotonic_s']=starts[0]['send_monotonic_s']
            v['terminal_report_delta_ms']=(terminal['report']-r['report'])&0xffffffff
            v['terminal_report_note']='RESULT/STATUS report interval; not exact motor START/STOP duration'
            first=[v['receive_monotonic_s'] for v in tr if v.get('receive_monotonic_s') is not None and v['type'] in ('START','KEEP')]
            gaps=[(y-x)*1000 for x,y in zip(first,first[1:])]
            v['traced_first_reply_max_gap_ms']=max(gaps,default=None)
            v['gap_limit']='Not complete CENTRAL_STATUS cadence: repeated START-id feedback is not appended to first-reply trace; no pcap'
            if stops:
                assert len(stops)==1
                stop=stops[0];v['STOP_RTT_ms']=stop['rtt_ms'];v['START_to_STOP_send_ms']=(stop['send_monotonic_s']-starts[0]['send_monotonic_s'])*1000
                speech=[a for a in es if a['event']=='TRANSCRIPT' and a['text'].strip().lower().rstrip('.!')=='stop' and a['audio_ended_monotonic_s']>starts[0]['send_monotonic_s'] and a.get('audio_metadata',{}).get('asr_completed',float('inf'))<=stop['send_monotonic_s'] and abs(a['at_monotonic_s']-end['at_monotonic_s'])<.1]
                v['speech_STOP_association']=[dict(text=a['text'],audio_started=a['audio_started_monotonic_s'],audio_ended=a['audio_ended_monotonic_s'],ASR_completed=a['audio_metadata']['asr_completed'],complete=a['audio_metadata']['complete'],end_reason=a['audio_metadata']['end_reason'],full_clip_after_START_send=a['audio_started_monotonic_s']>starts[0]['send_monotonic_s']) for a in speech]
                assert terminal['authority']=='STOPPED' and terminal['state']=='IDLE' and terminal['active']==0 and terminal['token']==''
            elif end['state']!='UNCERTAIN':assert terminal['authority'] in ('COMPLETED','LIMIT') and terminal['state']=='IDLE' and not terminal['active'] and not terminal['token']
        else:v['confirmed_no_START_HAND_rejection']=no_START_mode_rejection(end)
        out.append(v)
    diag=next(v['diagnostics'] for v in reversed(es) if v['event']=='WORKER_DIAGNOSTICS')
    return dict(session=name,files={str(f.relative_to(p)):dict(bytes=f.stat().st_size,sha256=sha(f)) for f in p.iterdir() if f.is_file()},exit=json.loads((p/'exit.json').read_text()),events=dict(collections.Counter(v['event'] for v in es)),movement_and_rejection=out,worker={k:diag.get(k) for k in ('first_exception','unhandled_timeout','asr_timeout_serial','asr_resume_serial','processes')},full_mode_transition_instrumentation=False,physical_observations='Operator confirms directions/STOP and stationary HAND<->VOICE/HAND motion; no raw central MODE_RESULT/encoders/targets/ground angle in this normal session')

def main():
    good=correlate('voice_normal_W4g3kf');bad=correlate('voice_normal_OaBNA3');moves=good['movement_and_rejection']
    assert len(moves)==11 and sum(v['START_count'] for v in moves)==10 and moves[-1]['confirmed_no_START_HAND_rejection']
    assert collections.Counter(v['outcome'] for v in moves[:10])=={'STOPPED':6,'COMPLETED':3,'LIMIT':1}
    assert not good['events'].get('UNCERTAIN',0) and bad['events']['UNCERTAIN']==1
    assert sum(bool(v.get('speech_STOP_association')) for v in moves)==6
    assert sum(any(a['full_clip_after_START_send'] for a in v.get('speech_STOP_association',[])) for v in moves)==5
    for v in moves[:10]:
        d=v['feedback'];assert all(d[k]==0 for k in ('wrong_session_or_source','unknown_request','context_mismatch','age_expired','nonadvancing_report','elapsed_regressed'))
    result=dict(classification='10 MOVEMENTS FUNCTIONAL PASS; FINAL INTENTIONAL NO-START MODE REJECTION; INTERMITTENT RELIABILITY OPEN',successful=good,previous_failure=bad,successful_feedback_accepted=sum(v['feedback']['accepted'] for v in moves[:10]),caveats=['Normal logs have no pcap/SWD or keyboard-origin log: speech association strong, cannot exclude simultaneous keyboard STOP','One capped STOP clip straddles START send; five full clips wholly after START send','Final rejection modeHAND/epoch0/report0 is Bridge-local; not a fresh central stationary ACK','Final shutdown STOP actually reports HAND/IDLE with nonzero epoch; operator return-to-VOICE timing not independently instrumented','Pronunciation as cause of missed speech is operator attribution, not proven audio analysis','No automatic recovery prototype is implemented in runtime'])
    (O/'correlation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['classification']);print('feedback accepted',result['successful_feedback_accepted']);print('outcomes',dict(collections.Counter(v['outcome'] for v in moves[:10])))
if __name__=='__main__':main()
