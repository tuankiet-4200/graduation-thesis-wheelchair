"""Retained PCM + synthetic startup regressions. Never use actual mic or UDP."""
from array import array
import hashlib
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
from queue import Empty
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import wave
from voice_control.audio import AudioError
from voice_control.interactive_audio import Segmenter, Signals, capture_worker

FIX=Path(__file__).parent/'fixtures/vad_startup'
SILENCE=bytes(640)
VOICED=array('h',[4000,-4000]*160).tobytes()
SATURATED=array('h',[-32768]*320).tobytes()

def frames(name):
    with wave.open(str(FIX/name),'rb') as w:
        assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,16000)
        data=w.readframes(w.getnframes())
    return [data[i:i+640] for i in range(0,len(data),640)]

def feed(s,pcm,start=0):
    clips=[]
    for i,f in enumerate(pcm,start+1):
        c=s.feed(f,i*.02)
        if c:clips.append(c)
    return clips

class StartupTests(unittest.TestCase):
    def test_fixture_identity_and_original_failure_condition(self):
        p=FIX/'startup400ms.wav'
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),'8fffb53c71a4c38aeb8964f2433442418bcd8d5e1c6f2c43f4dc96a1fb5d7b2c')
        f=frames(p.name);rms=[]
        for raw in f:
            v=array('h',raw);dc=sum(v)/len(v)
            rms.append(math.sqrt(sum((x-dc)**2 for x in v)/len(v)))
        self.assertAlmostEqual(sorted(rms)[10],390.93738527925973)
        self.assertAlmostEqual(max(.008,sorted(rms)[10]/32768*2.5),.029826155493107583)
        for raw in f[1:4]:self.assertEqual(set(array('h',raw)),{-32768})
    def test_failed400ms_alone_cannot_establish_READY_or_emit_clip(self):
        s=Segmenter();self.assertFalse(feed(s,frames('startup400ms.wav')))
        self.assertFalse(s.calibrated);self.assertEqual(s.startup_phase,'WARMUP')
        self.assertFalse(s.frames);self.assertFalse(s.pre);self.assertFalse(s.calibration)
    def test_failed_prefix_then_retained_quiet_calibrates_without_warm_audio(self):
        s=Segmenter();bad=frames('startup400ms.wav');quiet=frames('silence.wav')[50:]
        self.assertFalse(feed(s,bad+quiet[:50]));self.assertTrue(s.calibrated)
        self.assertEqual(s.warmup_frames,50);self.assertEqual(s.threshold,.008)
        d=s.startup_diagnostics();self.assertEqual(d['phase'],'READY')
        self.assertGreater(d['saturated_samples'],1200);self.assertEqual(d['warm_first20'][1]['dc_pcm'],-32768)
        self.assertEqual(len(d['calibration']),20);self.assertFalse(s.pre);self.assertFalse(s.frames)
    def test_normal_quiet_minimum1s_then_exact400ms_calibration(self):
        s=Segmenter();self.assertFalse(feed(s,[SILENCE]*49));self.assertEqual(s.startup_phase,'WARMUP')
        feed(s,[SILENCE],49);self.assertEqual(s.startup_phase,'CALIBRATION');self.assertFalse(s.calibration)
        feed(s,[SILENCE]*19,50);self.assertFalse(s.calibrated)
        feed(s,[SILENCE],69);self.assertTrue(s.calibrated);self.assertEqual(s.threshold,.008)
    def test_latest_qualification_at2s_then_ready_at2_4s(self):
        s=Segmenter();feed(s,[SATURATED]*90+[SILENCE]*10)
        self.assertEqual(s.warmup_frames,100);self.assertFalse(s.calibrated)
        feed(s,[SILENCE]*20,100);self.assertTrue(s.calibrated)
    def test_no_stability_by2s_fails_without_retry(self):
        s=Segmenter()
        with self.assertRaisesRegex(AudioError,'after2s'):feed(s,[SATURATED]*91+[SILENCE]*9)
        self.assertEqual(s.startup_phase,'FAILED');self.assertFalse(s.calibrated)
        with self.assertRaises(AudioError):feed(s,[SILENCE]*70,100)
        self.assertEqual(s.warmup_frames,100)
    def test_sustained_fullscale_negative_and_positive_cannot_look_silent(self):
        for raw in (SATURATED,array('h',[32767]*320).tobytes()):
            s=Segmenter()
            with self.assertRaisesRegex(AudioError,'unstable/saturated'):feed(s,[raw]*100)
            self.assertEqual(s.startup_diagnostics()['warmup_frames'],100)
            self.assertGreater(s.saturated_samples,0);self.assertEqual(s.sequence,0)
    def test_zero_mean_saturation_is_also_invalid(self):
        raw=array('h',[32767,-32768]*160).tobytes();s=Segmenter()
        with self.assertRaises(AudioError):feed(s,[raw]*100)
    def test_large_DC_without_rail_clipping_is_invalid(self):
        s=Segmenter();raw=array('h',[10000]*320).tobytes()
        with self.assertRaises(AudioError):feed(s,[raw]*100)
        self.assertEqual(s.saturated_samples,0)
    def test_moving_DC_within_absolute_limit_is_not_stable(self):
        s=Segmenter();a=array('h',[150]*320).tobytes();b=array('h',[-150]*320).tobytes()
        with self.assertRaises(AudioError):feed(s,[a,b]*50)
    def test_sustained_excess_noise_keeps_original_rejection(self):
        s=Segmenter();feed(s,[SILENCE]*50)
        with self.assertRaisesRegex(AudioError,'calibration too noisy'):feed(s,[VOICED]*20,50)
        self.assertFalse(s.calibrated);self.assertGreater(s.startup_diagnostics()['required_threshold'],.016)
        self.assertEqual(s.startup_diagnostics()['rejection_threshold'],.020)
    def test_brief_speech_during_calibration_cannot_hide_in_quiet_median(self):
        s=Segmenter();feed(s,[SILENCE]*50)
        with self.assertRaisesRegex(AudioError,'not quiet'):feed(s,[SILENCE]*16+[VOICED]*4,50)
        self.assertEqual(s.noise_floor,0);self.assertFalse(s.calibrated)
    def test_actual_voiced_window_during_calibration_rejected(self):
        s=Segmenter();feed(s,[SILENCE]*50)
        with self.assertRaisesRegex(AudioError,'too noisy'):feed(s,frames('speech.wav')[80:100],50)
    def test_stability_lost_during_calibration_reacquires_before_READY_only(self):
        s=Segmenter();feed(s,[SILENCE]*50)
        self.assertFalse(feed(s,[SATURATED],50));self.assertFalse(s.calibrated)
        self.assertEqual(s.startup_phase,'REACQUIRE');self.assertEqual(s.reacquisitions,1)
        self.assertFalse(s.calibration);self.assertFalse(s.calibration_stats)
        self.assertFalse(s.warm_window);self.assertFalse(s.pre);self.assertFalse(s.frames)
    def test_retained_silence_has_no_clips_and_speech_has_two_complete_clips(self):
        for name,count in [('silence.wav',0),('speech.wav',2)]:
            s=Segmenter();clips=feed(s,frames(name));self.assertTrue(s.calibrated)
            self.assertEqual(len(clips),count);self.assertTrue(all(c['complete'] for c in clips))
            self.assertTrue(all(c['started']>=1.4 for c in clips))
    def test_warmup_and_calibration_never_reach_preroll_or_ASR(self):
        s=Segmenter();self.assertFalse(feed(s,[VOICED]*50+[SILENCE]*20))
        self.assertTrue(s.calibrated);self.assertEqual(s.sequence,0)
        self.assertFalse(s.pre);self.assertFalse(s.frames)
    def test_short80ms_STOP_energy_and_source_clock_preserved_after_READY(self):
        s=Segmenter();feed(s,[SILENCE]*75)
        clips=feed(s,[VOICED]*4+[SILENCE]*10,75);self.assertEqual(len(clips),1)
        c=clips[0];self.assertTrue(c['complete']);self.assertEqual(c['voiced_frames'],4)
        self.assertGreaterEqual(c['started'],1.4);self.assertAlmostEqual(c['ended'],1.78)
    def test_diagnostics_and_state_storage_remain_bounded(self):
        s=Segmenter();feed(s,[SILENCE]*1000)
        d=s.startup_diagnostics();self.assertLessEqual(len(d['warm_first20']),20)
        self.assertLessEqual(len(d['last_stability_window']),10);self.assertEqual(len(d['calibration']),20)
        self.assertLess(len(json.dumps(d)),16000)

