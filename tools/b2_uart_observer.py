#!/usr/bin/env python3
"""Offline .sr decoder, bounded to one 2MHz/90s, 8-bit FX2 capture. No device APIs."""
from pathlib import Path
import argparse,collections,configparser,json,re,struct,zipfile

def crc16(raw):
 c=0xffff
 for b in raw:
  c^=b<<8
  for _ in range(8):c=((c<<1)^(0x1021 if c&0x8000 else 0))&0xffff
 return c

def packet(encoded):
 raw=bytearray();i=0
 while i<len(encoded):
  n=encoded[i];i+=1
  if not n or i+n-1>len(encoded):raise ValueError('COBS')
  if 0 in encoded[i:i+n-1]:raise ValueError('COBS')
  raw.extend(encoded[i:i+n-1]);i+=n-1
  if n!=255 and i<len(encoded):raw.append(0)
 if len(raw)!=46:raise ValueError('LENGTH')
 if raw[0]!=2:raise ValueError('VERSION')
 if crc16(raw[:44])!=int.from_bytes(raw[44:46],'little'):raise ValueError('CRC')
 typ,source,flags=raw[1:4];session,bridge,hand,seq,intent,beacon,age,cmd,state=struct.unpack_from('<QQQIIIHBB',raw,4)
 ok=cmd<=4 and age<=40
 if typ==2:ok=ok and source==1 and state==0 and not flags&~7 and (not flags&2 or (flags&5==5 and intent!=0)) and (not cmd or flags&2)
 elif typ in (1,3,5):ok=ok and source in (1,2) and not flags and not cmd and not state and (typ!=5 or source==2)
 elif typ==4:ok=ok and source==3 and not flags and state<=3
 else:ok=False
 if not ok:raise ValueError('SCHEMA')
 return dict(type=typ,source=source,flags=flags,session=session,bridge=bridge,hand=hand,seq=seq,intent=intent,beacon=beacon,age=age,command=cmd,state=state)

def uart_bytes(raw,bit,rate):
 levels=raw.translate(bytes(1 if b&(1<<bit) else 0 for b in range(256)))
 samples=rate/115200;next_start=0
 for match in re.finditer(b'\x01\x00',levels):
  start=match.start()+1
  if start<next_start:continue
  stop=round(start+9.5*samples)
  if stop>=len(levels):break
  if levels[round(start+.5*samples)]:continue
  value=sum(levels[round(start+(1.5+i)*samples)]<<i for i in range(8))
  next_start=start+round(9.8*samples)
  yield start/rate,value,bool(levels[stop])

def decode_stream(events,channel):
 frame=bytearray();collect=False;last=None;start=None;counts=collections.Counter();rows=[]
 for at,value,stop_ok in events:
  counts['bytes']+=1
  if not stop_ok:counts['UART_STOP_BIT_ERROR']+=1
  if frame and last is not None and at-last>=.010:
   rows.append(dict(channel=channel,time_s=at,result='PARTIAL_GAP',gap_ms=(at-last)*1000,encoded_hex=frame.hex()));counts['PARTIAL_GAP']+=1;frame.clear();collect=False
  if not collect:
   if not value:collect=True
  elif value==0:
   if frame:
    row=dict(channel=channel,start_s=start,time_s=at,encoded_hex=frame.hex())
    try:row.update(result='VALID',packet=packet(frame));counts['VALID']+=1
    except ValueError as e:row['result']=str(e);counts[str(e)]+=1
    rows.append(row);frame.clear()
  else:
   if len(frame)==47:
    rows.append(dict(channel=channel,time_s=at,result='ENCODED_OVERFLOW'));counts['ENCODED_OVERFLOW']+=1;frame.clear();collect=False
   else:
    if not frame:start=at
    frame.append(value)
  last=at
 if frame:counts['PARTIAL_AT_CAPTURE_END']+=1 # Observation boundary, not a target fault.
 return rows,dict(counts)

