# B1 ICR corrected firmware hardware retest — 11/12/2026

**Corrected ESP images FLASHED / VERIFIED; STM32 RETAINED / READBACK VERIFIED.
B1 ACCEPTANCE FAIL — blocked before functional input.**
HARDWARE-ONLY, VM physically disconnected by operator confirmation. No firmware
source edit, rebuild, candidate, stage/commit/push. No gesture, K0 retry or safety
reset/loss trial after first-fault detection; consoles closed.

A. Firmware identities / flash:

| Board | Identity | App BIN size / SHA256 | Result |
|---|---|---|---|
| Hand | MAC38:18:2B:2E:E9:D4, USB port4 |769840 / `1d150c37f0ac83abdc1280f27601d4e9ea9ba10e0529e944c5125ff057c5ccdc`|Corrected bootloader/partition/app flashed once; esptool write hashes verified; boot ELF prefix58025790f matches|
| Bridge | MAC38:3E:51:CB:11:DC, USB port2 |757568 / `db3da50514819ab9b4bb4bbf390f2f52f2b7fdbcc1e4a7a3ee63f12df827d326`|Corrected bootloader/partition/app flashed once; esptool write hashes verified; boot ELF prefix7e58ab9f4 matches|
| STM32 | ST-LINK37FF71064E57343643E71443 |9824 / `2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba`|HOTPLUG FLASH readback byte-identical; **no STM32 reset/flash**|

Artifact/config hashes match the accepted
[correction manifest](evidence/B1_ICR/LINK_FAULT_RESOLUTION/software_20261211_01/final_manifest.json).
USB paths mapped by actual MAC before writing; ttyUSB numbers alone were not used.
ESP verification is write-data hash plus boot identity, not full-flash readback.
Identity/flash ESP resets were part of the authorized preparation. Each console
opened once at115200 with DTR/RTS false before open; captured POWERON boot output
means port-open/flash settling must not be assumed electrically nonintrusive.
Crystal-estimation and4MB physical/2MB image-header warnings are preserved, no
settings changed or physical root cause inferred from them.

B. Communication baseline:

- Operator confirmed once: VM OFF,3 logic boards powered/connected, wiring/GND
  unchanged/correct, Neutral and both buttons released. No per-wire recheck asked.
- Hand calibrated successfully: `cal=1`, Neutral/OK, mapping VERIFIED. This does
  not prove its RF/application publisher remained healthy after the Bridge fault.
- Current captured Bridge boot ID `3591fa6c2fd23da4`; Hand boot
  `760456e80cd42223`. Bridge receives STM32 STATUS and transmits STATUS over RF;
  the frozen RF snapshot contains25 completed/queued/consumed callbacks.
- **No stable corrected-pair baseline PASS.** A new LINK_FAULT occurs during
  settling; STM32's current tuple has Hand ID0 and no accepted live sequence.
  Old cumulative accepted/seq values cannot be used as this session's result.
- Across preparation/flash/open window STM32 UART notifications35→2771,
  parse errors0→5. These are window-associated counts, not a confirmed electrical
  diagnosis. After captured boot through final snapshot they remain2771/5 with
  RX bytes frozen643491; quiescent RX does not establish a healthy link.
- The old233 commands/4.693s measurement belongs only to the original hardware
  session and is not relabeled as this retest's baseline.

C. LINK_FAULT correction hardware observations:

Bridge prints **FIRST_FAULT reason9 = RF_LINK**, not a UART/parser reason. Frozen
[first-fault extraction](evidence/B1_ICR/hardware/session_20261211_02_retest/first_fault_extract.json):

| Frozen field | Actual value |
|---|---:|
|RF TX ticket / type|26 / STATUS4|
|Start / submit / API return, Bridge clock ms|1311 /1311 /1312|
|Timeout at / observed, same clock ms|1361 /1361|
|Elapsed start→timeout / unchanged limit|50ms /50ms|
|FIFO depth / callback waiting|0 /1|
|Latest callback ticket / timestamp|25 /1272ms|
|Callback count/queued/dropped/bad/consumed|25 /25 /0 /0 /25|
|RF timeout/overflow/badcb/senderr/badlen/stale|1 /0 /0 /0 /0 /0|
|Owner poll gap / observed max poll gap|1ms /3ms|
|API result|ESP_OK0|

