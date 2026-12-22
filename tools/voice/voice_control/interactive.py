"""Persistent microphone UI; one UDP/Session owner, no automatic START replay."""
import json
from datetime import datetime, timezone
from queue import Empty, Full, Queue
import sys
import threading
import time
from .audio import AudioError
from .core import Intent, Session, MockSink
from .udp_transport import UDPClient, TransportError
from .interactive_audio import Workers


BACKGROUND={'','[blank_audio]','[inaudible]','[music playing]','(upbeat music)',
    '(people chattering)','(crowd chattering)','(birds chirping)','(indistinct chatter)',
    '(speaking in foreign language)','(singing in foreign language)','(clears throat)'}
def is_background(text):
    return isinstance(text,str) and ' '.join(text.strip().lower().split()) in BACKGROUND


class Reporter:
    """Console/disk backpressure cannot block the UDP owner."""
    def __init__(self, event_log=None, console=None):
        self.file=open(event_log,"x",encoding="utf-8") if event_log else None
        self.console=console
        self.queue = Queue(32)
        self.failed = threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def __call__(self, value):
        try:
            self.queue.put_nowait(dict(at_utc=datetime.now(timezone.utc).isoformat(),
                                      at_monotonic_s=time.monotonic(), **value))
        except Full:
            self.failed.set()

    def run(self):
        while True:
            value = self.queue.get()
            try:
                if value is None:
                    return
                if self.file:
                    self.file.write(json.dumps(value,ensure_ascii=False)+"\n");self.file.flush()
                if self.console:self.console.publish(value)
                else:print(json.dumps(value, ensure_ascii=False), flush=True)
            except Exception:
                self.failed.set()
                return
            finally:
                self.queue.task_done()

    def close(self):
        try:
            self.queue.put_nowait(None)
        except Full:
            self.failed.set()
        self.thread.join(timeout=1)
        if self.thread.is_alive():self.failed.set()
        elif self.file:self.file.close()


