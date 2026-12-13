# B2 — Policy C v3 UART error / RX stall: focused offline investigation

12/12/2026, Asia/Bangkok. `develop`, HEAD `427a7ea2a1d909635b9d1dff4d144895f742d790`.
**Verdict: strong software hypothesis requiring one targeted hardware observation.**
Most likely mechanism: a persistent USART ORE with RXNE=0 repeatedly re-enters the
existing error→abort→re-arm path without clearing the hardware error flag. That
conditional source mechanism is reproduced; **its occurrence/onset on these boards
is not proven**. It exists in both v2 and v3, so this is not a proven Policy C
regression. No firmware correction is implemented by this investigation.

## Evidence and identities

[Offline verification](evidence/B2_ICR/UART_STALL/investigation_20261212_01/verification.json)
checks both complete snapshot streams against all raw frozen dumps, command-log
hashes, manifests, readbacks and candidate artifacts. All 417 snapshots match raw
v3/88-word dumps; 838 capture commands exited 0. Capture command success does not
mean a healthy UART baseline. Both helpers ended at the failed READY gate.

| Capture | Samples | Target elapsed | UART errors | Rate/s | RX |
|---|---:|---:|---|---:|---|
| `baseline_44pv6hdz/capture_e0rnhtkg` | 208 | 24894ms | 902320→949289 | 1886.759862 | 2295→2295 |
| `baseline_rv8u7sy2/capture_63reiqv6` | 209 | 24926ms | 1202562→1249590 | 1886.704646 | 2295→2295 |

Every sample: sequence15, session hi/lo1503350792/514550322, TRANSPORT2, recoveries0,
parser/overflow/comm_soft/resyncs/hard0. Feedback valid; authorization, drive permit,
starts/generation, PI mask/duty, STBY/CCRs0; output inhibited. Target tick and sample
IDs progress. All downstream first_* remain empty (`first_valid=0`), consistent with
initialization after this firmware flash; no new downstream Motion fault.
Operator reports K0 once per baseline and one Bridge-reset attempt between them;
there is no Bridge boot-ID trace proving that attempted reset in these captures.
No STM32 reset is indicated by these counters/ticks. No USART register/error-subtype
observations or passive UART waveform were recorded.

Flash verification is combined from separate preserved sessions; their original
FAIL records are not rewritten:

| Image | Bytes | Full SHA256 | Evidence |
|---|---:|---|---|
| STM32 VM-OFF v3 | 33636 | `bfb1c9c0a4b744c28678ab0e54b903774a35cd7f8e3662600015aa95c959b9a5` | original `flash_7p9a8k1u/flash_qfdz19rl`, plus both baseline readbacks |
| Hand | 770688 | `396f6051e0bda99da9030dd3caa3f0cf4ff1f48ca0af5ef2a04c9ff1b728b2ca` | `flash_esp_yvv4layi`: MAC, write, all three full readbacks PASS |
| Bridge | 758048 | `a10dfde9553b0242188f8ac35c6ebb049f9b00c61892c94530326907fe9c3e41` | same session: MAC/write/bootloader PASS; `bridge_chunked_readback_slsal78g`: six app chunks concatenate byte-identically, app and partition hashes PASS |

All use candidate manifest SHA256
`abd110bf3cbb2bf8621b11d6a91cf97e4217da9a4504dc14c844b0d7dc3ca4d8`.
Prior v2 FORWARD readback was33228 bytes/SHA
`489e70fc1ff6a1cf8729fe9fac43064ee1dd70527d52e33c58dd1f2e917168de`;
its145 saved snapshots show RX520331→606963 and UART45 unchanged. Earlier
FORWARD/BACKWARD/LEFT evidence retains its original scope. That establishes a
changed observed outcome, not the cause of the new stall.

## Actual receive and recovery paths

Locations below refer to the hash-verified current source:

- `Core/Src/stm32f4xx_it.c:205`: USART2 IRQ calls `HAL_UART_IRQHandler`. ICR excludes
  the historical `stm32_uart2_irq_begin/end` hooks. HAL registered callbacks are
  disabled; the ICR callback overrides are used. No legacy transport is resumed.
- `ICR/Src/icr_stm32.c:64,67–77`: one-byte interrupt receive. A clean callback
  queues the byte and re-arms. A byte with HAL ErrorCode nonzero is discarded and
  sets `rx_error`; it cannot reach the parser. Only `HAL_UART_ErrorCallback`
  increments `uart_errors`, **once per callback, not once per physical bad byte or
  flag bit**. Queue overflow/re-arm failure sets `rx_error` but does not itself
  increment this counter.
- `Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c:2355–2410`: IRQ reads SR,
  CR1 and CR3, classifies PE/FE/NE/ORE, and reads receive DR through
  `UART_Receive_IT` only if the sampled RXNE and RXNEIE are set. That helper at3628
  additionally requires BUSY_RX. ORE at2416 aborts RX (`UART_EndRxTransfer`,3370),
  disables RXNEIE/PEIE/EIE, sets RxState READY, then calls the error callback.
  FE/NE without ORE are handled as nonblocking errors; HAL clears software
  ErrorCode after their callback. PEIE is not normally enabled with parity NONE.
