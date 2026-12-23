"""One operator-only Hand ROM identity probe; no flash/stub/reset APIs.

Preserve boot bytes before esptool flushes them for SYNC. Keep BOOT held
through the single no-reset connection to distinguish admission from flash IO.
Existing deployment/cache producers remain unchanged.
"""
import argparse
import contextlib
import re
import tempfile
import time
from pathlib import Path

import m10_rf5_deploy as d


def capture_boot(port, out, seconds=2.0, clock=time.monotonic):
    deadline = clock() + seconds
    raw = bytearray()
    limit = 65536
    capture_end = 'time_budget'
    while clock() < deadline and len(raw) < limit:
        block = port.read(min(4096, limit - len(raw)))
        if block:
            raw.extend(block)
            d.append(out / 'boot_rx.jsonl', dict(utc=d.UTC(), hex=block.hex()))
            (out / 'boot_rx.bin').write_bytes(raw)
            # These are untrusted diagnostic bytes, not firmware/identity proof.
            # A capture budget must not prevent the strict SDK SYNC/MAC check.
            # No filtering is applied to the SDK's protocol reader.
            if b'waiting for download' in raw:
                capture_end = 'download_banner'
                break
    if len(raw) >= limit:
        capture_end = 'byte_budget'
    (out / 'boot_rx.bin').write_bytes(raw)
    (out / 'boot_rx.txt').write_text(raw.decode('utf-8', errors='replace'))
    modes = re.findall(rb'boot:(0x[0-9a-fA-F]+)[^\r\n]*', raw)
    return dict(bytes=len(raw), capture_end=capture_end,
                last_boot_mode=modes[-1].decode() if modes else None,
                download_banner=b'waiting for download' in raw,
                application_boot_banner=b'SPI_FAST_FLASH_BOOT' in raw,
                note='RX read timestamps; buffered bytes alone do not prove reset chronology')


def probe(port, rom, loader, out, prompt=input):
    # Construct before manual EN: no post-button baud/open changes by this helper.
    chip = rom(port, 115200, trace_enabled=True)
    print('ACTION — GIỮ BOOT, nhấn/thả EN, chờ1giây. VẪN GIỮ BOOT rồi Enter.', flush=True)
    d.need(prompt('Enter khi BOOT vẫn đang giữ; VM RỜI: ') == '', 'No manual ROM authorization')
    boot = capture_boot(port, out)
    d.save(out / 'boot_summary.json', boot)
    port.timeout = 3  # Existing manual connector's SYNC/read timeout.
    print('WAIT — tiếp tục GIỮ BOOT trong lúc kiểm ROM/MAC; không nhấn EN nữa.', flush=True)
    chip.connect(mode='no_reset', attempts=1, detecting=True)
    d.need(not chip.sync_stub_detected, 'Fresh ROM required, stale RAM stub rejected')
    d.need(chip.CHIP_NAME == 'ESP32' and chip.USES_MAGIC_VALUE and chip.MAGIC_VALUE == 0x00f01d83,
           'Wrong ESP32 ROM type')
    magic = chip.read_reg(loader.ESPLoader.CHIP_DETECT_MAGIC_REG_ADDR)
    d.need(magic == chip.MAGIC_VALUE, 'Wrong ESP32 ROM magic')
    chip._post_connect()
    mac = ':'.join(f'{b:02x}' for b in chip.read_mac())
    d.save(out / 'observed_identity.json', dict(MAC=mac, magic=hex(magic), baud=port.baudrate))
    d.need(mac == d.MAC['hand'], 'Wrong Hand MAC')
    return dict(status='HAND_ROM_IDENTITY_PASS', MAC=mac, magic=hex(magic),
                baud=port.baudrate, boot=boot, flash_IO=False, stub_uploaded=False,
                automatic_reset=False, application_identity='NOT CHECKED')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--session', type=Path)
    args = ap.parse_args()
    base = d.R / 'docs/testing/evidence/B_LITE/hardware/m11'
    if args.session:
        out = args.session.resolve()
        d.need(out.is_relative_to(base.resolve()) and not out.exists(), 'Fresh evidence directory required')
        out.mkdir()
    else:
        out = Path(tempfile.mkdtemp(prefix='hand_rom_identity_', dir=base))
    port = None
    code = 1
    print('Evidence:', out, flush=True)
    try:
        print('VM RÚT/cutoff OFF. Đóng apps/console. Chỉ Hand ROM identity; không ghi flash.', flush=True)
        d.need(input('Enter xác nhận VM OFF: ') == '', 'No VM OFF attestation')
        d.save(out / 'pins.json', dict(helper_sha256=d.sha(__file__), hand_by_path=d.PORT['hand'],
                                     expected_MAC=d.MAC['hand'], method='MANUAL_HOLD_BOOT_NO_RESET_115200'))
        d.save(out / 'usb.json', d.Hardware().preflight('hand'))
        import serial
        _, _, loader, rom = d.modules()
        port = serial.Serial(port=None, baudrate=115200, timeout=.1, exclusive=True,
                             bytesize=8, parity='N', stopbits=1,
                             xonxoff=False, rtscts=False, dsrdtr=False)
        port.dtr = False
        port.rts = False
        port.port = d.PORT['hand']
        port.open()
        d.save(out / 'serial_settings.json', port.get_settings())
        with (out / 'protocol.log').open('x') as log, contextlib.redirect_stdout(log), contextlib.redirect_stderr(log):
            # Operator cues must remain visible; only SDK protocol trace goes to file.
            def operator_prompt(message):
                with contextlib.redirect_stdout(__import__('sys').__stdout__):
                    print('ACTION — GIỮ BOOT → nhấn/thả EN → chờ1giây; giữ BOOT đến PASS/ABORT.', flush=True)
                    return input(message)
            result = probe(port, rom, loader, out, operator_prompt)
        d.save(out / 'result.json', result)
        code = 0
        print('PASS — Hand ROM magic/MAC đúng. THẢ BOOT. Chưa ghi/erase/stub; gửi result.json.', flush=True)
    except BaseException as exc:
        d.latch(out, 'ROM_IDENTITY_ONLY', type(exc).__name__ + ': ' + str(exc))
        print('ABORT — THẢ BOOT. Không retry/ghi flash. ' + type(exc).__name__ + ': ' + str(exc), flush=True)
    finally:
        if port is not None:
            port.close()
        d.save(out / 'exit.json', dict(actual_exit=code, flash_IO=False))
        print('Evidence:', out, flush=True)
    return code


if __name__ == '__main__':
    raise SystemExit(main())