class ReacquisitionTests(unittest.TestCase):
    def test_recorded_statistics_transition_not_raw_PCM_replay(self):
        fixture=json.loads((FIX/'calibration_transition_stats.json').read_text())
        window=fixture['last_stability_window'];dc=[r['dc_pcm'] for r in window]
        self.assertAlmostEqual(max(dc)-min(dc),281.1)
        self.assertGreater(max(dc)-min(dc),Segmenter.DC_RANGE_PCM)
        self.assertTrue(all(abs(x)<=Segmenter.DC_LIMIT_PCM for x in dc))
        s=Segmenter();bad_at=window[-1]['ended_monotonic_s']
        # Missing earlier frames are synthetic quiet STATISTICS, not recorded PCM.
        for i in range(1,42):
            s._startup_frame(dict(ended_monotonic_s=bad_at-(51-i)*.02,dc_pcm=0.,rms_pcm=0.,saturated_samples=0))
        for row in window[:-1]:s._startup_frame(row)
        self.assertEqual(s.startup_phase,'CALIBRATION');deadline=s.startup_deadline
        s._startup_frame(window[-1]);self.assertEqual(s.startup_phase,'REACQUIRE')
        self.assertEqual(s.discarded_calibration_frames,1);self.assertEqual(s.noise_floor,0)
        self.assertFalse(s.calibration);self.assertFalse(s.calibration_stats)
        for i in range(1,31):
            self.assertIsNone(s._startup_frame(dict(ended_monotonic_s=bad_at+i*.02,dc_pcm=0.,rms_pcm=0.,saturated_samples=0)))
            if i<30:self.assertFalse(s.calibrated)
        self.assertTrue(s.calibrated);self.assertEqual(s.startup_frames,81)
        self.assertEqual(s.startup_deadline,deadline);self.assertEqual(len(s.calibration),20)
        self.assertFalse(s.pre);self.assertFalse(s.frames);self.assertEqual(s.sequence,0)
    def test_discard_partial_calibration_then_fresh10_and_full20(self):
        s=Segmenter();feed(s,[SILENCE]*57+[SATURATED])
        deadline=s.startup_deadline;self.assertEqual(s.discarded_calibration_frames,8)
        self.assertEqual(s.calibration,[]);self.assertEqual(s.calibration_stats,[])
        feed(s,[SILENCE]*9,58);self.assertEqual(s.startup_phase,'REACQUIRE')
        feed(s,[SILENCE],67);self.assertEqual(s.startup_phase,'CALIBRATION');self.assertEqual(s.calibration,[])
        feed(s,[SILENCE]*19,68);self.assertFalse(s.calibrated)
        feed(s,[SILENCE],87);self.assertTrue(s.calibrated)
        self.assertEqual(s.startup_deadline,deadline);self.assertEqual(s.noise_floor,0)
    def test_repeated_instability_cannot_renew_absolute_budget_even_with_flush(self):
        s=Segmenter();feed(s,[SILENCE]*50);deadline=s.startup_deadline
        with self.assertRaisesRegex(AudioError,'absolute startup budget'):
            for i in range(51,121):
                s.flush();s.feed(SATURATED if (i-51)%12==0 else SILENCE,i*.02)
        self.assertEqual(s.startup_frames,120);self.assertEqual(s.startup_deadline,deadline)
        self.assertGreaterEqual(s.reacquisitions,2);self.assertFalse(s.calibrated)
        with self.assertRaises(AudioError):s.feed(SILENCE,2.42)
    def test_sustained_instability_after_calibration_loss_fails_at_absolute_limit(self):
        s=Segmenter();feed(s,[SILENCE]*50+[SATURATED])
        a=array('h',[150]*320).tobytes();b=array('h',[-150]*320).tobytes()
        with self.assertRaisesRegex(AudioError,'absolute startup budget'):feed(s,([a,b]*35)[:69],51)
        self.assertEqual(s.startup_frames,120);self.assertFalse(s.calibrated)
    def test_sustained_saturation_after_calibration_loss_stays_failed_closed(self):
        s=Segmenter();feed(s,[SILENCE]*50)
        with self.assertRaisesRegex(AudioError,'absolute startup budget'):feed(s,[SATURATED]*70,50)
        self.assertEqual(s.sequence,0);self.assertFalse(s.pre);self.assertFalse(s.calibrated)
    def test_stable_window_at_deadline_is_not_premature_READY(self):
        s=Segmenter();feed(s,[SATURATED]*90+[SILENCE]*19+[SATURATED])
        with self.assertRaisesRegex(AudioError,'absolute startup budget'):feed(s,[SILENCE]*10,110)
        self.assertEqual(s.startup_frames,120);self.assertFalse(s.calibrated);self.assertEqual(s.calibration,[])
    def test_source_time_gap_cannot_extend_startup_budget(self):
        s=Segmenter();feed(s,[SILENCE]*50+[SATURATED]);deadline=s.startup_deadline
        with self.assertRaisesRegex(AudioError,'absolute startup budget'):s.feed(SILENCE,deadline+.001)
        self.assertEqual(s.startup_deadline,deadline);self.assertFalse(s.calibrated)
    def test_noise_rejection_and_short_STOP_after_reacquisition_unchanged(self):
        s=Segmenter();feed(s,[SILENCE]*50+[SATURATED]+[SILENCE]*10)
        with self.assertRaisesRegex(AudioError,'calibration too noisy'):feed(s,[VOICED]*20,61)
        self.assertEqual(s.startup_diagnostics()['rejection_threshold'],.020)
        s=Segmenter();feed(s,[SILENCE]*50+[SATURATED]+[SILENCE]*30)
        self.assertTrue(s.calibrated);count=s.startup_frames
        clips=feed(s,[VOICED]*4+[SILENCE]*10,81)
        self.assertEqual(len(clips),1);self.assertTrue(clips[0]['complete'])
        self.assertEqual(clips[0]['voiced_frames'],4);self.assertEqual(s.startup_frames,count)
        self.assertEqual(s.startup_phase,'READY')