class Interactive:
    output_state = 'DEVICE_OUTPUT'

    def __init__(self, workers, client_factory, report, clock=time.monotonic, keyboard_stop_only=False, offline=False, control=None):
        self.workers, self.signals = workers, workers.signals
        self.client_factory, self.report, self.clock = client_factory, report, clock
        self.client = None
        self.offline=offline;self.mock=MockSink() if offline else None
        self.output_state="MOCK_OUTPUT" if offline else "DEVICE_OUTPUT"
        self.events = []
        self.session = Session(sink=self, clock=clock)
        self.barrier = self.pending_since = self.clock()
        self.last_now = self.barrier
        self.seen_stop = self.signals.stop_serial.value
        self.last_sequence = 0
        self.paused = self.blocked = self.failed = False
        self.paused = True
        self.signals.enabled.clear()  # Explicit /listen per foreground operating session.
        self.mode_wait = False
        self.keyboard_stop_only = keyboard_stop_only
        self.seen_timeout=0;self.asr_recoveries=0
        self.last_live_at=0.;self.last_live_key=None
        self.control=control;self.central_context=None

    def boundary(self):
        self.barrier = self.clock()

    def healthy(self):
        return not self.failed and self.workers.healthy(self.clock())

    def timeout_pending(self):
        serial=getattr(self.signals,'asr_timeout_serial',None)
        return serial is not None and serial.value!=self.seen_timeout

    def inference_timeout(self):
        # Decide BEFORE processing timeout's STOP mailbox: never turn active
        # authority into an apparent idle state and then recover it.
        if self.client is not None or self.blocked or self.paused or self.failed or self.asr_recoveries:
            self.fail('ASR timeout with active/outstanding/uncertain authority or repeated failure')
            return
        self.session.cancel();self.boundary()
        try:detail=self.signals.timeout_info.get_nowait()
        except Empty:return  # No key/recognition/renewal permitted; original500ms ACK budget.
        serial=self.signals.asr_timeout_serial.value
        if (detail['serial']!=serial or not detail['failure'].get('reaped') or
            self.signals.stop_serial.value!=detail['stop_serial'] or
            self.seen_stop+1!=detail['stop_serial'] or not self.healthy()):
            self.fail('ASR timeout recovery context uncertain')
            return
        self.report(dict(event='ASR_TIMEOUT',recovery='idle utterance discarded',details=detail))
        self.last_sequence=max(self.last_sequence,detail['sequence'])
        self.session.cancel();self.boundary()
        self.signals.voice_since.value=self.clock()
        # At most one queued result/clip; timestamp boundary also covers feeder races.
        for q in (getattr(self.workers,'results',None),getattr(self.workers,'clips',None)):
            if q is not None:
                try:q.get_nowait()
                except Empty:pass
        self.seen_stop=detail['stop_serial'];self.seen_timeout=serial;self.asr_recoveries+=1
        self.signals.enabled.set()
        self.signals.asr_resume_serial.value=serial
        self.report(dict(event='ASR_RECOVERED',instruction='Pending cleared; fresh final speech required'))

    def live_status(self):
        now=self.clock()
        if now-self.last_live_at<.2:return
        recording=bool(getattr(getattr(self.signals,'recording',None),'value',0))
        asr=getattr(getattr(self.signals,'asr_sequence',None),'value',0)
        if self.failed or self.blocked:state='BLOCKED'
        elif self.timeout_pending():state='RECOVERING'
        elif self.paused:state='PAUSED'
        elif getattr(getattr(self.signals,'awaiting_quiet',None),'value',0):state='WAITING_QUIET'
        elif self.session.pending is not None:state='PENDING'
        elif self.client is not None and self.client.active:state='ACTIVE'
        elif self.mode_wait:state='MODE_WAIT'
        elif recording:state='RECORDING'
        elif asr:state='RECOGNIZING'
        else:state='LISTENING'
        pending_id=self.session.pending_id if self.session.pending else None
        key=(state,pending_id,recording,bool(asr))
        self.last_live_at=now
        if key!=self.last_live_key:
            self.last_live_key=key
            self.report(dict(event='LIVE_STATUS',state=state,pending_id=pending_id,
                             recording=recording,asr_sequence=asr))

    def guard(self):
        if (self.paused or self.blocked or self.timeout_pending() or not self.healthy() or
                self.signals.stop_serial.value != self.seen_stop):
            raise TransportError('STOP/worker health/context changed; no START/KEEP')

    def emit(self, command):
        """Called only by Session's explicit confirmation or restrictive STOP."""
        if self.offline:
            if command.intent != Intent.STOP:self.guard()
            self.mock.emit(command);self.mock.events[:]=self.mock.events[-128:]
            self.events.append(self.mock.events[-1]);self.events[:]=self.events[-128:]
            return
        if command.intent == Intent.STOP:
            if self.client is None:
                self.client = self.client_factory()
            reply = self.client.stop()
        else:
            self.guard()
            if self.client is not None:
                raise TransportError('STOP/retire previous intent before fresh confirmation')
            self.client = self.client_factory()
            try:
                self.client.open()  # ARM is nonmoving; never prefetch/reopen on its own.
                self.guard()        # STOP during ARM prevents START.
                if self.mode_wait:
                    # DeviceSession.open verified actual stationary central
                    # VOICE authorization, not a cached mode or local IDLE bit.
                    self.mode_wait = False
                    self.report(dict(event='MODE_READY', response=self.client.last_response,
                                     instruction='Fresh final utterance authorized; no old command replay'))
                reply = self.client.start(command)
                self.guard()        # STOP during START wait: no KEEP, restrictive STOP.
            except BaseException:
                if not self.hand_mode_refusal():
                    self.client.best_effort_stop()
                raise
        self.events.append(reply)
        self.events[:] = self.events[-128:]

    def hand_mode_refusal(self):
        return (not self.offline and not self.paused and not self.blocked and not self.failed and
                not self.timeout_pending() and self.healthy() and
                self.signals.stop_serial.value == self.seen_stop and self.client is not None and
                getattr(self.client, 'rejected_hand_arm', lambda: False)())

    def retire(self, reason):
        if self.client is not None:
            c = self.client
            # Snapshot existing owner-clock fields only, after restrictive STOP
            # on failure. Repeated START-id STATUS can renew health without a
            # new first-response trace; retain that clock before client close.
            device = getattr(c, 'device', None)
            feedback_clock = None
            if device is not None:
                checked, accepted = device.last_now, device.health_received
                feedback_clock = dict(last_check_monotonic_s=checked,
                    last_accepted_monotonic_s=accepted,
                    gap_ms=None if checked is None or accepted is None else (checked-accepted)*1000,
                    last_report=device.report, last_server_elapsed_ms=device.last_server_elapsed)
            self.report(dict(event='TRANSPORT_END', reason=reason, state=c.state,
                last_response=c.last_response, request_trace=c.request_trace,
                trace_dropped=c.trace_dropped, feedback_clock=feedback_clock,
                feedback_diagnostics=getattr(device, 'feedback_diagnostics', None)))
            c.close()  # Restrictive CLOSE; never reopens or replays a START.
            self.client = None
        self.session.cancel()
        self.boundary()
        if not self.paused and not self.blocked:
            self.signals.voice_since.value = self.clock()
            self.signals.enabled.set()

    def stop(self, reason):
        self.session.stop()
        confirmed = self.client is not None and self.client.state == 'STOPPED'
        if not (confirmed or self.offline):
            self.blocked = True
            self.mode_wait = False
            if self.client is not None:
                self.client.best_effort_stop()
        self.report(dict(event='STOP', reason=reason, confirmed=confirmed,local_confirmed=self.offline,offline=self.offline,kind='MOCK_ONLY' if self.offline else 'B_LITE_DEVICE',
                         blocked=self.blocked,paused=self.paused,failed=self.failed,
                         mode_wait=self.mode_wait,
                         central_mode=(self.client.last_response or {}).get('mode') if confirmed else None,
                         central_state=(self.client.last_response or {}).get('state') if confirmed else None,
                         error=self.session.error, instruction='No new movement without fresh final speech'))
        self.retire(reason)
        return confirmed or self.offline

    def fail(self, reason):
        if self.failed:
            return
        self.failed = self.blocked = True
        self.mode_wait = False
        self.signals.enabled.clear()
        if self.client is not None:
            self.client.best_effort_stop()  # Cease renewal first, no ACK wait on failure.
        self.session.fail(reason)
        detail=self.workers.diagnostics() if hasattr(self.workers,'diagnostics') else None
        self.report(dict(event='FAIL_CLOSED', reason=str(reason), diagnostics=detail,instruction='Cut VM if needed; no auto restart'))
        self.retire(reason)

    def poll(self):
        now = self.clock()
        if now < self.last_now:
            self.fail('owner monotonic clock regressed')
            return
        self.last_now = now
        if not self.healthy():
            self.fail('microphone/inference/owner worker unhealthy')
            return
        if self.timeout_pending():
            self.inference_timeout();self.live_status();return
        serial = self.signals.stop_serial.value
        if serial != self.seen_stop:
            self.seen_stop = serial
            self.stop('priority STOP mailbox (speech/keyboard); worker failures logged separately')
        before = self.session.pending
        self.session.tick()
        if before is not None and self.session.pending is None:
            self.boundary()
            self.report(dict(event='CONFIRMATION_EXPIRED'))
        if self.client is not None and self.client.active:
            try:
                self.guard()
                replies = self.client.pump_keep()
                self.events.extend(replies)
                self.events[:] = self.events[-128:]
                if not self.client.active:
                    state = self.client.state
                    if state not in ('STOPPED', 'COMPLETED', 'LIMIT', 'CLOSED'):
                        self.blocked = True
                        self.mode_wait = False
                    self.report(dict(event='TERMINAL', state=state, response=self.client.last_response,
                        instruction='Fresh final speech; /resume only after safe review for revoke/fault/uncertainty; no board fault cleared'))
                    self.retire(state)
            except TransportError as exc:
                self.blocked = True
                self.mode_wait = False
                self.client.best_effort_stop()
                self.report(dict(event='UNCERTAIN', reason=str(exc)))
                self.retire(str(exc))
        if self.control is not None and self.client is None:
            try:r=self.control.poll(self.clock())
            except (OSError,ValueError):r=None
            context=None if r is None else (r['mode'],r['epoch'])
            if context!=self.central_context:
                self.central_context=context;self.session.cancel();self.boundary()
                self.signals.voice_since.value=self.clock()
                self.report(dict(event='CENTRAL_STATUS',response=r,mode='UNKNOWN' if r is None else r['mode'],
                    instruction='Mode/epoch changed; old audio discarded, NEW final utterance required'))
        self.session.history[:] = self.session.history[-32:]
        self.live_status()

    def recognition(self, result):
        now = self.clock()
        sequence = result['sequence']
        if sequence <= self.last_sequence:
            return
        self.last_sequence = sequence
        self.report(dict(event='TRANSCRIPT', text=result['text'], asr_s=result.get('asr_s'),
            audio_started_monotonic_s=result['started'], audio_ended_monotonic_s=result['ended'],
            audio_metadata={k:result.get(k) for k in ('complete','end_reason','asr_started','asr_completed','voiced_frames','noise_floor','vad_threshold','suppressed_frames')},
            result_age_s=now-result['ended'], capture_to_owner_s=now-result['started'], sequence=sequence))
        if not self.barrier <= result['started'] <= result['ended'] <= now or now-result['ended'] > 2.:
            self.report(dict(event='DISCARDED_STALE_AUDIO',before_barrier=result['started']<self.barrier,age_expired=now-result['ended']>2,barrier=self.barrier))
            return
        if self.timeout_pending():
            self.report(dict(event='DISCARDED_RECOVERY_AUDIO'));return
        if not result.get('complete',True):
            self.report(dict(event='INCOMPLETE_UTTERANCE',reason=result.get('end_reason'),
                instruction='Pause, then say one short complete command; no movement from this audio'))
        try:
            command = self.session.parser.parse(result['text'])
        except ValueError as exc:
            background=is_background(result['text'])
            canceled=False
            if not background and self.session.pending is not None and not self.paused and not self.blocked and self.healthy():
                self.session.cancel('REJECTED');self.boundary();canceled=True
                self.report(dict(event='PENDING_CANCELLED',reason='conflicting/ambiguous unsupported speech'))
            self.report(dict(event='REJECTED_TRANSCRIPT',reason=str(exc),background=background,pending_cancelled=canceled))
            return
        if command.intent == Intent.STOP:
            return  # Worker already published STOP serial before enqueuing result.
        if self.paused or self.blocked or not self.healthy():
            return
        if self.control is not None and (self.control.last is None or self.control.pending is not None or self.clock()-self.control.last_at>=1):
            self.report(dict(event='DISCARDED_RECOVERY_AUDIO',reason='Central status unknown/stale'));return
        if self.client is not None and self.client.active:
            self.stop('new movement while ACTIVE; discard it, say it again after stop')
            return
        if not result.get('complete',True):
            if self.session.pending is not None:
                self.session.cancel();self.boundary();self.report(dict(event='PENDING_CANCELLED',reason='incomplete speech'))
            return
        if self.session.pending is not None:
            if command==self.session.pending:
                self.report(dict(event='REPEATED_PENDING',deadline=self.session.deadline,pending_id=self.session.pending_id))
            else:
                self.session.cancel();self.boundary()
                self.report(dict(event='PENDING_CANCELLED',reason='different movement; say a fresh command'))
            return
        self.session.recognize(result['text'])
        if self.session.pending:
            self.pending_since = now
            self.boundary()
            self.report(dict(event='AUTO_EXECUTE', text=result['text'], command=command.as_dict(),
                sequence=sequence, instruction='Fresh final utterance; central ARM and stationary START gates unchanged'))
            self.execute_recognized()

    def execute_recognized(self):
        """Owner-thread consume-once dispatch; no queued/manual or automatic replay."""
        self.session.confirm(self.session.pending_id)
        self.boundary()  # Discard audio captured while ARM/START was pending.
        if self.hand_mode_refusal():
            self.mode_wait = True
            self.session.cancel('MODE_WAIT')
            self.report(dict(event='EXECUTION_RESULT', offline=False, state='MODE_WAIT',
                error=self.session.error, response=self.client.last_response, mode_wait=True))
            self.session.error = ''
            self.retire('HAND-mode ARM refusal; no START sent, no authority acquired')
            self.report(dict(event='MODE_WAIT', instruction='Switch stationary to VOICE; a NEW final utterance, no /resume needed'))
            return
        # Diagnostic phase only. An ARM timeout can leave unknown authority,
        # but cannot be reported as a transmitted START. Restrictive handling
        # below is identical; this never makes the failure MODE_WAIT/safe.
        trace=[] if self.client is None else self.client.request_trace
        arm_unconfirmed=(self.client is not None and not self.client.trace_dropped and
            any(t.get('type')=='ARM' and 'receive_monotonic_s' in t and
                t['receive_monotonic_s'] is None for t in trace) and
            not any(t.get('type')=='START' for t in trace))
        self.report(dict(event='EXECUTION_RESULT', offline=self.offline,state=self.session.state, error=self.session.error,
            response=None if self.client is None else self.client.last_response,
            unconfirmed_operation='ARM' if arm_unconfirmed else None))
        if self.offline:
            self.session.cancel();self.signals.voice_since.value=self.clock()
        elif self.client is None or not self.client.active:
            if self.client is not None and getattr(self.client, 'rejected_hand_arm', lambda: False)():
                # Owner STOP/health could change after the initial refusal
                # classification. Preserve restrictive handling of that race.
                self.client.best_effort_stop()
            self.blocked = True
            self.mode_wait = False
            self.retire('ARM not confirmed; START not sent; no replay' if arm_unconfirmed else 'START not confirmed; no replay')
        elif self.keyboard_stop_only:
            self.signals.enabled.clear()
            self.report(dict(event='KEYBOARD_STOP_ONLY_ACTIVE', instruction='/stop; no spoken STOP while active in fallback'))

    def key(self, line, received):
        if self.timeout_pending() and line not in ('/stop','/cancel','/quit'):
            self.report(dict(event='CONFIRMATION_REJECTED',reason='ASR recovery in progress'));return
        if line == '/pause':
            self.paused = True
            self.signals.enabled.clear()
            confirmed = self.stop('operator pause before mode change')
            self.report(dict(event='PAUSED', STOP_confirmed=confirmed,
                instruction='Switch mode only after STOPPED/idle/stationary; pause clears no board fault'))
        elif line in ('/listen', '/resume'):
            if line=='/listen' and (self.blocked or self.failed):
                self.report(dict(event='RESUME_REJECTED',reason='Review failure with VM OFF; no automatic recovery'))
                return
            if self.client is not None and self.client.active:
                self.report(dict(event='RESUME_REJECTED', reason='STOP current intent first'))
                return
            if not self.healthy():
                self.report(dict(event='RESUME_REJECTED', reason='Workers unhealthy; no automatic worker restart'))
                return
            self.session.cancel()
            self.paused = self.blocked = False
            self.boundary()
            self.signals.voice_since.value = self.clock()
            self.signals.enabled.set()
            self.report(dict(event='MODE_WAIT' if self.mode_wait else 'LISTENING',
                instruction='VOICE mode required; fresh final speech; no board fault cleared'))
        elif line.startswith('/confirm'):
            self.report(dict(event='INPUT_REJECTED', reason='Manual confirmation removed; use Start Listening and a NEW final utterance'))
        elif line in ('/stop', '/cancel', '/quit'):
            if line=='/cancel' and not self.blocked:self.report(dict(event='PENDING_CANCELLED',reason='operator /cancel'))
            # Reader sets the priority serial even if the UDP owner is in RPC.
            return
        else:
            self.report(dict(event='HELP', commands='/listen | /stop | /pause | /resume | /quit; speech: Forward, Backward, Turn left, Turn right, Stop'))

    def close(self):
        self.paused = True
        self.signals.enabled.clear()
        if self.client is not None:
            self.client.best_effort_stop()
            self.retire('application exit')
        if self.control is not None:self.control.close()


