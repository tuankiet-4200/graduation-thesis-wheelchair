# B1 ICR RF transport & fault policy — software closeout, 11/12/2026

**IMPLEMENTED / HOST TESTED / BUILT. NOT FLASHED / NOT HARDWARE VERIFIED.**
Software phase complete; B1 hardware acceptance remains FAIL/BLOCKED pending a
separate retest. This is a functional fault-policy correction and robustness
improvement. It does not establish the electrical/RF cause of ticket26.
SOFTWARE-ONLY on `develop`; no board/USB/serial/ST-LINK access, flash/reset,
operator hardware action, source change to STM32/motor/PI/encoder, stage/commit/push.

A. Ticket26 / actual evidence

Ticket26 was Bridge→Hand **STATUS4**, sequence0, CONTROL owner. Bridge clock:
start/submit1311ms, API return1312ms, timeout/observation1361ms. `esp_now_send`
returned **ESP_OK0**. At50ms: FIFO0, callback waiting1; previous callback ticket25
at1272ms, count/queued/consumed25/25/25; dropped/bad/overflow/senderr/stale0.
Owner gap1ms/max3ms. See frozen
[first-fault extract](evidence/B1_ICR/hardware/session_20261211_02_retest/first_fault_extract.json)
and original `raw/bridge_console.txt` lines90–93 in that session. Console log
prefix and Bridge esp_timer have different origins; no radio latency is inferred.

B. Timeout → global fault path before this correction

`rl_send_raw` takes the sole TX slot and arms callback ticket26 before the SDK
call. `rl_poll` runs `rl_tx_poll`: no published completion at50ms sets `tx.fault`.
That sets `status.fault`; `rl_healthy()` becomes false. Bridge calls
`fail(BF_RF_LINK=9)` → `icr_bridge_fault` (drop pending, sticky LINK_FAULT5).
UART sends it to STM32; `icr_receive` maps it to TRANSPORT2, revokes intent and
renews session. There was no distinction between a STATUS TX deadline breach and
an integrity failure at the Bridge fault boundary.

C. Root cause / certainty

| Finding | Assessment |
|---|---|
|Configured callback deadline was breached in the frozen publication state|Confirmed by hardware evidence; not the earlier callback49ms/owner50ms bug|
|Callback arrived after50ms or never arrived|Unresolved; frozen snapshot cannot discriminate|
|FIFO publication loss|Not supported: queue empty, dropped/overflow0 in snapshot; fields sampled separately, not an atomic radio trace|
|Overlapping sends|No evidence; source admits only one active slot and does not release it until a queued completion is consumed|
|Registration/lifecycle mismatch|No evidence; SDK registration returns are checked, and ICR has no unregister/deinit/reinit path; no low-level Wi-Fi implementation failure ruled out|
|Overbroad hard fault policy|Confirmed in source and reproduced on host with STATUS/ESP_OK/no callback at50ms|
|RF interference, power, peer/channel, driver scheduling or lost callback|Unconfirmed; no cause selected without evidence|

Installed ESP-IDF5.4.1 header/doc were read directly, copied and hashed in
`focused_checks/`. Callback supplies MAC/status, no native transaction ID.
Documentation distinguishes MAC success from application delivery, recommends one
send at a time and queue-based callback handling, and gives no50ms completion
latency guarantee or callback-quiescence barrier used by this implementation.
No fabricated claim about prebuilt Wi-Fi driver internals. The old hardware
session's two K0 presses and the later retest's no-K0 record remain untouched;
this task adds no K0 causal claim.

D. Policy suitability

ICR has periodic source state, session/sequence validation and a STM32-originated
freshness beacon. A delayed Bridge STATUS callback alone is not proof that Hand
commands are stale or that parser/ownership integrity was lost. The inherited
RF hard latch applied the same terminal treatment used by legacy profiles;
ICR does not run the Grant/Epoch engine or need a grant-per-report deadline.
The old policy was unnecessarily terminal for ICR. The50ms detector is retained
as a **TX interruption detector**, separate from source timeout and integrity.

