#!/usr/bin/env python3
"""M9 M2 blocked investigation / diagnostic-only software phase: focused tests and one isolated build.

No serial, USB, ST-LINK, reset, flash or target memory commands exist here.
Each run requires a new evidence directory and a new artifact directory.
"""
from pathlib import Path
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
IDE = Path('/opt/st/stm32cubeide_2.2.0')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    parser.add_argument('--artifacts', type=Path, required=True)
    args = parser.parse_args()
    evidence = args.evidence.resolve()
    destination = args.artifacts.resolve()
    assert evidence.is_relative_to(ROOT) and destination.is_relative_to(ROOT)
    assert not (evidence / 'verification.json').exists() and not destination.exists(), 'Use NEW validation/artifact paths'
    evidence.mkdir(parents=True, exist_ok=True)
    logs = evidence / 'logs'
    logs.mkdir(exist_ok=True)
    result = dict(status='IN PROGRESS', software_only=True, hardware_access=False,
                  started_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  head=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                  commands=[])

    def save():
        (evidence / 'verification.json').write_text(json.dumps(result, indent=2) + '\n')

    def run(label, argv):
        argv = list(map(str, argv))
        log = logs / (label + '.txt')
        assert not log.exists()
        with log.open('w') as stream:
            p = subprocess.run(argv, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                               env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'})
        result['commands'].append(dict(label=label, argv=argv, exit_code=p.returncode,
                                       log=str(log.relative_to(ROOT)), sha256=sha(log)))
        save()
        print(label, 'exit', p.returncode, flush=True)
        assert p.returncode == 0, str(log)
        return log

    baseline_file = ROOT / 'docs/testing/evidence/M9_ACK/software_20261211_01/verification.json'
    baseline_d1 = json.loads(baseline_file.read_text())
    protected = json.loads((evidence / 'baseline_preservation.json').read_text())['protected_sha256']
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    (evidence / 'protected_artifacts.json').write_text(json.dumps(protected, indent=2) + '\n')

    cproject = ROOT / 'firmware/stm32_controller/.cproject'
    old = subprocess.check_output(['git', 'show', 'HEAD:firmware/stm32_controller/.cproject'],
                                  cwd=ROOT, text=True)
    blocks = re.findall(r'<cconfiguration\b.*?</cconfiguration>', old, re.S)
    assert len(blocks) == 23 and all(block in cproject.read_text() for block in blocks)
    result['historical_profile_blocks_unchanged'] = len(blocks)
    baseline = baseline_d1['source_sha256']
    sources = sorted(set(baseline) | {'tools/verify_m9_m2_blocked.py', 'tests/m2_blocked/Makefile', 'tests/m2_blocked/test_blocked.c', 'tests/rx_commit/test_rx_commit.c'})
    result['source_sha256'] = {p: sha(ROOT / p) for p in sources}
    result['changed_since_D1'] = [p for p, h in baseline.items() if sha(ROOT / p) != h]
    save()

    # Run the NEW reproducer against the actual archived D1 inputs, not a
    # second implementation or a baseline reconstructed from Git HEAD.
    old_work = Path(tempfile.mkdtemp(prefix='m9_m2_d1_baseline_'))
    archive = baseline_file.parent / 'source'
    for name in baseline:
        dst = old_work / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(archive / name, dst)
        assert sha(dst) == baseline[name]
    for name in ('Makefile', 'test_blocked.c'):
        dst = old_work / 'tests/m2_blocked' / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / 'tests/m2_blocked' / name, dst)
    fixture = 'tests/rx_commit/test_rx_commit.c'
    assert not subprocess.check_output(['git', 'diff', 'HEAD', '--', fixture], cwd=ROOT)
    dst = old_work / fixture
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / fixture, dst)
    result['host_baseline_source'] = str(old_work)
    run('baseline_D1_reproduction', ['make', '-C', old_work / 'tests/m2_blocked', 'DIAG=0', 'test', 'sanitize'])
    for diag in (0, 1):
        run('candidate_M2_diag_' + str(diag), ['make', '-C', 'tests/m2_blocked', 'DIAG=' + str(diag), 'test', 'sanitize'])
    run('ACK_diagnostic_host', ['make', '-C', 'tests/ack_diagnostic', 'test', 'sanitize', 'test-runtime', 'sanitize-runtime'])
    for suite in ('physical_input', 'grant_link', 'rx_commit', 'control', 'demo_runtime'):
        run('host_' + suite, ['make', '-C', 'tests/' + suite, 'test', 'sanitize'])
    run('candidate_full_demo_regression', ['make', '-B', '-C', 'tests/ack_diagnostic',
        'CFLAGS=-std=c11 -O2 -g -Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror -DSTM32_M9_M2_DIAGNOSTICS=1',
        'test-regression'])

    work = Path(tempfile.mkdtemp(prefix='m9_m2_diag_d1_'))
    project = work / 'source/firmware/stm32_controller'
    project.mkdir(parents=True)
    original = ROOT / 'firmware/stm32_controller'
    for folder in ('Core', 'Drivers', 'M9Input'):
        shutil.copytree(original / folder, project / folder)
    shutil.copytree(ROOT / 'firmware/common', project.parent / 'common')
    for path in [original / '.cproject', original / '.project', *original.glob('*.ld')]:
        shutil.copy2(path, project / path.name)
    result['build_source_sha256'] = {str(p.relative_to(work / 'source')): sha(p)
                                    for p in sorted((work / 'source').rglob('*')) if p.is_file()}
    result['build_work'] = str(work)
    build_log = run('build_stm32', [IDE / 'headless-build.sh', '-no-indexer',
                                   '-configuration', work / 'ide_config', '-data', work / 'workspace',
                                   '-import', project, '-cleanBuild',
                                   'STM32_GPIO_Register/M9_Comm_Physical'])
    build = build_log.read_text()
    assert '0 errors, 0 warnings' in build
    commands = [line for line in build.splitlines() if line.startswith('arm-none-eabi-gcc ')
                and ' -c ' in line and re.search(r'\.c"? ', line)]
    flags = ['STM32_DEMO_RUNTIME=1', 'STM32_M9_LOCAL_ACK=1', 'UT_RX_SLICE_BYTES=32', 'STM32_M9_RX_CHECKPOINTS=1',
             'SF_ACK_DIAGNOSTICS=1', 'STM32_M9_M2_DIAGNOSTICS=1', 'STM32_UART_PROFILE=0', 'STM32_UART_DIAGNOSTIC_MODE=0',
             'STM32_PREFAULT_TRACE=0', 'STM32_RX_BACKLOG_TRACE=0']
    assert len(commands) == 39 and all(all('-D' + f + ' ' in c for f in flags)
                                       and ' -Os ' in c for c in commands)
    (evidence / 'compile_commands.txt').write_text('\n'.join(commands) + '\n')
    result['C_compile_commands'] = len(commands)
    result['compiler_flags'] = flags + ['-Os']
    tools = next((IDE / 'plugins').glob('com.st.stm32cube.ide.mcu.externaltools.gnu-tools-for-stm32.*/tools/bin'))
    run('compiler_version', [tools / 'arm-none-eabi-gcc', '--version'])
    elf = project / 'M9_Comm_Physical/STM32_GPIO_Register_M9_Comm_Physical.elf'
    binary = elf.with_suffix('.bin')
    if not binary.exists():
        run('objcopy', [tools / 'arm-none-eabi-objcopy', '-O', 'binary', elf, binary])
    symbols = run('symbols', [tools / 'arm-none-eabi-nm', elf]).read_text()
    defined = {line.split()[-1] for line in symbols.splitlines() if line.split()}
    required = ['gl_demo_poll', 'm9_local_ack_poll', 'g_m9_rx_diag', 'ut_poll_with_checkpoints', 'sf_ack_input', 'g_sf_ack_diag', 'sf_ack_diag_physical', 'g_m9_m2_diag']
    forbidden = ['wb_begin', 'wb_end', 'gl_poll', 'stm32_app_runtime_uart_continue']
    assert all(s in defined for s in required) and all(s not in defined for s in forbidden)
    tag = 'M9_M2_CLOSURE_DIAGNOSTIC_VM_OFF_D1'
    assert tag.encode() in binary.read_bytes()
    run('layouts', [tools / 'arm-none-eabi-gdb', '-batch', elf,
                    '-ex', 'ptype /o m9_rx_diag_t', '-ex', 'ptype /o m9_rx_fault_t',
                    '-ex', 'ptype /o stm32_runtime_status_t', '-ex', 'ptype /o rt_status_t', '-ex', 'ptype /o sf_ack_diag_t', '-ex', 'ptype /o sf_ack_snapshot_t', '-ex', 'ptype /o safety_fsm_t', '-ex', 'ptype /o m9_m2_diag_t', '-ex', 'ptype /o m9_m2_episode_t', '-ex', 'ptype /o m9_m2_snapshot_t'])
    # No changes to the portable FSM, RC, UT, Safety cadence/main/ACK code.
    untouched = ['firmware/common/control/safety_fsm.c', 'firmware/common/control/safety_fsm.h',
        'firmware/stm32_controller/Core/Src/rx_commit.c', 'firmware/stm32_controller/Core/Src/uart_transport.c',
        'firmware/stm32_controller/Core/Src/demo_runtime.c', 'firmware/stm32_controller/Core/Src/main.c',
        'firmware/stm32_controller/M9Input/Src/m9_local_ack.c']
    assert all(sha(ROOT / n) == baseline[n] for n in untouched)
    result['unchanged_critical_sources'] = untouched
    # Compile objects retain relocations: byte-compare critical bodies before
    # link addresses move. No historical firmware rebuild is performed.
    old_build = Path(baseline_d1['build_work']) / 'source/firmware/stm32_controller/M9_Comm_Physical'
    new_build = elf.parent
    sections = {}
    for filename, names in [('safety_fsm.o', ['sf_commit_validate', 'sf_commit_publish']),
                            ('uart_transport.o', ['ut_commit_gate']),
                            ('stm32_runtime.o', ['stm32_runtime_commit_clock'])]:
        old_obj = next(old_build.rglob(filename)); new_obj = next(new_build.rglob(filename))
        for name in names:
            old_bin, new_bin = work / (name + '.old'), work / (name + '.new')
            run('section_old_' + name, [tools / 'arm-none-eabi-objcopy', '--dump-section', '.text.' + name + '=' + str(old_bin), old_obj, work / (name + '.old.o')])
            run('section_new_' + name, [tools / 'arm-none-eabi-objcopy', '--dump-section', '.text.' + name + '=' + str(new_bin), new_obj, work / (name + '.new.o')])
            assert old_bin.read_bytes() == new_bin.read_bytes(), name
            sections[name] = dict(bytes=new_bin.stat().st_size, sha256=sha(new_bin))
    result['critical_object_sections_identical_D1'] = sections
    destination.mkdir(parents=True)
    artifacts = []
    for path in (elf, binary, elf.with_suffix('.map')):
        new = destination / path.name
        shutil.copy2(path, new)
        artifacts.append(dict(path=str(new.relative_to(ROOT)), bytes=new.stat().st_size, sha256=sha(new)))
        archive = evidence / 'artifacts' / path.name
        archive.parent.mkdir(exist_ok=True)
        shutil.copy2(path, archive)
        assert sha(archive) == sha(new)
    result['build'] = dict(profile='M9_Comm_Physical', errors=0, warnings=0, tag=tag,
                           artifacts=artifacts, symbols_present=required, symbols_absent=forbidden)
    # Snapshot exactly the reviewed firmware/test inputs for offline reproduction.
    for name in sources:
        dst = evidence / 'source' / name
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dst)
    assert all(sha(ROOT / p) == h for p, h in result['source_sha256'].items())
    assert all(sha(ROOT / p) == h for p, h in protected.items())
    result['protected_artifacts_verified'] = len(protected)
    run('old_hardware_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/'
                                 'M9_THREE_BOARD_HARDWARE/session_20261210_01/verify.py'])
    run('V4_hardware_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_V4_HARDWARE/session_20261210_01/verify.py'])
    run('V2_V3_V4_software_manifests', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_RX_BACKLOG/verify_archive.py'])
    run('V5_software_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verify.py'])
    run('V5_hardware_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_V5_HARDWARE/session_20261210_01/verify.py'])
    run('UART_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_UART_DIAGNOSTIC/session_20261211_01/verify.py'])
    run('functional_retest_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_V5_FUNCTIONAL_RETEST/session_20261211_01/verify.py'])
    run('V5_functional_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_V5_FUNCTIONAL/session_20261211_01/verify.py'])
    run('D1_software_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_ACK/software_20261211_01/verify.py'])
    run('D1_hardware_manifest', ['python3', '-B', ROOT / 'docs/testing/evidence/M9_ACK_D1_HARDWARE/session_20261211_01/verify.py'])
    run('diff_check', ['git', 'diff', '--check'])
    assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT)
    result['index_empty'] = True
    result['status'] = 'IMPLEMENTED / HOST TESTED / BUILT'
    result['hardware_verdict'] = 'M2 diagnostic D1 NOT FLASHED / NOT HARDWARE TESTED; no functional correction; hardware closure failure reason remains unconfirmed'
    save()
    print(result['status'], flush=True)


if __name__ == '__main__':
    main()
