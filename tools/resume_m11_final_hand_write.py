"""Operator-only continuation of the pinned partial Hand sector write.

Recheck ROM MD5, never rewrite a previously confirmed sector, finish only the
original application-sector plan, then full byte/SHA256+neighbor verification.
Preserve the original full before-span. Interrupted writes and after-span reads
can resume in fresh sessions. No automatic retry/reset/rollback or other-board IO.
"""
import argparse
import contextlib
import hashlib
import signal
import sys
import traceback
from pathlib import Path

import continue_m11_final_hand_hold as hold

f = hold.deploy
d, R, phase = f.d, f.R, f.phase
BASE = R / 'docs/testing/evidence/B_LITE/hardware/m11/final_regression_hand_20261224_07'
SPAN = 856064
HISTORICAL = {
    'pins.json': 'a36c32a768516d1fa4db183b079c296a0fc52e00969fc94fefefc265f276909d',
    'ABORT.json': '25c9d17f6a4fea84bff32590b0333bdf0130d13f60a6ff567cdf0ff659ca2bfa',
    'exit.json': '481fba223260245cdc5a18865cf346a37fc09261fe8ffd2fd8fd62ae881bd3e1',
    'hand_stage/hand/result.json': 'b24f39c5c7c0962aff8fc0c76166cc4487fef799f74e35214358f6caa9afe6f5',
    'hand_stage/hand/write_plan.json': 'a67015d70c11c37451327a31a5e74b6180b53cbf429fa0031758bf300b38503b',
    'hand_stage/hand/write_authorization.json': '5993d11c116e7a577d3212fb172c343e4d7e5a438615c698947e9d7147eb4657',
    'hand_stage/hand/before_span.bin': 'bc23a8b3dff11527f7c53aab6711bd9d59d771d3088ee34ad01268f7c2c3cc0d',
}
save = phase.old.durable_save


def md5(data):
    return hashlib.md5(data).hexdigest()


def baseline():
    m = hold.inputs()
    f.stm_receipt(f.DEFAULT, m)
    for name, expected in HISTORICAL.items():
        d.need(d.sha(BASE / name) == expected, 'Original partial-write evidence changed: ' + name)
    f.cache_header(BASE, m['hand'], False)
    out = BASE / 'hand_stage/hand'
    before = (out / 'before_span.bin').read_bytes()
    desired, rows = phase.old.mode.hand_sector.plan_sectors(before, (R / m['hand']['path']).read_bytes())
    records = phase.regions(BASE, 'before_span', m['hand'], SPAN)
    d.need(len(records) == SPAN // 4096 and
           all(p.read_bytes() == before[a:a + 4096] for a, (p, _) in records.items()),
           'Original full SDK byte preservation baseline incomplete')
    plan = d.load(out / 'write_plan.json')
    dirty = [row['address'] for row in rows if not row['matches']]
    d.need([int(row['offset'], 16) for row in plan] == dirty, 'Original authorized sector list changed')
    for row in plan:
        a = int(row['offset'], 16)
        p = R / row['path']
        d.need(p.resolve().is_relative_to((out / 'sectors').resolve()) and row['bytes'] == 4096 and
               d.sha(p) == row['sha256'] and p.read_bytes() == desired[a:a + 4096],
               'Original sector payload/geometry changed')
    return m, desired, {int(row['offset'], 16): row for row in plan}


def confirmations(rows, plan, desired):
    found = {}
    for row in rows:
        a = int(row['offset'], 16)
        proof = row['ROM_MD5']
        d.need(a in plan and a not in found and
               proof == dict(address=a, bytes=4096, md5=md5(desired[a:a + 4096])),
               'Incomplete, duplicate or invalid sector ROM MD5 proof')
        found[a] = row
    return found


