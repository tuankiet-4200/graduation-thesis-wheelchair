import pathlib,subprocess,datetime,json,sys,time
sys.path.insert(0,'/tmp');from m9_decode import decode
root=pathlib.Path('/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01')
name=sys.argv[1];duration=float(sys.argv[2]);folder=root/name;folder.mkdir(exist_ok=False)
cli='/opt/st/stm32cubeide_2.2.0/plugins/com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.linux64_2.2.500.202603051304/tools/bin/STM32_Programmer_CLI'
cmd=[cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=HOTPLUG','freq=4000','-r32','0x20000190','64','-r32','0x20001ea4','28','-r32','0x20001de0','72']
(folder/'command.json').write_text(json.dumps({'command':cmd,'scope':'HOTPLUG live reads only; no halt/reset/write','interval_target_s':.25,'duration_target_s':duration},indent=2)+'\n')
start=time.monotonic();last=None;idx=0
print('STM32 OBSERVER START',name,flush=True)
with (folder/'samples.jsonl').open('w',buffering=1) as f:
 while time.monotonic()-start<duration and not (folder/'stop').exists():
  t=time.monotonic();utc=datetime.datetime.now(datetime.timezone.utc).isoformat();idx+=1;label=f'{name}/frame_{idx:05d}'
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(root/(label+'.txt')).write_bytes(p.stdout)
  if p.returncode:raise SystemExit('SWD read failed '+label)
  d=decode(label);d.update(host_start_utc=utc,host_elapsed_s=t-start,host_read_seconds=time.monotonic()-t);f.write(json.dumps(d)+'\n')
  a=d.get('app',{});ack=d.get('ACK',{});key=(a.get('state'),a.get('faults'),a.get('armed'),a.get('decision_motion_permit'),ack.get('presses'),ack.get('releases'))
  if key!=last:print('STATE',round(t-start,3),a, 'ACK',ack,flush=True);last=key
  if a and (a['inhibited']!=1 or a['motor_enabled']!=0 or a['left']!=0 or a['right']!=0):raise SystemExit('OUTPUT INVARIANT FAILED')
  time.sleep(max(0,.25-(time.monotonic()-t)))
print('STM32 OBSERVER END',name,idx,flush=True)