| Event | ICR policy now |
|---|---|
|Timely matching success callback|Retire ticket; MAC success never renews source freshness|
|Timely individual MAC failure|Count failure, retire ticket; publish only subsequent newly sampled states|
|Callback missing at50ms / later callback|Suspend TX and retain original owner/ticket/buffer/waiting; RX remains serviceable; revoke commands as below|
|Raw send API error|Separate send_errors counter; conservative TX suspension with same retained ownership; no blind retry|
|Original matching queued completion after suspension|Validate owner/ticket, retire exactly that slot; recovered counter increments; applications still revoke using suspension counter|
|Permanently absent callback|TX remains suspended; only a separately authorized board restart can re-establish SDK lifecycle|
|Unexpected/duplicate callback, wrong peer/owner/ticket, event/FIFO loss, invalid allowlisted lengths/Bridge schema, ticket exhaustion|Hard transport fault remains; Bridge reason9 (or schema8/UART reasons) still emits LINK_FAULT|
|Actual Hand/source loss or stale/duplicate stream|Unchanged STM32 LINK_TIMEOUT and local K0 recovery contract|

E. Actual correction / files

Five production files changed relative to this task's `before/` snapshot:

- `espnow_link/rf_tx.c`: ICR-only suspended state instead of terminal timeout;
  no ticket is released on expiry. Matching completion can retire that slot.
- `espnow_link/include/espnow_link.h`: ICR-only suspended/recovered/counter fields.
- `espnow_link/espnow_link.c`: publishes suspension state/counters, conservative
  API-error ownership retention; records actual raw-send API call duration.
  Existing callback49/owner50 fix and owner/queue checks remain.
- `esp32_bridge/main/app_icr.c`: interruption clears pending movement, queues
  sticky STOP, blocks Hand COMMAND/HELLO through recovery until STOP submitted,
  local UART TX complete, fresh different STM32 session, and TX unsuspended.
  Hand STOP remains admissible. Hard fault first-cause path stays intact.
- `esp32_hand/main/app_icr.c`: interruption revokes intent/release qualification,
  schedules STOP, and blocks publications until the held ticket is resolved.
  Counter check catches suspension and callback recovery in the same owner loop.

No new diagnostic-only firmware/profile, protocol format, SDK dependency or
recovery framework. No callback logging or long log on the recoverable owner
path; existing hard-fault snapshot/logger is retained. Added/extended tests in
`tests/icr`, `tests/icr_bridge`, new `tests/icr_hand`, and focused verifier
`tools/verify_icr_rf_policy.py`. Live wire-policy prose updated in
`docs/protocols/ICR_B1.md`; common ICR/STM32 executable code is unchanged.

F. Safety invariants / limits

- One outstanding RF send; no timeout-based slot release, fabricated callback,
  cached-command retransmission, or in-place SDK reset. Original late callback
  cannot be reassigned to a new send while that original completion is missing.
- Native callbacks lack a transaction ID. Validation assumes normal SDK
  one-completion-per-send lifecycle. An arbitrary duplicate native callback after
  a later send has begun is intrinsically indistinguishable; no claim is made
  of detecting that SDK contract violation. Queued stale tickets/owners and
  duplicate/unexpected callbacks while not waiting still hard-fault.
- Bridge STOP/session gate revokes existing authority. Hand holds cannot preserve
  intent or qualify a new press. Genuine source timeout remains latched and needs
  fresh disabled Neutral + local K0, then a new session and new Hand action.
- If Hand cannot transmit STOP, STM32 expires at the unchanged minimum of accepted
  receive+200ms and echoed beacon+160ms. Duplicate/old session/stale messages never
  refresh this. Admission beacon<=120ms, sample<=40ms, RF/pending residence<=20ms.
- B1 output inhibition remains permanent; no STBY/PWM/motor parameter changes.
  Host results do not prove physical stopping latency or hardware acceptance.

G. Host and build results

All relevant normal **and ASan/UBSan PASS**, final host record
`host_p549acv_/verification.json`:

| Suite | Result / scope |
|---|---|
|ICR core|11 groups /5637 checks; handshake, mapping, STOP, freshness, K0, reset/reconnect/no-auto-resume|
|Actual STM32 adapter with fake HAL|2441 checks; local button/recovery, inhibit and source timeout|
|Actual RF adapter with fake SDK|19 cases: success, timely queued callback+wrap, late callback+wrap, missing callback, API rejection with/without completion, MAC failure, sustained MAC loss, stale/wrong ticket/owner/peer, duplicate, queue overflow/loss, bounded STOP copy, stable1000 TX|
|Actual Bridge entry with fake UART/RF|21 cases: prior fault branches + late/missing/same-loop/repeated interruption, unchanged-session fence, later integrity fault; movement blocked while hold; STOP sent without global LINK_FAULT for a TX interruption|
|Actual Hand entry + actual STM32 core, fake wire/input|5 cases: late/same-loop/missing/API error/integrity; held input cannot resume; fresh release/Neutral/new press permits second start only after recovery; missing/integrity source timeout at synthetic tick240|
|Legacy Hand/RF|Policy and observation OFF/ON adapter normal/sanitized PASS;4 preprocessed source comparisons byte-identical with ICR OFF|

