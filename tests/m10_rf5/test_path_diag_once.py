"""Exact assembled operator launcher, no actual commands/devices/sockets."""
import contextlib
import io
import json
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

R = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(R/'tools'),str(R/'tools/voice')]
import run_voice_path_diag_once as run


class Fake:
    def __init__(self, case='ok'):
        self.case=case;self.clock=10.;self.ops=[];self.queue=[];self.subscribed=False;self.seq=0;self.next_status=10.;self.frozen=False;self.returncode=None;self.pid=23456
    def now(self): return self.clock
    def sleep(self, seconds): self.clock+=seconds
    def privileges(self): self.ops.append('sudo')
    def deployment(self,p):
        self.ops.append('DEPLOY')
        if self.case=='deployment':raise RuntimeError('MOCK deployment failure')
        p.mkdir()
        m=run.deploy.checks()
        for role,images in m['images'].items():
            out=p/role;out.mkdir();receipts={}
            for image in images:
                dest=out/'application.bin';dest.write_bytes((R/image['path']).read_bytes())
                receipts[image['offset']]=dict(path=str(dest))
            run.save(out/'result.json',dict(status='PASS',readbacks=receipts))
        run.save(p/'result.json',dict(status='TWO_APPLICATION_IDENTITIES_PASS',rollback=False))
    def network(self,p): self.ops.append('NETWORK');return 'MOCK0'
    def sample(self,p,name,m,b):
        self.ops.append('SAMPLE:'+name);self.clock+=.01
        s={n:0 for _,n in b['snapshot']['fields']}
        s.update(profile=2,initialized=1,output_inhibited=1,tick=int(self.clock*1000),session_lo=23,starts=5,icr_starts=5)
        if self.case=='ready':s['icr_state']=1
        d=dict(status_done=1 if name=='before' else 752)
        if self.case=='output':s['stby']=1
        if name=='after' and self.case=='start':s['starts']+=1
        if name=='after' and self.case=='reset':s['session_lo']+=1
        row=dict(snapshot=s,diagnostic=d);run.save(p/(name+'.json'),row);return row
    def start_capture(self,p,interface):
        self.ops.append('CAPTURE');self.path=p/'traffic.pcap'
        self.path.write_bytes(struct.pack('<IHHIIII',0xa1b2c3d4,2,4,0,0,65535,1))
        (p/'tcpdump.stderr.log').write_text('0 packets dropped by kernel\n')
        return self,self.pid
    def poll(self):
        if self.case=='recorder' and self.seq>10:return 124
        return self.returncode
    def wait(self,timeout):return self.returncode if self.returncode is not None else 124
    def observer_socket(self): self.ops.append('SOCKET8766');return self
    def packet(self,raw,incoming):
        ip=bytearray(20);ip[0]=0x45;ip[9]=17;ip[2:4]=(28+len(raw)).to_bytes(2,'big')
        ip[12:16]=bytes([192,168,4,1 if incoming else 2]);ip[16:20]=bytes([192,168,4,2 if incoming else 1])
        eth=b'\0'*12+b'\x08\x00'
        ports=(8766,43210) if incoming else (43210,8766)
        frame=eth+ip+struct.pack('!HHHH',*ports,8+len(raw),0)+raw
        ns=int(self.clock*1e9)
        with self.path.open('ab') as f:f.write(struct.pack('<IIII',ns//10**9,(ns%10**9)//1000,len(frame),len(frame))+frame)
    def send(self,raw):
        assert raw==b'OBS1' or len(raw)==2 and raw[:1] in (b'B',b'D') and raw[1:2] in b'0123456'
        self.ops.append(raw.decode());self.packet(raw,False)
        if raw==b'OBS1':
            assert not self.subscribed;self.subscribed=True;self.next_status=self.clock+.04
        else:
            bank=raw[:1].decode();page=int(raw[1:]);names=run.fields('vpd_bridge_t');d={n:0 for n in names}
            d.update(magic=0x56504431,words=len(names),status_rx=10 if bank=='B' else 750,observer_started=1,phase=0,mode=1)
            if self.case=='counter' and bank=='D':d['parse_error']=1
            if bank=='D':self.frozen=True
            self.queue.append(dict(kind='OBSERVATION_ONLY',bank=bank,page=page,words=[d[n] for n in names][page*8:page*8+8]))
        return len(raw)
    def receive(self,sock,timeout):
        if self.queue:self.clock+=.001;row=self.queue.pop(0)
        elif not self.frozen and self.case!='silence' and self.clock+timeout>=self.next_status:
            self.clock=max(self.clock,self.next_status);self.next_status=self.clock+.04;self.seq+=1;t=int(self.clock*1000)
            row=dict(kind='OBSERVATION_ONLY',q=self.seq,ms=t,rx_ms=t,epoch='0000000000000017',beacon=t,state=1 if self.case=='ready' else 0,cmd=0,fault=0)
            if self.case=='stale':row['rx_ms']=t-121
        else:self.clock+=timeout;return None
        raw=json.dumps(row).encode();self.packet(raw,True);return raw
    def interrupt(self,pid):
        self.ops.append('INT');assert pid==self.pid;self.returncode=124
        return SimpleNamespace(returncode=0,stdout=b'')
    def close(self):self.ops.append('CLOSE')


class OnceTests(unittest.TestCase):
    def test_exact_main_success_one_deployment_and_observation(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()),patch.object(run,'Hardware',return_value=Fake()) as factory,patch.object(run.deploy,'api_checks'):
            p=Path(tmp)/'once'
            with patch.object(sys,'argv',['run','--session',str(p)]),self.assertRaises(SystemExit) as code:run.main()
            self.assertEqual(code.exception.code,0);hw=factory.return_value
            self.assertEqual(hw.ops.count('DEPLOY'),1);self.assertEqual(hw.ops.count('OBS1'),1)
            result=run.deploy.dep.load(p/'observation/result.json');self.assertEqual(result['status'],'IDLE_OBSERVATION_COMPLETE')
            summary=run.deploy.dep.load(p/'observation/observation_summary.json');self.assertEqual(summary['seconds'],30);self.assertEqual(summary['control_requests'],0)
            r=run.deploy.dep.load(p/'observation/recorder_end.json');self.assertEqual(r['actual_exit'],124);self.assertTrue(r['classification']['capture_ok'])
            before=list(hw.ops)
            with patch.object(sys,'argv',['run','--session',str(p)]),self.assertRaises(FileExistsError):run.main()
            self.assertEqual(hw.ops,before)
    def failure(self,case):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            p=Path(tmp);hw=Fake(case);m,b=run.check()
            with self.assertRaises(RuntimeError):run.observe(p,hw,m,b)
            self.assertTrue((p/'ABORT.json').exists());self.assertLessEqual(hw.ops.count('OBS1'),1)
            before=list(hw.ops)
            with self.assertRaisesRegex(RuntimeError,'already attempted'):run.observe(p,hw,m,b)
            self.assertEqual(hw.ops,before)
            if case=='output':self.assertNotIn('SOCKET8766',hw.ops)
    def test_output_blocks_before_capture(self):self.failure('output')
    def test_no_STATUS_no_retry(self):self.failure('silence')
    def test_stale_STATUS(self):self.failure('stale')
    def test_unexpected_START(self):self.failure('start')
    def test_central_reset(self):self.failure('reset')
    def test_Bridge_parser_error(self):self.failure('counter')
    def test_recorder_unexpected_exit124_not_success(self):self.failure('recorder')
    def test_deployment_failure_prevents_observation(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()),patch.object(run,'Hardware',return_value=Fake('deployment')) as factory,patch.object(run.deploy,'api_checks'):
            p=Path(tmp)/'once'
            with patch.object(sys,'argv',['run','--session',str(p)]),self.assertRaises(SystemExit) as code:run.main()
            self.assertEqual(code.exception.code,1);self.assertNotIn('NETWORK',factory.return_value.ops);self.assertNotIn('OBS1',factory.return_value.ops)


if __name__=='__main__':unittest.main(verbosity=2)
