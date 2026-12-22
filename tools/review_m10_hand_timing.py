"""Offline Hand-only post-link review; no hardware and no target build invocation."""
from pathlib import Path
from types import SimpleNamespace
import argparse,contextlib,copy,io,json,re,shlex,subprocess
import m10_rf5_deploy as d
R=d.R;B=R/'docs/testing/evidence/M10_TRIPLE_CLICK/hand_build_20261218_01';OLD=d.M.parent

def main():
 global B
 parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,default=B);parser.add_argument('--rollback-manifest',type=Path);parser.add_argument('--diagnostic-only',action='store_true');args=parser.parse_args();B=args.out.resolve()
 v=d.load(B/'hand/verification.json');d.need(v['status']=='PASS','Hand build not PASS');build=Path(v['build_directory'])
 head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();d.need(head==v['source_commit'],'Build checkpoint mismatch')
 old=d.load(OLD/'candidate_manifest.json');candidate=copy.deepcopy(old)
 compiled=[];db=d.load(build/'compile_commands.json')
 for row in db:
  if '/work/hand/firmware/' not in row['file']:continue
  source=Path(row['file']);name='firmware/'+str(source).split('/firmware/',1)[1]
  d.need(source.read_bytes()==subprocess.check_output(['git','show',head+':'+name],cwd=R),'Compiled source differs from checkpoint: '+name)
  compiled.append(dict(path=name,sha256=d.sha(source),command=row['command']))
 app=next(x for x in compiled if x['path']=='firmware/esp32_hand/main/app_icr.c')
 for flag in ['-DHAND_MODE_TRIPLE_CLICK=1','-DHAND_RF_TWO_STAGE=1','-DICR_HAND_INTERACTIVE_V2=1','-DICR_LITE=1','-fstack-usage']:d.need(flag in app['command'],'Missing actual flag '+flag)
 config=build/'sdkconfig';d.need(d.sha(config)==old['boards']['hand']['configuration_sha256'][str(Path(d.load(OLD/'hand/verification.json')['build_directory'])/'sdkconfig').replace(str(R)+'/','')],'SDK config changed from deployed Hand')
 cfg=dict(re.findall(r'^(CONFIG_\w+)=(.*)$',config.read_text(),re.M));d.need(cfg['CONFIG_ESP_MAIN_TASK_STACK_SIZE']=='3584','Main stack config changed')
 cc=Path(shlex.split(app['command'])[0]);elf=next(R/x['path'] for x in v['artifacts'] if x['path'].endswith('.elf'))
 def command(name,args):
  q=subprocess.run(list(map(str,args)),check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT);(B/name).write_bytes(q.stdout);return q.stdout.decode(errors='replace')
 toolchain=command('toolchain.txt',[cc,'--version']).splitlines()[0]
 totals=command('size_totals.txt',[cc.with_name('xtensa-esp32-elf-size'),elf]);sections=command('size_sections.txt',[cc.with_name('xtensa-esp32-elf-size'),'-A',elf])
 stack=[]
 for f in build.rglob('*.su'):
  for line in f.read_text(errors='replace').splitlines():
   cols=line.split('\t')
   if len(cols)>=3 and cols[1].isdigit():stack.append(dict(function=cols[0].rsplit(':',1)[-1],bytes=int(cols[1]),kind=cols[2]))
 selected=[x for x in stack if x['function'] in ['app_main','tc_step','tc_diag_take','tc_edge_name','tc_reason_name','hm_hand_packet']]
 usage=dict(size_totals=totals,sections=sections,selected_static_frames=selected,main_task_stack=3584,measured_high_water=None,WCET_claimed=False,app_partition_bytes=0x100000)
 for x in v['artifacts']:d.need(d.sha(R/x['path'])==x['sha256'],'Built artifact changed')
 byname={Path(x['path']).name:x for x in v['artifacts']};flash=d.load(build/'flasher_args.json');images=[]
 d.need(flash['flash_settings']==dict(flash_mode='dio',flash_size='2MB',flash_freq='40m'),'Flash settings differ')
 _,cmds,_,rom=d.modules()
 for offset,file in flash['flash_files'].items():
  x=byname[file.replace('/','__')];raw=(R/x['path']).read_bytes()
  with contextlib.redirect_stdout(io.StringIO()):effective=cmds._update_image_flash_params(rom,int(offset,16),SimpleNamespace(chip='esp32',flash_mode='dio',flash_freq='40m',flash_size='2MB'),raw)
  d.need(effective==raw,'esptool would alter image bytes');images.append(dict(offset=offset,**x))
 d.need({x['offset'] for x in images}=={'0x1000','0x8000','0x10000'},'Unexpected images/offsets')
 board=copy.deepcopy(old['boards']['hand']);board.update(source_checkpoint=head,compiled_sources_match_final_checkpoint=head,compiled_source_identity=compiled,source_sha256=v['source_sha256'],artifacts=v['artifacts'],configuration_sha256={str(f.relative_to(R)):d.sha(f) for f in [config,build/'config/sdkconfig.h',build/'CMakeCache.txt',build/'compile_commands.json']},toolchain=toolchain,build_verification=str((B/'hand/verification.json').relative_to(R)),build_verification_sha256=d.sha(B/'hand/verification.json'),build_version=d.load(build/'project_description.json')['project_version'],warnings=v['warnings'])
 candidate.update(candidate='Hand-only natural Triple Click timing; Bridge/STM32 retained',checkpoint=head,utc=d.UTC());candidate['boards']['hand']=board;candidate['usage']['hand']=usage
 if args.diagnostic_only:
  delta=subprocess.check_output(['git','diff','--name-only','6293c410d3f7c0208b3c1bdd29bd5ef328fa6f90',head,'--','firmware'],cwd=R,text=True).splitlines()
  d.need(delta==['firmware/esp32_hand/main/app_icr.c'],'Diagnostic checkpoint changed other firmware')
  candidate['candidate']='Hand eligibility-reject snapshot diagnostics only; RF5 behavior/config retained'
 candidate['limitations']=['Hand candidate not deployed or hardware verified','Bridge/STM32 artifacts retained unchanged; no new target builds','No obstacle or CPU-hang protection claim','Static frames are not full call-chain or measured stack/WCET']
 d.save(B/'candidate_manifest.json',candidate);d.save(B/'usage_review.json',usage)
 previous=d.inputs();rollback=previous['images']['hand']
 if args.rollback_manifest:
  prior=d.load(args.rollback_manifest);rollback=prior['images'];d.need(prior['expected_MAC']==d.MAC['hand'],'Wrong prior Hand manifest')
  for image in rollback:d.need(d.sha(R/image['path'])==image['sha256'],'Prior Hand rollback image changed')
 manifest=dict(status='BUILT / NOT DEPLOYED / HARDWARE PENDING',hardware_execution=False,affected_boards=['hand'],source_checkpoint=head,candidate_manifest=str((B/'candidate_manifest.json').relative_to(R)),candidate_manifest_sha256=d.sha(B/'candidate_manifest.json'),images=images,flash_settings=flash['flash_settings'],expected_MAC=d.MAC['hand'],expected_USB=d.PORT['hand'],protocol=old['protocol'],retained_images={role:previous['images'][role] for role in ['bridge','stm32']},rollback_hand_images=rollback,usage=usage,warnings=v['warnings'],source_files={n:d.sha(R/n) for n in ['firmware/common/input/triple_click.c','firmware/common/input/triple_click.h','firmware/esp32_hand/main/app_icr.c']},toolchain=toolchain)
 manifest['diagnostic_only']=args.diagnostic_only
 d.save(B/'deployment_manifest.json',manifest);print(json.dumps(dict(source=head,images=images,compiled_repository_C_files=len(compiled),usage=usage),indent=2))
if __name__=='__main__':main()
