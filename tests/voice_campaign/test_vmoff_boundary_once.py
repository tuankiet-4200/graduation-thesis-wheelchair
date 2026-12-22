"""Exact one-command measurement with fake UDP/SWD/capture, no physical IO."""
import json
import ipaddress
import struct
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import run_voice_vmoff_boundary_once as x


class Capture:
    pid=9999
    def __init__(self):self.code=None
    def poll(self):return self.code
    def wait(self,timeout):assert self.code is not None;return self.code


class ObserverSocket:
    def __init__(self,hw):self.hw=hw;self.closed=False;self.started=False;self.freeze=False
    def send(self,payload):
        self.hw.wire(payload,8766,False)
        if payload==b'OBS1':
            assert not self.started;self.started=True;self.hw.baseline=self.hw.bridge()
        else:
            name,page=chr(payload[0]),int(chr(payload[1]));assert name in ('B','D')
            if name=='D' and page==0:self.freeze=True;self.hw.final=self.hw.bridge()
            v=self.hw.baseline if name=='B' else self.hw.final
            words=[v[k] for k in self.hw.info['Bridge_fields']][page*8:page*8+8]
            r=json.dumps(dict(kind='OBSERVATION_ONLY',bank=name,page=page,words=words)).encode()
            self.hw.observer_incoming.append(r);self.hw.wire(r,8766,True)
        return len(payload)
    def close(self):self.closed=True


class ControlSocket:
    def __init__(self,hw):self.hw=hw;self.incoming=[];self.closed=False;self.timeout=.15
    def connect(self,peer):assert peer==('192.168.4.1',8765)
    def settimeout(self,n):self.timeout=n
    def send(self,payload):
        q=json.loads(payload);assert q['type'] in ('ARM','STOP');self.hw.control.append(q)
        self.hw.wire(payload,8765,False)
        if q['type']=='ARM' and self.hw.case=='arm_timeout':return len(payload)
        if q['type']=='ARM' and self.hw.case=='expired_arm':raise x.ObservationExpired('Mock20s alarm during ARM')
        if q['type']=='STOP' and self.hw.case=='stop_timeout':return len(payload)
        if q['type']=='STOP':self.hw.epoch+=1
        r=dict(v=2,kind='B_LITE_DEVICE',bridge='RECEIVED',session=q['session'],request=q['request'],source='VOICE',
               status='ACK',authority='AUTHORIZED' if q['type']=='ARM' else 'STOPPED',reason='OK',mode='VOICE',state='IDLE',
               active=0,token='b'*32 if q['type']=='ARM' else '',epoch=f'{self.hw.epoch:016x}',elapsed=0,report=self.hw.tick())
        if q['type']=='ARM' and self.hw.case=='malformed_arm':r['token']=''
        self.incoming.append(json.dumps(r).encode());return len(payload)
    def recv(self,n):
        if self.incoming:
            self.hw.advance(.02);raw=self.incoming.pop(0);self.hw.wire(raw,8765,True);return raw
        self.hw.advance(self.timeout);raise TimeoutError('timed out')
    def close(self):self.closed=True


