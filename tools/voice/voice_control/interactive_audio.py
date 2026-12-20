"""Continuous PCM capture + bounded English ASR in separate processes.

Workers never own UDP/authority. Energy segmentation is not an emergency STOP
detector; keyboard/independent physical cutoff remain necessary.
"""
from array import array
from collections import deque
import math
import multiprocessing as mp
import os
from pathlib import Path
from queue import Empty, Full
import select
import signal
import subprocess
import sys
import tempfile
import time
import wave
from .audio import AudioError, InferenceTimeout, Whisper
from .core import Parser, Intent


def latest(queue, value):
    """Bounded, nonblocking latest slot; losing a command never grants motion."""
    try:
        queue.put_nowait(value)
    except Full:
        try:
            queue.get_nowait()
        except Empty:
            pass
        try:
            queue.put_nowait(value)
        except Full:
            pass


class Signals:
    def __init__(self, context):
        self.shutdown = context.Event()
        self.failed = context.Event()
        self.enabled = context.Event()
        self.enabled.set()
        self.voice_since = context.Value('d', time.monotonic())
        self.stop_serial = context.Value('Q', 0)
        self.capture_tick = context.Value('d', 0)
        self.asr_tick = context.Value('d', 0)
        self.busy_until = context.Value('d', 0)  # Diagnostic only, never a torn health predicate.
        self.asr_deadline = context.Value('d', 0)
        self.calibrated = context.Event()
        self.errors = context.Queue(1)
        self.startup = context.Queue(1)  # One bounded terminal startup summary.
        self.timeout_info = context.Queue(1)
        self.asr_timeout_serial = context.Value('Q', 0)
        self.asr_resume_serial = context.Value('Q', 0)
        self.recording = context.Value('b', 0)
        self.awaiting_quiet = context.Value('b', 0)
        self.asr_sequence = context.Value('Q', 0)

    def stop(self):
        with self.stop_serial.get_lock():
            if self.stop_serial.value == (1 << 64)-1:
                self.failed.set()
            else:
                self.stop_serial.value += 1
            return self.stop_serial.value

    def fail(self, exc, component='unknown', startup=None):
        # First published error wins; never overwrite the initiating exception.
        self.failed.set()
        try:
            self.errors.put_nowait(dict(component=component, exception=type(exc).__name__,
                message=str(exc)[:512], at_monotonic_s=time.monotonic(),
                capture_tick=self.capture_tick.value, asr_tick=self.asr_tick.value,
                asr_deadline=self.asr_deadline.value, startup=startup,
                inference=getattr(exc,'details',None)))
        except Full:
            pass
        self.stop()