def source_context(source, m, desired, plan, mock=False, seen=None):
    source = source.resolve()
    seen = set() if seen is None else set(seen)
    d.need(source not in seen and source.is_relative_to(R), 'Cyclic/outside recovery source')
    seen.add(source)
    if source == BASE:
        state = d.load(source / 'hand_stage/hand/result.json')
        proven = confirmations(state['written_sectors'], plan, desired)
        d.need(len(proven) == 73 and list(proven) == list(plan)[:73] and
               state['stage'] == 'WRITE_MISMATCHED_SECTOR', 'Original write failure changed')
        return dict(confirmed=proven, records={})
    pin = d.load(source / 'pins.json')
    state = d.load(source / 'hand_stage/hand/result.json')
    d.need(pin['helper_sha256'] == d.sha(__file__) and pin['manifest_sha256'] == f.MANIFEST_SHA and
           pin['hold_entry_sha256'] == d.sha(hold.__file__) and pin['image'] == m['hand'] and
           pin['baseline'] == str(BASE) and pin['no_intervening_Hand_flash_attested'] is True and
           (pin['mock_only'] is False or mock) and (source / 'ABORT.json').exists() and
           d.load(source / 'exit.json')['actual_exit'] != 0, 'Recovery source provenance/closure changed')
    parent = source_context(Path(pin['resume_from']), m, desired, plan, mock, seen)
    proven = confirmations(state['confirmed_sectors'], plan, desired)
    d.need(parent['confirmed'].items() <= proven.items(), 'Previously confirmed sector proof lost')
    records = dict(parent['records'])
    if records:
        d.need(pin['verification_only'] is True and state['write_may_have_occurred'] is False and
               not state['written_sectors'], 'Cannot reuse readback across another write')
    current = phase.regions(source, 'after_span', m['hand'], SPAN)
    if current:
        d.need(state['stage'] == 'FULL_SPAN_AFTER' and set(proven) == set(plan),
               'Readback cache before complete sector identity')
    for a, (p, row) in current.items():
        d.need(p.read_bytes() == desired[a:a + 4096], 'Actual readback mismatch; no automatic repair')
        if a in records:
            d.need(records[a][0].read_bytes() == p.read_bytes(), 'Conflicting readback cache')
        if row.get('reused_from'):
            d.need(a in records and (R / row['reused_from']).resolve() == records[a][0].resolve(),
                   'Broken readback provenance')
        records[a] = (p, row)
    return dict(confirmed=proven, records=records)


def perform(stage, image, hw, desired, plan, ctx, prompt):
    out = stage / 'hand'
    out.mkdir()
    chip = None
    state = dict(status='INCOMPLETE', written_sectors=[], confirmed_sectors=list(ctx['confirmed'].values()),
                 write_may_have_occurred=False, stage='ROM_IDENTITY')
    confirmed = dict(ctx['confirmed'])
    def event(name, **fields):
        state['stage'] = name
        state['confirmed_sectors'] = list(confirmed.values())
        save(out / 'result.json', state)
        d.append(out / 'operations.jsonl', dict(utc=d.UTC(), event=name, **fields))
    try:
        save(out / 'usb.json', hw.preflight())
        d.once(stage / 'attempt.once', dict(utc=d.UTC(), partial_write_recovery=True))
        event('ROM_IDENTITY')
        chip = hw.connect()
        mac = ':'.join(f'{b:02x}' for b in chip.read_mac())
        d.need(mac == d.MAC['hand'], 'Wrong Hand MAC; no flash operation')
        state.update(MAC=mac, chip=hw.chip_identity(chip, image))
        hw.attach(chip)
        event('LIVE_ROM_MD5_SCAN')
        pending = []
        for a, row in plan.items():
            actual = chip.flash_md5sum(a, 4096)
            wanted = md5(desired[a:a + 4096])
            d.append(out / 'live_md5.jsonl', dict(address=a, bytes=4096, actual=actual, expected=wanted))
            if a in ctx['confirmed']:
                d.need(actual == wanted, 'Previously confirmed sector changed at ' + hex(a) + '; no rewrite')
            if actual == wanted:
                confirmed[a] = dict(offset=hex(a), ROM_MD5=dict(address=a, bytes=4096, md5=actual))
            else:
                pending.append(row)
        event('LIVE_ROM_MD5_SCAN_PASS', remaining_writes=len(pending))
        print(f'VERIFIED — {len(confirmed)}/{len(plan)} sector đúng ROM MD5; cần ghi {len(pending)} sector. Không ghi lại sector đã đúng.', flush=True)
        save(out / 'write_plan.json', pending)
        if pending:
            d.need(not ctx['records'] and set(ctx['confirmed']) != set(plan), 'Read-only verification cannot write')
            d.need(prompt(f'VM RỜI. Enter cho phép ghi đúng {len(pending)} sector còn khác; input khác hủy: ') == '',
                   'No selective write authorization')
            save(out / 'write_authorization.json', dict(utc=d.UTC(), sector_count=len(pending),
                                                       plan_SHA256=d.sha(out / 'write_plan.json')))
            markers = out / 'sectors'
            markers.mkdir()
            for row in pending:
                a = int(row['offset'], 16)
                d.need(a not in confirmed, 'Confirmed sector rewrite forbidden')
                d.once(markers / (row['offset'] + '.once'), dict(utc=d.UTC()))
                state['write_may_have_occurred'] = True
                event('WRITE_MISMATCHED_SECTOR', offset=row['offset'])
                proof = hw.write_sector(chip, row, SPAN - 4096)
                d.need(proof == dict(address=a, bytes=4096, md5=md5(desired[a:a + 4096])), 'Write ROM MD5 missing')
                verified = dict(offset=row['offset'], ROM_MD5=proof)
                state['written_sectors'].append(verified)
                confirmed[a] = verified
                event('SECTOR_MD5_PASS', offset=row['offset'])
        d.need(set(confirmed) == set(plan), 'Not all intended sector identities confirmed')
        event('FULL_SPAN_AFTER')
        chip = chip.run_stub()
        d.need(chip.IS_STUB, 'Readback stub missing; no retry')
        chip.flash_set_parameters(2 * 1024 * 1024)
        hw.cache_phase = 'after_span'
        file = out / 'after_span.bin'
        hw.read_image(chip, dict(offset='0x0', bytes=SPAN), file)
        d.need(file.read_bytes() == desired, 'Full bytes/preserved neighbors mismatch; no application reset')
        app = out / 'application_readback.bin'
        app.write_bytes(file.read_bytes()[0x10000:0x10000 + image['bytes']])
        d.need(d.sha(app) == image['sha256'] and app.read_bytes() == (R / image['path']).read_bytes(),
               'Full application SHA256/byte identity mismatch')
        state.update(readback=dict(path=str(app.relative_to(R)), bytes=image['bytes'], sha256=d.sha(app)),
                     preserved_neighbors=True)
        event('FULL_APPLICATION_IDENTITY_AND_PRESERVATION_PASS')
        chip.hard_reset()
        state.update(status='HAND_RECAL_APPLICATION_IDENTITY_PASS', application_reset_requested=True)
    finally:
        if chip is not None:
            chip._port.close()
        state['confirmed_sectors'] = list(confirmed.values())
        save(out / 'result.json', state)


