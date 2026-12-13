"""Real timed host subprocesses, never a programmer, sound device or MCU.

All fabricated readback/snapshot bytes are HOST FIXTURES under TemporaryDirectory;
they are not hardware evidence. No audio or other external service is involved.
"""
from pathlib import Path
import contextlib
import io
import json
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R/'tools'))
import b2_hardware as hw


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.session=self.root/'HOST_FIXTURE_CAPTURES'
        self.session.mkdir()
        parent=json.loads((R/'docs/testing/evidence/B_LITE/BRIDGE_UART_RECOVERY/software_20261213_01/final_manifest.json').read_text())
        self.layout=parent['profiles']['powered']['snapshot']
        self.image=self.root/'HOST_FIXTURE_IMAGE.bin';self.image.write_bytes(b'HOST TEST ONLY: NOT FIRMWARE')
        self.manifest=self.root/'HOST_FIXTURE.json'
        self.manifest.write_text(json.dumps({'profiles':{'powered':{
            'artifacts':[{'path':str(self.image),'bytes':self.image.stat().st_size,'sha256':hw.sha(self.image)}],
            'snapshot':self.layout}}}))
        self.config=self.root/'fixture_config.json';self.configure()
        self.cli=self.root/'HOST_FIXTURE_PROGRAMMER.py'
        self.cli.write_text('#!'+sys.executable+'\n'+'''
import json,pathlib,sys,time
root=pathlib.Path(__file__).parent
cfg=json.loads((root/'fixture_config.json').read_text())
args=sys.argv[1:]
print('HOST FIXTURE ONLY; no hardware accessed',flush=True)
if cfg['native_error']:
    print('ST-LINK error (DEV_USB_COMM_ERR)',flush=True)
    raise SystemExit(1)
request=root/'request.txt'
if '-u' in args:
    time.sleep(cfg['identity_delay'])
    data=(root/'HOST_FIXTURE_IMAGE.bin').read_bytes()
    pathlib.Path(args[-1]).write_bytes(b'BAD HOST FIXTURE' if cfg['bad_readback'] else data)
elif '-w32' in args:
    i=args.index('-w32');request.write_text(str(int(args[i+2],0)))
elif '-r32' in args:
    time.sleep(cfg['snapshot_delay'])
    i=args.index('-r32');address=int(args[i+1],0)
    ack=int(request.read_text()) if request.exists() else 0
    if address==cfg['layout']['addresses']['g_b2_snapshot_request']:words=[ack]
    else:
        values={'version':0xB2000003,'profile':2,'output_inhibited':1,'ack':ack,'tick':12345}
        words=[values.get(name,0) for kind,name in cfg['layout']['fields']]
    for offset in range(0,len(words),8):
        print(f'0x{address+offset*4:08X} : '+' '.join(f'{v:08X}' for v in words[offset:offset+8]))
else:raise SystemExit('Unexpected fixture operation')
''');self.cli.chmod(0o700)
    def configure(self,identity=0,snapshot=0,native_error=False,bad_readback=False):
        self.config.write_text(json.dumps({'identity_delay':identity,'snapshot_delay':snapshot,'layout':self.layout,
                                          'native_error':native_error,'bad_readback':bad_readback}))
    def run_capture(self,handler,startup=False,seconds=3):
        args=['hardware','--capture','--phase','powered','--manifest',str(self.manifest),
              '--session',str(self.session),'--stlink','HOST_FIXTURE_ONLY','--seconds',str(seconds),'--interval','0.05','--quiet']
        if startup:args+=['--startup-vm-off-confirmed']
        with patch.object(sys,'argv',args),patch.object(hw,'programmer_cli',return_value=self.cli),contextlib.redirect_stdout(io.StringIO()):
            hw.main(handler)
    def saved(self):
        p,=self.session.glob('capture_*/manifest.json')
        return json.loads(p.read_text())
    def test_old_five_second_identity_limit_reproduces_real_subprocess_timeout(self):
        self.configure(identity=6)
        with self.assertRaisesRegex(RuntimeError,'identity_read \\(5s\\)'):
            self.run_capture(lambda *a:self.fail('No snapshot/cue after identity timeout'))
        m=self.saved();self.assertEqual(m['samples'],0);self.assertIsNone(m['firmware_identity'])
        self.assertEqual(len(m['commands']),1);c=m['commands'][0]
        self.assertTrue(c['timeout']);self.assertEqual(c['timeout_s'],5);self.assertGreaterEqual(c['elapsed_s'],5)
        self.assertEqual(c['argv'][0],str(self.cli));self.assertIsNone(m['timing']['capture_elapsed_s'])
    def test_slow_identity_does_not_consume_capture_budget(self):
        self.configure(identity=6);events=[]
        def handler(event,out,run):
            events.append(event)
            return False if len(events)==2 else None
        self.run_capture(handler,startup=True)
        self.assertEqual(len(events),2)
        m=self.saved();self.assertEqual(m['firmware_identity']['sha256'],hw.sha(self.image))
        self.assertGreaterEqual(m['timing']['setup_elapsed_s'],6)
        self.assertLess(m['timing']['capture_elapsed_s'],3)
        self.assertLess(events[0]['host_elapsed_s'],3)
        self.assertEqual(m['commands'][0]['timeout_s'],30)
        self.assertTrue(all(c['timeout_s']==5 for c in m['commands'][1:]))
        self.assertTrue(all(c['exit_code']==0 and c['argv'][0]==str(self.cli) for c in m['commands']))
    def test_snapshot_timeout_stays_five_seconds_with_VM_OFF_startup_option(self):
        self.configure(snapshot=6)
        with self.assertRaisesRegex(RuntimeError,'snapshot \\(5s\\)'):
            self.run_capture(lambda *a:self.fail('No cue on failed initial snapshot request'),startup=True)
        m=self.saved();self.assertIsNotNone(m['firmware_identity']);self.assertEqual(m['samples'],0)
        self.assertEqual(m['commands'][-1]['stage'],'snapshot')
        self.assertEqual(m['commands'][-1]['timeout_s'],5)
        self.assertTrue(m['commands'][-1]['timeout'])
    def test_expired_capture_budget_cannot_deliver_a_late_operator_cue(self):
        self.configure(snapshot=0.4)
        with self.assertRaisesRegex(RuntimeError,'Host capture deadline expired'):
            self.run_capture(lambda *a:self.fail('No late operator cue after capture deadline'),startup=True,seconds=0.2)
        m=self.saved();self.assertEqual(m['samples'],1)
        self.assertTrue(all(c['exit_code']==0 for c in m['commands']))
        self.assertNotIn('CLI deadline exceeded',m['status'])
    def test_startup_attestation_cannot_extend_programming_or_flash(self):
        args=['hardware','--flash','--phase','powered','--manifest',str(self.manifest),'--startup-vm-off-confirmed']
        with patch.object(sys,'argv',args),patch.object(hw,'programmer_cli') as cli,contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit):
            hw.main()
        cli.assert_not_called()
    def test_native_USB_error_is_not_timeout_and_never_delivers_a_cue(self):
        self.configure(native_error=True)
        with self.assertRaisesRegex(RuntimeError,'ST-LINK USB communication failed \\(DEV_USB_COMM_ERR\\)'):
            self.run_capture(lambda *a:self.fail('No cue before valid identity'),startup=True)
        m=self.saved();self.assertEqual(m['samples'],0);self.assertIsNone(m['firmware_identity'])
        c=m['commands'][0];self.assertEqual(c['exit_code'],1);self.assertFalse(c.get('timeout',False))
        self.assertEqual(c['timeout_s'],30);self.assertNotIn('CLI deadline exceeded',m['status'])
    def test_bad_identity_readback_still_fails_SHA256_before_a_cue(self):
        self.configure(bad_readback=True)
        with self.assertRaisesRegex(AssertionError,'Firmware readback mismatch'):
            self.run_capture(lambda *a:self.fail('No cue on wrong identity'),startup=True)
        m=self.saved();self.assertEqual(m['samples'],0);self.assertIsNone(m['firmware_identity'])
        self.assertEqual(m['commands'][0]['exit_code'],0)


if __name__=='__main__':unittest.main()