class Segmenter:
    FRAME_BYTES = 640  # 20ms,16kHz,mono PCM16
    WARM_MIN_FRAMES = 50       # Candidate minimum1s discarded, not measured settling time.
    WARM_MAX_FRAMES = 100      # Initial stability still required by2s.
    STABLE_FRAMES = 10         # Last200ms must all be usable before calibration.
    CALIBRATION_FRAMES = 20    # Original400ms/noise limits unchanged.
    STARTUP_MAX_FRAMES = WARM_MAX_FRAMES + CALIBRATION_FRAMES  # Absolute2.4s; never renewed.
    DC_LIMIT_PCM = .01 * 32768
    DC_RANGE_PCM = .008 * 32768
    SATURATION_PCM = 32760
    CALIBRATION_LIMIT_RATIO = 2.5  # Default ceiling.020; reject, never clamp.

    def __init__(self, threshold=.008, endpoint=.20, clip_cap=2., minimum_voiced=3):
        if not math.isfinite(threshold) or not .001 <= threshold <= .1:
            raise ValueError('VAD RMS must be .001.. .1')
        if not .10 <= endpoint <= .5 or not 1 <= clip_cap <= 2.5:
            raise ValueError('invalid endpoint/clip cap')
        self.base = self.threshold = threshold
        self.endpoint, self.max_frames, self.minimum_voiced = endpoint, round(clip_cap/.02), minimum_voiced
        self.pre = deque(maxlen=10);self.frames=[];self.sequence=0
        self.started=self.last_loud=0.;self.voiced=self.onset=0
        self.calibration=[];self.calibrated=False;self.noise_floor=0.
        self.suppressed=0;self.clipped_utterance=False
        self.startup_phase='WARMUP';self.warmup_frames=0
        self.warm_first=[];self.warm_window=deque(maxlen=self.STABLE_FRAMES)
        self.calibration_stats=[];self.startup_failure=None
        self.max_dc_pcm=self.max_rms_pcm=0.;self.saturated_samples=0
        self.warmup_ended=None
        self.startup_frames=0;self.startup_deadline=None
        self.reacquisitions=0;self.discarded_calibration_frames=0;self.last_reacquisition=None
        self.wait_quiet=False;self.quiet_frames=self.quiet_wait_frames=0

    def flush(self, wait_for_silence=False):
        was_waiting=self.wait_quiet
        self.wait_quiet=wait_for_silence;self.quiet_frames=0
        if not (was_waiting and wait_for_silence):self.quiet_wait_frames=0
        # Keep source sample clock and sequence monotonic across real STOP/resume.
        self.pre.clear();self.frames=[];self.voiced=self.onset=0;self.clipped_utterance=False

    def startup_diagnostics(self):
        required=max(self.base,self.noise_floor*2.5)
        return dict(phase=self.startup_phase,reason=self.startup_failure,
            frame_ms=20,warmup_frames=self.warmup_frames,
            startup_frames=self.startup_frames,startup_max_frames=self.STARTUP_MAX_FRAMES,
            startup_deadline_monotonic_s=self.startup_deadline,
            reacquisitions=self.reacquisitions,discarded_calibration_frames=self.discarded_calibration_frames,
            last_reacquisition=self.last_reacquisition,
            warm_min_frames=self.WARM_MIN_FRAMES,warm_max_frames=self.WARM_MAX_FRAMES,
            stable_frames=self.STABLE_FRAMES,dc_limit_pcm=self.DC_LIMIT_PCM,
            dc_range_limit_pcm=self.DC_RANGE_PCM,saturation_pcm=self.SATURATION_PCM,
            warmup_ended_monotonic_s=self.warmup_ended,
            max_abs_dc_pcm=self.max_dc_pcm,max_rms_pcm=self.max_rms_pcm,
            saturated_samples=self.saturated_samples,warm_first20=self.warm_first,
            last_stability_window=list(self.warm_window),
            calibration=self.calibration_stats,noise_floor=self.noise_floor,
            required_threshold=required,rejection_threshold=self.base*self.CALIBRATION_LIMIT_RATIO,
            calibration_peak_limit=required,
            base_threshold=self.base,selected_threshold=self.threshold)

    def reject_startup(self,reason):
        self.startup_phase='FAILED';self.startup_failure=reason
        raise AudioError(reason)

    def stable_signal(self):
        return (len(self.warm_window)==self.STABLE_FRAMES and
            all(abs(x['dc_pcm'])<=self.DC_LIMIT_PCM and x['saturated_samples']==0
                for x in self.warm_window) and
            max(x['dc_pcm'] for x in self.warm_window)-
            min(x['dc_pcm'] for x in self.warm_window)<=self.DC_RANGE_PCM)

    def _startup_frame(self, row):
        """Consume measured frame statistics; discard all pre-READY audio."""
        if self.startup_phase=='FAILED':raise AudioError(self.startup_failure)
        ended=row['ended_monotonic_s'];rms=row['rms_pcm']/32768.
        self.startup_frames+=1
        if self.startup_deadline is None:
            self.startup_deadline=ended-.02+self.STARTUP_MAX_FRAMES*.02
        # Source clock plus frame count: neither reacquisition nor flush renews it.
        if self.startup_frames>self.STARTUP_MAX_FRAMES or ended>self.startup_deadline+1e-9:
            self.reject_startup('VAD absolute startup budget2.4s exhausted; no READY')
        self.max_dc_pcm=max(self.max_dc_pcm,abs(row['dc_pcm']))
        self.max_rms_pcm=max(self.max_rms_pcm,row['rms_pcm'])
        self.saturated_samples+=row['saturated_samples']
        self.warm_window.append(row)
        if self.startup_phase in ('WARMUP','REACQUIRE'):
            self.warmup_frames+=1
            if len(self.warm_first)<20:self.warm_first.append(row)
            if self.warmup_frames>=self.WARM_MIN_FRAMES and self.stable_signal():
                self.startup_phase='CALIBRATION';self.warmup_ended=ended
            elif self.startup_phase=='WARMUP' and self.warmup_frames>=self.WARM_MAX_FRAMES:
                self.reject_startup('VAD startup signal unstable/saturated after2s; no READY')
        else:
            self.calibration_stats.append(row)
            if not self.stable_signal():
                self.reacquisitions+=1
                self.discarded_calibration_frames+=len(self.calibration_stats)
                self.last_reacquisition=dict(at_monotonic_s=ended,frame=self.startup_frames,
                    discarded_frames=len(self.calibration_stats),
                    stability_window=list(self.warm_window))
                self.calibration.clear();self.calibration_stats.clear();self.noise_floor=0.
                self.warm_window.clear()  # A wholly NEW stable window is mandatory.
                self.startup_phase='REACQUIRE'
            else:
                self.calibration.append(rms)
                self.noise_floor=sorted(self.calibration)[len(self.calibration)//2]
                if len(self.calibration)==self.CALIBRATION_FRAMES:
                    required=max(self.base,self.noise_floor*2.5)
                    if required>self.base*self.CALIBRATION_LIMIT_RATIO:
                        self.reject_startup('VAD calibration too noisy; lower input gain/quieter room; no READY')
                    if any(value>=required for value in self.calibration):
                        self.reject_startup('VAD calibration not quiet (speech/transient); keep quiet; no READY')
                    self.threshold=required;self.calibrated=True;self.startup_phase='READY'
        if not self.calibrated and self.startup_frames>=self.STARTUP_MAX_FRAMES:
            self.reject_startup('VAD absolute startup budget2.4s exhausted; no READY')
        return None

    def feed(self, pcm, ended):
        if self.startup_phase=='FAILED':raise AudioError(self.startup_failure)
        if len(pcm) != self.FRAME_BYTES:raise AudioError('invalid PCM frame')
        values=array('h',pcm)
        if sys.byteorder!='little':values.byteswap()
        mean=sum(values)/len(values)
        rms=math.sqrt(sum((v-mean)**2 for v in values)/len(values))/32768.
        if not self.calibrated:
            saturated=sum(v<=-self.SATURATION_PCM or v>=self.SATURATION_PCM for v in values)
            row=dict(ended_monotonic_s=ended,dc_pcm=mean,rms_pcm=rms*32768,
                     saturated_samples=saturated)
            return self._startup_frame(row)  # Startup PCM never enters ASR/pre-roll.
        if self.wait_quiet:
            self.quiet_wait_frames+=1
            self.quiet_frames=self.quiet_frames+1 if rms<self.threshold*.6 else 0
            if self.quiet_frames>=round(self.endpoint/.02):self.wait_quiet=False
            elif self.quiet_wait_frames>=50:
                raise AudioError('no quiet boundary within1s after ASR recovery')
            return None  # Discard old utterance tail; never fabricate a fresh command.
        if not self.frames:
            self.pre.append(pcm)
            self.onset=self.onset+1 if rms>=self.threshold else 0
            if self.onset<2:
                self.suppressed+=1;return None
            self.frames=list(self.pre);self.pre.clear()
            self.started=ended-.02*len(self.frames);self.last_loud=ended
            self.voiced=self.onset
        else:
            self.frames.append(pcm)
            if rms>=self.threshold*.6:
                self.last_loud=ended;self.voiced+=1
        capped=len(self.frames)>=self.max_frames
        if ended-self.last_loud < self.endpoint-1e-9 and not capped:return None
        clip=b''.join(self.frames);start=self.started;voiced=self.voiced
        complete=not capped and not self.clipped_utterance
        end_reason='cap' if capped else 'clipped_tail' if self.clipped_utterance else 'endpoint'
        # A tail of one clipped utterance is also incomplete. Keep transcribing
        # bounded chunks for STOP, but do not turn a clipped tail into movement.
        self.clipped_utterance=capped
        self.frames=[];self.voiced=self.onset=0
        if voiced<self.minimum_voiced or len(clip)<8000:
            self.suppressed+=1;return None
        self.sequence+=1
        if self.sequence >= (1<<63):raise AudioError('audio sequence exhausted')
        return dict(sequence=self.sequence,started=start,ended=ended,pcm=clip,
                    complete=complete,end_reason=end_reason,voiced_frames=voiced,noise_floor=self.noise_floor,
                    vad_threshold=self.threshold,suppressed_frames=self.suppressed)


def capture_worker(signals, clips, device, threshold, endpoint=.20, clip_cap=2.):
    os.setsid()
    process = None
    segmenter = None
    startup_published = False
    try:
        segmenter = Segmenter(threshold, endpoint, clip_cap)
        boundary = signals.voice_since.value
        recovery_epoch=signals.asr_resume_serial.value
        with tempfile.TemporaryFile() as log:
            anchor = time.monotonic()
            frame_count = 0
            process = subprocess.Popen(['arecord', '-q', '-D', device, '-t', 'raw',
                '-f', 'S16_LE', '-r', '16000', '-c', '1'], stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=log)
            buffer = b''
            last_data = time.monotonic()
            while not signals.shutdown.is_set():
                if process.poll() is not None:
                    log.seek(0)
                    raise AudioError(f'microphone exited code={process.returncode}: '+log.read(512).decode(errors='replace'))
                if not select.select([process.stdout], [], [], .05)[0]:
                    if time.monotonic()-last_data > .5:
                        raise AudioError('microphone PCM stalled')
                    continue
                raw = os.read(process.stdout.fileno(), 5120)
                if not raw:
                    raise AudioError('microphone EOF')
                last_data = time.monotonic()
                signals.capture_tick.value = last_data
                buffer += raw
                while len(buffer) >= Segmenter.FRAME_BYTES:
                    frame, buffer = buffer[:640], buffer[640:]
                    # Keep the original stream/sample clock. Receiving delayed
                    # PCM must not make old speech look newly captured.
                    frame_count += 1
                    ended = anchor+frame_count*.02
                    if not -.05 <= last_data-ended <= .5:
                        raise AudioError('microphone sample clock/backlog uncertain')
                    if signals.voice_since.value != boundary:
                        boundary=signals.voice_since.value
                        segmenter.flush(wait_for_silence=segmenter.wait_quiet)
                    if signals.asr_resume_serial.value!=recovery_epoch:
                        recovery_epoch=signals.asr_resume_serial.value
                        segmenter.flush(wait_for_silence=True)
                    clip = segmenter.feed(frame, ended)
                    signals.awaiting_quiet.value=segmenter.wait_quiet
                    signals.recording.value=bool(segmenter.frames) if segmenter.calibrated else 0
                    if segmenter.calibrated and not startup_published:
                        signals.startup.put_nowait(segmenter.startup_diagnostics())
                        startup_published=True
                        signals.calibrated.set()
                    if clip is not None:
                        latest(clips, clip)
    except BaseException as exc:
        if not signals.shutdown.is_set():
            detail=segmenter.startup_diagnostics() if segmenter is not None else None
            if detail is not None and not startup_published:
                try:signals.startup.put_nowait(detail)
                except Full:pass
            signals.fail(exc, 'capture', detail)
    finally:
        signals.recording.value=0
        signals.awaiting_quiet.value=0
        if process is not None:
            if process.poll() is None:
                process.kill()
            process.wait()
            if process.stdout:
                process.stdout.close()


def asr_worker(signals, clips, results, executable, model, threads, timeout):
    os.setsid()
    try:
        backend = Whisper(executable, model, threads, timeout)
        parser = Parser()
        timeout_count=0
        while not signals.shutdown.is_set():
            signals.asr_tick.value = time.monotonic()
            signals.asr_deadline.value = time.monotonic()+.5
            try:
                clip = clips.get(timeout=.05)
            except Empty:
                continue
            if (not signals.enabled.is_set() or clip['started'] < signals.voice_since.value or
                    time.monotonic()-clip['ended'] > 2.):
                continue
            signals.asr_deadline.value = time.monotonic()+timeout+.25
            signals.busy_until.value = signals.asr_deadline.value
            asr_started=time.monotonic()
            signals.asr_sequence.value=clip['sequence']
            try:
                with tempfile.TemporaryDirectory(prefix='voice-live-') as directory:
                    path = Path(directory)/'utterance.wav'
                    with wave.open(str(path), 'wb') as wav:
                        wav.setparams((1, 2, 16000, 0, 'NONE', 'not compressed'))
                        wav.writeframes(clip['pcm'])
                    transcript = backend.transcribe(path, signals.shutdown, allow_empty=True)
            except InferenceTimeout as exc:
                timeout_count+=1
                if timeout_count>1 or not exc.details.get('reaped'):
                    exc.details.update(timeout_count=timeout_count,recovery='forbidden')
                    raise
                # Kill/reap completed; request owner decision, never self-resume.
                signals.asr_sequence.value=0
                signals.enabled.clear()
                signals.asr_tick.value=time.monotonic()
                signals.asr_deadline.value=time.monotonic()+.5
                signals.busy_until.value=0
                # Publish pending BEFORE STOP: owner must assess authority before
                # mailbox handling can retire it into an apparently idle state.
                signals.asr_timeout_serial.value=timeout_count
                stop_serial=signals.stop()
                detail=dict(serial=timeout_count,stop_serial=stop_serial,sequence=clip['sequence'],
                    started=clip['started'],ended=clip['ended'],failure=exc.details)
                signals.timeout_info.put_nowait(detail)
                while signals.asr_resume_serial.value!=timeout_count:
                    if signals.shutdown.is_set() or signals.failed.is_set():return
                    if time.monotonic()>=signals.asr_deadline.value:
                        raise AudioError('inference timeout recovery not acknowledged within500ms')
                    time.sleep(.005)
                continue  # Failed utterance discarded. Boundary rejects queued old audio.
            finally:
                signals.asr_sequence.value=0
            signals.asr_tick.value = time.monotonic()
            signals.asr_deadline.value = time.monotonic()+.5
            signals.busy_until.value = 0
            asr_completed=time.monotonic()
            try:
                command = parser.parse(transcript.text)
            except ValueError:
                command = None
            if (command is not None and command.intent == Intent.STOP and
                    signals.enabled.is_set() and clip['started'] >= signals.voice_since.value):
                signals.stop()  # Includes capped clips; STOP must not need movement completeness.
            latest(results, dict(sequence=clip['sequence'], started=clip['started'],
                ended=clip['ended'], text=transcript.text, asr_s=transcript.elapsed_s,
                complete=clip.get('complete',True),end_reason=clip.get('end_reason'),asr_started=asr_started,asr_completed=asr_completed,
                voiced_frames=clip.get('voiced_frames'),noise_floor=clip.get('noise_floor'),
                vad_threshold=clip.get('vad_threshold'),suppressed_frames=clip.get('suppressed_frames')))
    except BaseException as exc:
        if not signals.shutdown.is_set():
            signals.fail(exc, 'asr')
    finally:
        signals.asr_sequence.value=0
        signals.asr_deadline.value=0
        signals.busy_until.value = 0


class Workers:
    def __init__(self, executable, model, device='default', threads=4, timeout=2., threshold=.008, endpoint=.20, clip_cap=2.):
        # Validate dependencies/limits without accessing a microphone here.
        Whisper(executable, model, threads, timeout)
        if not .25 <= timeout <= 5:
            raise AudioError('interactive inference timeout must be .25..5s')
        Segmenter(threshold,endpoint,clip_cap)
        self.first_error=None;self.closed=False;self.startup_info=None;self.timeout_record=None
        context = mp.get_context('spawn')
        self.signals = Signals(context)
        self.results, clips = context.Queue(1), context.Queue(1)
        self.clips = clips
        self.processes = [context.Process(target=capture_worker,
            args=(self.signals, clips, device, threshold, endpoint, clip_cap)), context.Process(target=asr_worker,
            args=(self.signals, clips, self.results, executable, str(model), threads, timeout))]

    def start(self):
        for process in self.processes:
            process.start()

    def healthy(self, now):
        s = self.signals
        if s.failed.is_set() or not all(p.is_alive() for p in self.processes):
            return False
        capture, deadline = s.capture_tick.value, s.asr_deadline.value
        now = max(now, time.monotonic())  # A process may update tick after caller sampled now.
        if not capture or not 0 <= now-capture <= .5:
            return False
        return bool(deadline and now < deadline)

    def diagnostics(self):
        # An unsafe owner abort may precede Queue feeder delivery; retain that
        # pending timeout after shutdown rather than lose its cleanup evidence.
        if not self.closed and (self.signals.shutdown.is_set() or self.signals.failed.is_set()) and getattr(self,'timeout_record',None) is None:
            try:self.timeout_record=self.signals.timeout_info.get_nowait()
            except Empty:pass
        if not self.closed and getattr(self,'startup_info',None) is None:
            try:self.startup_info=self.signals.startup.get_nowait()
            except Empty:pass
        if not self.closed and self.first_error is None:
            try:self.first_error=self.signals.errors.get_nowait()
            except Empty:pass
        now=time.monotonic()
        if self.signals.failed.is_set():reason='worker exception/failure flag'
        elif not all(p.is_alive() for p in self.processes):reason='worker process not alive'
        elif not 0 <= now-self.signals.capture_tick.value <= .5:reason='capture progress deadline'
        elif now >= self.signals.asr_deadline.value:reason='ASR progress deadline'
        else:reason=None
        return dict(first_exception=self.first_error,unhandled_timeout=getattr(self,'timeout_record',None),startup=getattr(self,'startup_info',None),health_failure=reason,
            asr_timeout_serial=self.signals.asr_timeout_serial.value,
            asr_resume_serial=self.signals.asr_resume_serial.value,
            recording=bool(self.signals.recording.value),asr_sequence=self.signals.asr_sequence.value,
            processes=[dict(pid=p.pid,exitcode=p.exitcode,alive=p.is_alive()) for p in self.processes],
            capture_tick=self.signals.capture_tick.value,asr_tick=self.signals.asr_tick.value,
            asr_deadline=self.signals.asr_deadline.value,observed_at=time.monotonic())

    def close(self):
        self.signals.shutdown.set()
        for process in self.processes:
            if process.pid is None:
                continue
            process.join(timeout=1)
            if process.is_alive():
                # Each worker starts a private process group; include a stuck
                # arecord/whisper child rather than orphaning it.
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    process.kill()
                process.join(timeout=1)
        self.diagnostics();self.closed=True
        for queue in (self.results, self.clips, self.signals.errors, self.signals.startup, self.signals.timeout_info):
            queue.cancel_join_thread()
            queue.close()