`focused_checks/reproduce_ticket26.c` reproduces the old global-fault policy:
before exit1 (expected), after exit0; same STATUS type/API result/50ms deadline,
not a physical RF reproduction. Sustained timely MAC failure callbacks do not
refresh actual STM32 state; stale duplicate stream still times out.
Development test failures were harness assertions/compile issues, corrected and
preserved as development logs; final suites pass. Sanitizers use existing
`detect_leaks=0` sandbox convention; address/undefined checks active.

Both affected ESP32 images built in fresh separate directories, IDF5.4.1/ESP32.
No compiler error/warning; two existing SDK Kconfig `visible if` warnings in each
selected build. No unrelated regression or STM32 rebuild.17 snapshotted common/
controller dependency inputs remain byte-identical. An intermediate Bridge build
is retained but **not selected**; the final build excludes blocking recovery logs.

H. Firmware identities / evidence / Git

| Selected firmware | App BIN bytes | SHA256 |
|---|---:|---|
|Hand `hand_stq81vxd`|769952|`45feb88c39bf8304a4790a56faa7c0a2d63ac9ef60c156fa65cfd839ea3d5865`|
|Bridge `bridge_xedx2zih`|757920|`c203103f9e614a28f8552c2b9f8d381ece3fdf4165e723b0b94e2d481e02e31a`|
|STM32 initial B1, retained / no rebuild|9824|`2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba`|

Hand ELF SHA256 `b93bd678ae002f2993acc7a97a9f53fe09b9de13a8dc6e800d41b10d8a12f46f`.
Bridge ELF SHA256 `66950278ad53f1893f1051ff76c7a38ecb19587fe50c600d1d35ee855edfc20c`.
Full sdkconfig hashes unchanged:
Hand `473a761e023a8d5dce263f2f8ee3e06161e2157eebba8867827e2db27f534638`;
Bridge `5e6b8b410a218e56ed8477797407358020dfc73e72dd05cbc37253290a0a797c`.
Peer MACs/channel6/UART2 GPIO17/16/GPIO27/MPU mapping/tick/timing unchanged.
Artifact manifest includes ELF/BIN/map, bootloader, partition, generated header,
full config, flasher args, compiler/symbol logs and command argv/exit/hash.

New namespace:
`docs/testing/evidence/B1_ICR/RF_TRANSPORT_POLICY/software_20261211_01/`.
[Final manifest](evidence/B1_ICR/RF_TRANSPORT_POLICY/software_20261211_01/final_manifest.json)
selects exactly one final pair; preserves before/after inputs, task delta and
records.9018 historical evidence/archive files are protected by before/after
SHA256 verification, including both hardware sessions, original/corrected images
and M9 archive. Previous closeouts and manifests are unchanged. Existing dirty
workspace preserved; task delta is against task-start snapshot, not Git HEAD.
`develop` HEAD `277d4c2808ea805b6dc410d36273b3fb15e14f79`, index empty.
No stage/commit/push. Check the frozen closeout with:

```sh
python3 tools/verify_icr_rf_policy.py --check
```

I. Separate hardware retest plan (not executed here)

1. Use only the final selected Hand/Bridge pair and verify exact artifact/config
   hashes. VM physically OFF, logic/wiring/Neutral/buttons confirmation once.
   Retain STM32 if identity/state allow; no automatic STM32 reflash/reset.
2. Settle console/calibration and establish live tuple/periodic command deltas,
   output inhibit/STBY LOW/PWM OFF. Startup fault uses normal K0 only if needed.
3. Continue grouped four directions, release/Neutral STOP, real Hand loss,
   reconnect/held-at-boot/independent resets and fresh-action recovery. Keep VM OFF.
4. If TX interruption occurs, check actual STOP/session revocation and recovery
   without held-intent resume; a permanently missing callback must remain blocked.
   Hard fault: retain first-fault RF snapshot and stop affected functional tests.
   Do not assume this policy corrected the underlying radio/driver behavior.
5. Measure logical STOP/source timeout only when comparable timestamps support it;
   no cross-clock radio or physical motor stopping claim. No new candidate chain
   by default, no simultaneous code edits during retest.

J. **Exactly one next step:** perform a separate VM-OFF B1 hardware retest using
this final Hand/Bridge pair. B1 hardware is not PASS; B2 remains outside this task.
Software phase ends here.