def summarize_sr(path,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(path) as z:
  if sum(x.file_size for x in z.infolist())>190_000_000:raise ValueError('Capture exceeds bounded size')
  c=configparser.ConfigParser();c.read_string(z.read('metadata').decode());dev=c['device 1']
  if int(dev.get('unitsize','1'))!=1:raise ValueError('Only verified 8-bit/one-byte layout supported')
  match=re.fullmatch(r'([0-9.]+)\s*([kMG]?)Hz',dev['samplerate']);assert match,'Unknown samplerate'
  rate=float(match[1])*{'':1,'k':1000,'M':1000000,'G':1000000000}[match[2]]
  if rate!=2_000_000:raise ValueError('Expected exactly 2MHz')
  bits={v:int(k[5:])-1 for k,v in dev.items() if re.fullmatch(r'probe\d+',k) and v in ['STM_TX','BR_TX']}
  if set(bits)!={'STM_TX','BR_TX'} or any(not 0<=x<8 for x in bits.values()):raise ValueError('Missing channel labels')
  base=dev.get('capturefile','logic-1');parts=sorted([n for n in z.namelist() if n==base or re.fullmatch(re.escape(base)+r'-\d+',n)],key=lambda n:0 if n==base else int(n.rsplit('-',1)[1]))
  if not parts:raise ValueError('No logic chunks')
  raw=b''.join(z.read(n) for n in parts)
  if not raw:raise ValueError('Empty capture')
 summary={'sample_rate':rate,'duration_s':len(raw)/rate,'time_basis':'sample-relative, independent of host/SWD clock','channels':{}}
 for name,bit in bits.items():
  rows,counts=decode_stream(uart_bytes(raw,bit,rate),name);summary['channels'][name]=counts
  with (out/(name+'_frames.jsonl')).open('w') as f:
   for row in rows:f.write(json.dumps(row)+'\n')
  # Summarize gaps and echoed-beacon lag on the analyzer's common sample clock.
 all_rows=[]
 for name in bits:
  all_rows += [json.loads(line) for line in (out/(name+'_frames.jsonl')).read_text().splitlines()]
 valid=sorted([r for r in all_rows if r['result']=='VALID'],key=lambda r:r['time_s'])
 metrics={};last={};status=None;lags=[];largest={}
 for row in valid:
  p=row['packet'];typ=p['type'];key=(typ,p['session'],p['bridge'],p['hand'])
  metrics[str(typ)]=metrics.get(str(typ),0)+1
  if key in last:
   gap=(row['time_s']-last[key]['time_s'])*1000
   if typ in (2,4) and gap>largest.get(str(typ),{}).get('gap_ms',-1):largest[str(typ)]={'gap_ms':gap,'before_s':last[key]['time_s'],'after_s':row['time_s'],'session':p['session']}
  last[key]=row
  if typ==4:status=p
  if typ==2 and status and p['session']==status['session']:
   lag=(status['beacon']-p['beacon'])&0xffffffff
   if lag<0x80000000:lags.append(lag)
 summary['packet_type_counts']=metrics;summary['largest_same_tuple_gaps']=largest
 summary['max_command_beacon_lag_from_latest_wire_STATUS_ms']=max(lags) if lags else None
 summary['beacon_metric_limit']='Lag from last observed STATUS is not exact STM32 admission age or RF RTT.'
 summary['first_wire_anomalies']=[r for r in all_rows if r['result']!='VALID'][:10]
 summary['limitations']=['Wire frames are observations, not proof of STM32 admission.','Host capture launch UTC is not exact sample-zero UTC.','Initial/end partial capture and physical noise at probes can differ from target parser.','No RF or Hand GPIO evidence is fabricated.']
 (out/'uart_summary.json').write_text(json.dumps(summary,indent=2)+'\n');return summary
if __name__=='__main__':
 a=argparse.ArgumentParser(description=__doc__);a.add_argument('--input',type=Path,required=True);a.add_argument('--output',type=Path,required=True);v=a.parse_args();print(json.dumps(summarize_sr(v.input,v.output),indent=2))
