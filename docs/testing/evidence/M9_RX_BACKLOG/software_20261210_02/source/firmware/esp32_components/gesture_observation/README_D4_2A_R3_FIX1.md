# D4.2A-R3-FIX1 — TX timeout investigation

Branch feature/demo-runtime. Diagnostic implementation and host verification;
not a demonstrated repair of the hardware timeout. No flash, commit or push.
R2 schema, classifier/calibration, neutral mock, Grant/Epoch and STM32 unchanged.

## Evidence and source findings

User hardware evidence: Hand boot8919b64761669b78, observation seq0..5 during
calibration; send/ok/fail/timeout5/5/0/0 becomes6/5/0/1. Hand then stays faulted.
Bridge capture contains startup only. This establishes a local timeout, not the
absence of a Wi-Fi callback or Bridge reception. mac_ok/mac_fail count events
consumed by the owner task, not callbacks executed by Wi-Fi.

Call path: policy_main -> go_prepare -> rl_send_observation -> send_packet ->
rl_tx_start -> esp_now_send. Before the SDK call, cb_ticket/cb_owner/waiting are
published under the existing mux. sent_cb copies owner/ticket and timestamp into
the same control event FIFO. rl_event polls timeout BEFORE dequeue and validates
owner and ticket before rl_tx_complete. Only RL_CONTROL calls hp_complete.

rl_tx_poll retains the original50ms threshold, measured from the caller-supplied
now at rl_tx_start (before encoding-to-SDK dispatch finishes). It measures lack
of consumed completion, not solely radio latency. A callback at102ms queued for
a100ms send still faults if the owner next polls at150ms. The host reproduction
proves this mechanism, but does not identify it as the hardware cause. No timeout
or event ordering policy was changed in this patch.

Both control and observation require rl_idle, with control selected first.
Observation cannot preempt an active control frame; STOP cannot preempt an
already submitted observation. On timeout, active raw storage remains quarantined
and no new TX owner may start. A late callback cannot restore health.

Actual SDKCONFIGs: ESP-IDF5.4.1, esp32, tick1000Hz, main and Wi-Fi pinned CPU0.
Owner priorities Hand3/Bridge5, logger1, IMU1. Hand owner has no I2C or console
write in its loop; latest snapshot and queues are zero-wait, delay1 tick. These
facts do not prove a scheduler latency bound. API-call entry is not an on-air
timestamp. Send return ESP_OK means submission accepted, not peer application RX.

Bridge takes observation after UART/control work; receive_cb routes type05 to a
separate one-slot mailbox. Schema checks/logging happen later, never as a radio
application ACK. UART APIs use zero wait for reads, FIFO pushes and completion;
bounded UART servicing can still delay task consumption. More importantly, a
Bridge UART/RF fault takes the existing offline -> close UART -> delay1s ->
esp_restart path. A reboot can interrupt RF availability. Current captures do not
establish a reboot at the sixth Hand send.

Ranked hypotheses requiring the next paired capture:

1. Callback not observed within50ms: RF/SDK completion delay or temporary peer
   unavailability, including a Bridge restart. No radio-level cause proven.
2. Timely callback queued but Hand owner services it too late. Reproduced on
   host; no hardware callback/queue timing existed in the supplied logs.
3. Caller-to-SDK delay or a slow SDK call consumes the existing timeout window.
4. Callback queue loss/owner error. Less supported by overflow0 and five normal
   completions, but the new counters make it distinguishable.

## Bounded diagnostics (no scheduling decisions)

Eight continuation files: espnow_link.c and include/espnow_link.h in espnow_link;
Hand and Bridge main/app_main.c; tests/hand/{Makefile,test_idf.c,idf_shim.h}; this
README. Existing R3/R2 edits are preserved separately.

`g_rf_link_status.diagnostic` contains:

- callback.count/queued/dropped/bad: callback entries, successful enqueue, lost
  TX event, invalid association. callback.ticket/owner/at_ms/latency_ms/result
  describe the latest callback (result0 MAC success,1 MAC failure).
