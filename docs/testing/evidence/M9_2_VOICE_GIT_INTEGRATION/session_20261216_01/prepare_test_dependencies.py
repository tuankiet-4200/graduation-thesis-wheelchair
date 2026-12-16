"""Retain existing PCM/cache inputs; no compilation, model execution or device access."""
from pathlib import Path
import hashlib,json,shlex,shutil,tarfile
R=Path(__file__).resolve().parents[5];O=Path(__file__).resolve().parent
I=R/'.integration-worktrees/m9_2_voice_20261216_01';V=R.parent/'graduation-thesis-voice'
A=R/'archives/m9_2_voice_integration_20261216_01'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 files={};source_roots={}
 fixture='tools/voice/tests/fixtures/vad_startup';expected=json.loads((V/fixture/'README.json').read_text())
 for name in ('startup400ms.wav','silence.wav','speech.wav'):
  n=fixture+'/'+name;assert sha(V/n)==expected[name]['sha256'];source_roots[n]=V
 rf='docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01'
 for name in ('lease','lease_san','hand_app','hand_app_san','bridge_app','bridge_app_san','voice','voice_san'):source_roots[rf+'/'+name]=R
 for name in ('voice_session_0.so','voice_session_1.so','session_san_0','session_san_1'):source_roots['docs/testing/evidence/B_LITE/M9_2_VOICE/laptop_20261214_01/host/'+name]=R
 more=['tests/icr_lite/build/voice_host_server','tests/protocol/build/test_protocol','tests/protocol/build/test_protocol_sanitize','tests/protocol/build/test_observation','tests/protocol/build/test_observation_sanitize','tests/voice_udp/build/test','tests/voice_udp/build/test_sanitize','tests/motion_monitor/build/test','tests/motion_monitor/build/sanitize','tests/motion_controller/build/test','tests/motion_controller/build/sanitize','tests/pi_speed/build/test','tests/pi_speed/build/sanitize','tests/icr_lite/build/backend','tests/icr_lite/build/backend_san']
 for n in more:source_roots[n]=R
 for n,root in source_roots.items():
  p=root/n;assert p.is_file(),n
  files[n]=dict(bytes=p.stat().st_size,sha256=sha(p),source_worktree='voice' if root==V else 'develop',scope='retained_PCM_fixture' if n.endswith('.wav') else 'retained_host_executable_not_firmware')
  target=I/n;target.parent.mkdir(parents=True,exist_ok=True)
  if target.exists():assert sha(target)==sha(p),str(target)
  else:shutil.copy2(p,target)
 archive=A/'host_regression_inputs.tar.gz'
 with tarfile.open(archive,'x:gz') as t:
  for n,root in source_roots.items():t.add(root/n,arcname=n,recursive=False)
 # Record legacy fixture provenance honestly: two target-facing adapter sources
 # differ from its14December pre-build snapshot. Current RF4 native tests below
 # use15December engines; no new joint C build is claimed.
 L=R/'docs/testing/evidence/B_LITE/M9_2_VOICE/laptop_20261214_01'
 prior=json.loads((L/'before.json').read_text());line=(L/'host_build_sanitize_final.log').read_text().splitlines()[1]
 source_comparison=[]
 for n in shlex.split(line):
  if not n.endswith('.c'):continue
  p=(R/'tests/icr_lite'/n).resolve();v=prior.get(str(p))
  if v:source_comparison.append(dict(path=str(p.relative_to(R)),matches_14December_prebuild=v['sha256']==sha(p),current_sha256=sha(p),prebuild_sha256=v['sha256']))
 registry=dict(archive=str(archive.relative_to(R)),archive_bytes=archive.stat().st_size,archive_sha256=sha(archive),files=files,legacy_fixture_build_log=str((L/'host_build_sanitize_final.log').relative_to(R)),legacy_fixture_source_comparison=source_comparison,limitations='Existing host binaries reused without rebuilding. Legacy14December C shared fixtures are compatibility engines, not claimed rebuilt from current RF4 adapters. Separate current RF4 native cache tests and exact unchanged firmware identity supplement them. Three WAVs were ignored in V3 Git tree and are restored from this hash-pinned local payload; final tracked tools/voice remains exactly62 files.')
 with (O/'host_dependencies.json').open('x') as f:json.dump(registry,f,indent=2);f.write('\n')
 for p in [O/'host_dependencies.json',O/'prepare_test_dependencies.py',archive]:
  q=I/p.relative_to(R);q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
 print('PASS retained input hashes/copies/archive',len(files),'files; no rebuild')
if __name__=='__main__':main()
