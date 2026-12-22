"""Small stdlib terminal, independent of JSON disk writer and UDP owner.

Only meaningful states reach this queue. Cbreak input and redraw have one owner;
noise events never erase a partially typed confirmation. No transport lives here.
"""
import os
from queue import Queue, Empty, Full
import select
import sys
import termios
import threading
import time
import tty


def message(e):
    kind=e.get('event')
    if kind=='STARTUP':return 'Starting microphone — keep quiet:1–2s stabilization, then400ms calibration.'
    if kind=='READY':return ('LOCAL MOCK — NO UDP / NO MOTOR\n' if e.get('offline') else 'B_LITE_DEVICE — actual central acceptance required\n')+'VOICE READY — Listening\nSay Forward / Go back / Left / Right / Stop.'
    if kind=='PENDING_CONFIRMATION':return f'Heard: {e["text"]!r}\nCommand: {e["command"]["intent"]}\n{e["prompt"]} or /cancel —10s, no automatic confirmation.'
    if kind=='CONFIRM_RESULT':
        if e.get('unconfirmed_operation')=='ARM':
            return 'BLOCKED — ARM not confirmed; no START sent. CUT VM; review before a new session.'
        if e.get('offline'):return 'CONFIRMED LOCAL ONLY — no UDP / no motor. Listening.'
        r=e.get('response') or {}
        if e.get('mode_wait'):
            return 'MODE_WAIT — HAND selected; ARM refused, no START. Switch stationary to VOICE; say a NEW command and confirm its NEW ID. No /resume needed.'
        if r.get('reason')=='WRONG_MODE' and r.get('request')==1:
            return 'BLOCKED — ARM refused: HAND selected; no START sent. Stationary VOICE ACK required, then /resume and fresh speech/confirmation.'
        return ('ACTIVE — STM32 ACCEPTED. Say Stop or /stop.' if r.get('authority')=='ACCEPTED' and r.get('state')=='ACTIVE' else 'BLOCKED — START not confirmed; review before resuming.')
    if kind=='STOP':
        if not (e.get('offline') or e.get('confirmed')):return 'STOP UNCERTAIN — CUT VM; BLOCKED.'
        prefix='STOPPED — LOCAL ONLY; no hardware claim.' if e.get('offline') else 'STOP confirmed.'
        if not e.get('offline') and e.get('central_mode') in ('OFF','HAND','VOICE') and e.get('central_state')=='IDLE':
            prefix+=' Central '+e['central_mode']+' / IDLE.'
        if e.get('failed'):return prefix+' BLOCKED — worker/application failed; keep VM OFF.'
        if e.get('blocked'):return prefix+' BLOCKED remains — review with VM OFF; /resume only after safe VOICE readiness.'
        if e.get('paused'):return prefix+' PAUSED — switch only while stationary; /resume after actual VOICE ACK.'
        if e.get('mode_wait'):return prefix+' MODE_WAIT — new speech +confirmation checks actual VOICE authority; no automatic restart.'
        if e.get('central_mode') and e.get('central_state')=='IDLE':return prefix+' Listening.'
        return 'STOPPED — LOCAL ONLY; no hardware claim. Listening.' if e.get('offline') else 'STOP confirmed — Listening.'
    if kind=='ASR_RECOVERED':return 'Recognition timed out; pending cleared. Pause briefly, then say a fresh command.'
    if kind=='PENDING_CANCELLED':return 'Pending canceled: '+e['reason']+' — Listening.'
    if kind=='CONFIRMATION_EXPIRED':return 'Confirmation expired — Listening.'
    if kind=='CONFIRMATION_REJECTED':return 'Confirmation rejected — use the current ID only.'
    if kind=='LISTENING':return 'VOICE READY — Listening.'
    if kind=='MODE_WAIT':return 'MODE_WAIT — no VOICE authority. Choose VOICE while stationary; new speech +manual confirmation, no /resume. No command replay.'
    if kind=='MODE_READY':return 'VOICE authority verified by STM32 — stationary ARM passed for this freshly confirmed command.'
    if kind=='PAUSED':return 'PAUSED — no movement; /resume needs fresh speech.'
    if kind in ('FAIL_CLOSED','UNCERTAIN'):return 'BLOCKED — '+e.get('reason','failure')+'; CUT VM, no automatic restart.'
    if kind=='TERMINAL':return e['state']+' — '+('Listening.' if e['state'] in ('STOPPED','COMPLETED','LIMIT','CLOSED') else 'BLOCKED; CUT VM and review.')
    if kind=='ERROR':return 'ERROR — '+e['error']+'; no movement. Keep/cut VM OFF.'
    return None


