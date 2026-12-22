#!/usr/bin/env bash
# Ordinary Voice application with one network/idle-STOP admission, no campaign.
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)"
cd "$ROOT"
export VOICE_PYTHON="${VOICE_PYTHON:-/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python}"
export VOICE_LOG_DIR
VOICE_LOG_DIR="$(mktemp -d "$ROOT/docs/testing/evidence/B_LITE/hardware/m10_rf5/voice_normal_XXXXXX")"
trap 'rc=$?; printf "{\"actual_exit\":%d}\n" "$rc" > "$VOICE_LOG_DIR/exit.json"; if (( rc != 0 )); then printf "STOP — giữ/cắt VM OFF; không retry/resume. Evidence: %s\n" "$VOICE_LOG_DIR" >&2; fi' EXIT
printf 'VM PHẢI RỜI/cutoff OFF. Hand Neutral/thả, đã chọn VOICE bằng Triple Click nếu cần.\nEvidence: %s\n' "$VOICE_LOG_DIR"
mapfile -t interfaces < <(nmcli -t -f DEVICE,TYPE device status | awk -F: '$2=="wifi" {print $1}')
(( ${#interfaces[@]} == 1 )) || { echo 'Cần một Wi-Fi interface rõ ràng; giữ VM OFF.' >&2; exit 2; }
interface="${interfaces[0]}"
[[ "$interface" =~ ^[A-Za-z0-9_.:-]+$ ]] || exit 2
echo 'WAIT — sudo chỉ để tắt Wi-Fi powersave; nhập mật khẩu nếu hỏi.'
sudo -v
{
  set -x
  nmcli connection modify id wheelchair-b-lite 802-11-wireless.powersave 2
  connection="$(nmcli --escape no -g GENERAL.CONNECTION device show "$interface")"
  if [[ "$connection" != wheelchair-b-lite ]]; then
    nmcli --wait 30 connection up id wheelchair-b-lite ifname "$interface"
  fi
  sudo -n -- iw dev "$interface" set power_save off
  ping -n -c 1 -W 1 192.168.4.1
  set +x
} >> "$VOICE_LOG_DIR/network_setup.log" 2>&1
PYTHONPATH="$ROOT/tools/voice" "$VOICE_PYTHON" -B -m voice_control.network_preflight --log "$VOICE_LOG_DIR/readiness_network.json"
PYTHONPATH="$ROOT/tools/voice" "$VOICE_PYTHON" -B - "$VOICE_LOG_DIR" <<'PY'
import json,sys
from pathlib import Path
from voice_control.udp_transport import UDPClient
from voice_control.control import ControlClient
p=Path(sys.argv[1]);c=UDPClient('192.168.4.1',8765,.15,'B_LITE_DEVICE');reply=None;error=None
try:
    status=ControlClient()
    try:
        actual=status.query()
        (p/'central_readiness.json').write_text(json.dumps(actual,indent=2)+'\n')
        if not (actual['mode']=='VOICE' and actual['output_off'] and actual['stationary'] and not actual['fault'] and not actual['authority']):
            raise RuntimeError('Need actual central VOICE/output-off/stationary without another owner; no STOP during HAND/other owner')
    finally:status.close()
    reply=c.stop()  # One STOP only. No ARM/START/MODE or retry.
    if not (reply['status']=='ACK' and reply['authority']=='STOPPED' and reply['mode']=='VOICE' and reply['state']=='IDLE' and reply['active']==0 and reply['token']==''):
        raise RuntimeError('Need actual central VOICE/STOPPED/IDLE; keep VM OFF')
    print('VERIFIED — actual Central VOICE / STOPPED / IDLE, active0, empty token; RTT %.2f ms. VM vẫn RỜI.' % c.request_trace[-1]['rtt_ms'],flush=True)
except BaseException as exc:
    error=type(exc).__name__+': '+str(exc)
    raise
finally:
    (p/'readiness_stop.json').write_text(json.dumps(dict(reply=reply,error=error,request_trace=c.request_trace),indent=2)+'\n')
    c.close()  # Existing restrictive CLOSE on disposal, never another START/STOP retry.
PY
echo 'WAIT — đang mở mic bình thường. Chỉ khi READY +idle STOP PASS: bạn tự quyết định nối VM, kiểm bánh đứng yên. Start Listening chỉ khi mô hình an toàn; fresh final movement speech tự chạy qua ARM/START.'
echo 'UNCERTAIN/BLOCKED/bất thường: cắt/rút VM ngay; /stop hoặc /quit; KHÔNG /resume/retry. Kết thúc: rút VM rồi /quit.'
bash tools/voice/scripts/run_device_mic.sh
