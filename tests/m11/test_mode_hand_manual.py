"""Manual connector + exact phase orchestration on synthetic flash; zero hardware IO."""
import contextlib,importlib.util,io,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import resume_m11_hand_manual as m
spec=importlib.util.spec_from_file_location('manual_phase_fixture',R/'tests/m11/test_mode_hand_phase_resume.py')
f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)

class Port:
    def __init__(self,hw,**kw):
        assert kw==dict(port=None,baudrate=115200,timeout=3,exclusive=True,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)
        self.hw=hw;self.baudrate=115200;self.bytesize=8;self.parity='N';self.stopbits=1
        self.xonxoff=self.rtscts=self.dsrdtr=False;self.closed=False
    def open(self):
        assert self.port==m.d.PORT['hand'] and not self.dtr and not self.rts
        self.hw.events.append('open')
    def close(self):self.closed=True;self.hw.events.append('close')
    def get_settings(self):return dict(baudrate=self.baudrate,bytesize=8,parity='N',stopbits=1,xonxoff=False,rtscts=False,dsrdtr=False)

class Chip(f.Chip):
    USES_MAGIC_VALUE=True;MAGIC_VALUE=0x00f01d83;sync_stub_detected=False
    def __init__(self,port,baud):
        assert baud==115200
        super().__init__(port.hw);self._port=port;self.hw.connections+=1;self.hw.events.append('loader')
    def connect(self,**kw):
        assert kw==dict(mode='no_reset',attempts=1,detecting=True)
        self.hw.events.append('no_reset')
        if self.case=='sync_error':raise RuntimeError('No serial data received')
        self.sync_stub_detected=self.case=='stale_stub'
    def _post_connect(self):self.hw.events.append('post_connect')
    def read_reg(self,address):
        self.hw.events.append('magic');return 0 if self.case=='wrong_magic' else self.MAGIC_VALUE
    def read_mac(self):
        self.hw.events.append(('MAC',self._port.baudrate))
        return bytes.fromhex('000000000001' if self.case=='wrong_MAC_after_baud' and self._port.baudrate==19200 else m.d.MAC['hand'].replace(':',''))
    def change_baud(self,baud):
        assert baud==19200;self.hw.events.append('change_baud');self._port.baudrate=baud
    def get_security_info(self,*a):raise AssertionError('No generic chip autodetection')
    def get_chip_id(self,*a):raise AssertionError('No generic chip autodetection')

class Hardware(f.Hardware,m.Hardware):
    def __init__(self,*a,**kw):super().__init__(*a,**kw);self.events=[]
    def fresh_rom(self):
        modules=m.d.modules()
        with patch('serial.Serial',side_effect=lambda **kw:Port(self,**kw)),patch.object(m.d,'modules',return_value=(*modules[:3],Chip)):
            return m.Hardware.fresh_rom(self)

