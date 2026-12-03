"""Offline review of retained M6.3C evidence. No hardware/tool invocation."""
from pathlib import Path
import hashlib
import json
import struct

FIELDS = ('version', 'state', 'reason', 'acknowledged', 'last_sequence', 'enabled',
          'running', 'allow_vm', 'compare', 'tick_ms', 'raw_count', 'delta_count',
          'position_count', 'sample_count', 'sample_gap_ms', 'encoder_error',
          'position_valid', 'faults', 'snapshot_id', 'publish_seq', 'sample_tick_ms')


def unpack(entry):
    raw = bytes.fromhex(entry['data']) if entry['encoding'] == 'hex' else entry['data'].encode('utf-8')
    assert hashlib.sha256(raw).hexdigest() == entry['sha256']
    return raw


def verify():
    folder = Path(__file__).parent
    archive_raw = (folder / 'archive.json').read_bytes()
    archive = json.loads(archive_raw)
    manifest = json.loads((folder / 'manifest.json').read_text())
    assert hashlib.sha256(archive_raw).hexdigest() == manifest['archive_sha256']
    assert archive['missing_requested_evidence'] == []
    originals, captures, logs_count = {}, {}, 0
    for run in archive['runs']:
        files = {name: unpack(entry) for name, entry in run['files'].items()}
        originals.update({str(Path(run['source_directory']) / name): data for name, data in files.items()})
        info = json.loads(files['elf_info.json'])
        assert info['profile_vm'] == 1 and info['profile'] == 'M6_Motor_Encoder_Powered_Bench'
        assert info['elf_sha256'] == archive['tested_elf_sha256']
        symbols = info['symbols']
        base, snap, cap = (symbols[n] for n in ('g_m6_me_input', 'g_m6_me_snapshot', 'g_m6_me_snapshot_request'))
        logs = []
        for name in sorted(n for n in files if n.endswith('.log')):
            text = files[name].decode('utf-8')
            cmd = json.loads(text.splitlines()[0])
            assert cmd[1:3] == ['-c', 'port=SWD'] and cmd[4] == 'mode=HOTPLUG'
            assert cmd[5] in ('-u', '-w32')
            if cmd[5] == '-u':
                assert 'Data read successfully' in text
                assert len(files[Path(cmd[8]).name]) == int(cmd[7])
            else:
                assert int(cmd[6], 16) in (base, base + 4, cap)
                assert '32-bit data download complete' in text
            logs.append(cmd)
            logs_count += 1
        for name in sorted(n for n in files if n.endswith('.json') and n != 'elf_info.json'):
            report = json.loads(files[name])
            raw = files[name.removesuffix('.json') + '.bin']
            data = dict(zip(FIELDS, struct.unpack('<11Iiq8I', raw)))
            assert data == report['status'] and report['elf_sha256'] == archive['tested_elf_sha256']
            assert data['version'] == 0x60301 and data['allow_vm'] == 1
            assert all(data[k] == 0 for k in ('state', 'enabled', 'running', 'compare', 'encoder_error', 'faults', 'delta_count'))
            assert data['position_valid'] == 1 and data['sample_gap_ms'] == 10
            matches = []
            for i, cmd in enumerate(logs[:-1]):
                if cmd[5] != '-u' or int(cmd[6], 16) != snap or files[Path(cmd[8]).name] != raw:
                    continue
                seq = logs[i + 1]
                assert seq[5] == '-u' and int(seq[6], 16) == snap + 80
                assert data['publish_seq'] % 2 == 0
                assert struct.unpack('<I', files[Path(seq[8]).name])[0] == data['publish_seq']
                writes = [c for c in logs[:i] if c[5] == '-w32' and int(c[6], 16) == cap]
                assert writes and int(writes[-1][7], 16) == data['snapshot_id']
                matches.append(i)
            assert matches, name
            if report['label'] == 'boot':
                reads = [c for c in logs if c[5] == '-u' and int(c[6], 16) == base and int(c[7]) == 8]
                assert reads and struct.unpack('<II', files[Path(reads[-1][8]).name]) == (1, 0)
            captures[data['snapshot_id']] = data
    assert set(captures) == set(range(1, 11))
    for identifier, data in captures.items():
        assert data['publish_seq'] == 2 * identifier
    for label, entry in archive['flash_logs'].items():
        raw = unpack(entry)
        originals[entry['source_path']] = raw
        text = raw.decode('utf-8')
        assert '4000 KHz' in text and 'Hot Plug' in text
        assert 'Erasing internal memory sector 0' in text
        if label == 'successful':
            assert 'File download complete' in text and 'Download verified successfully' in text
            assert 'Software reset is performed' in text
            assert 'STM32_GPIO_Register_M6_Motor_Encoder_Powered_Bench.elf' in text
        else:
            assert 'Error: failed to erase memory' in text and 'Download verified successfully' not in text
    assert set(originals) == {f['source_path'] for f in manifest['original_files']}
    for f in manifest['original_files']:
        raw = originals[f['source_path']]
        assert len(raw) == f['size_bytes'] and hashlib.sha256(raw).hexdigest() == f['sha256']
    for first, last, count, elapsed, position in [(1, 2, 191, 1910, 0),
                                                (3, 4, 109, 1090, 103),
                                                (6, 7, 104, 1040, -103)]:
        a, b = captures[first], captures[last]
        assert b['sample_count'] - a['sample_count'] == count
        assert b['sample_tick_ms'] - a['sample_tick_ms'] == elapsed == count * 10
        assert b['position_count'] - a['position_count'] == position
    assert [captures[i]['position_count'] for i in range(1, 11)] == [0, 0, 0, 103, 103, 103, 0, 0, 0, 0]
    assert all(d['raw_count'] == d['position_count'] for d in captures.values())
    assert (captures[4]['acknowledged'], captures[4]['last_sequence'], captures[4]['reason']) == (514, 2, 3)
    assert (captures[7]['acknowledged'], captures[7]['last_sequence'], captures[7]['reason']) == (1027, 4, 3)
    assert captures[5]['sample_tick_ms'] - captures[4]['sample_tick_ms'] == 322740
    for i, count, ticks in [(8, 107510, 1075100), (9, 107684, 1076840), (10, 107778, 1077780)]:
        d = captures[i]
        assert (d['sample_count'], d['sample_tick_ms'], d['last_sequence'], d['acknowledged'], d['reason']) == (count, ticks, 4, 1027, 2)
    print(f'Offline verified: {len(archive["runs"])} directories, {len(originals)} files, '
          f'{logs_count} helper CLI logs,10 coherent frozen captures,2 flash logs; all stated count/timing deltas match.')
    print('This does not verify source protection or waive the documented procedural deviation.')


if __name__ == '__main__':
    verify()
