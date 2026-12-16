"""Pure file/byte-stream tests. Never opens serial, SWD, mic or UDP."""
import copy,datetime,importlib.util,json,sys,tempfile,unittest
from pathlib import Path
# Resolve repository explicitly so the test does not depend on caller cwd.
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
N=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_continue_20261216_01'
sys.path.insert(0,str(N))
import session_support as g
ACK=b'MODE_RESULT request=1 outcome=10 selected=4 state=0 session=1234567890abcdef\r\n'

def row(tick=10000):
    r=json.loads((N/'compatibility.json').read_text())
    s={name:0 for _,name in r['schema_snapshot']['fields']};d={name:0 for _,name in r['schema_diagnostics']['fields']}
    s.update(version=0xB2000003,profile=2,initialized=1,feedback_valid=1,output_inhibited=1,stationary_ms=200,tick=tick,ack=9)
    d.update(version=0xB2D20002,ack=9,selected=4)
    return dict(host_utc=g.utc(),snapshot=s,diagnostics=d)

class Gates(unittest.TestCase):
    def test_nmcli_formats(self):
        for x in ['disable','disabled','2','2 (disable)','2 (disabled)',' disable\n']:self.assertTrue(g.powersave_disabled(x),x)
        for x in ['default','0','1','3','enable','20','2 garbage']:self.assertFalse(g.powersave_disabled(x),x)
    def test_pre_ack_fragments_not_reset_counts(self):
        c=g.ConsoleGuard();c.feed(b'\xff'+b'rst:ets Jul 29 2019\r\n'*41+b'rst:0x1 (POWERON_RESET)\n')
        self.assertIsNone(c.ack);c.command_sent();self.assertEqual(c.feed(ACK)['selected'],4)
    def test_ack_fragmented_every_byte(self):
        c=g.ConsoleGuard();c.command_sent()
        for b in ACK:c.feed(bytes([b]))
        self.assertEqual(c.ack_end,len(ACK));self.assertEqual(c.ack['outcome'],10)
    def test_no_historical_ack_reuse(self):
        c=g.ConsoleGuard();c.feed(ACK);self.assertIsNone(c.ack);c.command_sent();self.assertIsNone(c.feed(b'Listening\n'))
    def test_post_ack_boot_same_chunk(self):
        c=g.ConsoleGuard();c.command_sent()
        with self.assertRaises(g.StopSession):c.feed(ACK+b'rst:0x1 (POWERON_RESET)\n')
    def test_post_ack_fragmented_reset(self):
        c=g.ConsoleGuard();c.command_sent();c.feed(ACK);c.feed(b'r')
        with self.assertRaises(g.StopSession):c.feed(b'st:0x1')
    def test_pre_ack_panic(self):
        c=g.ConsoleGuard()
        with self.assertRaises(RuntimeError):c.feed(b'Guru Meditation Error:')
    def test_wrong_image(self):
        c=g.ConsoleGuard()
        with self.assertRaises(g.StopSession):c.feed(b'ELF file SHA256: deadbeef\n')
    def test_mode_loss(self):
        c=g.ConsoleGuard();c.command_sent();c.feed(ACK)
        with self.assertRaises(g.StopSession):c.feed(ACK.replace(b'selected=4',b'selected=1'))
    def test_refused_ack(self):
        c=g.ConsoleGuard();c.command_sent()
        with self.assertRaises(g.StopSession):c.feed(ACK.replace(b'outcome=10',b'outcome=9'))
    def test_partial_vs_malformed_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'x';p.write_bytes(b'{"ok":1}\n{"incomplete":');self.assertEqual(g.complete_rows(p),[{'ok':1}])
            p.write_bytes(b'{bad}\n')
            with self.assertRaises(json.JSONDecodeError):g.complete_rows(p)
    def test_output_fault_mode_and_schema(self):
        original=row();g.check_sample(original)
        for section,key,value in [('snapshot','ccr1',1),('snapshot','pi_enabled_mask',3),('snapshot','first_valid',1),('snapshot','icr_fault',1),('snapshot','command',2),('diagnostics','selected',1),('diagnostics','ack',8)]:
            r=copy.deepcopy(original);r[section][key]=value
            with self.assertRaises(g.StopSession,msg=key):g.check_sample(r)
    def test_forward_permission_not_idle_permission(self):
        r=row();r['snapshot'].update(command=1,authorized=1,intent=5,drive_permit=1,stby=1,ccr1=160,ccr2=160,pi_enabled_mask=3,output_inhibited=0)
        with self.assertRaises(g.StopSession):g.check_sample(r)
        g.check_sample(r,allow_forward=True)
    def make_live(self,p):
        (p/'capture').mkdir();(p/'console_live.json').write_text(json.dumps(dict(host_utc=g.utc(),ACK=True)))
        (p/'mode_results.jsonl').write_text(json.dumps(dict(outcome=10,selected=4,state=0)))
        (p/'capture/snapshots.jsonl').write_text(''.join(json.dumps(row(t))+'\n' for t in range(4000,10001,500)))
    def test_fresh_existing_five_second_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);self.make_live(p);self.assertEqual(g.admit(p),10000)
    def test_stale_telemetry(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);self.make_live(p);r=row();r['host_utc']='2000-01-01T00:00:00+00:00'
            (p/'capture/snapshots.jsonl').write_text(json.dumps(r)+'\n')
            with self.assertRaises(g.StopSession):g.live(p)
    def test_ended_or_aborted_console(self):
        for filename in ['ABORT.json','console_ended.json']:
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp);self.make_live(p);(p/filename).write_text('{}')
                with self.assertRaises(g.StopSession):g.live(p)
    def test_first_abort_cause_retained(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);g.latch(p,'B','reset');before=(p/'ABORT.json').read_bytes();g.latch(p,'A','stale')
            self.assertEqual((p/'ABORT.json').read_bytes(),before)
    def test_old_console_replay(self):
        p=R/'docs/testing/evidence/B_LITE/hardware/m9_2_voice/voice_pc_checkpoint_vmoff_20261216_01/console_60ib9iyb.log'
        raw=p.read_bytes();cut=raw.index(b' LOCAL_TX');cut=raw.index(b'\n',cut)+1
        c=g.ConsoleGuard();c.feed(raw[:cut]);c.command_sent()
        for offset in range(cut,len(raw),13):c.feed(raw[offset:offset+13])
        self.assertEqual(c.ack['session'],'db640a10ca96e756')