class Tests(unittest.TestCase):
    def setUp(self):
        self.td=tempfile.TemporaryDirectory(dir=R/'.m11-deps');self.addCleanup(self.td.cleanup);self.root=Path(self.td.name)
    def invoke(self,name,source=None,case='normal',physical=None,readonly=False,fail=False,response=''):
        made=[];prompts=[];p=self.root/name
        def factory(stage,image,records):
            h=Hardware(stage,image,records,case,physical,readonly);made.append(h);return h
        def prompt(s):
            if 'thả BOOT và EN' in s:
                made[-1].events.append('manual_action');prompts.append(s)
                if response=='EOF':raise EOFError()
                if response=='DENY_SECOND':return 'NO' if len(prompts)==2 else ''
                return response
            return ''
        args=['deploy','--session',str(p)]+(['--resume-from',str(source)] if source else [])
        with patch('serial.Serial',side_effect=AssertionError('No actual serial')),patch.object(m.phase.BASE,'connect',side_effect=AssertionError('No auto-reset connector')),patch.object(m.phase.old.mode.paired,'Hardware',side_effect=AssertionError('No STM32/Bridge IO')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
            if fail:
                with self.assertRaises((RuntimeError,EOFError)):m.main(args,hw_factory=factory,prompt=prompt)
            else:self.assertEqual(m.main(args,hw_factory=factory,prompt=prompt),0)
        return p,made[0],prompts
    def test_complete_manual_every_group_and_writer_handoff_preserves110_and_neighbors(self):
        p,h,prompts=self.invoke('complete')
        self.assertEqual(h.connections,len(prompts));self.assertEqual(len(prompts),21)
        self.assertEqual(h.group_reconnects,19)
        self.assertEqual([a for phase,a,n in h.calls if phase=='before_span'][0],0x6e000)
        self.assertEqual(len([a for phase,a,n in h.calls if phase=='before_span']),99)
        self.assertEqual(h.events[:7],['open','manual_action','loader','no_reset','magic','post_connect',('MAC',115200)])
        for q in (p/'hand_stage/hand').glob('rom_connect_*.json'):
            v=m.d.load(q);self.assertFalse(v['automatic_fallback']);self.assertEqual(v['reset_sequences'],0)
            self.assertEqual(v['MAC_19200'],m.d.MAC['hand']);self.assertEqual(v['status'],'ROM115200_TO19200_IDENTITY_PASS')
        self.assertTrue(m.phase.old.acceptance(p,m.phase.old.inputs(),True))
        self.assertEqual(h.flash[:0x10000]+h.flash[0x10000+len(h.candidate):],h.before[:0x10000]+h.before[0x10000+len(h.candidate):])
    def test_failed_sync_identity_or_manual_input_never_reads_writes_or_resets(self):
        for case,response in [('sync_error',''),('stale_stub',''),('wrong_magic',''),('wrong_MAC_after_baud',''),('normal','NO'),('normal','EOF')]:
            with self.subTest(case=case,response=response):
                p,h,prompts=self.invoke(case+response,case=case,response=response,fail=True)
                self.assertEqual(len(prompts),1);self.assertFalse(h.calls)
                self.assertFalse(any(x[0]=='erase' for x in h.trace));self.assertNotIn(('app_reset',),h.trace)
                self.assertEqual(h.events[-1],'close');self.assertLessEqual(h.events.count('no_reset'),1)
                self.assertFalse(m.d.load(p/'hand_stage/hand/result.json')['write_may_have_occurred'])
    def test_declined_group_reconnect_stops_after16_reads_without_write_or_auto_reset(self):
        p,h,prompts=self.invoke('cancel_group',response='DENY_SECOND',fail=True)
        self.assertEqual(len(prompts),2);self.assertEqual(len(h.calls),16)
        self.assertEqual(h.calls[0][1],0x6e000);self.assertEqual(h.connections,1)
        self.assertFalse(any(x[0]=='erase' for x in h.trace));self.assertNotIn(('app_reset',),h.trace)
        self.assertFalse(m.d.load(p/'hand_stage/hand/result.json')['write_may_have_occurred'])
        with patch.object(m.phase,'header',m.header):
            ctx=m.phase.load_resume(p,m.phase.old.inputs()['hand'],856064,True)
        self.assertEqual(len(ctx['records']),126)
    def test_after_write_failure_resumes_manual_readonly_no_second_write(self):
        p,h,_=self.invoke('post_error',case='after_transport',fail=True)
        q,k,_=self.invoke('post_done',source=p,physical=h.flash,readonly=True)
        self.assertEqual([a for phase,a,n in k.calls if phase=='after_span'][0],0x3000)
        self.assertFalse(any(x[0]=='erase' for x in k.trace));self.assertIn(('app_reset',),k.trace)
        self.assertTrue(m.phase.old.acceptance(q,m.phase.old.inputs(),True))
        pin=m.d.load(p/'pins.json');pin['manual_connector_sha256']='wrong';m.d.save(p/'pins.json',pin)
        with patch.object(m.phase,'header',m.header),self.assertRaisesRegex(RuntimeError,'Manual connector provenance'):
            m.phase.load_resume(p,m.phase.old.inputs()['hand'],856064,True)
    def test_plan_checks_history_cache_and_no_IO(self):
        with patch('serial.Serial',side_effect=AssertionError('No hardware')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(m.main(['plan']),0)
        self.assertEqual(len(m.phase.load_resume(m.SOURCE,m.phase.old.inputs()['hand'],856064)['records']),110)

if __name__=='__main__':unittest.main(verbosity=2)