class Hardware:
    mock_only=True
    def __init__(self,case='normal'):
        self.case=case;self.t=100.;self.info,self.build,self.shim=x.checks();self.control=[];self.packets=[]
        self.observer_incoming=[];self.epoch=1;self.q=0;self.stopped=False
        self.baseline={};self.final={};self.process=Capture();self.observer=ObserverSocket(self);self.closed=False
    def now(self):return self.t
    def advance(self,n):self.t+=n
    def sleep(self,n):self.advance(n)
    def tick(self):return int(self.t*1000)
    def anchor(self):
        n=int(self.t*1e9);return dict(utc_ns=10**15+n,monotonic_before_ns=n,monotonic_after_ns=n)
    def privileges(self):pass
    def network(self,p):return 'mockwifi'
    def preflight(self,p):pass
    def bridge(self):
        v={k:0 for k in self.info['Bridge_fields']};v.update(magic=0x56504431,words=len(v),tick=self.tick(),mode=4,
            status_rx=int(self.t*25),result_rx=len(self.control),control_send=len(self.control),control_ok=len(self.control),
            status_at=self.tick(),status_beacon=self.tick(),session_lo=self.epoch)
        return v
    def sample(self,p,name,manifest,build):
        if self.case=='expired_before' and name=='before':
            self.advance(20);raise x.ObservationExpired('Mock20s alarm before ARM')
        s={n:0 for _,n in build['snapshot']['fields']};s.update(profile=2,initialized=1,output_inhibited=1,
            icr_state=0,feedback_valid=1,stationary_ms=200,tick=self.tick(),session_lo=self.epoch,starts=5,icr_starts=5)
        v={n:0 for n in self.info['STM_fields']};v.update(magic=0x56504431,words=len(v),tick=self.tick(),mode=4,
            status_attempt=int(self.t*25),status_started=int(self.t*25),status_done=int(self.t*25),
            result_started=len(self.control),result_done=len(self.control),session_lo=self.epoch)
        if self.case=='unsafe_before' and name=='before':s.update(drive_permit=1,stby=1)
        self.advance(.1);result=dict(snapshot=s,diagnostic=v,host_monotonic_s=self.now());(p/name).mkdir();x.d.save(p/name/'sample.json',result);return result
    def start_capture(self,p,interface):
        self.path=p/'network/traffic.pcap';(p/'network/tcpdump.stderr.log').write_text('listening on mockwifi\n0 packets dropped by kernel\n')
        self.write_pcap();return self.process,8888
    def capture_ready(self,p,interface):return True
    def observer_socket(self):return self.observer
    def client(self):
        c=x.UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE');self.csocket=ControlSocket(self);c.socket=self.csocket;return c
    def receive(self,sock,timeout):
        self.advance(min(timeout,.02))
        if self.case=='capture_early_exit' and self.control and self.process.code is None:
            self.process.code=124;self.write_pcap()
        if self.observer_incoming:return self.observer_incoming.pop(0)
        if self.case=='observer_unavailable' or sock.freeze:return None
        self.q+=1
        row=dict(kind='OBSERVATION_ONLY',q=self.q,ms=self.tick(),rx_ms=self.tick(),epoch=f'{self.epoch:016x}',
                 beacon=self.tick(),state=0,cmd=0,fault=0,mode=4,phase=0,rx=self.q*40,status=self.q,
                 obs_ok=self.q-1,obs_err=0,ctl_ok=len(self.control),ctl_err=0,errno=0,loop_max=1,gap_max=40,reset=0,why=0)
        raw=json.dumps(row).encode();self.wire(raw,8766,True);return raw
    def wire(self,raw,port,incoming):
        self.packets.append(dict(timestamp_ns=10**15+int(self.t*1e9),raw=raw,port=port,incoming=incoming))
    def write_pcap(self):
        data=bytearray(b'\xd4\xc3\xb2\xa1'+struct.pack('<HHIIII',2,4,0,0,65535,1))
        for p in self.packets:
            server='192.168.4.1';host='192.168.4.2';src,dst=(server,host) if p['incoming'] else (host,server)
            sp,dp=(p['port'],40000+p['port']-8765) if p['incoming'] else (40000+p['port']-8765,p['port'])
            udp=struct.pack('!HHHH',sp,dp,len(p['raw'])+8,0)+p['raw']
            ip=bytes([0x45,0])+struct.pack('!H',20+len(udp))+bytes(4)+bytes([64,17])+bytes(2)+ipaddress.IPv4Address(src).packed+ipaddress.IPv4Address(dst).packed
            frame=bytes(12)+b'\x08\x00'+ip+udp;ns=p['timestamp_ns'];sec,rem=divmod(ns,10**9)
            data+=struct.pack('<IIII',sec,rem//1000,len(frame),len(frame))+frame
        self.path.write_bytes(data)
    def interrupt(self,pid):
        assert pid==8888;self.process.code=130;self.write_pcap();return SimpleNamespace(returncode=0,stdout=b'')
    def close(self):self.closed=True


class Tests(unittest.TestCase):
    def invoke(self,case='normal',expected=0):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);p=Path(tmp.name)/'once';hw=Hardware(case)
        with patch('builtins.input',return_value=''),patch('voice_control.udp_transport.time.monotonic',hw.now),patch('serial.Serial',side_effect=AssertionError('No serial')),patch('subprocess.run',side_effect=AssertionError('No physical command')):
            result=x.main([],hw_factory=lambda:hw,session=p)
        self.assertEqual(result,expected);self.assertTrue(hw.closed)
        return p,hw
    def test_exact_main_success_one_ARM_STOP_zero_START_and_epoch_change(self):
        p,hw=self.invoke();self.assertEqual([v['type'] for v in hw.control],['ARM','STOP'])
        self.assertTrue(hw.observer.closed);self.assertTrue(hw.csocket.closed)
        result=x.d.load(p/'result.json');self.assertLessEqual(result['observation_elapsed_s'],20)
        summary=x.d.load(p/'summary.json');self.assertEqual(summary['control_packet_types'],['ARM','STOP'])
        self.assertNotEqual(*summary['central_epochs']);self.assertEqual(summary['central_deltas']['starts'],0)
        self.assertEqual(result['recorder']['classification']['termination'],'INTENTIONAL_INTERRUPTION')
        self.assertFalse((p/'ABORT.json').exists())
    def test_ARM_timeout_still_one_STOP_no_retry(self):
        p,hw=self.invoke('arm_timeout',1);self.assertEqual([v['type'] for v in hw.control],['ARM','STOP'])
        self.assertTrue((p/'ABORT.json').exists());self.assertEqual(x.d.load(p/'control.json')['STOP']['authority'],'STOPPED')
    def test_malformed_ARM_cannot_trigger_extra_best_effort_STOP(self):
        p,hw=self.invoke('malformed_arm',1);self.assertEqual([v['type'] for v in hw.control],['ARM','STOP'])
        self.assertTrue(x.d.load(p/'control.json')['errors'])
    def test_STOP_timeout_does_not_retry_or_send_CLOSE(self):
        p,hw=self.invoke('stop_timeout',1)
        self.assertEqual([v['type'] for v in hw.control],['ARM','STOP'])
        self.assertTrue(any(v.startswith('STOP:') for v in x.d.load(p/'control.json')['errors']))
    def test_budget_expiry_never_continues_measurement(self):
        p,hw=self.invoke('expired_before',1)
        self.assertFalse(hw.control);self.assertFalse(hw.observer.started)
        self.assertIsNotNone(hw.process.poll())
        p,hw=self.invoke('expired_arm',1)
        self.assertEqual([v['type'] for v in hw.control],['ARM','STOP'])
        self.assertTrue(hw.observer.freeze)
        self.assertFalse((p/'after').exists())
        self.assertIn('ObservationExpired',x.d.load(p/'result.json')['reason'])
    def test_exit124_without_cleanup_is_not_success(self):
        p,hw=self.invoke('capture_early_exit',1)
        self.assertEqual([v['type'] for v in hw.control],['ARM','STOP'])
        end=x.d.load(p/'recorder_end.json')
        self.assertEqual(end['actual_exit'],124)
        self.assertEqual(end['classification']['termination'],'UNEXPECTED_TERMINATION')
        self.assertFalse(end['classification']['capture_ok'])
    def test_missing_observer_or_unsafe_outputs_stop_before_ARM(self):
        for case in ('observer_unavailable','unsafe_before'):
            with self.subTest(case=case):
                p,hw=self.invoke(case,1);self.assertFalse(hw.control);self.assertTrue((p/'ABORT.json').exists())
    def test_consumed_session_blocks_before_IO_and_check_is_file_only(self):
        p,hw=self.invoke();before=list(hw.control)
        with self.assertRaisesRegex(RuntimeError,'Session already exists'):
            x.main([],hw_factory=lambda:self.fail('No new IO'),session=p)
        self.assertEqual(hw.control,before)
        with patch('subprocess.run',side_effect=AssertionError('No process')),patch.object(x.Hardware,'privileges',side_effect=AssertionError('No hardware')):
            self.assertEqual(x.main(['--check']),0)
    def test_real_capture_adapter_has_immediate_mode_bounded_owned_PID(self):
        hw=x.Hardware()
        with patch.object(hw.recorder,'start_capture',return_value=(Capture(),8888)) as start:
            hw.start_capture(Path('/tmp/mock'), 'mockwifi')
        self.assertEqual(hw.recorder.capture_budget_s+3,20);self.assertEqual(x.capture_tools.pcap.FILTER,x.FILTER)
        start.assert_called_once()
    def test_safety_does_not_ignore_real_START_or_fault(self):
        hw=Hardware()
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);before=hw.sample(p,'before',hw.shim,hw.build);after=hw.sample(p,'after',hw.shim,hw.build)
            after['snapshot']['starts']+=1
            with self.assertRaisesRegex(RuntimeError,'Unexpected START'):x.safety(after,before)
            before['snapshot']['faults']=8
            with self.assertRaisesRegex(RuntimeError,'profile/init/fault'):x.safety(before)
    def test_safety_preserves_error_and_STATUS_progress_guards(self):
        hw=Hardware()
        with tempfile.TemporaryDirectory() as directory:
            p=Path(directory);before=hw.sample(p,'before',hw.shim,hw.build);hw.advance(.1)
            after=hw.sample(p,'after',hw.shim,hw.build)
            for field in ('uart_errors','parse_errors','overflows','comm_hard'):
                after['snapshot'][field]+=1
                with self.assertRaisesRegex(RuntimeError,'communication error'):x.safety(after,before)
                after['snapshot'][field]-=1
            after['diagnostic']['status_done']=before['diagnostic']['status_done']
            with self.assertRaisesRegex(RuntimeError,'STATUS TX completion'):x.safety(after,before)
    def test_pcap_boundaries_distinguish_late_delivery_and_invalid_response(self):
        p,hw=self.invoke()
        old=x.d.load(p/'summary.json');_,packets=x.legacy.read_pcap(p/'network/traffic.pcap')
        args=[p,x.d.load(p/'before/sample.json'),x.d.load(p/'after/sample.json'),
              x.d.load(p/'bridge_B.json'),x.d.load(p/'bridge_D.json')]
        rows=[q for q in packets if q['src_port']==8766 and isinstance(q.get('json'),dict) and 'q' in q['json']]
        # One contiguous Bridge STATUS pair with a delayed host interarrival.
        rows[1]['timestamp_ns']=rows[0]['timestamp_ns']+180000000
        rows[1]['json'].update(ms=rows[0]['json']['ms']+40,rx_ms=rows[0]['json']['rx_ms']+40)
        reply=next(q for q in packets if q['src_port']==8765 and q['json']['request']==1)
        request=next(q for q in packets if q['dst_port']==8765 and q['json']['type']=='ARM')
        reply['timestamp_ns']=request['timestamp_ns']+170000000
        result=x.summarize(*args,old['control'],packets,old['host_clock_anchors'])
        self.assertIn('Bridge sideband snapshot',result['boundary'])
        self.assertIn('ARM return path exceeds150ms',result['boundary'])
        # Captured malformed JSON response is not a proven absent packet.
        reply['payload_hex']=b'{bad'.hex()
        result=x.summarize(*args,old['control'],packets,old['host_clock_anchors'])
        self.assertIn('failed existing response schema',result['boundary'])
        self.assertNotIn('No matching ARM response',result['boundary'])


if __name__=='__main__':unittest.main(verbosity=2)
