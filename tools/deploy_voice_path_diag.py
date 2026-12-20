"""Future operator-only two-board application deployment. plan is file-only.
No Hand operation. Reuse reviewed RF5 identity/flash and supported read_flash API.
Deployment approval is separate from permission to prepare/build this candidate.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import signal
import sys
import traceback
from types import SimpleNamespace

import m10_rf5_deploy as dep
import m10_rf5_fresh_identity as fresh

R = dep.R
M = R / 'docs/testing/evidence/M10_VOICE_PATH_DIAG/build_20261220_01/candidate_manifest.json'
M_SHA = 'd70625d6946c2e7830e9a6c2e9e5b42235810990579924851bfbb9fe1383d702'


def checks():
    dep.need(dep.sha(M) == M_SHA, 'Candidate manifest changed; stop for review')
    m = dep.load(M)
    for name, digest in m['helper_pins'].items():
        dep.need(dep.sha(R / name) == digest, 'Reviewed helper changed: ' + name)
    for bank in ('images', 'rollback_images'):
        for images in m[bank].values():
            for image in images:
                p = R / image['path']
                dep.need(p.stat().st_size == image['bytes'] and dep.sha(p) == image['sha256'], 'Image mismatch: ' + str(p))
    for image in m['retained_bridge_boot_and_partition']:
        dep.need(dep.sha(R / image['path']) == image['sha256'], 'Retained RF5 artifact changed')
    return m


def api_checks(m):
    dep.verify_api_arguments()
    fresh.read_api_contract()
    _, cmds, _, rom = dep.modules()
    for bank in ('images', 'rollback_images'):
        for image in m[bank]['bridge']:
            raw = (R / image['path']).read_bytes()
            args = SimpleNamespace(chip='esp32', flash_mode='dio', flash_freq='40m', flash_size='2MB')
            with contextlib.redirect_stdout(io.StringIO()):
                effective = cmds._update_image_flash_params(rom, int(image['offset'], 16), args, raw)
            dep.need(effective == raw, 'Loader would alter pinned application bytes')


class Hardware:
    preflight = dep.Hardware.preflight
    flash = dep.Hardware.flash
    cli = dep.Hardware.cli
    connect_rom = fresh.Hardware.connect_rom
    settings = fresh.Hardware.settings
    read_image = fresh.Hardware.read_image


def run(p, m, hw, rollback=False):
    """Exactly one sequence. Test backend is an explicit argument, never env-selected."""
    dep.need(not (p / 'ABORT.json').exists(), 'ABORT latched; no retry')
    dep.need(not (p / 'deployment.once').exists(), 'Already attempted; no retry')
    images = m['rollback_images' if rollback else 'images']
    for role in ('bridge', 'stm32'):
        dep.save(p / role / 'usb_preflight.json', hw.preflight(role))
    dep.once(p / 'deployment.once', dict(utc=dep.UTC(),rollback=rollback))
    states = {}
    device = None
    try:
        role = 'bridge'
        out = p / role
        state = states[role] = dict(status='INCOMPLETE', readbacks={}, write_may_have_occurred=False)
        device = hw.connect_rom()
        mac = ':'.join(f'{x:02x}' for x in device.read_mac())
        state['MAC'] = mac
        dep.save(out / 'result.json', state)
        dep.need(mac == dep.MAC[role], 'Wrong Bridge MAC; no stub or write')
        device = device.run_stub()
        dep.need(device.IS_STUB, 'RAM stub not active')
        device.WRITE_FLASH_ATTEMPTS = 1
        device.flash_set_parameters(2 * 1024 * 1024)
        state['serial_settings'] = hw.settings(device)
        state['write_may_have_occurred'] = True
        dep.save(out / 'result.json', state)
        print('WAIT — Bridge: one application write, then supported full readback.', flush=True)
        hw.flash(device, images[role])
        for image in images[role]:
            dest = out / ('readback_' + image['offset'] + '.bin')
            dep.need(not dest.exists(), 'Readback already exists')
            hw.read_image(device, image, dest)
            valid = (dest.read_bytes() == (R / image['path']).read_bytes() and dep.sha(dest) == image['sha256'])
            dep.need(valid, 'Bridge full readback mismatch; no reset/retry')
            state['readbacks'][image['offset']] = dict(path=str(dest),sha256=dep.sha(dest),bytes=dest.stat().st_size)
        state['identity_status'] = 'FULL_APPLICATION_BYTE_AND_SHA256_PASS'
        dep.save(out / 'result.json', state)
        device.hard_reset()
        state['application_reset_requested'] = True
        state['status'] = 'PASS'
        dep.save(out / 'result.json', state)
        device._port.close()
        device = None
        print('VERIFIED — Bridge application. WAIT — STM32 program/verify/full readback.', flush=True)
        role = 'stm32'
        state = states[role] = dict(status='INCOMPLETE', readbacks={}, write_may_have_occurred=False)
        dep.run_stm(p, p / role, hw, dict(images=images), state)
        state['status'] = 'PASS'
        dep.save(p / role / 'result.json', state)
        dep.save(p / 'result.json', dict(status='TWO_APPLICATION_IDENTITIES_PASS',rollback=rollback,VM='PHYSICALLY DISCONNECTED',hardware_functional_verdict='NOT TESTED'))
    except BaseException as exc:
        dep.latch(p, 'deployment', type(exc).__name__ + ': ' + str(exc))
        raise
    finally:
        if device is not None:
            device._port.close()
        for role, state in states.items():
            dep.save(p / role / 'result.json', state)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['plan', 'deploy', 'rollback'])
    ap.add_argument('--session', type=Path)
    a = ap.parse_args()
    m = checks()
    api_checks(m)  # File/API inspection only; no serial/socket/SWD access.
    if a.action == 'plan':
        print('OFFLINE PASS — candidate + rollback hashes/API; Bridge app only -> STM32; Hand untouched. NOT DEPLOYED.')
        return
    dep.need(a.session is not None, 'Fresh evidence session path required')
    print('ACTION REQUIRED — chỉ chạy sau khi được duyệt deployment. Rời VM; giữ Hand released/Neutral.\n'
          'Đóng Voice/serial/SWD owners; Bridge USB đúng cổng0:2 + ST-Link đúng board; không thêm nguồn target.', flush=True)
    dep.need(input('Gõ DEPLOY VM OFF (rollback cũng cần phê duyệt riêng): ') == 'DEPLOY VM OFF', 'No physical authorization')
    p = a.session.resolve()
    p.mkdir(parents=True, exist_ok=False)
    for role in ('bridge', 'stm32'):
        (p / role).mkdir()
    dep.save(p / 'pins.json', dict(manifest_sha256=M_SHA,helper_sha256=dep.sha(__file__),utc=dep.UTC()))
    _, _, loader, _ = dep.modules()
    loader.WRITE_BLOCK_ATTEMPTS = 1
    def deadline(_sig, _frame):
        raise TimeoutError('Bounded deployment expired; stop, no retry')
    signal.signal(signal.SIGALRM, deadline)
    signal.alarm(600)
    code = 0
    class Tee:
        def __init__(self, log): self.log = log
        def write(self, text):
            self.log.write(text); self.log.flush(); sys.__stdout__.write(text); sys.__stdout__.flush()
            return len(text)
        def flush(self): self.log.flush(); sys.__stdout__.flush()
    try:
        with (p / 'deployment.log').open('x') as log, contextlib.redirect_stdout(Tee(log)), contextlib.redirect_stderr(Tee(log)):
            try:
                run(p, m, Hardware(), rollback=a.action == 'rollback')
            except BaseException as exc:
                code = 130 if isinstance(exc, KeyboardInterrupt) else 1
                dep.latch(p, 'deployment', type(exc).__name__ + ': ' + str(exc))
                traceback.print_exc()
    finally:
        signal.alarm(0)
        dep.save(p / 'exit.json', dict(actual_exit=code,utc=dep.UTC()))
    print(('PASS — hai application identity; chưa kiểm chức năng.' if not code else 'ABORT — giữ evidence, không retry.'), p)
    raise SystemExit(code)


if __name__ == '__main__':
    main()