def keyboard_reader(signals, keys, quit_event):
    try:
        while not signals.shutdown.is_set():
            raw = sys.stdin.readline()
            line = raw.strip()
            if not raw or line in ('/stop', '/cancel', '/quit'):
                signals.stop()
            if not raw or line == '/quit':
                quit_event.set()
                return
            try:
                keys.put_nowait((line, time.monotonic()))
            except Full:
                pass  # STOP mailbox is independent; never queue an old confirm.
    except BaseException as exc:
        signals.fail(exc)
        quit_event.set()


def run(args):
    offline=getattr(args,'offline_mic',False)
    if offline and args.udp:raise ValueError('Offline mock rejects UDP')
    # Validate configuration before starting any terminal thread or worker.
    if offline:factory=None
    else:
        host,port=args.udp.rsplit(':',1)
        port=int(port)
        if not host or not 1<=port<=65535:raise ValueError('invalid UDP endpoint')
        factory=lambda:UDPClient(host,port,args.udp_timeout,'B_LITE_DEVICE')
    from .operator_console import Console
    workers=Workers(args.whisper_cli,args.model,args.device,args.threads,args.asr_timeout,args.vad_rms,
                    getattr(args,'vad_endpoint',.20),getattr(args,'clip_cap',2.))
    keys,quit_event=Queue(16),threading.Event()
    reporter=Reporter(getattr(args,'event_log',None))
    console=Console(workers.signals,keys,quit_event) if getattr(args,'console','json')=='human' else None
    reporter.console=console
    from .control import ControlClient
    controller=Interactive(workers,factory,reporter,keyboard_stop_only=args.keyboard_stop_only,offline=offline,
        control=None if offline else ControlClient(host,port,args.udp_timeout))
    try:
        reporter(dict(event='STARTUP',offline=offline))
        workers.start();deadline=time.monotonic()+5
        while True:
            startup=workers.diagnostics().get('startup')
            if workers.healthy(time.monotonic()) and workers.signals.calibrated.is_set() and startup is not None:
                break
            if workers.signals.failed.is_set() or time.monotonic()>=deadline:
                controller.fail('microphone/ASR/calibration startup not ready');return 2
            time.sleep(.02)
        reporter(dict(event='AUDIO_STARTUP',diagnostics=startup))
        reporter(dict(event='READY',offline=offline,mode='LOCAL MOCK — NO UDP / NO MOTOR' if offline else 'persistent actual microphone',motion_cap_s=4,keyboard_stop_only=args.keyboard_stop_only))
        if console is None:threading.Thread(target=keyboard_reader,args=(workers.signals,keys,quit_event),daemon=True).start()
        while not quit_event.is_set() and not controller.failed:
            if reporter.failed.is_set() or (console is not None and not console.healthy()):
                controller.fail('evidence writer/console failed or stalled');break
            controller.poll()
            if controller.failed:break
            try:
                line,received=keys.get_nowait();controller.key(line,received)
            except Empty:pass
            controller.poll()
            try:controller.recognition(workers.results.get_nowait())
            except Empty:pass
            time.sleep(.005)
        controller.poll()
        return 2 if controller.failed or controller.blocked else 0
    except (KeyboardInterrupt,EOFError):
        controller.stop('Ctrl+C/EOF');return 2
    finally:
        controller.close();workers.close()
        reporter(dict(event='WORKER_DIAGNOSTICS',diagnostics=workers.diagnostics()))
        reporter.close()
        if console:console.close()
        if reporter.failed.is_set():raise AudioError("Evidence log incomplete; no success claim")
