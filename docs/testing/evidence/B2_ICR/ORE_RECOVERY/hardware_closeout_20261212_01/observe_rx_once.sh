#!/usr/bin/env bash
# OPERATOR ONLY. Prepared, not executed by Codex. One bounded read-only bundle.
set -eu
cd -- "$(dirname -- "$0")/../../../../../.."
printf '%s  %s\n' 2106cc3e3d56ff3820992c45a54ac6d3597babcf080a4daf8226ef49ecb147dd \
  docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/final_manifest.json | sha256sum -c -
B2_CLI=/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI
B2_OUT=$(mktemp -d docs/testing/evidence/B2_ICR/hardware/ore_recovery_retest/rx_state_XXXXXX)
date -u +%FT%TZ >"$B2_OUT/started_utc.txt"
# Lengths are BYTES. USART DR at0x40004404 is never included.
for B2_SPEC in 'icr_before 0x20000090 200' 'sr_before 0x40004400 4' \
  'uart_control 0x40004408 16' 'uart_handle 0x20000034 72' \
  'nvic_enable 0xE000E104 4' 'nvic_pending 0xE000E204 4' \
  'rx_flags 0x20000190 8' 'sr_after 0x40004400 4' 'icr_after 0x20000090 200'
do
  read -r B2_LABEL B2_ADDRESS B2_BYTES <<< "$B2_SPEC"
  if ! timeout 5s "$B2_CLI" -c port=SWD sn=37FF71064E57343643E71443 \
    mode=HOTPLUG freq=4000 -r32 "$B2_ADDRESS" "$B2_BYTES" \
    >"$B2_OUT/$B2_LABEL.txt" 2>&1
  then
    printf 'STOP: read failed; keep VM OFF and preserve %s; no retry/reset.\n' "$B2_OUT"
    exit 1
  fi
done
date -u +%FT%TZ >"$B2_OUT/ended_utc.txt"
python3 -B docs/testing/evidence/B2_ICR/ORE_RECOVERY/hardware_closeout_20261212_01/summarize_rx.py "$B2_OUT"
printf 'Return this single observation bundle and stop: %s\n' "$B2_OUT"
