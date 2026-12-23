"""Hand-only continuation with the demonstrated hold-BOOT operator cue.

Use the frozen corrective deployer/connector/cache policy unchanged. Hold BOOT
through SYNC and both MAC checks, then pause for release confirmation before
stub/flash IO. No additional resets, retries, probe or deployment IO.
"""
import sys
from pathlib import Path

import deploy_m11_final_regression as deploy

d = deploy.d
R = deploy.R
PROOF = R / 'docs/testing/evidence/B_LITE/hardware/m11/hand_rom_identity_fhahtw7s'
PROOF_SHA = '46488eb90c46d1776b5c24ce55c879779bd6d917e48ef3f927c5751f87da6c4e'
DEPLOY_SHA = '6042160a39ecd338844e17b0b22d13f43a384327489ec7448180dc51beb24efd'
CONNECTOR_SHA = '406497183c8296c12723a8fb05bb4ae29ae5ea270ed807a392b112310afdf45c'


def inputs():
    d.need(d.sha(deploy.__file__) == DEPLOY_SHA and d.sha(deploy.manual.__file__) == CONNECTOR_SHA,
           'Frozen deployer/connector changed; review first')
    d.need(d.sha(PROOF / 'result.json') == PROOF_SHA and not (PROOF / 'ABORT.json').exists() and
           d.load(PROOF / 'exit.json')['actual_exit'] == 0, 'Successful Hand ROM proof changed')
    v = d.load(PROOF / 'result.json')
    d.need(v['status'] == 'HAND_ROM_IDENTITY_PASS' and v['MAC'] == d.MAC['hand'] and
           v['magic'] == '0xf01d83' and v['baud'] == 115200 and
           v['flash_IO'] is False and v['automatic_reset'] is False,
           'Wrong retained ROM identity/method')
    return deploy.inputs()


def operator_prompt(prompt):
    def held(message):
        if message == 'Enter chỉ sau khi đã thả BOOT và EN: ':
            message = ('ACTION MỚI — giữ BOOT → nhấn/thả EN → chờ1giây; '
                       'VẪN GIỮ BOOT rồi Enter. Sau VERIFIED sẽ có bước dừng để THẢ BOOT: ')
        return prompt(message)  # Invalid input/EOF remain invalid; never synthesize Enter.
    return held


def with_release_confirmation(connect):
    def fresh_rom(self):
        chip = connect(self)  # Frozen strict ROM/magic/MAC115200→19200 checks.
        try:
            print('ACTION — THẢ BOOT. Tool đang dừng; chưa upload stub/đọc/ghi tiếp.', flush=True)
            d.need(self.operator_prompt('Đã THẢ BOOT và EN hoàn toàn? Enter để tiếp tục: ') == '',
                   'BOOT release confirmation missing; no further IO')
            d.append(self.session / 'hand/boot_release.jsonl',
                     dict(utc=d.UTC(), connector_calls=len(list((self.session / 'hand').glob('rom_connect_*.json'))),
                          operator_release_attested=True, entrypoint_sha256=d.sha(__file__)))
            return chip
        except BaseException:
            chip._port.close()
            raise
    return fresh_rom


def main(argv=None, prompt=input, hardware_factory=None):
    args = list(sys.argv[1:] if argv is None else argv)
    d.need(bool(args) and args[0] in ('hand', 'plan', 'idle'), 'Hand-only entry; STM32 deployment forbidden')
    inputs()
    print('Giữ BOOT qua SYNC/MAC. Sau VERIFIED tool DỪNG: thả BOOT rồi Enter. VM RỜI.', flush=True)
    original = deploy.manual.Hardware.fresh_rom
    deploy.manual.Hardware.fresh_rom = with_release_confirmation(original)
    try:
        return deploy.main(args, prompt=operator_prompt(prompt), hardware_factory=hardware_factory)
    finally:
        deploy.manual.Hardware.fresh_rom = original


if __name__ == '__main__':
    raise SystemExit(main())
