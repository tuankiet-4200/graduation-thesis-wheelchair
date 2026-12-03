"""Offline replay of retained user evidence; never invokes a probe/tool/firmware."""
from pathlib import Path
import hashlib
import json
import struct

FIELDS = ('version', 'state', 'reason', 'acknowledged', 'last_sequence', 'enabled',
          'running', 'allow_vm', 'compare', 'tick_ms', 'raw_count', 'delta_count',
          'position_count', 'sample_count', 'sample_gap_ms', 'encoder_error',
          'position_valid', 'faults', 'snapshot_id', 'publish_seq', 'sample_tick_ms')


def verify():
    archive = json.loads(Path(__file__).with_name('archive.json').read_text())
    snapshots, files_count, logs_count = {}, 0, 0
    for run in archive['runs']:
        files = {}
        for name, entry in run['files'].items():
            raw = bytes.fromhex(entry['data']) if entry['encoding'] == 'hex' else entry['data'].encode('utf-8')
            assert hashlib.sha256(raw).hexdigest() == entry['sha256'], name
            files[name] = raw
            files_count += 1
        info = json.loads(files['elf_info.json'])
        assert info['elf_sha256'] == archive['tested_elf_sha256'] and info['profile_vm'] == 0
        symbols = info['symbols']
        snap, cap, base = (symbols[n] for n in ('g_m6_me_snapshot', 'g_m6_me_snapshot_request', 'g_m6_me_input'))
        logs = []
        for name in sorted(n for n in files if n.endswith('.log')):
            text = files[name].decode('utf-8')
            command = json.loads(text.splitlines()[0])
            assert command[1:3] == ['-c', 'port=SWD'] and command[4] == 'mode=HOTPLUG'
            action, address = command[5], int(command[6], 16)
            assert action in ('-u', '-w32'), command
            if action == '-u':
                raw = files[Path(command[8]).name]
                assert len(raw) == int(command[7]) and 'Data read successfully' in text
            else:
                assert address in (base, base + 4, cap) and '32-bit data download complete' in text
            logs.append((name, command))
            logs_count += 1
        for name in sorted(n for n in files if n.endswith('.json') and n != 'elf_info.json'):
            report = json.loads(files[name])
            raw = files[name.removesuffix('.json') + '.bin']
            data = dict(zip(FIELDS, struct.unpack('<11Iiq8I', raw)))
            assert data == report['status'], name
            assert report['elf_sha256'] == archive['tested_elf_sha256']
            assert data['version'] == 0x60301 and data['publish_seq'] % 2 == 0
            assert all(data[k] == 0 for k in ('allow_vm', 'state', 'enabled', 'running', 'compare', 'faults', 'encoder_error'))
            assert data['position_valid'] == 1 and data['sample_gap_ms'] == 10
            matches = []
            for i, (_, cmd) in enumerate(logs[:-1]):
                if cmd[5] != '-u' or int(cmd[6], 16) != snap or files[Path(cmd[8]).name] != raw:
                    continue
                seq = logs[i + 1][1]
                assert seq[5] == '-u' and int(seq[6], 16) == snap + 80
                assert struct.unpack('<I', files[Path(seq[8]).name])[0] == data['publish_seq']
                writes = [c for _, c in logs[:i] if c[5] == '-w32' and int(c[6], 16) == cap]
                assert writes and int(writes[-1][7], 16) == data['snapshot_id']
                matches.append(i)
            assert matches, ('No logged coherent capture', name)
            if report['label'] == 'boot':
                mailbox = [c for _, c in logs if c[5] == '-u' and int(c[6], 16) == base and int(c[7]) == 8]
                assert mailbox and struct.unpack('<II', files[Path(mailbox[-1][8]).name]) == (1, 0)
            snapshots[(Path(run['source_directory']).name, report['label'])] = data

    def get(suffix, label):
        return snapshots[('m63a_vmoff_' + suffix, label)]

    pairs = [
        ('capture_h67ovrh2', 'stationary_before', 'capture_e1bz9ag0', 'stationary_after', 0, 2680, 268),
        ('forward_m2v90tgz', 'pulse_before', 'forward_m2v90tgz', 'pulse_after_timeout', 0, 1050, 105),
        ('reverse_rui3h17p', 'pulse_before', 'reverse_rui3h17p', 'pulse_after_timeout', 0, 1090, 109),
        ('capture_4ng4j4wc', 'post_pulse_quad_before', 'capture_p5rmudh5', 'post_pulse_quad_after', 4, 211450, 21145),
    ]
    for first, a, last, b, position, ticks, count in pairs:
        before, after = get(first, a), get(last, b)
        assert after['position_count'] - before['position_count'] == position
        assert after['sample_tick_ms'] - before['sample_tick_ms'] == ticks
        assert after['sample_count'] - before['sample_count'] == count
        assert ticks == count * 10
    for suffix, label, position in [('capture_e7gdcbkj', 'quad_forward_before', 0),
                                    ('capture_q_pf7srs', 'quad_forward_after', 4),
                                    ('capture_61qsx2z9', 'quad_reverse_before', 4),
                                    ('capture_xpq1ovcj', 'quad_reverse_after', 0)]:
        data = get(suffix, label)
        assert data['raw_count'] == data['position_count'] == position
    for suffix, label, request, sequence, reason in [
        ('held_stop_tjomups8', 'held_stop_after', 257, 1, 2),
        ('forward_m2v90tgz', 'pulse_after_timeout', 770, 3, 3),
        ('reverse_rui3h17p', 'pulse_after_timeout', 1283, 5, 3),
        ('capture_p5rmudh5', 'post_pulse_quad_after', 1283, 5, 2)]:
        data = get(suffix, label)
        assert (data['acknowledged'], data['last_sequence'], data['reason']) == (request, sequence, reason)
    assert len(snapshots) == 16
    print(f'Offline archive verified: {len(archive["runs"])} directories, {files_count} files, '
          f'{logs_count} raw CLI logs, {len(snapshots)} coherent frozen captures; T1–T7 values agree.')
    print('Flash verification log missing. No new hardware operations or broader safety claim.')


if __name__ == '__main__':
    verify()
