"""Actual indoor PCM/statistics regressions; no mic, ASR process, UDP or boards."""
from pathlib import Path
import hashlib,json,unittest,wave
from voice_control.interactive_audio import Segmenter
from voice_control.audio import AudioError

FIX=Path(__file__).parent/'fixtures/vad_startup'
def pcm_frames():
    with wave.open(str(FIX/'indoor44s.wav'),'rb') as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,16000)
        b=w.readframes(w.getnframes())
    return [b[i:i+640] for i in range(0,len(b),640)]
def row(i,rms):return dict(ended_monotonic_s=i*.02,dc_pcm=0.,rms_pcm=rms*32768,saturated_samples=0)
def warm(s):
    for i in range(1,51):s._startup_frame(row(i,0.))
def previous_calibration(s):
    # Only actual calibration statistics retained. This warm prefix is synthetic.
    warm(s)
    stats=json.loads((FIX/'indoor_previous_stats.json').read_text())
    for i,r in enumerate(stats['calibration'],51):s._startup_frame({**r,'ended_monotonic_s':i*.02})
def replay(threshold=None):
    s=Segmenter();clips=[];ready=None
    for i,b in enumerate(pcm_frames(),1):
        c=s.feed(b,i*.02)
        if s.calibrated and ready is None:
            ready=s.startup_frames
            if threshold is not None:s.threshold=threshold # sensitivity only, not startup-policy replay
        if c:clips.append(c)
    return s,clips,ready

class IndoorTests(unittest.TestCase):
    def test_original_PCM_identity_gain_and_startup_are_not_failure_reproduction(self):
        self.assertEqual(hashlib.sha256((FIX/'indoor44s.wav').read_bytes()).hexdigest(),'c7225a92de0a1928b2fbb9fd9805f69554277f33d7a7fea9e2ec0e7106fbbb6a')
        s,clips,ready=replay();self.assertEqual(ready,84);self.assertEqual(s.threshold,.008)
        self.assertGreater(s.saturated_samples,0);self.assertEqual(s.reacquisitions,0)
        self.assertEqual(len(clips),8)
    def test_all_four_direction_and_three_STOP_slots_segmented_at_default(self):
        s,clips,ready=replay()
        for start in (12,16,20,24,28,32,36):
            self.assertTrue(any(c['ended']>start and c['started']<start+4 for c in clips),start)
        for start in (12,16,20,24):
            self.assertEqual(sum(c['complete'] and start<c['started']<start+4 for c in clips),1)
        short=[c for c in clips if 32<c['started']<36]
        self.assertEqual(len(short),1);self.assertTrue(short[0]['complete']);self.assertEqual(short[0]['voiced_frames'],13)
        self.assertFalse(any(c['started']<12 and c['ended']>4 for c in clips))
        self.assertFalse(any(c['ended']>40 for c in clips))
        # Retain the actual pre-STOP cap and tail; never label all clips complete.
        self.assertEqual(sum(not c['complete'] for c in clips),2)
    def test_previous_room_statistics_admitted_without_startup_audio_leak_or_deadline_extension(self):
        s=Segmenter();previous_calibration(s)
        self.assertTrue(s.calibrated);self.assertEqual(s.startup_frames,70)
        self.assertAlmostEqual(s.threshold,.01851201670176945)
        self.assertEqual(s.startup_deadline,2.4);self.assertEqual(s.sequence,0)
        self.assertFalse(s.frames);self.assertFalse(s.pre)
    def test_short_natural_STOP_and_all_slots_survive_previous_noise_threshold_and_ceiling(self):
        for threshold in (.01851201670176945,.020):
            s,clips,ready=replay(threshold);self.assertEqual(len(clips),7)
            for start in (12,16,20,24,28,32,36):
                matches=[c for c in clips if start<c['started']<start+4]
                self.assertEqual(len(matches),1,(threshold,start))
                self.assertTrue(matches[0]['complete']);self.assertGreaterEqual(matches[0]['voiced_frames'],3)
            short=next(c for c in clips if 32<c['started']<36)
            self.assertAlmostEqual(short['started'],34.44);self.assertAlmostEqual(short['ended'],34.92)
    def test_noise_ceiling_has_no_clamping_and_failure_stays_latched(self):
        s=Segmenter();warm(s)
        with self.assertRaisesRegex(AudioError,'too noisy'):
            for i in range(51,71):s._startup_frame(row(i,.0081))
        self.assertFalse(s.calibrated);self.assertEqual(s.startup_diagnostics()['rejection_threshold'],.020)
        with self.assertRaises(AudioError):s.feed(bytes(640),1.42)
    def test_peak_at_selected_onset_still_rejects_speech_or_transient(self):
        s=Segmenter();warm(s)
        with self.assertRaisesRegex(AudioError,'not quiet'):
            for i in range(51,71):s._startup_frame(row(i,.010 if i==70 else .004))
        self.assertFalse(s.calibrated);self.assertEqual(s.sequence,0)
    def test_ceiling_boundary_admitted_but_above_it_rejected(self):
        for floor,accepted in ((.008,True),(.00800001,False)):
            s=Segmenter();warm(s)
            try:
                for i in range(51,71):s._startup_frame(row(i,floor))
            except AudioError:self.assertFalse(accepted)
            self.assertEqual(s.calibrated,accepted)
if __name__=='__main__':unittest.main(verbosity=2)