- `ICR/Src/icr_stm32.c:79–87,101`: repair hard-latches TRANSPORT, inhibits outputs,
  masks USART2 IRQ, aborts RX, discards queued bytes/parser partial state, clears
  the software rx_error flag, and re-arms before enabling IRQ. The hard fault does
  **not** bypass UART servicing: the main loop still runs repair, receive parsing
  and status transmission. K0 does not perform a USART reset or flag clear.
- HAL `HAL_UART_AbortReceive` at2004–2048 resets interrupts/count/state; it does
  **not** read SR/DR or clear peripheral error flags. `UART_Start_Receive_IT`
  at3263 clears only software ErrorCode, sets BUSY_RX and re-enables EIE/RXNEIE.
- `ICR/Src/icr_stm32.c:142`: `rx_bytes` counts main-loop dequeuing work, not physical
  wire arrivals or every DR read. Error callbacks can discard bytes and repair
  can flush the ring; frozen rx_bytes alone does not prove an electrically silent
  line. This distinction also permits continuous bad input as an alternative.

The required ORE/FE/NE/PE clear sequence is a read of SR followed by a read of DR,
also explicit in the local HAL clear macros (`stm32f4xx_hal_uart.h:500–532`).
ORE can coexist with RXNE=0. See ST [RM0090, USART receiver/error handling](https://www.st.com/resource/zh/reference_manual/DM00031020.pdf#page=978).
Reading SR alone is not a complete flag clear; reading a register range that
includes DR can consume RX data/clear evidence.

Under **ORE=1/RXNE=0**, the current handler skips the DR read, aborts RX and invokes
the callback. Repair then re-enables the same uncleared peripheral condition. This
can give one additional error callback per receive re-arm without any new byte.
Blocking ORE temporarily disables its RX interrupts, allowing main-loop progress;
that fits the continued ticks/feedback better than an assumed unbounded FE-only
interrupt storm. The exact1887/s cannot be derived from source without target loop/
flag observations: no loop counter, subtype or cycle trace is in these captures.
The measured rate is a callback rate, not a UART bit rate or RF packet-loss rate.

K0 failure is expected while RX cannot restore fresh valid source/released proof:
`icr_recover` (`firmware/common/icr/icr.c:169`) requires transport_ok, have_rx and
the original freshness gates. This is not evidence of a broken K0 button. UART
driver errors directly hard-latch TRANSPORT; `comm_hard=0` is consistent because
that field counts Policy C frame-error escalation, not all driver faults.

## v2/v3 comparison and configuration

[Exact adapter diff](evidence/B2_ICR/UART_STALL/investigation_20261212_01/v2_v3_uart_adapter.diff):
only parser rejection/expiry now calls `frame_error`, recording reason/time and
using Policy C. Init, callbacks, repair and UART servicing are unchanged. Parser
and policy counters never advance here, so evidence points before that new branch.
New runtime/status/snapshot fields change RAM layout; raw v3 decoding was verified
against the selected image, not v2 addresses. A conditional weakness inherited
from v2 cannot alone establish why v3 now encounters it.

Build-record hashes confirm byte-identical v2/v3 `main.c`, MSP, IRQ, system-clock
source and HAL UART C/H. Bridge app and CMake selection also match its previously
retained B1 image. Selected SDK config SHA
`5e6b8b410a218e56ed8477797407358020dfc73e72dd05cbc37253290a0a797c` is unchanged.

| Side | Exact candidate configuration |
|---|---|
| STM32F407VETx | USART2 PA2 TX/PA3 RX, AF7, no pull; NVIC priority0 enabled;115200,8 data,1 stop,no parity/no flow,oversampling16; one-byte RX interrupt, no RX DMA |
| STM32 clock | SYSCLK HSI16MHz, AHB/APB1 /1; PLL configured for RNG but not SYSCLK. HAL BRR derives from PCLK1; expected BRR0x008B (nominal115108 baud). No clock-setting change between these images |
| Bridge ESP32 /IDF5.4.1 | UART2 GPIO17 TX→STM32 PA3; GPIO16 RX←STM32 PA2;115200/8N1,no flow. UART_SCLK_DEFAULT maps to APB in the selected ESP32 SDK; configured XTAL40MHz/CPU160MHz unchanged |

ESP flashing baud57600 belongs to the ROM/esptool programming connection, not the
application UART2 baud. Encoder init uses PA0/PA1 and PA6/PA7, not PA2/PA3.
These are verified **flashed-source/configuration identities**; actual live
peripheral registers, wiring levels and oscillator accuracy have not been measured
in this task. No source evidence identifies a new pin/baud/framing mismatch.

## Focused offline reproduction and certainty

Run only on host:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
python3 -B docs/testing/evidence/B2_ICR/UART_STALL/investigation_20261212_01/analyze.py
python3 -B docs/testing/evidence/B2_ICR/UART_STALL/investigation_20261212_01/reproduce.py
```

[Reproduction record](evidence/B2_ICR/UART_STALL/investigation_20261212_01/reproduction.json):
GCC host compile/run PASS for both v2 and v3. The harness extracts the exact HAL
error branch, abort/start/receive-entry functions and adapter callback/repair.
With one assumed initial ORE/RXNE0 and no new input:10000 repairs produce10000
callbacks, no receive-data helper call, safe restriction on every repair. The
no-flags control produces0 errors. No firmware target is built. NVIC scheduling,
normal DR receive behavior, DMA and physical time/rate are not simulated. The
initial peripheral condition is a **hypothesis**, not synthetic hardware evidence.
Prior platform host suites stubbed HAL receive/abort and did not model SR/DR flag
side effects, so their PASS does not rule out this inherited recovery weakness.

Ranked assessment:

1. **Strongest:** persistent ORE/RXNE0 + incomplete peripheral error clear on
   re-arm. Conditional software mechanism reproduced; target flags missing.
2. Continuous physical/framing/noise/configuration problem repeatedly generates
   errors and causes dropped/flush-only reception. Not excluded by rx_bytes0 delta;
   neither waveform nor error subtype exists. No specific bad wire/board is proven.
3. New Policy C parser/session defect is less supported: error counter comes from
   HAL, parser/resync paths have no recorded event, and UART owner/config are unchanged.

No unique hardware root cause, Policy C regression, UART hard-fault-policy defect
or physical cause is declared proven. All safety restrictions remain required.

## Exactly one next operator action: selective read-only register bundle

With VM still physically OFF, Hand released/Neutral, preserve the current latch.
**No K0, reset, flash, serial-monitor opening, DR read, halt or repeated baseline.**
Use existing ST-LINK for one bounded bundle below. Addresses come from the selected
v3 ELF/map/DWARF: huart2=0x20000034,size72; g_icr_stm32=0x20000090. UART ErrorCode
offset68=0x20000078; RxState offset66 is one byte, not a host-sized enum.
The status first36 bytes include publication/tick/loops/rx_bytes/max_slice/
overflow/uart_errors/parser/recovery. Do not use these addresses for another image.

**Prepared only; Codex has not run this hardware command.** Fresh terminal:

```sh
cd /home/kietnt/Projects/graduation-thesis-wheelchair
bash <<'BASH'
set -eu
B2_CLI=/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI
B2_OUT=$(mktemp -d docs/testing/evidence/B2_ICR/hardware/comm_policy_retest/uart_registers_XXXXXX)
for B2_SPEC in 'sr_before 0x40004400 4' 'status_before 0x20000090 36' \
  'uart_handle 0x20000034 72' 'brr_cr1_cr2_cr3 0x40004408 16' \
  'rcc_cfgr 0x40023808 4' 'status_after 0x20000090 36' 'sr_after 0x40004400 4'
do
  read -r B2_LABEL B2_ADDRESS B2_BYTES <<< "$B2_SPEC"
  if ! timeout 10s "$B2_CLI" -c port=SWD sn=37FF71064E57343643E71443 \
    mode=HOTPLUG freq=4000 -r32 "$B2_ADDRESS" "$B2_BYTES" \
    >"$B2_OUT/$B2_LABEL.txt" 2>&1
  then
    printf 'STOP: read failed; preserve %s\n' "$B2_OUT"
    exit 1
  fi
done
printf 'Read-only bundle complete: %s\n' "$B2_OUT"
BASH
```

STM32 CLI `-r32` length is **bytes**: SR uses4, never8. USART DR0x40004404 is
explicitly excluded; control reads start at0x40004408. No peripheral view/bulk dump.
Reads are live and non-atomic; SR-only reads do not themselves complete the SR→DR
clear sequence, although normal firmware may act between observations. All command
failures/timeouts stop; no retry. This needs no added analyzer/UART adapter.

Decision from this single bundle: persistent `SR &0x28 ==0x08` (ORE1/RXNE0),
increasing callback/loop counters and re-arm-compatible control state corroborate
the reproduced recovery loop; software ErrorCode may sample0 because re-arm clears
it. ORE observation still does not establish the original overrun trigger. FE/NE/
RXNE activity or different BRR/clock settings instead leave an input/configuration
measurement question. Absent/ambiguous flags are insufficient evidence, not a reason
to reset or run more baselines. Return the bundle and stop for the narrow decision.

Only this report and its offline analysis/reproduction evidence were added. Existing
firmware/configuration, candidates, old raw logs/manifests/readbacks are unchanged;
working-tree changes from earlier tasks remain uncommitted. No target rebuild,
board access/capture/reset/flash/K0/VM, commit or push. B2 baseline/functional
acceptance stays BLOCKED; full B2/powered gates and MOTOR-STARTUP-01 remain OPEN.