class Console:
    def __init__(self, signals, keys, quit_event, stdin=None, stdout=None):
        self.signals,self.keys,self.quit=signals,keys,quit_event
        self.stdin=stdin or sys.stdin;self.stdout=stdout or sys.stdout
        self.queue=Queue(32);self.failed=threading.Event();self.shutdown=threading.Event()
        self.last_tick=time.monotonic();self.line='';self.escape=''
        self.live_lock=threading.Lock();self.live='STARTING';self.pending_prompt=None
        self.toast=None;self.toast_until=0.;self.toast_at=0.;self.live_dirty=False
        self.last_live_draw=0.
        self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()

    def publish(self,e):
        kind=e.get('event')
        if kind=='LIVE_STATUS':
            state=e['state']
            if state=='PENDING':value=f"PENDING — /confirm {e['pending_id']} or /cancel"
            elif state=='RECORDING':value='RECORDING — speech detected'
            elif state=='RECOGNIZING':value='RECOGNIZING'
            elif state=='WAITING_QUIET':value='RECOVERING — pause briefly; waiting for quiet input'
            elif state=='ACTIVE':value='ACTIVE — '+('RECORDING' if e.get('recording') else 'RECOGNIZING' if e.get('asr_sequence') else 'say Stop or /stop')
            else:value=state
            with self.live_lock:
                self.live=value;self.live_dirty=True
                if state=='PENDING':self.pending_prompt=f"/confirm {e['pending_id']} or /cancel"
                elif state in ('RECOVERING','BLOCKED','PAUSED'):self.pending_prompt=None
            return
        if kind in ('REJECTED_TRANSCRIPT','INCOMPLETE_UTTERANCE','DISCARDED_STALE_AUDIO'):
            if kind=='REJECTED_TRANSCRIPT' and e.get('background'):return
            now=time.monotonic()
            with self.live_lock:
                if now-self.toast_at>=2:
                    self.toast=('Incomplete audio — pause; say one short command.' if kind=='INCOMPLETE_UTTERANCE' else
                                'Audio too old/context changed — say it again.' if kind=='DISCARDED_STALE_AUDIO' else
                                'Not a command — use Forward, Go back, Left, Right or Stop.')
                    self.toast_at=now;self.toast_until=now+2;self.live_dirty=True
            return
        with self.live_lock:
            if kind=='READY':self.live='LISTENING';self.live_dirty=True
            if kind=='PENDING_CONFIRMATION':self.pending_prompt=e['prompt']+' or /cancel'
            elif kind in ('STOP','PENDING_CANCELLED','CONFIRMATION_EXPIRED','CONFIRM_RESULT','FAIL_CLOSED','UNCERTAIN','ASR_RECOVERED','PAUSED','TERMINAL','MODE_WAIT','MODE_READY'):
                self.pending_prompt=None
                if kind=='STOP':self.live=('BLOCKED' if e.get('blocked') or e.get('failed') or not (e.get('offline') or e.get('confirmed')) else 'PAUSED' if e.get('paused') else 'MODE_WAIT' if e.get('mode_wait') else 'STOPPED')
                elif kind in ('FAIL_CLOSED','UNCERTAIN'):self.live='BLOCKED'
                elif kind=='PAUSED':self.live='PAUSED'
                elif kind=='ASR_RECOVERED':self.live='RECOVERING — pause briefly'
                elif kind=='MODE_WAIT':self.live='MODE_WAIT'
                elif kind=='MODE_READY':self.live='AUTHORIZED — awaiting confirmed START result'
                elif kind=='CONFIRM_RESULT':
                    response=e.get('response') or {}
                    self.live='LISTENING' if e.get('offline') else 'MODE_WAIT' if e.get('mode_wait') else 'ACTIVE' if response.get('authority')=='ACCEPTED' and response.get('state')=='ACTIVE' else 'BLOCKED'
                elif kind=='TERMINAL':self.live=e['state'] if e['state'] in ('STOPPED','COMPLETED','LIMIT','CLOSED') else 'BLOCKED'
                else:self.live='LISTENING'
                self.toast=None;self.live_dirty=True
        text=message(e)
        if text is not None:
            try:self.queue.put_nowait(text)
            except Full:self.failed.set()

    def accept(self,line):
        if line in ('/stop','/cancel','/quit'):self.signals.stop()
        if line=='/quit':self.quit.set();return
        try:self.keys.put_nowait((line,time.monotonic()))
        except Full:pass  # Priority STOP above does not depend on this queue.

    def draw(self,text='',is_tty=False):
        if is_tty:
            with self.live_lock:
                status=('PENDING — '+self.pending_prompt) if self.pending_prompt else self.live
                if not self.pending_prompt and self.toast and time.monotonic()<self.toast_until:status+=' | '+self.toast
            self.stdout.write('\r\033[K'+(text+'\n' if text else '')+status+' | > '+self.line)
        elif text:self.stdout.write(text+'\n')
        self.stdout.flush()

    def run(self):
        saved=None
        try:
            fd=self.stdin.fileno();is_tty=os.isatty(fd) and self.stdout.isatty()
            if is_tty:saved=termios.tcgetattr(fd);tty.setcbreak(fd);self.draw(is_tty=True)
            while not self.shutdown.is_set() or not self.queue.empty():
                self.last_tick=time.monotonic()
                try:self.draw(self.queue.get_nowait(),is_tty)
                except Empty:pass
                now=time.monotonic()
                with self.live_lock:
                    if self.toast and now>=self.toast_until:self.toast=None;self.live_dirty=True
                    redraw=self.live_dirty and now-self.last_live_draw>=.2
                    if redraw:self.live_dirty=False;self.last_live_draw=now
                if redraw and is_tty:self.draw(is_tty=True)
                if self.shutdown.is_set():continue
                if not select.select([fd],[],[],.03)[0]:continue
                data=os.read(fd,128)
                if not data:self.signals.stop();self.quit.set();return
                for ch in data.decode('ascii',errors='ignore'):
                    if ch=='\x1b':self.escape=ch;continue
                    if self.escape:
                        if ch.isalpha() or ch=='~':self.escape=''
                        continue
                    if ch in ('\r','\n'):
                        line,self.line=self.line,''
                        if is_tty:self.draw(line,is_tty)
                        if line:self.accept(line)
                    elif ch in ('\x7f','\b'):self.line=self.line[:-1]
                    elif ch.isprintable() and len(self.line)<128:self.line+=ch
                    if is_tty:self.draw(is_tty=True)
        except (OSError,ValueError):self.failed.set();self.signals.stop();self.quit.set()
        finally:
            if saved is not None:termios.tcsetattr(fd,termios.TCSANOW,saved)

    def healthy(self):return not self.failed.is_set() and time.monotonic()-self.last_tick<=.5

    def close(self):self.shutdown.set();self.thread.join(timeout=1)
