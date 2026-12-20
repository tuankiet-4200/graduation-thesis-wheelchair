"""Retained stale results stay rejected; standalone entry point never weakens gates."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import test_interactive as base

ROOT=Path(__file__).resolve().parents[3]

class LatencyProfileTests(unittest.TestCase):
    setUp=base.InteractiveTests.setUp

    def test_all_31_historical_transcripts_still_rejected_before_any_authorization(self):
        path=ROOT/'docs/testing/evidence/M10_SYSTEM/voice_latency_20261220_01/historical_transcripts.json'
        rows=json.loads(path.read_text())['transcripts']
        self.assertEqual(len(rows),31)
        for r in rows:
            self.setUp();self.clock.advance(10)
            end=self.clock()-r['result_age_s']
            self.app.recognition(dict(sequence=1,started=end-r['audio_s'],ended=end,
                                      text=r['text'],asr_s=r['asr_s'],complete=True))
            self.assertIsNone(self.app.session.pending)
            self.assertFalse(self.calls)
            self.assertEqual(self.reports[-1]['event'],'DISCARDED_STALE_AUDIO')
            self.assertTrue(self.reports[-1]['age_expired'])

    def test_exact_standalone_shell_uses_measured_profile_and_original_deadlines(self):
        source=ROOT/'tools/voice/scripts/run_device_mic.sh'
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);script=root/'tools/voice/scripts/run_device_mic.sh'
            script.parent.mkdir(parents=True)
            shutil.copyfile(source,script)
            self.assertEqual(hashlib.sha256(source.read_bytes()).digest(),hashlib.sha256(script.read_bytes()).digest())
            (root/'docs/testing/evidence/B_LITE/hardware/m10_rf5').mkdir(parents=True)
            cli=root/'whisper';cli.touch();cli.chmod(0o700)
            model=root/'model';model.touch()
            (root/'tools/voice/demo.env').write_text(f'export VOICE_WHISPER_CLI="{cli}"\nexport VOICE_MODEL="{model}"\n')
            python=root/'fake-python'
            python.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$VOICE_TEST_ARGS"\n')
            python.chmod(0o700)
            args=root/'args'
            result=subprocess.run(['bash',str(script)],env={**os.environ,'VOICE_PYTHON':str(python),
                                  'VOICE_TEST_ARGS':str(args)},capture_output=True,text=True,timeout=3)
            self.assertEqual(result.returncode,0,result.stderr)
            values=args.read_text().splitlines()
            for flag,value in [('--threads','4'),('--asr-timeout','2'),('--udp-timeout','0.15'),
                               ('--device-profile','B_LITE_DEVICE'),('--udp','192.168.4.1:8765')]:
                self.assertEqual(values[values.index(flag)+1],value)
            self.assertIn('--interactive-mic',values)
            self.assertNotIn('--keyboard-stop-only',values)
            self.assertNotIn('--offline-mic',values)
            self.assertIn('require actual central VOICE ACK separately',result.stdout)
            self.assertEqual(len(list((root/'docs/testing/evidence/B_LITE/hardware/m10_rf5').iterdir())),1)

if __name__=='__main__':unittest.main(verbosity=2)
