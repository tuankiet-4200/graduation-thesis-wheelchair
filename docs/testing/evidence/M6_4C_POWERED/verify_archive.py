#!/usr/bin/env python3
"""Validate retained bytes and numeric observations OFFLINE, never hardware PASS.

No probe, subprocess, target transport or firmware imports. Physical motion,
wiring, voltage measurements and source protection remain human observations.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile

HERE = Path(__file__).resolve().parent
SHA = '2791af7fed88714e27b207b6a8d0458063c0caf56b37493b19be437f269e2a90'
FMT = '<9I2i3I' + 'Iiq6I' * 2 + '4I'
FIELDS = ('version profile_id allow_vm state reason acknowledged last_sequence '
          'enabled running requested_a requested_b compare_a compare_b tick_ms').split()
FIELDS += [f'{c}_{f}' for c in ('a', 'b') for f in
           'raw delta position samples tick_ms gap_ms valid error faults'.split()]
FIELDS += 'faults motor_faults snapshot_id publish_seq'.split()
MOTIONS = {'A_FORWARD': (4,1,0), 'A_REVERSE': (5,-1,0),
           'B_FORWARD': (6,0,1), 'B_REVERSE': (7,0,-1),
           'BOTH_PP': (8,1,1), 'BOTH_NN': (9,-1,-1),
           'BOTH_PN': (10,1,-1), 'BOTH_NP': (11,-1,1)}
EXPECTED = {  # Net AFTER minus BEFORE position; not instantaneous delta field.
    'A_FORWARD_l7wjj84u': (96,0), 'A_REVERSE_qe2xz0r1': (-106,0),
    'B_FORWARD_zphoo_qi': (0,121), 'B_REVERSE_i9lm5s9r': (0,-124),
    'BOTH_PP_6f9q_928': (83,124), 'BOTH_NN_36sw_34c': (-83,-121),
    'BOTH_PN_k_zoykti': (84,-121), 'BOTH_NP_ujt9xy82': (-93,121),
}


def payload(item):
    return bytes.fromhex(item['data']) if item['encoding'] == 'hex' else item['data'].encode('utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--originals', action='store_true', help='Also compare every available original file byte-for-byte')
    args = parser.parse_args()
    archive_bytes = (HERE / 'archive.json').read_bytes()
    archive = json.loads(archive_bytes)
    manifest = json.loads((HERE / 'manifest.json').read_bytes())
    assert hashlib.sha256(archive_bytes).hexdigest() == manifest['archive_sha256']
    verification_bytes = (HERE / 'verification.json').read_bytes()
    assert hashlib.sha256(verification_bytes).hexdigest() == manifest['verification_sha256']
    verification = json.loads(verification_bytes)
    assert len(verification['host_suites']) == 25 and len(verification['build']) == 13
    assert all(result['exit_code'] == 0 for suite in verification['host_suites'].values()
               for result in suite.values())
    assert verification['target_build_exit_code'] == verification['target_errors'] == verification['target_warnings'] == 0
    assert archive['tested_elf_sha256'] == SHA
    assert archive['missing_requested_evidence'] == [
        '/tmp/m64_powered_boot_4aa73a3u', '/tmp/m64_powered_capture_6eyhbbpl',
        '/tmp/m64-powered-user-flash.AM91x4.log', 'M6_4C_B_FORWARD.sr']
    entries = {}
    runs = archive['runs']
    assert len(runs) == 22
    for index, run in enumerate(runs):
        for name, item in run['files'].items():
            entries[f'runs/{index}/files/{name}'] = (str(Path(run['source_directory']) / name), item)
    assert len(entries) == len(manifest['original_files']) == 480
    assert len({i['archive_location'] for i in manifest['original_files']}) == 480
    for entry in manifest['original_files']:
        source, item = entries[entry['archive_location']]
        raw = payload(item)
        assert source == entry['source_path'] and len(raw) == entry['size_bytes']
        assert hashlib.sha256(raw).hexdigest() == item['sha256'] == entry['sha256']
        if args.originals:
            assert Path(source).read_bytes() == raw, source
    assert archive['assets'] == manifest['assets'] and len(archive['assets']) == 6
    for asset in archive['assets']:
        raw = (HERE / asset['stored_path']).read_bytes()
        assert len(raw) == asset['size_bytes']
        assert hashlib.sha256(raw).hexdigest() == asset['sha256']
        if args.originals:
            assert Path(asset['source_path']).read_bytes() == raw
    with zipfile.ZipFile(HERE / 'M6_4C_B_REVERSE.sr') as z:
        assert z.testzip() is None
        metadata = z.read('metadata').decode('utf-8')
        assert 'samplerate=1 MHz' in metadata and 'probe1=D0' in metadata and 'probe2=D1' in metadata
        assert len(z.read('logic-1-1')) > 0

    captured, command_pairs = {}, {}
    uploads = writes = failed_attempts = 0
    for run in runs:
        files = run['files']
        name = Path(run['source_directory']).name.removeprefix('m64_powered_')
        info = json.loads(payload(files['elf_info.json']))
        assert info['elf_sha256'] == SHA
        assert (info['profile_id'], info['profile_vm']) == (2,1)
        sym = info['symbols']
        assert sym == {'g_m64_input':0x20000168, 'g_m64_snapshot':0x20000038,
                       'g_m64_snapshot_request':0x20000030, 'g_m64_status':0x200000d0}
        records = []
        for filename in sorted(files):
            if not filename.startswith('cli_'):
                continue
            log = payload(files[filename]).decode('utf-8')
            cmd = json.loads(log.splitlines()[0])
            assert 'mode=HOTPLUG' in cmd
            if run['phase'] == 'failed_target_connection':
                assert name == 'capture_jh84ewqh' and len(files) == 2
                assert '-u' in cmd and 'Unable to get core ID' in log and 'No STM32 target found' in log
                assert '3.29V' in log  # Probe reading does not establish target-power root cause.
                failed_attempts += 1
                continue
            assert 'Error:' not in log
            if '-u' in cmd:
                at = cmd.index('-u')
                address, length = int(cmd[at+1],0), int(cmd[at+2],0)
                raw = payload(files[Path(cmd[at+3]).name])
                assert len(raw) == length and 'Data read successfully' in log
                records.append(('read', address, raw))
                uploads += 1
            else:
                at = cmd.index('-w32')
                address, value = int(cmd[at+1],0), int(cmd[at+2],0)
                assert address in (sym['g_m64_input'], sym['g_m64_input']+4, sym['g_m64_snapshot_request'])
                assert '32-bit data download complete' in log
                records.append(('write',address,value))
                writes += 1
        snapshots = {}
        for filename in sorted(files):
            if not filename.endswith('.json') or filename == 'elf_info.json':
                continue
            report = json.loads(payload(files[filename]))
            raw = payload(files[filename[:-5]+'.bin'])
            s = dict(zip(FIELDS, struct.unpack(FMT,raw)))
            assert report['status'] == s and report['elf_sha256'] == SHA
            assert (s['version'],s['profile_id'],s['allow_vm']) == (0x60401,2,1)
            assert all(s[k] == 0 for k in 'state enabled running compare_a compare_b faults motor_faults'.split())
            for c,width in [('a',32),('b',16)]:
                assert s[f'{c}_valid'] == 1 and s[f'{c}_gap_ms'] == 10
                assert s[f'{c}_error'] == s[f'{c}_faults'] == 0
                assert s[f'{c}_raw'] == s[f'{c}_position'] % (1 << width)
            assert s['publish_seq'] % 2 == 0 and s['snapshot_id'] > 0
            indices = [i for i, rec in enumerate(records) if rec == ('read',sym['g_m64_snapshot'],raw)]
            assert len(indices) == 1
            i = indices[0]
            assert records[i-1] == ('write',sym['g_m64_snapshot_request'],s['snapshot_id'])
            assert records[i+1] == ('read',sym['g_m64_snapshot']+148,struct.pack('<I',s['publish_seq']))
            snapshots[report['label']] = s
            captured[name,report['label']] = s
        if 'before' in snapshots:
            before,after = snapshots['before'],snapshots['after']
            command = next(k for k in MOTIONS if name.startswith(k+'_'))
            number,a,b = MOTIONS[command]
            seq = after['last_sequence']
            assert seq == before['last_sequence']+2
            assert (after['acknowledged'],after['requested_a'],after['requested_b'],after['reason']) == (seq<<8|number,a,b,3)
            assert ('write',sym['g_m64_input']+4,(seq-1)<<8|1) in records
            assert ('write',sym['g_m64_input']+4,seq<<8|number) in records
            delta = tuple(after[f'{c}_position']-before[f'{c}_position'] for c in ('a','b'))
            for c,width,expected in zip(('a','b'),(32,16),delta):
                modulo = 1 << width
                raw_diff = (after[f'{c}_raw']-before[f'{c}_raw']) % modulo
                assert raw_diff != modulo//2
                signed = raw_diff if raw_diff < modulo//2 else raw_diff-modulo
                assert signed == expected
            command_pairs[name] = delta
    assert len(captured) == 34 and len(command_pairs) == 13 and failed_attempts == 1
    for name,delta in EXPECTED.items():
        assert command_pairs[name] == delta
    # These numeric endpoints do not prove physical success/failure or its cause.
    for name in ['B_FORWARD_zcinerhm','B_FORWARD_t7795u0d','B_REVERSE_v36ac46_','B_REVERSE_8dcdu_kv','B_FORWARD_nh0_pa6h']:
        assert command_pairs[name] == (0,0)

    def only(name):
        values = [s for (n,_),s in captured.items() if n == name]
        assert len(values) == 1
        return values[0]

    assert (captured['A_REVERSE_qe2xz0r1','after']['a_position'],
            captured['A_REVERSE_qe2xz0r1','after']['a_raw']) == (-10,4294967286)
    assert (captured['B_REVERSE_i9lm5s9r','after']['b_position'],
            captured['B_REVERSE_i9lm5s9r','after']['b_raw']) == (-3,65533)
    assert captured['B_REVERSE_i9lm5s9r','before']['b_position'] == 121
    assert (captured['BOTH_PN_k_zoykti','after']['b_position'],
            captured['BOTH_PN_k_zoykti','after']['b_raw']) == (-121,65415)
    stop,final = only('stop_dmzdcb22'),only('capture_bc9wotxp')
    for s,ident,seq,samples,tick in [(stop,17,34,61942,619420),(final,18,36,62183,621830)]:
        assert (s['snapshot_id'],s['publish_seq'],s['last_sequence'],s['reason']) == (ident,seq,14,2)
        assert (s['a_position'],s['b_position'],s['a_raw']) == (-9,0,4294967287)
        for c in ('a','b'):
            assert s[f'{c}_delta'] == 0 and s[f'{c}_samples'] == samples and s[f'{c}_tick_ms'] == tick
    assert final['a_tick_ms']-stop['a_tick_ms'] == 10*(final['a_samples']-stop['a_samples']) == 2410
    for phase in ['initial_A_TIM2_B_not_connected_to_TIM3','dual_real_encoder_session']:
        group = sorted((s for run in runs if run['phase'] == phase for (n,_),s in captured.items()
                        if n == Path(run['source_directory']).name.removeprefix('m64_powered_')),
                       key=lambda s:s['snapshot_id'])
        for before,after in zip(group,group[1:]):
            assert after['snapshot_id'] > before['snapshot_id']
            for c in ('a','b'):
                assert after[f'{c}_tick_ms']-before[f'{c}_tick_ms'] == 10*(after[f'{c}_samples']-before[f'{c}_samples'])
    print(f'OFFLINE VERIFIED: 22 directories, 480 embedded originals +6 waveform/settings files; 34 coherent frozen snapshots; {uploads} uploads/{writes} writes.')
    print('Numeric ACK, net signed count changes, 32/16-bit zero crossings and final STOP/stationary endpoints agree. Missing originals remain explicitly listed.')
    print('NOT an automatic hardware PASS: physical observations, VM/wiring/protection, active STOP and measurements are outside this verifier.')


if __name__ == '__main__':
    main()
