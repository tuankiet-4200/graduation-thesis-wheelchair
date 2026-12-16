"""Offline packet/PC/STM correlation. No capture tools or network/device calls."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
from pcap_records import read_pcap
P=Path(__file__).resolve().parent
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
def utc_ns(text):
    t=datetime.fromisoformat(text)-datetime(1970,1,1,tzinfo=timezone.utc)
    return ((t.days*86400+t.seconds)*1000000+t.microseconds)*1000

def main():
    n=P/'network';output=P/'packet_review.json'
    if (n/'traffic.pcap').exists() and (not (n/'end.json').exists() or not json.loads((n/'end.json').read_text()).get('closed')):
        raise SystemExit('Recorder file may still change. Keep VM OFF; finish bounded cleanup before offline hashing. No capture restart/retry.')
    result={'scope':'OFFLINE correlation only; host packet visibility is not application recv/radio delivery or hardware acceptance','status':'INCOMPLETE','errors':[]};packets=[]
    try:
        end=json.loads((n/'end.json').read_text());result['recorder_end']=end
        if not end['closed']:raise ValueError('Recorder not confirmed closed; pcap may still change')
        file=n/'traffic.pcap'
        if end['sha256']!=sha(file):raise ValueError('Closed pcap hash differs from recorder result')
        meta,packets=read_pcap(file);result.update(pcap=meta,pcap_sha256=sha(file),status='DECODED')
        if end['reason'] or end['kernel_drops']!=0:result['errors'].append('Recorder non-normal status/drop count; retain limitation')
    except (ValueError,OSError,KeyError) as exc:result['errors'].append(str(exc))
    # Never discard any successfully decoded packet/payload; binary pcap remains primary raw evidence.
    with (P/'packet_records.jsonl').open('x') as f:
        for x in packets:f.write(json.dumps(x)+'\n')
    keyed={}
    for x in packets:
        j=x['json']
        if isinstance(j,dict):keyed.setdefault((j.get('session'),j.get('request')),[]).append(x)
    traces=[];file=P/'pc/udp_stop/console.log'
    if file.exists():
        try:
            d=json.loads(next(l for l in file.read_text().splitlines() if l.startswith('{')))
            traces.append((d['outputs'][-1]['session'],d['request_trace']))
        except (StopIteration,ValueError,KeyError) as exc:result['errors'].append('Connectivity trace: '+str(exc))
    eventfile=P/'pc/turns/events.jsonl';events=[]
    if eventfile.exists():
        for l in eventfile.read_text().splitlines():
            try:events.append(json.loads(l))
            except ValueError:result['errors'].append('Incomplete/malformed PC event record')
        for e in events:
            if e.get('event')=='TRANSPORT_END' and e.get('last_response'):traces.append((e['last_response']['session'],e['request_trace']))
    correlations=[];sync={'ARM':'AUTHORIZED','START':'ACCEPTED','STOP':'STOPPED','CLOSE':'CLOSED'}
    for session,trace in traces:
        for t in trace:
            same=keyed.get((session,t['request']),[]);sent=[x for x in same if x['direction']=='PC_TO_DEVICE' and x['json'].get('type')==t['type']];incoming=[x for x in same if x['direction']=='DEVICE_TO_PC']
            row={'session':session,'request':t['request'],'type':t['type'],'PC_trace':t,'pcap_outgoing_indices':[x['index'] for x in sent],'all_matching_inbound_indices':[x['index'] for x in incoming]}
            if sent:row['host_capture_out_minus_PC_send_utc_ms']=(sent[0]['timestamp_ns']-utc_ns(t['send_utc']))/1000000
            if t['type'] in sync and sent:
                first=next((x for x in incoming if x['json'].get('authority')==sync[t['type']] and x['timestamp_ns']>=sent[0]['timestamp_ns']),None)
                row['first_sync_reply_index']=None if first is None else first['index']
                if first:row['host_visible_sync_RTT_ms']=(first['timestamp_ns']-sent[0]['timestamp_ns'])/1000000
            else:row['reply_semantics']='Asynchronous observations; no per-KEEP ACK requirement or inferred packet-loss ratio'
            correlations.append(row)
    result['PC_trace_correlations']=correlations
    contexts={};gaps=[]
    for x in packets:
        j=x['json']
        if x['direction']!='DEVICE_TO_PC' or not isinstance(j,dict):continue
        key=(j.get('session'),j.get('epoch'),j.get('token'),j.get('active'))
        if j.get('authority')=='ACCEPTED':contexts[key]=(j.get('report'),x['timestamp_ns'],x['index'])
        elif j.get('authority')=='CONTINUING' and key in contexts:
            previous,stamp,index=contexts[key];report=j.get('report')
            if isinstance(report,int) and isinstance(previous,int) and 0<(report-previous)%2**32<2**31:
                gaps.append({'session':j['session'],'previous_index':index,'index':x['index'],'central_report':report,'host_visible_advancing_gap_ms':(x['timestamp_ns']-stamp)/1000000,'scope':'NIC-visible progression only; never exact application health_received/deadline'})
                contexts[key]=(report,x['timestamp_ns'],x['index'])
    result['host_visible_advancing_feedback_gaps']=gaps
    snapshots=P/'capture/snapshots.jsonl';rows=list(map(json.loads,snapshots.read_text().splitlines())) if snapshots.exists() else []
    reports=[]
    for x in packets:
        j=x['json']
        if x['direction']=='DEVICE_TO_PC' and isinstance(j,dict) and isinstance(j.get('report'),int) and rows:
            near=min(rows,key=lambda r:abs(((r['snapshot']['tick']-j['report']+2**31)%2**32)-2**31))
            reports.append({'packet_index':x['index'],'report':j['report'],'authority':j.get('authority'),'nearest_snapshot_tick':near['snapshot']['tick'],'snapshot_minus_report_ms':((near['snapshot']['tick']-j['report']+2**31)%2**32)-2**31})
    result['central_report_snapshot_links']=reports
    result['event_inventory']={'STARTUP':sum(e.get('event')=='STARTUP' for e in events),'READY':sum(e.get('event')=='READY' for e in events),'confirmations':[e for e in events if e.get('event')=='CONFIRM_RESULT'],'terminals':[e for e in events if e.get('event')=='TERMINAL'],'right_gate':json.loads((P/'pc/turns/right_gate.json').read_text()) if (P/'pc/turns/right_gate.json').exists() else None}
    result['acceptance']='Review raw hashes, actual central COMPLETED twice, exact2 generations/targets/encoder signs and physical observations/tail. Successful scoped Left/Right evidence needs no further general diagnostic campaign. Original ABORT, if any, remains ABORT.'
    with output.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print('Offline packet correlation:',result['status'],'packets=',len(packets),'errors=',result['errors'],'(no automatic hardware verdict)')
if __name__=='__main__':main()
