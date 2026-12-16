"""Fake-only passive recorder/pcap tests. No sudo, packet capture, network or hardware."""
from pathlib import Path
import copy,io,json,os,struct,tempfile,time,unittest
from types import SimpleNamespace
from unittest.mock import patch
import packet_capture as cap
from pcap_records import FILTER,PcapError,read_pcap
from session_support import StopSession,utc
from capture_fixtures import global_header,packet_record,stop_pair
class Tests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.p=Path(self.temp.name);(self.p/'network').mkdir()
        self.patch=patch.object(cap,'P',self.p);self.patch.start();self.addCleanup(self.patch.stop)
    def pcap(self,data=None):
        req,reply=stop_pair();data=data if data is not None else global_header()+packet_record(req,'PC_TO_DEVICE',1000000000)+packet_record(reply,'DEVICE_TO_PC',1020000000)
        f=self.p/'network/traffic.pcap';f.write_bytes(data);return f
    def ready(self,stamp=None):
        n=self.p/'network';(n/'ready.json').write_text(json.dumps({'interface':'wlo1','filter':FILTER}));(n/'live.json').write_text(json.dumps({'host_utc':stamp or utc(),'ready':True}))
    def test_full_payload_direction_timestamps(self):
        meta,ps=read_pcap(self.pcap());self.assertEqual(meta['packet_count'],2);self.assertEqual(ps[0]['json'],stop_pair()[0]);self.assertEqual(ps[1]['json'],stop_pair()[1]);self.assertEqual(ps[1]['timestamp_ns']-ps[0]['timestamp_ns'],20000000)
    def test_partial_tail_preserved_and_final_rejected(self):
        f=self.pcap();f.write_bytes(f.read_bytes()+b'\0\0')
        meta,ps=read_pcap(f,partial=True);self.assertEqual(len(ps),2);self.assertEqual(meta['pending_bytes'],2)
        with self.assertRaises(PcapError):read_pcap(f)
    def test_endpoint_mismatch_rejected(self):
        req,_=stop_pair();b=bytearray(packet_record(req,'PC_TO_DEVICE',1000000000));b[16+14+20+2:16+14+20+4]=struct.pack('!H',9999)
        with self.assertRaises(PcapError):read_pcap(self.pcap(global_header()+b))
    def test_linktype_and_snaplen_rejected(self):
        for offset,val in [(20,113),(16,96)]:
            data=bytearray(global_header());data[offset:offset+4]=struct.pack('<I',val)
            with self.subTest(offset=offset),self.assertRaises(PcapError):read_pcap(self.pcap(data))
    def test_stale_or_ended_capture_blocks_live_gate(self):
        self.pcap();self.ready('2000-01-01T00:00:00+00:00')
        with self.assertRaises(StopSession):cap.require_capture(self.p)
        self.ready();(self.p/'network/end.json').write_text('{}')
        with self.assertRaises(StopSession):cap.require_capture(self.p)
    def test_header_may_wait_first_packet_but_not_after_connectivity_proof(self):
        self.pcap(b'');self.ready();cap.require_capture(self.p)
        (self.p/'network/connectivity_verified.json').write_text('{}')
        with self.assertRaises(StopSession):cap.require_capture(self.p)
    def test_actual_nonce_bidirectional_STOP_is_required(self):
        self.pcap();self.ready();(self.p/'pc/udp_stop').mkdir(parents=True);_,reply=stop_pair()
        (self.p/'pc/udp_stop/console.log').write_text(json.dumps({'outputs':[reply]})+'\n')
        self.assertEqual(cap.verify_stop(self.p)['host_visible_RTT_ms'],20.)
        data=global_header()+packet_record(stop_pair()[0],'PC_TO_DEVICE',1000000000);self.pcap(data)
        with self.assertRaises(StopSession):cap.verify_stop(self.p)
    def test_byte_budget_blocks_power(self):
        self.pcap();self.ready()
        with patch.object(cap,'MAX_BYTES',24),self.assertRaises(StopSession):cap.require_capture(self.p)
    def test_worker_bounded_root_handshake_and_cleanup_with_fake_process(self):
        n=self.p/'network';real_sleep=time.sleep;process=[];signals=[]
        class Fake:
            def __init__(self,argv,**kw):
                self.pid=123;self.returncode=None;self.err=kw['stderr'];self.err.write(b'listening on wlo1, link-type EN10MB\n');self.err.flush();self.argv=argv
                (n/'traffic.pcap').write_bytes(global_header());r,w=os.pipe();os.write(w,b'424242\n');os.close(w);self.stdout=os.fdopen(r,'rb');process.append(self)
            def poll(self):return self.returncode
            def wait(self,**kw):return self.returncode
        def signal_run(argv,**kw):
            self.assertEqual(argv,['/usr/bin/sudo','-n','--','/bin/kill','-INT','424242']);signals.append(argv);process[0].err.write(b'0 packets captured\n0 packets dropped by kernel\n');process[0].err.flush();process[0].returncode=0;return SimpleNamespace(returncode=0,stdout=b'')
        def sleep(x):
            if (n/'live.json').exists():(n/'stop_request.json').write_text('{}')
            real_sleep(.001)
        with patch.object(cap.subprocess,'Popen',Fake),patch.object(cap.subprocess,'run',signal_run),patch.object(cap.time,'sleep',sleep):cap.worker()
        spec=json.loads((n/'spec.json').read_text());self.assertEqual(spec['bounded_seconds'],600);self.assertEqual(spec['bounded_packets'],20000);self.assertIn('-p',spec['argv']);self.assertIn('-U',spec['argv']);self.assertEqual(spec['argv'][-1],FILTER)
        self.assertEqual(len(signals),1);end=json.loads((n/'end.json').read_text());self.assertTrue(end['closed']);self.assertEqual(end['kernel_drops'],0);self.assertIsNone(end['reason']);process[0].stdout.close()
    def test_permission_failure_is_abort_before_any_client_or_power(self):
        n=self.p/'network'
        denied=[]
        class Denied:
            pid=123;returncode=1
            def __init__(self,*a,**kw):
                r,w=os.pipe();os.close(w);self.stdout=os.fdopen(r,'rb');denied.append(self);kw['stderr'].write(b'permission denied\n');kw['stderr'].flush()
            def poll(self):return 1
        with patch.object(cap.subprocess,'Popen',Denied):
            with self.assertRaises(SystemExit):cap.worker()
        self.assertTrue((self.p/'ABORT.json').exists());self.assertFalse((n/'ready.json').exists());self.assertEqual(json.loads((n/'end.json').read_text())['actual_exit'],1);denied[0].stdout.close()
if __name__=='__main__':unittest.main()
