#!/usr/bin/env python3
"""Host-only negative reproduction: remove just urgent initial Neutral publication."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
source=R/'firmware/common/icr/icr_lite.c'
needle='''#if ICR_HAND_INTERACTIVE_V2
        h->restrict_pending=true; /* Publish the actual press-in-Neutral proof now. */
#endif
'''
s=source.read_text();assert s.count(needle)==1
before=O/'before';before.mkdir(exist_ok=True);candidate=before/'without_urgent_press.c';candidate.write_text(s.replace(needle,''))
a=O/'artifacts';a.mkdir(exist_ok=True);binary=a/'without_urgent_press_host'
args=['cc','-std=c11','-O1','-Wall','-Wextra','-Wpedantic','-Wconversion','-Wshadow','-Werror','-DICR_LITE=1','-DICR_HAND_INTERACTIVE_V2=1','-Ifirmware/common/icr','-Ifirmware/common/input','-Ifirmware/common/protocol','tests/icr_lite/test_hand_v2.c','firmware/common/icr/icr.c',str(candidate),'firmware/common/protocol/protocol.c','firmware/common/protocol/cobs.c','-o',str(binary)]
p=subprocess.run(args,cwd=R,capture_output=True,text=True);assert p.returncode==0,p.stderr
p=subprocess.run([str(binary)],cwd=R,capture_output=True,text=True);(O/'press_marker_before.log').write_text(p.stdout+p.stderr)
assert p.returncode==1 and 'r.hand_control' in p.stderr,p.stdout+p.stderr
(O/'press_marker_regression.json').write_text(json.dumps({'status':'Expected pre-fix failure reproduced','scope':'Actual Hand/Bridge/STM32 core in20 publisher phase fixtures; no hardware','original_core_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'variant':'Only urgent initial press-in-Neutral publication removed; no deadline or filtering change','before_exit':p.returncode,'current_PASS_log':'v2_platform_10.log (HAND V2 core10 cases)','interpretation':'A queued initial Neutral report can miss the recognized press/first-direction transition; urgent genuine Neutral publication removes this software race. Does not establish cause of observed~2s physical delay.'},indent=2)+'\n')
print('PASS expected prior initial-Neutral marker race reproduced; not a measured2s cause')
