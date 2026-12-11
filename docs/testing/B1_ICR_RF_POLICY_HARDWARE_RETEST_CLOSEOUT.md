# B1 ICR RF policy hardware retest — closeout 11/12/2026

**FLASHED / VERIFIED. B1 HARDWARE FAIL / BLOCKED before functional authorization.**
HARDWARE-ONLY, VM motor physically disconnected by one operator confirmation.
No source edit, rebuild, diagnostic candidate, STM32 reset/flash, stage/commit/push.
After the operator released Hand/returned Neutral, both captures were closed;
this closeout uses existing evidence only. No further K0/reset/flash/capture.
No software correction or root-cause investigation is implemented here. Stop for review.

1. Firmware identities / flash verification

| Board | App BIN bytes / SHA256 | Verification |
|---|---|---|
|Hand, MAC38:18:2B:2E:E9:D4|769952 / `45feb88c39bf8304a4790a56faa7c0a2d63ac9ef60c156fa65cfd839ea3d5865`|Selected final artifact flashed once; bootloader/partition/app write hashes verified; boot ELF prefix `b93bd678a` matches|
|Bridge, MAC38:3E:51:CB:11:DC|757920 / `c203103f9e614a28f8552c2b9f8d381ece3fdf4165e723b0b94e2d481e02e31a`|Selected final artifact flashed once; three write hashes verified; boot ELF prefix `66950278a` matches|
|STM32, ST-LINK37FF71064E57343643E71443|9824 / `2632ab35f2b46e12fdf0cfbb2afacdbeaba07b3b6c0acba1bf3c0f22fad9acba`|HOTPLUG9824-byte readback byte-identical; retained; no reset/flash|

Hand full ELF SHA256 `b93bd678ae002f2993acc7a97a9f53fe09b9de13a8dc6e800d41b10d8a12f46f`.
Bridge full ELF SHA256 `66950278ad53f1893f1051ff76c7a38ecb19587fe50c600d1d35ee855edfc20c`.
Full sdkconfig hashes match the accepted RF-policy manifest:
Hand `473a761e023a8d5dce263f2f8ee3e06161e2157eebba8867827e2db27f534638`;
Bridge `5e6b8b410a218e56ed8477797407358020dfc73e72dd05cbc37253290a0a797c`.
Exact archived flasher offsets/config used. MAC was checked before each write,
not inferred from ttyUSB number. ESP verification is write-data hash plus boot
identity, not a full-flash readback. STM32 had full selected-BIN readback.
ESP ROM-identification/flash resets were authorized preparation, not reset-safety
trials. Consoles opened once with DTR/RTS false; POWERON boot lines were captured,
so port-open/flash settling is not assumed electrically nonintrusive. Hand's
initial pre-boot tail fragments are preserved, not treated as the new baseline.
The old runbook's initial-artifact paths were superseded by the explicitly
accepted RF-policy manifest; no firmware mixing.

2. Baseline / UART and RF counters

Hand calibration PASS: `cal=1`, Neutral/OK, mapping VERIFIED. Current captured
boot IDs: Bridge `2007904b52bbdbe8`, Hand `770f956f47575738`; STM32 tuple matches.
Ten-second baseline: STM32 tick7180692→7190654, **493 accepted command updates
in9962ms =20.207ms/update average**, no new rejections, START or STOP. This is
an average from accepted-count/tick deltas, not a per-packet jitter trace.

| Counter window | UART errors | Parser errors | Ring overflow |
|---|---:|---:|---:|
|Before ESP preparation → settled baseline|2771→5440 (+2669)|5→11 (+6)|0→0|
|Settled baseline → final|5440→5440 (0)|11→11 (0)|0→0|

Preparation-window notifications are separated from settled deltas; no electrical
cause is inferred. `max_slice=9` is retained/cumulative, not a WCET measurement.
**RF MAC success/failure, callback timeout, suspended/recovered, FIFO counters were
not directly measured on the running ESPs.** This build does not periodically log
them; the available USB surfaces were USB-UART and ST-LINK, not a nonintrusive ESP
RAM/debug feed. Their old software/previous-run values are not reused as current
measurements. Bridge emitted no FIRST_FAULT diagnostic snapshot in this run.

3. Two current K0 recoveries / sessions

Let S0=`16858809921280605044`, S1=`16858809921280605045`,
S2=`16858809921280605046`, S3=`16858809921280605047`,
S4=`16858809921280605048`. These are runtime tokens, not clock values.

| Event | Observed transition | Cumulative recoveries | First observed state / STM32 tick |
|---|---|---:|---|
|Current K0 #1, historical TRANSPORT2|S0→S1|1→2|READY/fault0 at7241371|
|LINK_TIMEOUT episode1|S1→S2|2 unchanged|FAULT1 at7287891|
|Current K0 #2, after fresh disabled Neutral returned|S2→S3|2→3|READY/fault0 at7582901|
|LINK_TIMEOUT episode2|S3→S4|3 unchanged|FAULT1 at7584530|