- consumed: TX events dequeued, including an event subsequently rejected by
  owner/ticket validation. max_event_lag_ms measures dequeue minus callback;
  max_poll_gap_ms uses actual esp_timer samples, not caller now.
- submit_ms/return_ms/call_ms: SDK call-entry/return and elapsed time including
  preemption. submit_delay_ms is call-entry minus caller-supplied timestamp.
  message_type/sequence identify the latest submitted packet; send_result is
  the immediate SDK result,0 ESP_OK.
- first_timeout: frozen once, retains current ticket/owner/type/sequence,
  logical at_ms/start_ms, actual observed_ms, submit/return, poll gap, consumed
  count, queue depth, callback snapshot and callback_waiting. No later callback
  can overwrite it. Live counters continue after fault.

All times are wrapping uint32 esp_timer milliseconds. Callback fields use the
existing mux; main owns status and freeze publication. No logging/parsing in
callbacks, extra queue, heap allocation, busy wait or new recovery path. Callback
snapshot and queue depth are separate samples: they do not prove an atomic queue
state. A preemption between enqueue and diagnostic counter update may expose an
in-flight update. Compare ticket and subsequent live counters before interpreting
that boundary. Counters wrap; this is bounded RAM diagnostics, not a trace.

Existing logger queues carry synchronized value copies. rf_txdiag logs live
diagnostics with the ordinary~1Hz snapshot; FIRST_TIMEOUT is printed once per
logger boot. Bridge also prints OBS_RX counts even when no observation passes
validation. Logs may be overwritten (best effort); RAM remains inspectable.
Added fixed copies/timestamps and logger output have unmeasured target overhead;
no hard-real-time, RF-latency or WCET guarantee is claimed.

## Reproduction and verification

```sh
for suite in protocol hand bridge espnow observation_rf gesture mpu6050 control demo_runtime rx_commit grant_link; do
    make -C tests/$suite test sanitize || exit 1
done
```

Normal + ASan/UBSan PASS across these11 suites. Hand retains11 policy tests and
now27 adapter scenarios per normal/sanitized run:11 feature OFF,16 feature ON.
New scenarios: five_then_sixth, queued_delay, callback_late (MAC FAIL after51ms,
still mac_fail0 because event cannot be consumed), callback_drop, slow_submit,
inline_wrap and caller_clock. Existing stop_during_obs, stale_owner, multiplex,
observation mailbox flood and original feature OFF tests remain PASS.
five_then_sixth verifies five successful events, sixth timeout exactly50ms,
no resubmission after fault and a frozen snapshot despite a later callback.

