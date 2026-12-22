"""Focused passive-observer checks. No ports, debugger or motor hardware."""
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import observe_hand_final_powered as o


def pair(tick,command=1,active=True):
    v=o.inputs();s={name:0 for _,name in v['snapshot']['fields']}
    s.update(version=v['snapshot']['version'],profile=2,tick=tick,initialized=1,feedback_valid=1,
             start_ms=1000,session_hi=1,session_lo=2,intent=3 if active else 0,generation=4,starts=1,icr_starts=1,
             command=command if active else 0,stationary_ms=200,icr_state=2 if active else 1,
             authorized=int(active),drive_permit=int(active),stby=int(active),
             pi_enabled_mask=3 if active else 0,output_inhibited=int(not active))
    h={name:0 for _,name in v['hand_diagnostics']['fields']}
    h.update(selected=1,accepted_live=1,packet_session_hi=1,packet_session_lo=2,
             accepted_rx_at=(tick-10)&0xffffffff,accepted_beacon=(tick-20)&0xffffffff,
             control=int(active),released=1,flags=7 if active else 1,command=command if active else 0)
    return s,h


class Tests(unittest.TestCase):
    def test_binding_current_packet_freshness_and_wrap(self):
        s,h=pair(10,active=False)
        s['sequence']=h['seq']=42;h.update(packet_hand_lo=1,packet_bridge_lo=2,
            received_at=(h['accepted_rx_at']-1)&0xffffffff,received_beacon=h['accepted_beacon'])
        self.assertTrue(o.released_hand_proof(s,h))
        for change in ({'accepted_live':0},{'flags':5},{'packet_bridge_lo':0},
                       {'received_beacon':1},{'seq':41},{'packet_session_hi':9},
                       {'accepted_rx_at':(s['tick']-200)&0xffffffff},
                       {'accepted_beacon':(s['tick']-160)&0xffffffff}):
            with self.subTest(change=change):
                self.assertFalse(o.released_hand_proof(s,{**h,**change}))

    def test_exact_binding_branch_no_serial_network_or_actuation(self):
        def row(tick,seq,selected=1):
            s,h=pair(tick,active=False)
            s['sequence']=h['seq']=seq;h.update(accepted=seq,selected=selected,
                packet_hand_lo=1,packet_bridge_lo=2,received_at=h['accepted_rx_at'],received_beacon=h['accepted_beacon'])
            return s,h
        for case,expected in (('VOICE_to_HAND',0),('already_HAND',0),('output',1),
                              ('new_START',1),('new_UART_error',1),('stale',1),('timeout',1),
                              ('same_seq',1),('identity_changed',1),('transport',1)):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as directory:
                first=row(1000,1,4 if case=='VOICE_to_HAND' else 1)
                second=row(1300,2);third=row(1600,3)
                if case=='output':second[0]['stby']=1
                if case=='new_START':second[0]['starts']+=1
                if case=='new_UART_error':second[0]['uart_errors']+=1
                if case=='stale':
                    for s,h in (second,third):h['accepted_rx_at']=(s['tick']-200)&0xffffffff
                if case=='same_seq':second[1]['seq']=third[1]['seq']=1
                if case=='identity_changed':
                    second[1]['packet_bridge_lo']=3;third[1]['packet_bridge_lo']=4
                rows=[first,second,third,RuntimeError('Mock end: no proof/no retry')]
                if case=='transport':rows=[RuntimeError('Mock snapshot failure')]
                clock=[0,0,0,31] if case=='timeout' else [0]*30
                with patch.object(o.acceptance,'SESSION',Path(directory)/'unused'),patch('builtins.input',return_value=''),\
                     patch.object(o.final.Hardware,'preflight',return_value={'mock_only':True}),\
                     patch.object(o.Reader,'sample',side_effect=rows) as read,\
                     patch.object(o,'open_console',side_effect=AssertionError('No serial')),\
                     patch('subprocess.run',side_effect=AssertionError('No hardware/network')),\
                     patch.object(o.time,'sleep'),patch.object(o.time,'monotonic',side_effect=clock):
                    self.assertEqual(o.main(['--binding-only']),expected)
                p=next(Path(directory).glob('hand_binding_restore_*'))
                result=o.d.load(p/'result.json')
                self.assertEqual(result['actual_exit'],expected)
                self.assertEqual(result['application_host_TX'],0)
                self.assertEqual((p/'ABORT.json').exists(),bool(expected))
                if not expected:
                    self.assertIn('PASS',result['status']);self.assertEqual(read.call_count,3 if case=='VOICE_to_HAND' else 2)

    def test_binding_no_invalid_input_or_EOF_authorization(self):
        for answer in ('/confirm 1',EOFError()):
            with self.subTest(answer=answer),patch.object(o,'inputs',return_value={}),\
                 patch('builtins.input',side_effect=answer if isinstance(answer,Exception) else lambda _:answer),\
                 patch.object(o.Reader,'sample',side_effect=AssertionError('No IO before authorization')),\
                 patch.object(o,'open_console',side_effect=AssertionError('No serial')),\
                 patch('subprocess.run',side_effect=AssertionError('No hardware')),self.assertRaises((RuntimeError,EOFError)):
                o.main(['--binding-only'])

    def test_file_only_preflight_and_no_hardware(self):
        with patch('subprocess.run',side_effect=AssertionError('No hardware')), patch.object(o,'open_console',side_effect=AssertionError('No ports')):
            self.assertEqual(o.main(['--verify-local']),0)

    def test_forward_backward_same_START_35s_and_one_cue(self):
        for command in (1,2):
            s,h=pair(1000,command);observe=o.Observe(s['version']);observe.feed(s,h)
            self.assertEqual(s['starts'],1)
            for tick in (31000,35999):
                s,h=pair(tick,command);self.assertFalse(any('35s' in msg for msg in observe.feed(s,h)))
            s,h=pair(36000,command);self.assertTrue(any('35s' in msg for msg in observe.feed(s,h)))
            s,h=pair(37000,command);self.assertFalse(any('35s' in msg for msg in observe.feed(s,h)))
            self.assertEqual(len(observe.long_seen),1)

    def test_restarted_generation_cannot_be_called_continuous(self):
        s,h=pair(1000);observe=o.Observe(s['version']);observe.feed(s,h)
        s,h=pair(36000);s['generation']+=1;s['starts']+=1;s['icr_starts']+=1
        with self.assertRaisesRegex(RuntimeError,'START/generation changed'):observe.feed(s,h)
        self.assertFalse(observe.long_seen)

    def test_fault_stale_proof_active_expiry_and_idle_counters(self):
        for changes,diag in (({'faults':8},{}),({}, {'accepted_live':0}),
                             ({},{'accepted_rx_at':800}),({'comm_soft':1},{})):
            first,hand=pair(900);observe=o.Observe(first['version']);observe.feed(first,hand)
            s,h=pair(1000);s.update(changes);h.update(diag)
            with self.subTest(changes=changes,diag=diag),self.assertRaises(RuntimeError):observe.feed(s,h)
        s,h=pair(1000,active=False);observe=o.Observe(s['version']);observe.feed(s,h)
        s,h=pair(1200,active=False);s['comm_soft']=1;observe.feed(s,h) # Idle retirement retained, not active communication PASS.

    def test_retained_hardware_same_ack_active_is_not_a_released_button(self):
        p=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/hand_final_powered_s0erumvj'
        events=[o.json.loads(line) for line in (p/'snapshots.jsonl').read_text().splitlines()]
        cli=[o.json.loads(line) for line in (p/'cli.jsonl').read_text().splitlines()]
        layouts=o.d.load(p/'pins.json');s=events[-1]['snapshot'];h=events[-1]['diagnostics']
        for record,layout,address in ((s,layouts['snapshot'],layouts['snapshot']['addresses']['g_b2_snapshot']),
                                      (h,layouts['hand_diagnostics'],layouts['hand_diagnostics']['address'])):
            raw=next(v for v in reversed(cli) if v['argv'][-3:-1]==['-r32',hex(address)])
            self.assertEqual(raw['actual_exit'],0)
            words=o.decode(bytes.fromhex(raw['raw_hex']).decode(errors='replace'),address,layout['words'])
            decoded={name:value if kind=='uint32_t' or value<0x80000000 else value-0x100000000
                     for (kind,name),value in zip(layout['fields'],words)}
            self.assertEqual(decoded,record)
        self.assertEqual(s['ack'],h['ack']);self.assertEqual(s['tick'],h['tick'])
        self.assertEqual(h['released'],1);self.assertEqual(h['flags'],7)
        self.assertFalse(h['control']==1 and h['released']==0 and h['command']==s['command'])
        observer=o.Observe(s['version'])
        for event in events:observer.feed(event['snapshot'],event['diagnostics'])
        self.assertEqual(observer.key[4:6],(2,2));self.assertFalse(observer.long_seen)

    def test_real_pressed_packet_and_rearm_latch_still_required(self):
        for changes in ({'released':0},{'flags':1},{'flags':3},{'flags':5},{'control':0},{'command':2}):
            s,h=pair(1000);h.update(changes)
            with self.subTest(changes=changes),self.assertRaisesRegex(RuntimeError,'Active HAND control mismatch'):
                o.Observe(s['version']).feed(s,h)

    def test_uint32_wrap_does_not_change_elapsed_contract(self):
        s,h=pair(0xfffffff0);s['start_ms']=0xfffffff0
        observe=o.Observe(s['version']);observe.feed(s,h)
        s,h=pair((0xfffffff0+35000)&0xffffffff);s['start_ms']=0xfffffff0
        self.assertTrue(any('35s' in msg for msg in observe.feed(s,h)))

    def test_exact_reader_request_ack_and_companion_without_flash_or_reset(self):
        v=o.inputs();s,h=pair(1000,active=False);schema=v['snapshot'];info=v['hand_diagnostics'];calls=[]
        reader=o.Reader(Path('/tmp'),schema,info)
        def dump(address,words):
            return '\n'.join(f'0x{address+i*4:08X} : '+' '.join(f'{n&0xffffffff:08X}' for n in words[i:i+4]) for i in range(0,len(words),4))
        def cli(args):
            calls.append(args);address=int(args[1],16)
            if args[0]=='-w32':
                self.assertEqual(address,schema['addresses']['g_b2_snapshot_request']);return 'write request only'
            self.assertEqual(args[0],'-r32')
            if address==schema['addresses']['g_b2_snapshot_request']:return dump(address,[0])
            row,fields=(s,schema['fields']) if address==schema['addresses']['g_b2_snapshot'] else (h,info['fields'])
            row.update(ack=1,version=schema['version'] if row is s else info['version'])
            return dump(address,[row[name] for _,name in fields])
        reader.cli=cli;got,hand=reader.sample();self.assertEqual(got['ack'],hand['ack'])
        self.assertEqual([v[0] for v in calls],['-r32','-w32','-r32','-r32'])
        with tempfile.TemporaryDirectory() as directory:
            real=o.Reader(Path(directory),schema,info)
            text=f'ST-LINK SN : {o.d.SN}\nDevice ID : 0x413\nNVM size : 512 KBytes\n'
            with patch('subprocess.run',return_value=SimpleNamespace(returncode=0,stdout=text.encode())) as run:
                real.cli(['-r32',hex(schema['addresses']['g_b2_snapshot_request']),4])
            argv=run.call_args.args[0]
            self.assertIn('mode=HOTPLUG',argv);self.assertIn('sn='+o.d.SN,argv)
            self.assertEqual(run.call_args.kwargs['timeout'],5)
            self.assertNotIn('-rst',argv);self.assertNotIn('-u',argv);self.assertNotIn('-d',argv)
            self.assertTrue((Path(directory)/'cli.jsonl').exists())

    def test_exact_main_with_fake_inputs_admission_failure_and_cleanup(self):
        text=b'I (1000) gesture: CONTROL_INPUT pitch_rel=0.0 roll_rel=0.0 state=NEUTRAL reason=OK cal=1 need_neutral=0 map=VERIFIED btn[ok/raw/db/why/q/intent/age]=1/1/1/5/1/0/1\n'
        class Port:
            m10_connection_setup={'serial_opens':1,'UART_TX_bytes':0}
            closed=False
            def __init__(self,reads):self.reads=reads
            def get_settings(self):return {'baudrate':115200}
            def close(self):self.closed=True
            def read(self,n):
                if not self.reads:raise KeyboardInterrupt()
                self.reads-=1;return text
            def write(self,*args):raise AssertionError('No host application TX')
        for case,expected in (('normal',130),('pre_admission_active',1),('snapshot_failure',1)):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as directory:
                s,h=pair(1000,active=case=='pre_admission_active');h['command']=0;h['control']=0
                port=Port(2 if case=='snapshot_failure' else 1)
                samples=[(s,h),RuntimeError('Mock snapshot transport failure')] if case=='snapshot_failure' else [(s,h)]
                with patch.object(o.acceptance,'SESSION',Path(directory)/'unused'),patch('builtins.input',return_value=''),patch.object(o.final.Hardware,'preflight',return_value={'mock_only':True}),patch.object(o,'open_console',return_value=port),patch.object(o.Reader,'sample',side_effect=samples),patch('subprocess.run',side_effect=AssertionError('No physical CLI')),patch.object(o.time,'sleep'):
                    self.assertEqual(o.main(['--seconds','10']),expected)
                p=next(Path(directory).glob('hand_final_powered_*'))
                self.assertTrue(port.closed)
                self.assertEqual(o.d.load(p/'result.json')['application_host_TX'],0)
                self.assertEqual((p/'ABORT.json').exists(),expected==1)
                self.assertEqual((p/'hand.bin').read_bytes(),text*(2 if case=='snapshot_failure' else 1))


if __name__=='__main__':unittest.main(verbosity=2)