Operator reported one press/release for each current K0 request; the cumulative
starting recovery1 belongs to prior history. No extra K0 was requested while
READY. Recovery did not START or preserve an old intent. K0 is not established as
the cause of either later timeout. No STM32 reboot or counter reset intervened.
Second recovery did not sustain READY: last sampled READY7584212, first sampled
FAULT7584530. Its first READY and first fault observations are1629ms apart;
this is an observation interval, not exact recovery-to-fault latency.

4. Two LINK_TIMEOUT episodes

Both faults are **LINK_TIMEOUT1**, distinct from historical TRANSPORT2 and Bridge
LINK_FAULT5. No new UART/parser/overflow counter coincided with either episode.

- Episode1: last sampled healthy7287567, first sampled fault7287891, host
  **14:27:59.314 ICT** (`07:27:59.314 UTC`). Session S1→S2, intent0, starts0/stops0.
- Episode2: last sampled healthy7584212, first sampled fault7584530, host
  **14:32:52.796 ICT** (`07:32:52.796 UTC`). Session S3→S4, intent0, starts0/stops0.

Snapshots: `raw/gestures_stop_072/073.json` and
`raw/neutral_press_check_173/174.json`. These timestamps are host observation
starts and live target reads; neither is a timestamp of the exact fault instruction.
Relevant session/last_rx/beacon/fault values agree across first/private/second
reads at each fault snapshot, although the complete publication pair is not coherent.

5. Classifier, VALID, Hand button and intent

Around episode1, classifier logs change Neutral (relative roll about-3.8°) →
AMBIGUOUS/DIAGONAL_OR_BORDER (roll-6.1°), then return Neutral. Around episode2,
Neutral (pitch5.1°, roll4.6°) → AMBIGUOUS/DIAGONAL_OR_BORDER (pitch6.3°), then
Neutral (pitch5.1°). These are500ms/transition log observations correlated by host
receipt time, not synchronized packet-generation timestamps.

At both first-fault observations, STM32's latest decoded Hand command has
**flags0 (VALID=0), command0, intent0**, already in the renewed session. Before
fault, the latest sampled Hand command was disabled/fresh (flags1); afterward,
flags1 commands again arrive and are accepted while fault stays latched for K0.
Across captured packets only flags0/1 were sampled; ENABLE/PRESS_QUALIFIED was
not observed. Runtime intent0 was sampled in first/private/second reads throughout.

Operator reported the full gesture/two-STOP group, later holding Hand at Neutral
after K0, and finally releasing Hand/returning Neutral. **Raw Hand GPIO27 level
and exact press/release timestamps were not measured.** STM32 PE4 reads are K0,
not Hand. Disabled flags do not prove the Hand button was physically released:
qualification, fault, input validity and session logic can also suppress enable.
No GPIO/wiring failure or exact reason for absent qualified intent is concluded.

Whole Hand capture logs contain Neutral918, RIGHT57, Ambiguous89, Invalid77
entries; Invalid includes DWELL66, ACCEL5, FAST_MOTION3 and calibration3.
FORWARD/BACKWARD/LEFT classifier states were not positively logged. Operator
performed poses and classifier output are different evidence levels; the report
does not relabel the reported actions as successfully recognized directions.

6. Command reception continued

Physical/application traffic did **not** remain frozen at either fault. For
example, the post-first-fault observation window receives73325 UART bytes over
25230 target ms, with accepted+282/rejected+965 and no UART/parser/overflow delta.
The120-second Neutral check has RX+351526, accepted+5914/rejected+64 and no such
error delta. Final tick7666510: RX2104702, accepted32128, rejected3518, Hand/Bridge
IDs still match, have_rx1/released1, last_rx7666494 and beacon7666440. Last packet
is fresh disabled flags1 in S4, while fault1 remains latched. Accepted-count growth
means valid disabled states continue; it does not mean motion is authorized.

7. Which timestamp expired

Unchanged STM32 contract: while have_rx is set, fault if either
`now-last_rx >=200ms` or `now-beacon >=160ms`. Only admitted valid current-session,
increasing-sequence commands refresh those fields. An arriving invalid packet
with a newer beacon does not itself renew authority/freshness.
All values below are **STM32 milliseconds**, not host or ESP clocks.

| Episode | Retained last valid receive | Retained beacon | Receive+200 | Beacon+160 | First fault snapshot tick |
|---|---:|---:|---:|---:|---:|
|1|7287550|7287480|7287750|**7287640**|7287891|
|2|7584335|7584280|7584535|**7584440**|7584530|

The earlier deadline in both is the retained **beacon+160ms**. Episode1 is first
observed after both deadlines, so the snapshot alone cannot identify the precise
condition/tick when fault latched; beacon expiry is the earlier eligible deadline.
Episode2 is already faulted with receive age195ms (<200) and beacon age250ms
(>=160): this supports beacon expiry rather than the200ms receive watchdog at
that observation. The same retained values appear in all three fault reads;
there is still no atomic fault-event trace proving the exact latch tick.
New invalid packet beacons7287800/7584480 are in the latest-packet observation,
not the retained last-valid freshness fields. They do not legalize the stream.
No physical motor STOP, RF on-air or tight logical STOP latency is inferred.

