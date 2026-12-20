"""Retained real boot/DHCP race + corrected exact host preparation ordering."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(R/'tools'),str(R/'tools/voice'),str(Path(__file__).parent)]
import run_voice_active_first_stop as active
from test_active_first_stop import Fake,Port,RAM
import test_feedback_once as feedback_tests
P=R/'docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_operational_once_20261221_01'


class Tests(unittest.TestCase):
    def test_actual_fixture_network_PASS_precedes_console_boot_and_DHCP_is_after_deadline(self):
        opening=json.loads((P/'console/open.json').read_text())['connection']['opened_monotonic_s']
        rows=[json.loads(s) for s in (P/'console/lines.jsonl').read_text().splitlines()]
        dhcp=next(v['monotonic_s'] for v in rows if 'DHCP server assigned IP' in v['text'])
        udp=json.loads((P/'network/udp_stop.json').read_text())['request_trace'][0]
        self.assertLess(opening,udp['send_monotonic_s'])
        self.assertGreater(dhcp,udp['send_monotonic_s']+.15)
        receipt=json.loads((P/'setup/network.json').read_text());self.assertEqual(receipt['status'],'PASS')
        self.assertLess(receipt['utc'],json.loads((P/'console/tx.jsonl').read_text().splitlines()[0])['utc'])
        self.assertEqual((P/'network/traffic.pcap').stat().st_size,24)
        log=(P/'network/tcpdump.stderr.log').read_text()
        self.assertIn('0 packets captured',log);self.assertIn('2 packets received by filter',log)
    def test_actual_preflight_reconnects_after_post_open_proof_even_if_stale_network_inspect_PASS(self):
        with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
            p=Path(tmp)
            for n in ('pc','setup','network','console','stm'):(p/n).mkdir()
            h=Fake(p);port=Port(h)
            port.data=[b'B_LITE_BRIDGE wire3 boot=0000000000000021\n']
            def inspect():
                self.assertIs(h.port,port)
                self.assertTrue((p/'stm/post_open_1/sample.json').exists())
                h.io.append('network_inspect');return {'status':'PASS','interface':'wlo9'}
            def connect(_):
                self.assertIn('network_inspect',h.io);self.assertEqual(port.tx,[])
                h.io.append('network_connect');h.t+=1.6;return 'wlo9'
            def ping(_):
                self.assertIn('network_connect',h.io);self.assertEqual(port.tx,[])
                h.io.append('ping')
            h.current_network=inspect;h.network_path_ready=ping
            ram=RAM(h);ram.network=connect
            with patch.object(active,'open_console',return_value=port),patch.object(active,'serial_settings',return_value={}),patch.object(active.ram,'Hardware',return_value=ram),patch.object(active.ram.deploy.dep.Hardware,'preflight',return_value={}),patch.object(active.time,'sleep',return_value=None),patch('subprocess.run',side_effect=AssertionError('Real command forbidden')),patch('subprocess.Popen',side_effect=AssertionError('Real process forbidden')),patch('socket.socket',side_effect=AssertionError('Real socket forbidden')):
                result=h.preflight(p)
            self.assertEqual(result['interface'],'wlo9');self.assertEqual(port.tx,[b'\ntrace arm\n',b'\nmode voice\n'])
            self.assertLess(h.io.index('network_inspect'),h.io.index('network_connect'))
    def test_ping_is_one_non_control_probe_and_failure_is_not_retried(self):
        h=active.Hardware(Path('/tmp/UNUSED'))
        with patch.object(h,'command',side_effect=RuntimeError('Unreachable')) as call:
            with self.assertRaisesRegex(RuntimeError,'Unreachable'):h.network_path_ready(h.p)
        call.assert_called_once_with(['ping','-n','-c','1','-W','1','192.168.4.1'],h.p)
    def test_capture_uses_supported_immediate_mode(self):
        feedback_tests.LaunchTests('test_recorder_retains_authenticated_terminal_session_without_real_sudo').test_recorder_retains_authenticated_terminal_session_without_real_sudo()


if __name__=='__main__':unittest.main(verbosity=2)