Actual logs are local /tmp/d4_2a_r3_fix1/*_final.log and *_build_final.log, not
hardware measurements. Build ESP-IDF5.4.1/esp32 using existing directories:

```sh
. /home/kietnt/esp/esp-idf/export.sh
APP="$PWD/firmware/esp32_hand" # then esp32_bridge
OUT="$APP/build/d4_2a_r3"
idf.py -C "$APP" -B "$OUT" -DSDKCONFIG="$OUT/sdkconfig" -DIDF_TARGET=esp32 build
```

All four target builds PASS: R3 ON Hand/Bridge, and OFF baselines Hand
build/d4_1c and Bridge build/m42b. Final app sizes: Hand ON0xbc2f0, OFF0xbbca0;
Bridge ON0xba5c0, OFF0xba040. ELF SHA256 values and actual binary byte counts
are recorded in /tmp/d4_2a_r3_fix1/build_evidence.json. SDK BT Kconfig visible-if
warning is pre-existing; no hardware result is inferred from these builds.

Actual new SDK-mock outputs (normal and ASan/UBSan):

```text
RESULT: actual ESP-NOW adapter five_then_sixth PASS, 161 checks (SDK mocked, no RF hardware)
RESULT: actual ESP-NOW adapter queued_delay PASS, 38 checks (SDK mocked, no RF hardware)
RESULT: actual ESP-NOW adapter callback_late PASS, 33 checks (SDK mocked, no RF hardware)
RESULT: actual ESP-NOW adapter callback_drop PASS, 40 checks (SDK mocked, no RF hardware)
RESULT: actual ESP-NOW adapter slow_submit PASS, 28 checks (SDK mocked, no RF hardware)
RESULT: actual ESP-NOW adapter inline_wrap PASS, 38 checks (SDK mocked, no RF hardware)
RESULT: actual ESP-NOW adapter caller_clock PASS, 31 checks (SDK mocked, no RF hardware)
```

## Next user-operated hardware experiment (NO-MOTOR)

1. Leave STM32 firmware, motor inhibit and all wiring unchanged; motors absent.
   Flash the new Hand/Bridge R3 binaries with the manual commands below. Open
   both monitors before resetting, so neither boot/restart is missed. Codex has
   not flashed or reset either board.
2. Start Bridge first and capture its ready/peer/channel and periodic logs. Then
   start Hand, hold neutral and capture at least10s after fault (or30s if none).
   Do not restart immediately after timeout: late callback evidence is valuable.
3. Collect HAND FIRST_TIMEOUT, live rf_txdiag lines before/after it; Bridge
   OBS_ONLY/OBS_RX, periodic UART/RF status and any reboot/HOLD lines. Compare
   configured peer with actual other STA MAC. Cross-board clocks are not synced;
   use boot IDs, seq and recording context, not subtracting their timestamps.
4. For no callback: frozen callback.ticket differs from current ticket and
   waiting1. For queued completion: matching ticket, queued count ahead of
   consumed, waiting0; callback latency<50 and queue>0 supports late consumption.
   A matching callback latency>=50 supports late callback. dropped>0 or bad>0
   identifies separate queue/association faults. Large submit_delay/call or poll
   gap separates dispatch/SDK/owner delay. A later live callback is retained even
   though the adapter stays faulted. A previous-ticket result is not the current
   send result. q is total FIFO depth, not a dedicated TX queue count.
5. Bridge obs_rx>0 means mailbox routing; accepted>0 plus matching seq means
   application validation. Neither implies STM32 receipt. UART_FORWARD stays0.
   Any timeout must still stop all further submissions; motion remains disabled.

```sh
HAND="$PWD/firmware/esp32_hand"
BRIDGE="$PWD/firmware/esp32_bridge"
HAND_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_HAND_PORT'
BRIDGE_PORT='/dev/serial/by-id/REPLACE_WITH_VERIFIED_BRIDGE_PORT'
idf.py -C "$HAND" -B "$HAND/build/d4_2a_r3" -DSDKCONFIG="$HAND/build/d4_2a_r3/sdkconfig" -p "$HAND_PORT" -b 115200 flash
idf.py -C "$BRIDGE" -B "$BRIDGE/build/d4_2a_r3" -DSDKCONFIG="$BRIDGE/build/d4_2a_r3/sdkconfig" -p "$BRIDGE_PORT" -b 115200 flash
# Separate terminals,115200 from existing console config:
idf.py -C "$HAND" -B "$HAND/build/d4_2a_r3" -DSDKCONFIG="$HAND/build/d4_2a_r3/sdkconfig" -p "$HAND_PORT" monitor
idf.py -C "$BRIDGE" -B "$BRIDGE/build/d4_2a_r3" -DSDKCONFIG="$BRIDGE/build/d4_2a_r3/sdkconfig" -p "$BRIDGE_PORT" monitor
```

Minimal debugger views: g_rf_link_status, g_rf_link_status.diagnostic.first_timeout,
g_rf_link_status.diagnostic.callback; Hand g_hand_status; Bridge
g_bridge_observation_status and g_bridge_status. Suspend can perturb RF timing;
prefer paired serial capture, not breakpoints during the50ms window.
