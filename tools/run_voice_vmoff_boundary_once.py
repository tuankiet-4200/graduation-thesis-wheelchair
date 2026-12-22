"""One operator-only <=20s VM-OFF measurement. No START/KEEP/MODE/CLOSE/mic/serial.

Reuse deployed VPD OBS1, frozen RAM request/ACK, native UDP codec/RPC and M10.1
recorder. Exactly one ARM attempt then one STOP; never retry/reset/re-arm.
"""
import argparse
import json
import math
import os
from pathlib import Path
import re
import signal
import socket
import sys
import time
import traceback
import hand_final_acceptance as accepted
import deploy_m10_hand_final as final
import run_voice_path_diag_once as legacy
import run_voice_feedback_once as capture_tools
from voice_campaign.recorder import RecorderLifecycle

R=final.R;d=final.d
sys.path.insert(0,str(R/'tools/voice'))
from voice_control.udp_transport import UDPClient
from voice_control.pc_protocol import decode_response
from voice_control.network_preflight import inspect

PREP=R/'docs/testing/evidence/M10_HAND_FINAL/voice_vmoff_boundary_preparation_20261222_01'
LAYOUT=PREP/'layout.json'
LAYOUT_SHA='f25121de3e32d3bfb2839819b724a529fb9a4bfccd00949e2de283f986a671ee'
SESSION=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_vmoff_boundary_20261222_01'
FILTER='udp and host 192.168.4.1 and (port 8765 or port 8766)'
WINDOW=20
CAPTURE_SECONDS=17  # Existing timeout INT/+3 KILL: independent upper bound20s.


class ObservationExpired(BaseException):
    """Never swallowed by an RPC's normal timeout/error handling."""


def checks():
    accepted.validate()
    d.need(d.sha(LAYOUT)==LAYOUT_SHA,'Reviewed diagnostic layout changed')
    info=d.load(LAYOUT);m,_=final.checks()
    for item in (info['ELF'],info['MAP']):
        q=R/item['path'];d.need(q.stat().st_size==item['bytes'] and d.sha(q)==item['sha256'],'Current STM32 ELF/map changed')
    d.need(info['manifest_SHA256']==final.MANIFEST_SHA and
           d.sha(R/'firmware/common/icr/voice_path_diag.h')==info['VPD_header_SHA256'],'Diagnostic configuration mismatch')
    build=d.load(R/m['builds']['powered']['verification_path'])
    d.need(build['voice_path_diag'] is True and info['STM_RAM_bytes']==4*len(info['STM_fields'])==112,'Wrong VPD image/layout')
    shim={'diagnostic_RAM':{'powered':{'RAM_observation':{'address':hex(info['STM_RAM_address']),'bytes':info['STM_RAM_bytes']}}}}
    return info,build,shim


def safety(sample,before=None):
    legacy.safe(sample)  # Per-snapshot actual IDLE/READY +off/fault/command guards.
    s=sample['snapshot'];v=sample['diagnostic']
    d.need(v['mode']==4 and not v['fault'],'Actual central VOICE required; no MODE command permitted')
    d.need(s['feedback_valid']==1 and s['stationary_ms']>=200 and
           s['speed_right_millirpm']==s['speed_left_millirpm']==0,'Stationary encoder proof missing')
    if before:
        b=before['snapshot']
        d.need(0<((s['tick']-b['tick'])&0xffffffff)<60000,'Central clock reset/regressed')
        d.need(all(s[k]==b[k] for k in ('starts','icr_starts')),'Unexpected START; no further stimulus')
        d.need(all(s[k]==b[k] for k in ('uart_errors','parse_errors','overflows','comm_hard')),
               'New central communication error')
        d.need(((v['status_done']-before['diagnostic']['status_done'])&0xffffffff)>0,
               'No actual STM32 STATUS TX completion progress')
        # STOP may legitimately retire epoch. Observe it; never fabricate/reuse authority.


