#!/usr/bin/env python3
"""Offline evidence validation only. Never imports a probe or accesses hardware."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

HERE = Path(__file__).resolve().parent
SHA = '39d92ba6da767cd450564d5729baa8ba16955c4907ce95b6a54e645cf1f64372'
FMT = '<9I2i3I' + 'Iiq6I' * 2 + '4I'
FIELDS = ('version profile_id allow_vm state reason acknowledged last_sequence '
          'enabled running requested_a requested_b compare_a compare_b tick_ms').split()
FIELDS += [f'{c}_{f}' for c in ('a', 'b') for f in
           'raw delta position samples tick_ms gap_ms valid error faults'.split()]
FIELDS += 'faults motor_faults snapshot_id publish_seq'.split()


def payload(item):
    return bytes.fromhex(item['data']) if item['encoding'] == 'hex' else item['data'].encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals', action='store_true', help='Also require original /tmp files, byte for byte')
    args = parser.parse_args()
    archive_bytes = (HERE / 'archive.json').read_bytes()
    archive = json.loads(archive_bytes)
    manifest = json.loads((HERE / 'manifest.json').read_bytes())
    assert hashlib.sha256(archive_bytes).hexdigest() == manifest['archive_sha256']
    assert archive['tested_elf_sha256'] == SHA and archive['missing_requested_evidence'] == []
    runs = archive['runs']
    assert len(runs) == 26
    expected = {}
    for index, run in enumerate(runs):
        for name, item in run['files'].items():
            expected[f'runs/{index}/files/{name}'] = (str(Path(run['source_directory']) / name), item)
    expected['flash_log'] = (archive['flash_log']['source_path'], archive['flash_log'])
    assert len(expected) == len(manifest['original_files']) == 460
    assert len({i['archive_location'] for i in manifest['original_files']}) == 460
    for entry in manifest['original_files']:
        source, item = expected[entry['archive_location']]
        raw = payload(item)
        assert source == entry['source_path']
        assert hashlib.sha256(raw).hexdigest() == entry['sha256'] == item['sha256']
        assert len(raw) == entry['size_bytes']
        if args.originals:
            assert Path(source).read_bytes() == raw, source

    captures = {}
    uploads = writes = 0
    for index, run in enumerate(runs):
        files = run['files']
        info = json.loads(payload(files['elf_info.json']))
        assert info['elf_sha256'] == SHA
        assert (info['profile_id'], info['profile_vm']) == (1, 0)
        symbols = info['symbols']
        records = []
        for name in sorted(files):
            if not name.startswith('cli_'):
                continue
            log = payload(files[name]).decode('utf-8')
            command = json.loads(log.splitlines()[0])
            assert 'mode=HOTPLUG' in command
            if index == 25:
                assert '-u' in command and 'Unable to get core ID' in log and 'No STM32 target found' in log
                assert '3.29V' in log
                continue
            assert 'Error:' not in log
            if '-u' in command:
                at = command.index('-u')
                address, length = int(command[at+1], 0), int(command[at+2], 0)
                raw = payload(files[Path(command[at+3]).name])
                assert len(raw) == length and 'Data read successfully' in log
                records.append(('read', address, raw))
                uploads += 1
            else:
                at = command.index('-w32')
                address, value = int(command[at+1], 0), int(command[at+2], 0)
                assert address in (symbols['g_m64_input'], symbols['g_m64_input']+4,
                                   symbols['g_m64_snapshot_request'])
                assert '32-bit data download complete' in log
                records.append(('write', address, value))
                writes += 1
        for name in sorted(files):
            if not name.endswith('.json') or name == 'elf_info.json':
                continue
            report = json.loads(payload(files[name]))
            raw = payload(files[name[:-5] + '.bin'])
            status = dict(zip(FIELDS, struct.unpack(FMT, raw)))
            assert report['status'] == status and report['elf_sha256'] == SHA
            assert (status['version'], status['profile_id'], status['allow_vm']) == (0x60401, 1, 0)
            assert all(status[k] == 0 for k in
                       'state enabled running compare_a compare_b faults motor_faults'.split())
            for c in ('a', 'b'):
                assert status[f'{c}_valid'] == 1 and status[f'{c}_gap_ms'] == 10
                assert status[f'{c}_error'] == status[f'{c}_faults'] == 0
            assert status['snapshot_id'] > 0 and status['publish_seq'] % 2 == 0
            matching = [i for i, rec in enumerate(records) if rec == ('read', symbols['g_m64_snapshot'], raw)]
            assert len(matching) == 1
            i = matching[0]
            assert records[i-1] == ('write', symbols['g_m64_snapshot_request'], status['snapshot_id'])
            assert records[i+1] == ('read', symbols['g_m64_snapshot']+148,
                                    struct.pack('<I', status['publish_seq']))
            captures[index, report['label']] = status
    assert len(captures) == 34
    assert len(runs[25]['files']) == 2  # Failed connection produced no snapshot or RAM binary.

    def only(index):
        found = [v for (i, _), v in captures.items() if i == index]
        assert len(found) == 1
        return found[0]

    def positions(index, a, b):
        s = only(index)
        assert (s['a_position'], s['b_position'], s['a_raw'], s['b_raw']) == (a, b, a, b)
        return s

    for i, a, b in ((0,0,0), (1,0,0), (2,0,0), (3,0,4), (4,0,4), (5,0,0),
                    (6,0,0), (7,4,0), (8,4,0), (9,0,0), (19,0,0),
                    (20,4,0), (21,4,0), (22,4,4), (23,4,4), (24,4,4)):
        positions(i, a, b)
    held = captures[10, 'held_stop_after']
    assert (held['last_sequence'], held['acknowledged'], held['reason']) == (1, 0x101, 2)
    for index, seq, command, a, b in ((11,3,4,1,0),(12,5,5,-1,0),(13,7,6,0,1),
                                     (14,9,7,0,-1),(15,11,8,1,1),(16,13,9,-1,-1),
                                     (17,15,10,1,-1),(18,17,11,-1,1)):
        before, after = captures[index, 'before'], captures[index, 'after']
        assert after['last_sequence'] == before['last_sequence'] + 2 == seq
        assert (after['acknowledged'], after['requested_a'], after['requested_b'], after['reason']) == (seq << 8 | command, a, b, 3)
        assert before['a_position'] == before['b_position'] == after['a_position'] == after['b_position'] == 0
    for index in range(19, 25):
        assert only(index)['last_sequence'] == 17
    final = only(24)
    assert (final['tick_ms'], final['snapshot_id'], final['publish_seq']) == (834982,30,60)
    for c in ('a', 'b'):
        assert (final[f'{c}_samples'], final[f'{c}_tick_ms']) == (83498,834980)
    assert only(23)['reason'] == final['reason'] == 2
    # Compare only within documented sessions, never across power-cycle boundaries.
    for group in ([only(0),only(1)], [only(i) for i in range(2,6)],
                  sorted((s for (i,_),s in captures.items() if 6 <= i <= 24),
                         key=lambda s: s['snapshot_id'])):
        for before, after in zip(group, group[1:]):
            assert after['snapshot_id'] > before['snapshot_id']
            for c in ('a','b'):
                assert after[f'{c}_tick_ms']-before[f'{c}_tick_ms'] == 10*(after[f'{c}_samples']-before[f'{c}_samples'])
    flash = payload(archive['flash_log']).decode('utf-8')
    assert 'Download verified successfully' in flash and 'Software reset' in flash
    print(f'PASS: 460 original files, 26 directories + flash log; {uploads} successful uploads, {writes} RAM writes; 34 coherent frozen snapshots')
    print('PASS: ACK/directions, independent counts, session boundaries, final 4/4 and observed 10 ms average; no new hardware operations')


if __name__ == '__main__':
    main()
