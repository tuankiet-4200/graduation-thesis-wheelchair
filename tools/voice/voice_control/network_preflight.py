"""Read-only SoftAP/powersave admission for the standalone device launcher.

No socket, mode, START, reconnect or power-save mutation. Keep raw command receipts
on both PASS and BLOCKED; a previous network check cannot admit a new connection.
"""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from m10_rf5_nm_powersave import require_disabled


def inspect(run=subprocess.run):
    receipt = dict(utc=datetime.now(timezone.utc).isoformat(), commands=[], status='BLOCKED')

    def command(argv):
        q = run(argv, capture_output=True, text=True, timeout=5,
                env={**os.environ, 'LC_ALL': 'C'})
        receipt['commands'].append(dict(argv=argv, actual_exit=q.returncode,
                                       stdout=q.stdout, stderr=q.stderr))
        if q.returncode:
            raise RuntimeError('Network inspection command failed')
        return q.stdout.strip()

    try:
        routes = json.loads(command(['ip', '-j', 'route', 'get', '192.168.4.1']))
        if len(routes) != 1:
            raise RuntimeError('Ambiguous device route')
        interface = routes[0]['dev']
        if not re.fullmatch(r'[a-zA-Z0-9_.:-]+', interface):
            raise RuntimeError('Invalid interface')
        connection = command(['nmcli', '--escape', 'no', '-g', 'GENERAL.CONNECTION',
                              'device', 'show', interface])
        ssid = command(['nmcli', '--escape', 'no', '-g', '802-11-wireless.ssid',
                        'connection', 'show', 'id', connection])
        link = command(['iw', 'dev', interface, 'link'])
        if ssid != 'wheelchair-b-lite' or not re.search(r'^\s*SSID: wheelchair-b-lite\s*$', link, re.M):
            raise RuntimeError('Connect wheelchair-b-lite while VM is disconnected')
        profile = command(['nmcli', '-g', '802-11-wireless.powersave',
                           'connection', 'show', 'id', connection])
        runtime = command(['iw', 'dev', interface, 'get', 'power_save'])
        require_disabled(profile)
        if runtime != 'Power save: off':
            raise RuntimeError('Runtime Wi-Fi power save must be off')
        receipt.update(status='PASS', interface=interface, connection=connection,
                       profile_powersave=profile, runtime_powersave=runtime)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.TimeoutExpired) as exc:
        receipt['error'] = type(exc).__name__ + ': ' + str(exc)
    return receipt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--log', type=Path, required=True)
    a = ap.parse_args()
    # Exclusive creation: preserve any historical receipt, even a setup failure.
    with a.log.open('x') as f:
        receipt = inspect()
        json.dump(receipt, f, indent=2)
        f.write('\n')
    print('NETWORK ' + receipt['status'] + ' — ' +
          (receipt.get('error') or 'wheelchair-b-lite; profile/runtime powersave OFF'))
    return 0 if receipt['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
