"""One manual Bridge ROM115200→38400 path; all serial/ROM IO fake."""
from pathlib import Path
import contextlib,io,json,os,sys,tempfile,unittest
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import deploy_m11_candidate as m
os.environ["ESPTOOL_CFGFILE"]=str(m.f.CFG)  # Before the first installed SDK import.

class Tests(unittest.TestCase):
    def connection(self,case='normal'):
        td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(td.cleanup)
        p=Path(td.name);(p/'bridge').mkdir();calls=[]
        class Port:
            baudrate=115200;bytesize=8;parity='N';stopbits=1;xonxoff=False;rtscts=False;dsrdtr=False
            def __init__(self,**kw):
                self.closed=False;calls.append(('serial',kw));assert kw['baudrate']==115200 and kw['exclusive']
            def open(self):calls.append(('open',self.port))
            def close(self):self.closed=True;calls.append(('close',))
            def get_settings(self):return dict(baudrate=self.baudrate,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        port=Port(baudrate=115200,exclusive=True);calls.clear()
        class Chip:
            CHIP_NAME='ESP32';USES_MAGIC_VALUE=True;MAGIC_VALUE=0x00f01d83
            sync_stub_detected=case=='stub'
            def __init__(self,p,baud):self._port=p;self.n=0;calls.append(('loader',baud))
            def connect(self,**kw):
                calls.append(('connect',kw));assert kw==dict(mode='no_reset',attempts=1,detecting=True)
                if case=='stream':raise RuntimeError('Serial stream stopped')
            def read_reg(self,addr):calls.append(('magic',addr));return 0 if case=='wrong_chip' else self.MAGIC_VALUE
            def _post_connect(self):calls.append(('post_connect',))
            def read_mac(self):
                self.n+=1;calls.append(('MAC',self._port.baudrate))
                wrong=case=='wrong_MAC' or (case=='wrong_MAC_after_baud' and self.n==2)
                return bytes.fromhex('000000000001' if wrong else '383e51cb11dc')
            def change_baud(self,baud):calls.append(('change_baud',baud));self._port.baudrate=baud
            def get_security_info(self,*a):raise AssertionError('Generic security-info probe forbidden')
            def run_stub(self):raise AssertionError('No stub/write before connector returns PASS')
        module=SimpleNamespace(ESPLoader=SimpleNamespace(CHIP_DETECT_MAGIC_REG_ADDR=0x40001000))
        hw=m.Hardware(p,'manual',lambda _:'',38400)
        self.assertEqual(hw.baud,115200)
        with patch('serial.Serial',return_value=port),patch.object(m.d,'modules',return_value=(None,None,module,Chip)),contextlib.redirect_stdout(io.StringIO()):
            if case=='normal':chip=hw.connect('bridge');self.assertEqual(hw.settings(chip)['baudrate'],38400)
            else:
                with self.assertRaises(RuntimeError):hw.connect('bridge')
        return p,port,calls
    def test_exact_manual_115200_magic_MAC_baud_MAC_order(self):
        p,port,calls=self.connection()
        self.assertEqual([c[0] for c in calls],['open','loader','connect','magic','post_connect','MAC','change_baud','MAC'])
        self.assertEqual([c for c in calls if c[0]=='MAC'],[('MAC',115200),('MAC',38400)])
        r=json.loads((p/'bridge/connection.json').read_text());self.assertEqual(r['stage'],'ROM_IDENTITY_PASS');self.assertFalse(r['automatic_fallback']);self.assertEqual(r['reset_sequences'],0)
        self.assertEqual(r['opened_settings']['baudrate'],115200);self.assertEqual(r['bulk_settings']['baudrate'],38400)
    def test_wrong_chip_MAC_stub_stream_or_changed_identity_stops_without_write(self):
        for case in ('wrong_chip','wrong_MAC','stub','stream','wrong_MAC_after_baud'):
            with self.subTest(case=case):
                p,port,calls=self.connection(case);self.assertTrue(port.closed);self.assertEqual(sum(c[0]=='connect' for c in calls),1)
                if case!='wrong_MAC_after_baud':self.assertNotIn(('change_baud',38400),calls)
                r=json.loads((p/'bridge/connection.json').read_text());self.assertIn('error',r);self.assertFalse(r['flash_IO'])
    def test_Hand_access_blocked_before_serial(self):
        h=m.Hardware(Path('/tmp/MOCK_ONLY'),'manual',lambda _:'',38400)
        with patch('serial.Serial',side_effect=AssertionError('No port access')):
            with self.assertRaisesRegex(RuntimeError,'Bridge-only'):h.connect('hand')
    def test_actual_installed_sync_flag_skips_generic_probe_only(self):
        _,_,loader,rom=m.d.modules();chip=object.__new__(rom)
        chip._port=SimpleNamespace(name='/dev/MOCK_ONLY');chip._construct_reset_strategy_sequence=lambda mode:(None,)
        calls=[];chip._connect_attempt=lambda *args:calls.append(args) or None
        chip.get_chip_id=lambda:(_ for _ in ()).throw(AssertionError('Generic chip ID must not be called'))
        chip.get_security_info=chip.get_chip_id
        with contextlib.redirect_stdout(io.StringIO()):loader.ESPLoader.connect(chip,mode='no_reset',attempts=1,detecting=True)
        self.assertEqual(len(calls),1);self.assertEqual(rom.MAGIC_VALUE,0x00f01d83)
