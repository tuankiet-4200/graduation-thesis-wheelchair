#!/usr/bin/env python3
"""Offline archive integrity only. No subprocess/build/device access."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parent
files = json.loads((root / 'manifest.json').read_text())['files']
actual = {str(p.relative_to(root)) for p in root.rglob('*')
          if p.is_file() and p.name != 'manifest.json'}
assert actual == set(files)
for n, v in files.items():
    b = (root / n).read_bytes()
    assert len(b) == v['bytes'], n
    assert hashlib.sha256(b).hexdigest() == v['sha256'], n
s = json.loads((root / 'summary.json').read_text())
assert s['operations']['STM32_flash_sequences'] == s['operations']['K0_attempts'] == 1
assert all(s['operations'][x] == 0 for x in ('source_edits', 'builds', 'Hand_ARM_attempts', 'further_reset_or_reflash'))
assert not s['operations']['new_candidate']
assert s['ACK']['mask'] == 0 and s['ACK']['basis_age_ms'] == 34
assert s['ACK']['terminal_state'] == 1 and s['ACK']['terminal_ms'] == 144425
assert s['ACK']['recovery_committed_count'] == 1 and s['ACK']['cancel_count'] == 0
assert s['after_ACK_fault']['blocked_age_at_capture_ms'] == 11
assert s['after_ACK_fault']['capture_reason'] == 11
assert s['after_ACK_fault']['physical_episode_age_at_capture_ms'] == 3
assert s['after_ACK_fault']['recovery_counter'] == 0
assert hashlib.sha256((root / 'stm32_D1_readback.bin').read_bytes()).hexdigest() == s['readback']['sha256']
a = json.loads((root / 'after_ACK_01.json').read_text())['ack_diag']
b = json.loads((root / 'after_ACK_02.json').read_text())['ack_diag']
assert all(a[k] == b[k] for k in ('edge', 'prepare', 'retry', 'terminal', 'api_reject'))
for n in ('hand_01', 'bridge_01'):
    assert json.loads((root / f'serial/{n}.meta.json').read_text())['ended_at_utc']
print('PASS', len(files), 'D1 hardware evidence files; verified flash, committed ACK and later M2 RX_BACKLOG retained; no device access')