class CaptureProcessTests(unittest.TestCase):
    def run_capture(self,failed_prefix=False,saturated=False):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);root=Path(temp.name)
        fake=root/'arecord';fixture=str(FIX/'startup400ms.wav')
        fake.write_text('#!'+sys.executable+'\nimport os,time,wave\nfrom array import array\n'
            +f'with wave.open({fixture!r},"rb") as w:data=w.readframes(w.getnframes())\n'
            +'for n in range(300):\n'
            +( ' raw=array("h",[-32768]*320).tobytes()\n' if saturated else
               ' raw=data[n*640:(n+1)*640] if n<20 else bytes(640)\n' if failed_prefix else ' raw=bytes(640)\n')
            +' os.write(1,raw);time.sleep(.02)\n');fake.chmod(0o700)
        ctx=mp.get_context('spawn');signals=Signals(ctx);clips=ctx.Queue(1)
        with patch.dict(os.environ,PATH=str(root)+os.pathsep+os.environ['PATH']):
            p=ctx.Process(target=capture_worker,args=(signals,clips,'default',.008));p.start()
        def cleanup():
            signals.shutdown.set();p.join(2)
            if p.is_alive():p.kill();p.join()
            for q in (signals.errors,signals.startup,clips):q.cancel_join_thread();q.close()
        self.addCleanup(cleanup)
        return signals,clips,p
    def test_production_worker_failed_PCM_prefix_then_quiet_no_clip(self):
        s,clips,p=self.run_capture(failed_prefix=True)
        self.assertTrue(s.calibrated.wait(4));self.assertFalse(s.failed.is_set())
        d=s.startup.get(timeout=1);self.assertEqual(d['phase'],'READY')
        self.assertGreater(d['saturated_samples'],1200)
        with self.assertRaises(Empty):clips.get(timeout=.05)
    def test_production_worker_sustained_saturation_exports_first_cause(self):
        s,clips,p=self.run_capture(saturated=True)
        self.assertTrue(s.failed.wait(4));self.assertFalse(s.calibrated.is_set())
        e=s.errors.get(timeout=1);d=s.startup.get(timeout=1)
        self.assertEqual(e['component'],'capture');self.assertIn('after2s',e['message'])
        self.assertEqual(e['startup']['phase'],'FAILED');self.assertEqual(d['phase'],'FAILED')
        self.assertEqual(d['warmup_frames'],100)
        with self.assertRaises(Empty):clips.get(timeout=.05)

if __name__=='__main__':unittest.main(verbosity=2)
