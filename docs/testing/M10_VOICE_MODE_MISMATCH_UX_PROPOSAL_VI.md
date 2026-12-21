**21/12: hardware functional PASS, checkpoint PC `134f40160a62e3c3c7674f61071c15541fbca858`; proposal implemented.**
[Closeout and remaining limitations](M10_VOICE_MODE_WAIT_CLOSEOUT_VI.md).

# MODE_WAIT — đề xuất đã được duyệt và triển khai PC-only

21/12: SOFTWARE-VERIFIED / PENDING OPERATOR UX VERIFICATION. Chi tiết triển khai,
regression và thao tác app thường: [MODE_WAIT](M10_VOICE_MODE_WAIT_VI.md).
Phần dưới giữ lập luận thiết kế lúc đề xuất; các cụm “if approved/proposal only”
là trạng thái lịch sử, không phải trạng thái hiện tại. Firmware và deadlines giữ nguyên.

## Minimal state distinction

Known refusal qualifies only if previous owner was healthy/unblocked, current fresh
session has exactly ARM request1, no START ever sent, correlated validated response
REJECT/REJECTED/WRONG_MODE/HAND/IDLE/active0/tokenempty, no STOP/worker/context race.
Keep old active/UNCERTAIN/fault/failed state sticky. Merely seeing WRONG_MODE text
or a subsequent STOP ACK must not clear a pre-existing BLOCKED condition.

On qualified case:

- Consume/delete old pending once; erase token/active/cache and close that client.
- Report `MODE_WAIT — HAND selected; no START sent; choose VOICE while stationary`.
- Do not call this communication failure or advertise VOICE READY from cached mode.
- Genuine timeout/feedback loss/revocation/ambiguous START still BLOCKED, with
  existing fail-closed STOP and no auto restart. No auto `/resume` on these paths.

## Fresh readiness: important current protocol limit

Bridge's local WRONG_MODE response has epoch0/report0. A central STOPPED/IDLE ACK
proves restrictive outcome/current mode, **does not expose encoder stationary
qualification**. Existing central ARM authorizes only when stationary, selected
VOICE, fault-free, output not authorized, fresh epoch/proof. That is the existing
nonmoving stationary admission; a separate state bit cannot be inferred from IDLE.

There is **no ordinary read-only mode/stationary subscription** in UDP8765 while
unbound. Do NOT continuously send STOP while HAND is in use: it would interrupt
legitimate HAND movement. Do NOT auto-ARM in background just to poll readiness,
reuse old tokens, fake a fresh report or import a diagnostic observer into normal UI.

Smallest PC-only option (recommended for review):

1. MODE_WAIT may continue hearing **new candidates**; it never restores old pending
   or gives a READY/movement claim from mode-cache alone. UI explains that actual
   Voice readiness will be checked with the next fresh manual confirmation.
2. User switches stationary toVOICE and says a new command; manual `/confirm newID`
   triggers the existing fresh ARM RPC. No `/resume` solely for the simple mismatch.
3. **Before START**, actual central AUTHORIZED/VOICE/IDLE/fresh epoch/token verifies
   existing stationary/fault/output gates. Only that result clears MODE_WAIT for
   this newly, manually authorized movement; then existing START path/STOP-priority
   race checks apply. Nothing automatically moves just because a mode changed.
4. If still HAND: another known ARM-only refusal remains MODE_WAIT/no START. If
   timeout or ambiguous authority occurs: enter genuine BLOCKED. Each attempt is
   explicit new speech+manual confirmation, never an automatic retry of old intent.
5. Every movement still gets a new session/ARM/token; STOP/close retires them normally.

This gives automatic return to usable listening **without claiming that PC already
knows the physical mode before any new request**. If the product requirement means
“do not even listen for a new candidate until independent stationary VOICE proof”,
that stricter passive auto-resume cannot be implemented with current ordinary
unbound protocol alone. It needs an explicit approved readiness transaction or a
new read-only signal. Do not silently substitute periodic STOP/ARM polling.

Affected modules if approved: `interactive.py` for mode-wait classification/lifecycle,
`operator_console.py` for MODE_WAIT wording/status, focused interactive tests. Keep
UDP codec, firmware, feedback148ms/STOP150ms/source300ms, ASR2s and all motion caps
unchanged. A typed mode-specific exception may improve internal classification,
but exact existing decoded response +owner trace suffices; no broad transport redesign.

Focused tests required on implementation: retained confirm11 mode refusal; real
OaBNA3 UNCERTAIN remains blocked; stale pending/token cannot restart; HAND repeated
fresh confirmation never START; switch+fresh speech/confirm→actual ARM readiness→
one START; STOP/health failure during ARM blocksSTART; mode/refusal race and old
BLOCKED never auto-clear. Current3 classifier characterization tests cover actual
fixtures and malformed/START/active/token/unknown outcomes; they are **not proof
that runtime auto-recovery is implemented or hardware-verified**.