At deadline, ticket26 completion was **not present in the published callback/FIFO
state**. This differs from the fixed host case: ticket26 callback already present
at49ms, only dequeued by owner at50ms. The corrected detector remains active and
hits its genuine callback-deadline condition here. “Genuine” means the configured
50ms callback deadline was violated, **not proof of physical RF loss or a known
low-level cause**. Snapshot does not show whether ticket26 eventually completed
late or never completed. ESP_OK is submit success, not delivery/execution proof.
The original pre-correction hardware episode still cannot be assigned this cause
retroactively.

`notified=1` means local UART TX completed. Independently, STM32 last validated
packet is LINK_FAULT5/source BRIDGE2 with ID3591fa6c2fd23da4, confirming receipt
of this notification. STM32 was already latched TRANSPORT from preparation;
this is not a demonstrated READY→FAULT transition in the corrected retest.
Console prefixes1829/1848ms and Bridge `at_ms1361` are different clock origins;
do not subtract them as radio/notification latency.

D. Four directions: **NOT RUN**. No functional instructions were sent after
first-fault detection. No physical Hand press/new intent was requested. Mapping
has sensor-side VERIFIED/Neutral evidence only, not four-direction end-to-end PASS.

E. Dead-man / physical release-to-STOP / Neutral-to-STOP / STOP precedence:
**NOT RUN**. STM32 lifetime `starts=0`, `stops=0`; this is not an active STOP test.
No logical or physical STOP latency measurement claimed.

F. Hand timeout, reconnect/fresh action, held-at-boot and independent
Hand/Bridge/STM32 reset safety: **NOT RUN**. ESP reset during identity/flash is not
these explicit safety cases. STM32 stayed on the retained running image throughout.
No hardware replay/duplicate/corrupt injection interface was used.

G. Fault/recovery/output inhibit:

- Bridge new fault first-cause captured; no K0 requested because current
  establishment is blocked. STM32 `recoveries=1` is retained history from the
  previous hardware session, not a recovery in this retest. The prior operator
  correction “K0 pressed twice” remains unchanged in that original evidence.
- All four snapshots show inhibit1, command0/authorization0, starts0. STBY PD2
  output latch/input LOW, TIM4 clock OFF, PD12/13 input. No unexpected authority
  observed. These are register/live-state observations, not external waveform,
  voltage measurement, powered motor safety or full no-auto-resume acceptance.
- Final tick3825673: FAULT/TRANSPORT2, Bridge bound/Hand0, have_seq0/have_rx0,
  ring empty/rx_error0; no further RX/accepted progress after captured fault.
  Motor/PI/encoder parameters unchanged, MOTOR-STARTUP-01 OPEN.

H. Timing / limitations:
Bridge frame26's callback deadline condition is measured by its own50ms clock
comparison; no increase/disable/guard change performed. No physical radio latency
or exact callback arrival for ticket26 is available. Live STM32 HOTPLUG reads
are non-atomic; matching runtime copies at the captured snapshots and independent
register observations are retained. No halt/reset/write for observation.
The unavailable stable baseline and movement prevent measuring command cadence,
logical STOP or Hand-loss timeout in this corrected retest. Max observed slice9
is retained/cumulative, not a new retest WCET result. No Grant/Epoch, Atomic
Closure or Work Budget acceptance applied.

I. Evidence / Git:
New namespace:
`docs/testing/evidence/B1_ICR/hardware/session_20261211_02_retest/`.
[Verification summary](evidence/B1_ICR/hardware/session_20261211_02_retest/verification.json)
contains exact firmware/config identities, actual command argv/exit codes,
STM32 readback, raw consoles/first-fault, pre/post snapshots, preparation/stop and
preservation checks. Raw captures closed once, not reopened for retries.
Original B1 artifacts, corrected artifacts, old hardware/M9 and correction
software evidence remain unchanged;73 live source inputs verified unchanged.
Branch `develop`, HEAD277d4c2808ea805b6dc410d36273b3fb15e14f79, index empty;
no stage/commit/push. Only this evidence/closeout and live PROJECT_STATUS updated;
previous status copied before update.

J. **B1 verdict: FAIL / BLOCKED before functional acceptance; no B2.**
**Exactly one next step:** a separate SOFTWARE-ONLY investigation of the RF
callback deadline for ticket26/reason9 using this frozen first-fault evidence.
No additional hardware action or code change in this retest task.
