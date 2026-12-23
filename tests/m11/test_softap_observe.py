"""Small correlated observation; exact main uses only fake hardware."""
import contextlib,io,json,sys,tempfile,unittest
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
import observe_m11_softap_once as m

class Fake:
    def __init__(self,case='normal'):
        self.t=0.;self.opens=0;self.closes=0;self.case=case;self.sent=set();self.reads=[]
    def now(self):return self.t
    def sleep(self,n):self.t+=n
    def preflight(self):
        if self.case=='busy':raise RuntimeError('Busy device')
        return dict(expected_by_path='/dev/MOCK_BRIDGE',resolved='/dev/MOCK_BRIDGE')
    def interface(self):return 'MOCK_WIFI'
    def settings(self,s):return dict(baudrate=115200,bytesize=8,parity='N',DTR_requested=False,RTS_requested=False)
    def presence(self,usb):return dict(expected_by_path=True,resolved=True)
    def open(self):
        self.opens+=1
        if self.case=='open_failure':raise RuntimeError('Cannot open')
        self.open_at=self.t
        return self
    def read(self,n):
        self.reads.append(self.t)
        age=self.t-self.open_at
        if self.case=='disconnect' and age>12:raise OSError('USB disconnected')
        for k,at,raw in [(0,0,b'\xfftruncated rst:0x1 (POWERON_RESET)\r\n'),(1,1,b'I (900) bridge_trace: BT_READY export=1\r\n'),(2,9,b'partial')]:
            if age>=at and k not in self.sent:self.sent.add(k);return raw
        return b''
    def close(self):self.closes+=1
    def scan(self,p,name,interface,pump):
        m.event(p,'MOCK_scan_start',name=name)
        for _ in range(20):pump();self.sleep(.1)
        (p/(name+'.txt')).write_text(name+' MOCK_ONLY\n')
        m.event(p,'MOCK_scan_end',name=name)
        return dict(exit=0,timed_out=False,ssid_seen=name=='port_held_open')

class Tests(unittest.TestCase):
    def run_main(self,case='normal',error=False):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup)
        root=Path(td.name);hw=Fake(case)
        with patch.object(m,'ROOT',root),patch.object(m,'Hardware',return_value=hw),patch('builtins.input',return_value=''),contextlib.redirect_stdout(io.StringIO()):
            if error:
                with self.assertRaises((RuntimeError,OSError)):m.main()
            else:m.main()
        p=next((root/'docs/testing/evidence/B_LITE/hardware/m11').iterdir())
        return p,hw,json.loads((p/'result.json').read_text())
    def test_exact_main_one_descriptor_raw_partial_settings_and_scan_boundaries(self):
        p,h,r=self.run_main();self.assertEqual((h.opens,h.closes),(1,1))
        self.assertGreaterEqual(h.t-h.open_at,22);self.assertEqual(r['UART_TX_bytes'],0)
        self.assertEqual(r['explicit_resets'],0);self.assertNotIn('PASS',r['status'])
        events=[json.loads(x) for x in (p/'events.jsonl').read_text().splitlines()]
        kinds=[v['kind'] for v in events]
        self.assertLess(kinds.index('serial_open_end'),kinds.index('serial_close_begin'))
        self.assertGreaterEqual(kinds.count('serial_settings'),4)
        self.assertIn('final_partial_line',kinds)
        self.assertEqual((p/'bridge.bin').read_bytes(),b'\xfftruncated rst:0x1 (POWERON_RESET)\r\nI (900) bridge_trace: BT_READY export=1\r\npartial')
        self.assertTrue(r['port_held_open']['ssid_seen']);self.assertFalse(r['after_close']['ssid_seen'])
    def test_serial_disconnect_closes_once_and_never_reopens(self):
        p,h,r=self.run_main('disconnect',True)
        self.assertEqual((h.opens,h.closes),(1,1));self.assertEqual(r['status'],'CAPTURE_FAILED')
        self.assertTrue((p/'bridge.bin').exists());self.assertNotIn('after_close',r)
    def test_busy_or_open_error_stops_no_retry(self):
        for case in ('busy','open_failure'):
            with self.subTest(case=case):
                p,h,r=self.run_main(case,True);self.assertLessEqual(h.opens,1)
                self.assertEqual(r['status'],'CAPTURE_FAILED');self.assertNotIn('after_close',r)
    def test_real_scan_argv_and_receive_pumping_with_fake_process(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);h=Fake();calls=[];pumps=[]
            class Process:
                returncode=None
                def __init__(self,argv,stdout,stderr):
                    calls.append(argv);self.n=0
                    stdout.write(b'IN-USE SSID BSSID CHAN SIGNAL\n       wheelchair-b-lite 38:3E:51:CB:11:DD 6 88\n')
                def poll(self):
                    self.n+=1
                    if self.n>3:self.returncode=0
                    return self.returncode
                def wait(self,timeout):self.returncode=0
                def terminate(self):raise AssertionError('No timeout')
                def kill(self):raise AssertionError('No hung process')
            with patch.object(m.subprocess,'Popen',Process):
                r=m.Hardware.scan(h,p,'held','MOCK_WIFI',lambda:pumps.append(h.now()))
            self.assertTrue(r['ssid_seen']);self.assertTrue(r['bssid_seen']);self.assertEqual(r['exit'],0);self.assertTrue(pumps)
            self.assertEqual(calls[0][-4:],['ifname','MOCK_WIFI','--rescan','yes'])
    def test_open_115200_once_no_baud_edge_flush_write_or_reset(self):
        calls=[]
        class Serial:
            def __init__(self,**kw):calls.append(('construct',kw));self.kw=kw
            def open(self):
                self.assertions=(self.dtr is False and self.rts is False)
                if not self.assertions:raise AssertionError('Control lines must be requested before open')
                calls.append(('open',self.port))
            def fileno(self):return -123
            def close(self):calls.append(('close',))
        with patch.dict(sys.modules,serial=SimpleNamespace(Serial=Serial)),patch('termios.tcgetattr',return_value=[0,0,0,0,0,0,[]]),patch('termios.tcsetattr'),patch.object(m.rx,'serial_settings',return_value={}):
            port=m.open_bridge();port.close()
        self.assertEqual([x[0] for x in calls],['construct','open','close'])
        self.assertEqual(calls[0][1]['baudrate'],115200);self.assertIsNone(calls[0][1]['port'])
        self.assertIn('usb-0:2:',calls[1][1])
    def test_EOF_before_attestation_does_not_construct_hardware(self):
        with patch('builtins.input',side_effect=EOFError),patch.object(m,'Hardware',side_effect=AssertionError('No IO')):
            with self.assertRaises(EOFError):m.main()
if __name__=='__main__':unittest.main()