def main(argv=None, prompt=input, hardware_factory=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=('plan', 'deploy'))
    ap.add_argument('--source', type=Path, default=BASE)
    ap.add_argument('--session', type=Path, default=BASE.with_name('final_regression_hand_20261224_08'))
    args = ap.parse_args(argv)
    m, desired, plan = baseline()
    mock = hardware_factory is not None
    ctx = source_context(args.source, m, desired, plan, mock)
    phase.old.mode.hand_sector.sdk()
    if args.action == 'plan':
        print('OFFLINE PASS — pinned baseline/sector proof chain; confirmed=%s, readback_cache=%s; no IO' %
              (len(ctx['confirmed']), len(ctx['records'])))
        return 0
    p = args.session.resolve()
    d.need(p.is_relative_to(R) and not p.exists(), 'Fresh session required; no retry')
    d.need(prompt('VM RÚT/cutoff OFF; apps/console đóng. Hand không có ghi/erase khác kể từ source. Enter cho Hand-only recovery: ') == '',
           'No VM OFF/provenance attestation')
    p.mkdir()
    readonly = set(ctx['confirmed']) == set(plan)
    save(p / 'pins.json', dict(helper_sha256=d.sha(__file__), hold_entry_sha256=d.sha(hold.__file__),
                              manifest_sha256=f.MANIFEST_SHA, image=m['hand'], baseline=str(BASE),
                              resume_from=str(args.source.resolve()), no_intervening_Hand_flash_attested=True,
                              mock_only=mock, verification_only=readonly, STM32_source=str(f.DEFAULT)))
    stage = p / 'hand_stage'
    stage.mkdir()
    code = 1
    original_connect = f.manual.Hardware.fresh_rom
    original_prompt = f.manual.Hardware.__dict__['operator_prompt']
    f.manual.Hardware.fresh_rom = hold.with_release_confirmation(original_connect)
    f.manual.Hardware.operator_prompt = staticmethod(hold.operator_prompt(prompt))
    previous = signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('2400s bootloader budget; no retry')))
    signal.alarm(2400)
    try:
        with (p / 'deployment.log').open('x') as log, contextlib.redirect_stdout(phase.old.mode.paired.Tee(sys.stdout, log)), contextlib.redirect_stderr(phase.old.mode.paired.Tee(sys.stderr, log)):
            hw = hardware_factory(stage, m['hand'], ctx['records']) if mock else (f.manual.ReadOnlyHardware if readonly else f.manual.Hardware)(stage, m['hand'], ctx['records'])
            perform(stage, m['hand'], hw, desired, plan, ctx, prompt)
            save(p / 'acceptance.json', dict(status='CORRECTIVE_APPLICATION_IDENTITY_PASS', stage='hand',
                                            mock_only=mock, baseline=str(BASE), full_byte_SHA256=True,
                                            Bridge='UNCHANGED', STM32='UNCHANGED_FROM_ACCEPTED_CORRECTIVE_DEPLOY'))
            code = 0
    except BaseException as exc:
        d.latch(p, 'HAND_PARTIAL_WRITE_RECOVERY', type(exc).__name__ + ': ' + str(exc))
        traceback.print_exc()
        raise
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, previous)
        f.manual.Hardware.fresh_rom = original_connect
        f.manual.Hardware.operator_prompt = original_prompt
        save(p / 'exit.json', dict(actual_exit=code))
        print('Evidence:', p, flush=True)
    print('PASS — full Hand application bytes/SHA256 +NVS/boot/partition preservation. VM stays RỜI.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