class Launcher(unittest.TestCase):
    def setup_fake(self,p):
        import run_pc
        (p/'pc/udp_stop').mkdir(parents=True)
        (p/'pc/udp_stop/result.json').write_text('{"operator_review":"PASS"}')
        return run_pc
    def test_direct_tty_normal_mic_exit(self):
        import io,os
        from unittest.mock import patch,MagicMock
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.setup_fake(p);child=MagicMock();child.poll.side_effect=[None,0,0];child.returncode=0
            with patch.object(m,'P',p),patch.object(m,'admit'),patch.object(m,'live'),patch.object(m.time,'sleep'),patch.object(m,'open',side_effect=lambda *a,**kw:io.StringIO('PASS\n'),create=True),patch.object(m.subprocess,'Popen',return_value=child) as spawn,patch.object(sys,'argv',['run_pc.py','mic_idle']),patch.dict(os.environ,VOICE_WHISPER_CLI='/fake/whisper',VOICE_MODEL='/fake/model'):
                m.main()
            self.assertIsNone(spawn.call_args.kwargs['stdout']);self.assertIn('--event-log',spawn.call_args.args[0]);self.assertFalse((p/'ABORT.json').exists())
            self.assertEqual(json.loads((p/'pc/mic_idle/result.json').read_text())['operator_review'],'PASS')
    def test_live_abort_interrupts_existing_child(self):
        import io,os,signal
        from unittest.mock import patch,MagicMock
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=self.setup_fake(p);child=MagicMock();child.poll.return_value=None;child.returncode=2
            with patch.object(m,'P',p),patch.object(m,'admit'),patch.object(m,'live',side_effect=g.StopSession('post-ACK reset')),patch.object(m,'open',return_value=io.StringIO(),create=True),patch.object(m.subprocess,'Popen',return_value=child),patch.object(sys,'argv',['run_pc.py','mic_idle']),patch.dict(os.environ,VOICE_WHISPER_CLI='/fake/whisper',VOICE_MODEL='/fake/model'):
                with self.assertRaises(SystemExit):m.main()
            child.send_signal.assert_called_once_with(signal.SIGINT);child.wait.assert_called_once_with(timeout=6)
            self.assertTrue((p/'ABORT.json').exists());self.assertFalse((p/'pc/mic_idle/result.json').exists())
    def test_no_second_attempt_or_unreviewed_stage(self):
        import run_pc as m
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with patch.object(m,'P',p),patch.object(m.subprocess,'Popen') as spawn,patch.object(sys,'argv',['run_pc.py','forward']):
                with self.assertRaises(FileNotFoundError):m.main()
                spawn.assert_not_called()

if __name__=='__main__':unittest.main(verbosity=2)