8. Bridge FIRST_FAULT / RF TX lock

Bridge console contains boot/identity only: **no FIRST_FAULT or FIRST_TIMEOUT**,
no observed Bridge STOP or LINK_FAULT notification. No sustained TX lock is
established; valid command reception continues after both source timeouts.
This does not prove zero RF MAC failures or zero transient callback interruptions.
The final firmware has no recoverable-interruption console event and ESP RAM
counters were unavailable through these surfaces. Therefore ticket/message type,
callback deadline/late completion, suspended/recovered counter and A/B/C transport
recovery classification are **not directly exercised/verified here**. Do not
classify these LINK_TIMEOUT episodes as callback timeout, global RF integrity
failure, or proof that the physical RF cause was fixed.

9. Why no START / functional coverage

STM32 lifetime starts0 and stops0 before/after the task; no reset cleared them.
All observed runtime copies have authority0/command0/intent0. Fault prevents
starting; a new qualified valid intent and direction were not observed admitted.
That is the confirmed boundary, not a proven root cause of the missing intent.
The raw Hand GPIO/button qualification trace is absent and transient packet/
input states between snapshots can be missed. Do not claim a broken button,
specific code bug, or operator error from these data alone.

| Acceptance item | Current result |
|---|---|
|Operator gesture/two-STOP group|Reported completed; end-to-end authorization NOT VERIFIED|
|Four-direction mapping at STM32|No command1..4/START; NOT VERIFIED|
|Release-to-STOP / Neutral-to-STOP / STOP precedence under RUNNING|No preceding RUNNING, stops0; NOT VERIFIED|
|K0/local recovery and no-auto-start|Two current recoveries observed safe-off; READY later lost to source timeout|
|Output inhibit|Observed in636 snapshots, STBY latch/input LOW and TIM4 clock OFF; PD12/13 input|
|Controlled radio loss / reconnect / fresh restart / held-at-boot / independent board-reset safety|NOT RUN after blocker; preparation resets are not substituted for these tests|
|RF late/missing callback controlled recovery|NOT VERIFIED; no identified interruption trace|

10. Communication loss versus invalid-input/freshness timeout

Actual communication loss would require evidence of missing source delivery or a
controlled disconnection test. Neither is established here. These episodes have
ongoing packet delivery, latest VALID0, adjacent AMBIGUOUS logs and retained valid
freshness expiring. They are **consistent with invalid-input/freshness timeout
while the transport continues**. Exact contribution of classification dwell,
sample age, publisher scheduling, debounce/session timing or RF gaps remains
unresolved. A500ms classifier log and roughly0.33s snapshots are not a complete
20ms input/packet trace. This is an observed availability blocker at the validity/
freshness/authorization boundary; no hardware/software root cause is declared.

Snapshot limits:636 live HOTPLUG observations;121 runtime two-read pairs equal,
**0 publication-same-even pairs**. No halt/reset/write was used for observation.
Runtime publications/ISR counters/last-packet fields are non-atomic. Stable zero
START/authority/intent and direct GPIO/RCC observations recur; they are not an
atomic transition trace, a powered safety claim, or exact latency measurement.

11. Evidence and Git

Namespace: `docs/testing/evidence/B1_ICR/hardware/session_20261211_03_rf_policy/`.
[Verification summary](evidence/B1_ICR/hardware/session_20261211_03_rf_policy/verification.json),
[firmware verification](evidence/B1_ICR/hardware/session_20261211_03_rf_policy/firmware_verification.json),
[recovery transitions](evidence/B1_ICR/hardware/session_20261211_03_rf_policy/recovery_transitions.json),
correlated first/second timeout JSON, command logs, all636 raw/text snapshots,
closed raw consoles, operator confirmations and before/after preservation records.
Helper copies/offline analysis are evidence scripts, not firmware candidates.

9258 pre-existing evidence/archive files and accepted firmware/config artifacts
are preserved by hashes.80 task-start inputs are checked unchanged except live
PROJECT_STATUS documentation, whose prior exact copy is retained. Only this
closeout, new evidence and PROJECT_STATUS are written in the hardware task.
Branch `develop`, HEAD `277d4c2808ea805b6dc410d36273b3fb15e14f79`, index empty;
pre-existing dirty B1/M9 workspace preserved, no stage/commit/push.
No source correction or rebuild. No further hardware action during final closeout.

12. Verdict / exactly one next step

**B1 HARDWARE FAIL / BLOCKED before functional authorization.** Baseline and
inhibited local recovery observed, full B1 functional acceptance incomplete.
Do not proceed to B2. Operator is released/Neutral; captures closed.

**Exactly one next step: review this hardware closeout and its evidence.**
No software investigation/correction or additional hardware test starts before review.