class Hardware(legacy.Hardware):
    mock_only=False
    def __init__(self):
        self.recorder=capture_tools.Hardware();self.recorder.capture_budget_s=CAPTURE_SECONDS
    def network(self,p):
        devices=self.command(['nmcli','-t','-f','DEVICE,TYPE','device','status'],p)
        interfaces=[v.split(':')[0] for v in devices.splitlines() if v.endswith(':wifi')]
        d.need(len(interfaces)==1 and re.fullmatch(r'[A-Za-z0-9_.:-]+',interfaces[0]),'Need one clear Wi-Fi interface')
        interface=interfaces[0]
        self.command(['nmcli','connection','modify','id','wheelchair-b-lite','802-11-wireless.powersave','2'],p)
        current=self.command(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show',interface],p)
        if current!='wheelchair-b-lite':
            self.command(['nmcli','--wait','30','connection','up','id','wheelchair-b-lite','ifname',interface],p,35)
        self.command(['/usr/bin/sudo','-n','--','iw','dev',interface,'set','power_save','off'],p)
        result=inspect();d.save(p/'network.json',result)
        d.need(result['status']=='PASS' and result['interface']==interface,'SoftAP/route/profile/runtime powersave check failed')
        return interface
    def start_capture(self,p,interface):
        # Configuration of the existing recorder only; no change to its parser/transport.
        capture_tools.pcap.FILTER=FILTER
        return self.recorder.start_capture(p,interface)
    def capture_ready(self,p,interface):return self.recorder.capture_ready(p,interface)
    def interrupt(self,pid):return self.recorder.interrupt_capture(pid)
    def close(self):self.recorder.close_handles()
    def preflight(self,p):d.save(p/'usb_STLink.json',final.Hardware().preflight('stm32'))
    def client(self):return UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE')
    def anchor(self):return self.recorder.anchor()


class Observations:
    def __init__(self,p,hw,sock,info):
        self.p=p;self.hw=hw;self.sock=sock;self.info=info;self.rows=[];self.pages={};self.freeze_sent=False
    def receive(self,wait=.04):
        raw=self.hw.receive(self.sock,wait)
        if raw is None:return
        d.append(self.p/'observer_raw.jsonl',dict(utc=d.UTC(),monotonic_s=self.hw.now(),hex=raw.hex()))
        row=json.loads(raw)
        d.need(row.get('kind')=='OBSERVATION_ONLY','Unexpected observer schema')
        if 'bank' in row:
            d.need(row['bank'] in ('B','D') and type(row.get('page')) is int and
                   isinstance(row.get('words'),list) and all(type(v) is int and 0<=v<=0xffffffff for v in row['words']),'Malformed diagnostic page')
            self.pages[(row['bank'],row['page'])]=row['words'];return
        d.need(all(type(row.get(k)) is int for k in ('q','ms','rx_ms','beacon','status','state','cmd','fault','mode')) and
               re.fullmatch('[0-9a-fA-F]{16}',row.get('epoch','')),'Malformed observer STATUS')
        self.rows.append(dict(host_monotonic_s=self.hw.now(),**row))
        d.need(row['state'] in (0,1) and row['cmd']==row['fault']==0 and row['mode']==4,
               'Unexpected nonmoving/mode/fault observation; no START allowed')
    def bank(self,name):
        count=math.ceil(len(self.info['Bridge_fields'])/8)
        for page in range(count):
            if name=='D' and page==0:self.freeze_sent=True
            self.sock.send(f'{name}{page}'.encode()) # One send/page, no retransmission.
            end=self.hw.now()+.4
            while (name,page) not in self.pages:
                d.need(self.hw.now()<end,'Diagnostic page unavailable; no retry/reset')
                self.receive(min(.04,max(0,end-self.hw.now())))
        words=sum((self.pages[(name,page)] for page in range(count)),[])
        d.need(len(words)==len(self.info['Bridge_fields']),'Incomplete Bridge diagnostic bank')
        result=dict(zip(self.info['Bridge_fields'],words))
        d.need(result['magic']==0x56504431 and result['words']==len(words),'Wrong Bridge diagnostic layout')
        d.save(self.p/('bridge_'+name+'.json'),result);return result
    def freeze_once(self):
        if not self.freeze_sent:
            self.freeze_sent=True;self.sock.send(b'D0') # Observer only, not control/reset.


def control_once(p,client,state,anchor):
    """Existing codec/RPC150ms; only ARM and STOP. No automatic extra STOP/CLOSE.

    Use low-level RPC so malformed ARM/STOP replies cannot invoke the normal
    movement client's additional best-effort STOP. No motion is ever requested.
    """
    state.update(anchor=anchor,request_trace=client.request_trace,ARM=None,STOP=None,errors=[])
    def save():d.save(p/'control.json',state)
    try:
        state['ARM_attempted']=True;save()
        reply=client._exchange(client._message('ARM'));state['ARM']=reply;save()
        d.need(reply['status']=='ACK' and reply['authority']=='AUTHORIZED' and reply['mode']=='VOICE' and
               reply['state']=='IDLE' and reply['active']==0 and reply['token'] and reply['epoch']!='0'*16,
               'ARM not actually authorized in stationary VOICE')
    except Exception as exc:state['errors'].append('ARM: '+type(exc).__name__+': '+str(exc))
    finally:
        # Mandatory single restrictive STOP even if ARM timed out; no replay of ARM.
        state['STOP_attempted']=True;save()
        try:
            reply=client._exchange(client._message('STOP'));state['STOP']=reply;save()
            d.need(reply['status']=='ACK' and reply['authority']=='STOPPED' and reply['mode']=='VOICE' and
                   reply['state']=='IDLE' and reply['active']==0 and reply['token']=='','STOP not confirmed')
        except Exception as exc:state['errors'].append('STOP: '+type(exc).__name__+': '+str(exc))
        finally:
            if client.socket is not None:client.socket.close() # Local close; NO protocol CLOSE.
            save()


def summarize(p,before,after,bridge_before,bridge_after,control,packets,anchors):
    observer=[q for q in packets if q['direction']=='DEVICE_TO_PC' and q['src_port']==8766 and
              isinstance(q.get('json'),dict) and 'q' in q['json']]
    outgoing=[q for q in packets if q['direction']=='PC_TO_DEVICE' and q['dst_port']==8765]
    types=[(q.get('json') or {}).get('type') for q in outgoing]
    d.need(types in ([],['ARM','STOP']),'Unexpected control packet scope in pcap: '+str(types))
    evidence=[];delivery=[]
    offsets=[(a['utc_ns']-(a['monotonic_before_ns']+a['monotonic_after_ns'])/2) for a in anchors]
    stable_clock=len(offsets)>=2 and max(offsets)-min(offsets)<1000000
    for a,b in zip(observer,observer[1:]):
        x,y=a['json'],b['json'];host=(b['timestamp_ns']-a['timestamp_ns'])/1e6
        bridge=(y['ms']-x['ms'])&0xffffffff;rx=(y['rx_ms']-x['rx_ms'])&0xffffffff
        item=dict(host_gap_ms=host,Bridge_gap_ms=bridge,Bridge_UART_gap_ms=rx,
                  q_advance=(y['q']-x['q'])&0xffffffff,beacon_before=x['beacon'],beacon_after=y['beacon'])
        delivery.append(item)
        if stable_clock and host>=148 and item['q_advance']==1 and bridge<=80 and rx<=80:
            evidence.append('Delay observed between Bridge sideband snapshot and host packet ingress; UART RX interval in this pair <=80ms')
    rpcs=[]
    for request in outgoing:
        sent=request['json'];matches=[q for q in packets if q['src_port']==8765 and q['direction']=='DEVICE_TO_PC' and
            q['dst']==request['src'] and q['dst_port']==request['src_port'] and isinstance(q.get('json'),dict) and
            (q['json'].get('session'),q['json'].get('request'),q['json'].get('source'))==(sent['session'],sent['request'],'VOICE')]
        valid=[]
        for q in matches:
            try:decode_response(bytes.fromhex(q['payload_hex']),'B_LITE_DEVICE')
            except Exception:continue
            valid.append(q)
        reply=valid[0] if valid else None
        rpcs.append(dict(type=sent['type'],request=sent['request'],kernel_send_ns=request['timestamp_ns'],
                         kernel_reply_ns=None if reply is None else reply['timestamp_ns'],
                         kernel_RTT_ms=None if reply is None else (reply['timestamp_ns']-request['timestamp_ns'])/1e6,
                         matching_packets=len(matches),valid_matching_packets=len(valid)))
    for item in rpcs:
        if stable_clock and item['type']=='ARM' and item['kernel_RTT_ms'] is not None and item['kernel_RTT_ms']>=150:
            evidence.append('ARM return path exceeds150ms at host capture; producer/Bridge/network split needs diagnostic counters')
        trace=next((v for v in control.get('request_trace',[]) if v['type']==item['type']),None)
        anchor=control.get('anchor')
        if stable_clock and anchor and trace and trace.get('receive_monotonic_s') is None and item['kernel_reply_ns'] is not None:
            deadline_low=(trace['send_monotonic_s']+.15)*1e9+anchor['utc_ns']-anchor['monotonic_after_ns']
            if item['kernel_reply_ns']+1000000<deadline_low:
                evidence.append('Matching reply reached host capture before RPC deadline but not client; host ingress/socket/acceptance boundary, not proven application bug')
        if item['type']=='ARM' and item['kernel_reply_ns'] is None:
            evidence.append('Matching ARM response captured but failed existing response schema' if item['matching_packets'] else
                            'No matching ARM response at captured host ingress; exact upstream hop not localized by this absence alone')
    result=dict(scope='VM-OFF generic STATUS and one ARM->STOP; ACTIVE publisher/KEEP/motor effects NOT TESTED',
        counter_windows_unsynchronized=True,control=control,control_packet_types=types,pcap_transactions=rpcs,
        observer_packets=len(observer),observer_epoch_segments=list(dict.fromkeys(q['json']['epoch'] for q in observer)),
        observer_delivery_pairs=delivery,max_host_observer_gap_ms=max((v['host_gap_ms'] for v in delivery),default=None),
        observation_boundary_evidence=list(dict.fromkeys(evidence)),
        boundary='; '.join(dict.fromkeys(evidence)) if evidence else 'NOT LOCALIZED in this single measurement; stop, no expanded campaign',
        host_clock_anchors=anchors,host_wall_monotonic_offset_stable_within1ms=stable_clock)
    if before and after:
        result['central_deltas']={k:after['snapshot'][k]-before['snapshot'][k] for k in ('starts','icr_starts','icr_stops','comm_soft','comm_resyncs','comm_hard','uart_errors','parse_errors','overflows')}
        result['STM_VPD_deltas']={k:after['diagnostic'][k]-before['diagnostic'][k] for k in ('status_attempt','status_started','status_done','result_started','result_done','hal_error')}
        result['STM_STATUS_TX_progress_observed']=result['STM_VPD_deltas']['status_done']>0
        result['central_epochs']=[f"{v['snapshot']['session_hi']:08x}{v['snapshot']['session_lo']:08x}" for v in (before,after)]
        result['STM_maxima_before_after']={k:[before['diagnostic'][k],after['diagnostic'][k]] for k in
            ('main_gap_max','status_begin_gap_max','status_done_gap_max','tx_duration_max','busy_age')}
        if result['STM_VPD_deltas']['hal_error']>0:
            evidence.insert(0,'STM32 UART TX HAL error observed in measurement interval; per-transaction attribution needs review')
    if bridge_before and bridge_after:
        result['Bridge_deltas']={k:bridge_after[k]-bridge_before[k] for k in ('status_rx','result_rx','eligible','feedback_selected','control_send','control_ok','control_error','parse_error','line_error','reset_count','observer_error')}
        result['Bridge_UART_STATUS_progress_observed']=result['Bridge_deltas']['status_rx']>0
        if result['Bridge_deltas']['parse_error']>0 or result['Bridge_deltas']['line_error']>0:
            evidence.insert(0,'Bridge UART line/parser error observed in interval; electrical vs framing cause not established')
        if result['Bridge_deltas']['control_error']>0:
            evidence.append('Bridge control UDP send error observed in interval')
        result['Bridge_maxima_before_after']={k:[bridge_before[k],bridge_after[k]] for k in
            ('loop_gap_max','status_gap_max','uart_pending_max','event_depth_max','rf_call_max')}
        result['Bridge_last_cause_before_after']={k:[bridge_before[k],bridge_after[k]] for k in
            ('cause','cause_at','cause_detail','reset_at','reset_phase','reset_bound')}
    result['observation_boundary_evidence']=list(dict.fromkeys(evidence))
    result['boundary']='; '.join(dict.fromkeys(evidence)) if evidence else 'NOT LOCALIZED in this single measurement; stop, no expanded campaign'
    d.save(p/'summary.json',result);return result


def run(p,hw,info,build,shim):
    (p/'network').mkdir();interface=None;capture=None;life=None;obs=None;client=None
    before=after=bb=bd=None;packets=[];anchors=[];state={};failure=None;recorder=None;start=None;ended=None
    # Setup is outside the <=20s live observation. No board access yet.
    hw.privileges();interface=hw.network(p);hw.preflight(p)
    d.need(input('VM RỜI/cutoff OFF, Hand thả/Neutral, app/debugger đã đóng. Enter cho phép đúng1 ARM→STOP, KHÔNG START: ')== '', 'No operator authorization')
    d.once(p/'run.once',dict(utc=d.UTC(),ARM=1,STOP=1,START=0,maximum_observation_s=WINDOW))
    old_handler=None
    def expired(*_):raise ObservationExpired('20s observation budget expired; no retry/extension')
    try:
        start=hw.now();anchors.append(hw.anchor());d.save(p/'window.json',dict(start_monotonic_s=start,deadline_monotonic_s=start+WINDOW,capture_independent_INT_s=CAPTURE_SECONDS,capture_KILL_upper_s=WINDOW))
        if not hw.mock_only:
            old_handler=signal.signal(signal.SIGALRM,expired);signal.setitimer(signal.ITIMER_REAL,WINDOW)
        life=RecorderLifecycle(clock=hw.now,budget_s=CAPTURE_SECONDS,emit=lambda e:d.append(p/'recorder_events.jsonl',e))
        capture,pid=hw.start_capture(p,interface);life.bind_pid(pid,capture)
        limit=min(start+5,hw.now()+3)
        while not hw.capture_ready(p,interface):
            d.need(capture.poll() is None and hw.now()<limit,'Passive capture not ready');hw.sleep(.02)
        before=hw.sample(p,'before',shim,build);safety(before)
        d.need(hw.now()<start+WINDOW,'Observation budget exhausted before OBS1')
        obs=Observations(p,hw,hw.observer_socket(),info);obs.sock.send(b'OBS1')
        end=hw.now()+1
        while not obs.rows:
            d.need(hw.now()<end,'OBS1 unavailable/no STATUS response; stop, no reset/re-arm')
            obs.receive(.04)
        bb=obs.bank('B')
        d.need(hw.now()<start+12,'Insufficient observation budget for one ARM/STOP; no control request')
        print('VERIFIED — actual central VOICE/nonmoving/output-off; capture +Bridge STATUS ready. ONE ARM→STOP now; không thao tác.',flush=True)
        client=hw.client();control_once(p,client,state,hw.anchor())
        while hw.now()<start+12 and capture.poll() is None and not state['errors']:
            obs.receive(min(.04,start+12-hw.now()))
        bd=obs.bank('D');after=hw.sample(p,'after',shim,build);safety(after,before)
        anchors.append(hw.anchor())
        d.need(hw.now()-start<=WINDOW,'Observation exceeded20s')
        failure='; '.join(state['errors']) or None
    except BaseException as exc:
        failure=type(exc).__name__+': '+str(exc);(p/'failure_traceback.txt').write_text(traceback.format_exc())
    finally:
        ended=hw.now()
        if old_handler is not None:signal.setitimer(signal.ITIMER_REAL,0);signal.signal(signal.SIGALRM,old_handler)
        if obs is not None:
            try:obs.freeze_once()
            except Exception:pass
            obs.sock.close()
        if client is not None and client.socket is not None:client.socket.close()
        if capture is not None and life is not None:
            if capture.poll() is None:life.request_stop(reason='operator',send_interrupt=hw.interrupt)
            try:actual=capture.wait(timeout=3)
            except Exception:actual=capture.poll()
            text=(p/'network/tcpdump.stderr.log').read_text(errors='replace');drops=re.search(r'(\d+) packets dropped by kernel',text);complete=False
            try:
                meta,packets=legacy.read_pcap(p/'network/traffic.pcap');complete=True
                d.save(p/'packet_inventory.json',dict(meta=meta,sha256=d.sha(p/'network/traffic.pcap'),packets=packets))
            except Exception as exc:failure=failure or 'Pcap: '+str(exc)
            recorder=life.finish(actual,closed=actual is not None,packet_file_complete=complete,kernel_drops=int(drops[1]) if drops else None,prior_failure=None)
            d.save(p/'recorder_end.json',recorder)
            if not recorder['classification']['capture_ok']:failure=failure or 'Recorder: '+recorder['classification']['reason']
        else:
            proc=getattr(getattr(hw,'recorder',None),'capture_process',None)
            if proc is not None:d.save(p/'unbound_capture.json',dict(actual_exit=proc.poll(),independent_INT_s=CAPTURE_SECONDS,KILL_upper_s=WINDOW,reason='PID handshake failed; no OBS/ARM, no unknown PID signal'))
        hw.close()
    try:summary=summarize(p,before,after,bb,bd,state,packets,anchors)
    except Exception as exc:failure=failure or 'Offline evidence: '+str(exc);summary={'boundary':'Incomplete; stop and preserve evidence'}
    if failure:d.latch(p,'VM_OFF_boundary',failure)
    d.save(p/'result.json',dict(status='ABORT/INCOMPLETE' if failure else 'MEASUREMENT_COMPLETE; NO ACTIVE ACCEPTANCE',reason=failure,
        VM='Operator attested disconnected throughout',control=state,observation_budget_s=WINDOW,
        observation_elapsed_s=None if start is None else ended-start,postprocessing_elapsed_s=hw.now()-ended,
        recorder=recorder,boundary=summary['boundary']))
    closed=capture is not None and capture.poll() is not None
    files={str(q.relative_to(p)):{'bytes':q.stat().st_size,'sha256':d.sha(q)}
           for q in p.rglob('*') if q.is_file() and (closed or q.name not in ('traffic.pcap','tcpdump.stderr.log'))}
    d.save(p/'inventory.json',dict(files=files,capture_finalized=closed))
    print(('INCOMPLETE — ' +failure if failure else 'DONE — one ARM→STOP; no START.')+'\nBoundary: '+summary['boundary']+'\nEvidence: '+str(p),flush=True)
    return 1 if failure else 0


def main(argv=None,hw_factory=None,session=SESSION):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--check',action='store_true');args=ap.parse_args(argv)
    info,build,shim=checks()
    if args.check:print('OFFLINE PASS — current deployed artifacts/layout +20s/ARM/STOP scope; no hardware.');return 0
    p=Path(session);d.need(not p.exists(),'Session already exists; no retry/reset. Preserve evidence.')
    p.mkdir();d.save(p/'pins.json',dict(manifest_SHA256=final.MANIFEST_SHA,
        acceptance_record_SHA256=accepted.RECORD_SHA,layout_SHA256=LAYOUT_SHA,helper_SHA256=d.sha(__file__),
        mock_only=hw_factory is not None,maximum_observation_s=WINDOW,ARM=1,STOP=1,START=0))
    try:return run(p,hw_factory() if hw_factory else Hardware(),info,build,shim)
    except BaseException as exc:
        started=(p/'run.once').exists();d.latch(p,'ending' if started else 'setup',type(exc).__name__+': '+str(exc))
        d.save(p/'launcher_exception.json',dict(reason=type(exc).__name__+': '+str(exc),hardware_measurement_started=started))
        if not (p/'result.json').exists():d.save(p/'result.json',dict(status='MEASUREMENT_ABORT' if started else 'SETUP_ABORT',reason=str(exc)))
        print('ABORT — VM vẫn RỜI. Evidence:',p,flush=True);return 1


if __name__=='__main__':raise SystemExit(main())
