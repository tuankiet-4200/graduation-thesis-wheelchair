"""No real IO: exact verification-only run and its STOP timeout/cleanup."""
import contextlib
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools'),str(R/'tools/voice'),str(Path(__file__).parent)]
import verify_voice_idle_stop_once as v
from test_feedback_once import Fake as NetworkFake


class Fake(NetworkFake):
    def admission(self,p,m,layout):self.io.append('fresh_network');self.t+=1.6;return 'wlo9'
    def sample(self,p,name,m,layout):
        out=p/'stm'/name;out.mkdir();self.t+=.1
        s={n:0 for _,n in layout['snapshot']['fields']}
        s.update(profile=2,initialized=1,output_inhibited=1,tick=int(self.t*1000),session_lo=23)
        d={'mode':1 if self.case=='HAND' else 4,'status_done':int(self.t*100)}
        row={'snapshot':s,'diagnostic':d};v.b.save(out/'sample.json',row);return row
    def udp_stop(self,p):
        self.io.append('one_STOP_exchange')
        if self.case=='timeout':
            self.case='capture_missing_reply';super().udp_stop(p);self.case='timeout'
            raise RuntimeError('TransportError: UNCERTAIN: timed out')
        return super().udp_stop(p)


class Tests(unittest.TestCase):
    def trial(self,case='normal'):
        td=tempfile.TemporaryDirectory();self.addCleanup(td.cleanup);p=Path(td.name)
        for n in ('setup','network','stm'):(p/n).mkdir()
        shutil.copyfile(v.SESSION/'pins.json',p/'pins.json');h=Fake(p,case)
        with contextlib.redirect_stdout(io.StringIO()),patch('socket.socket',side_effect=AssertionError('Real socket forbidden')),patch('subprocess.run',side_effect=AssertionError('Real commands forbidden')),patch('subprocess.Popen',side_effect=AssertionError('Real processes forbidden')):
            code=v.run(p,h)
        return code,p,h
    def test_exact_idle_STOP_no_microphone_no_movement_and_one_attempt(self):
        code,p,h=self.trial();self.assertEqual(code,0)
        self.assertEqual(h.io.count('one_STOP_exchange'),1);self.assertNotIn('voice',h.io)
        self.assertTrue((p/'network/connectivity_capture.json').exists())
        self.assertEqual(json.loads((p/'result.json').read_text())['planned_STARTs'],0)
        before=list(h.io)
        with self.assertRaisesRegex(RuntimeError,'consumed'):v.run(p,h)
        self.assertEqual(before,h.io)
    def test_timeout_preserves_partial_capture_and_samples_without_retransmission(self):
        code,p,h=self.trial('timeout');self.assertEqual(code,2)
        self.assertEqual(h.io.count('one_STOP_exchange'),1)
        self.assertTrue((p/'ABORT.json').exists());self.assertTrue((p/'stm/after/sample.json').exists())
        self.assertGreater((p/'network/traffic.pcap').stat().st_size,24)
        self.assertEqual(h.io.count('capture_cleanup'),1)
    def test_wrong_mode_aborts_without_MODE_or_STOP(self):
        code,p,h=self.trial('HAND');self.assertEqual(code,2)
        self.assertNotIn('capture',h.io);self.assertNotIn('one_STOP_exchange',h.io)
    def test_EOF_cannot_authorize_any_IO(self):
        code,p,h=self.trial('EOF');self.assertEqual(code,2);self.assertEqual(h.io,[])


if __name__=='__main__':unittest.main(verbosity=2)
