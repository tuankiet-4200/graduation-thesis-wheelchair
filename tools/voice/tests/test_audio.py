from array import array
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import wave
from voice_control.audio import AudioError, Recorder, Whisper, check_wav


class AudioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.wav = self.root / "sample.wav"
        self.model = self.root / "model.bin"
        self.model.touch()
        self.write_wav()

    def write_wav(self, rate=16000, channels=1, samples=None):
        if samples is None:
            samples = [1000, -1000] * 8000
        with wave.open(str(self.wav), "wb") as f:
            f.setparams((channels, 2, rate, 0, "NONE", "not compressed"))
            f.writeframes(array("h", samples).tobytes())

    def fake_backend(self, body, timeout=1):
        exe = self.root / "fake-cli"
        exe.write_text(f"#!{sys.executable}\nimport sys, pathlib, time\n" + body)
        exe.chmod(0o700)
        return Whisper(exe, self.model, timeout=timeout)

    def test_format_duration_and_silence(self):
        self.assertEqual(check_wav(self.wav), 1)
        for kwargs in ({"rate": 8000}, {"channels": 2}, {"samples": [0] * 16000},
                       {"samples": [1000] * 3999}, {"samples": [1000] * 128001}):
            self.write_wav(**kwargs)
            with self.assertRaises(AudioError):
                check_wav(self.wav)

    def test_truncated_and_missing_file(self):
        self.wav.write_bytes(self.wav.read_bytes()[:-100])
        with self.assertRaises(AudioError):
            check_wav(self.wav)
        with self.assertRaises(AudioError):
            check_wav(self.root / "missing.wav")

    def test_adapter_uses_english_and_structured_output_file(self):
        b = self.fake_backend("assert sys.argv[sys.argv.index('-l')+1] == 'en'\n"
                              "assert '-ng' in sys.argv\n"
                              "pathlib.Path(sys.argv[sys.argv.index('-of')+1]+'.txt').write_text('Forward.')\n")
        result = b.transcribe(self.wav)
        self.assertEqual(result.text, "Forward.")
        self.assertEqual(result.audio_s, 1)

    def test_failure_missing_empty_and_large_output(self):
        for body in ("sys.exit(7)", "pass",
                     "pathlib.Path(sys.argv[sys.argv.index('-of')+1]+'.txt').write_text('')",
                     "pathlib.Path(sys.argv[sys.argv.index('-of')+1]+'.txt').write_text('x'*5000)"):
            with self.subTest(body=body), self.assertRaises(AudioError):
                self.fake_backend(body).transcribe(self.wav)

    def test_timeout_kills_worker(self):
        with self.assertRaisesRegex(AudioError, "timed out"):
            self.fake_backend("time.sleep(10)", timeout=0.1).transcribe(self.wav)

    def test_cancel_in_flight(self):
        cancel = threading.Event()
        timer = threading.Timer(0.1, cancel.set)
        timer.start()
        try:
            with self.assertRaisesRegex(AudioError, "cancelled"):
                self.fake_backend("time.sleep(10)").transcribe(self.wav, cancel)
        finally:
            timer.join()

    def test_cancel_before_start(self):
        cancel = threading.Event()
        cancel.set()
        with self.assertRaisesRegex(AudioError, "cancelled"):
            self.fake_backend("raise Exception('should not start')").transcribe(self.wav, cancel)

    def test_missing_dependency(self):
        with self.assertRaises(AudioError):
            Whisper(self.root / "no-cli", self.model)
        with patch("voice_control.audio.subprocess.Popen", side_effect=FileNotFoundError("arecord")):
            with self.assertRaises(AudioError):
                Recorder(self.wav)

    def test_microphone_process_error(self):
        with patch("voice_control.audio.subprocess.Popen") as popen:
            popen.return_value.poll.return_value = 1
            popen.return_value.wait.return_value = 1
            recorder = Recorder(self.wav)
            with self.assertRaisesRegex(AudioError, "capture failed"):
                recorder.finish()


class CLITests(unittest.TestCase):
    def run_cli(self, phrase, answer):
        return subprocess.run([sys.executable, "-m", "voice_control", "--text", phrase],
                              input=answer, text=True, capture_output=True, timeout=3)

    def test_explicit_confirm_mock(self):
        import json
        for phrase, command in (
            ("Forward.", {"intent": "FORWARD", "continuous": True}),
            ("Backward.", {"intent": "BACKWARD", "continuous": True}),
            ("Turn left.", {"intent": "TURN_LEFT", "angle_deg": 90}),
            ("Turn right.", {"intent": "TURN_RIGHT", "angle_deg": 90}),
        ):
            r = self.run_cli(phrase, "/confirm 1\n")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(json.loads(r.stdout.splitlines()[-1])["outputs"],
                             [{"kind": "MOCK_ONLY", **command}])

    def test_invalid_and_eof_no_output(self):
        for phrase in ("Forward.", "do not forward"):
            r = self.run_cli(phrase, "")
            self.assertEqual(r.returncode, 2)
            self.assertIn('"outputs": []', r.stdout)

    def test_stop_overrides_pending(self):
        r = self.run_cli("Backward.", "/stop\n")
        self.assertEqual(r.returncode, 0)
        self.assertIn('"outputs": [{"kind": "MOCK_ONLY", "intent": "STOP"}]', r.stdout)

    def test_cancel_emits_nothing(self):
        r = self.run_cli("Turn left.", "/cancel\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn('"state": "CANCELLED"', r.stdout)
        self.assertIn('"outputs": []', r.stdout)

    def test_stop_needs_no_confirmation(self):
        r = self.run_cli("Stop.", "")
        self.assertEqual(r.returncode, 0)
        self.assertIn('"outputs": [{"kind": "MOCK_ONLY", "intent": "STOP"}]', r.stdout)

    def test_old_distance_phrase_is_rejected(self):
        r = self.run_cli("Move forward five meters.", "/confirm 1\n")
        self.assertEqual(r.returncode, 2)
        self.assertIn('"state": "REJECTED"', r.stdout)
        self.assertIn('"outputs": []', r.stdout)


if __name__ == "__main__":
    unittest.main()
