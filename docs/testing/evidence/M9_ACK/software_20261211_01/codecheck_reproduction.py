from pathlib import Path
import subprocess,json,hashlib
r=Path.cwd();e=r/'docs/testing/evidence/M9_ACK/software_20261211_01';out=e/'codecheck';out.mkdir(exist_ok=True)
v=json.loads((r/'docs/testing/evidence/M9_TIMEBASE/software_20261210_01/verification.json').read_text());cc=Path(next(c['argv'][0] for c in v['commands'] if c['label']=='compiler_version'));oc=cc.with_name('arm-none-eabi-objcopy');od=cc.with_name('arm-none-eabi-objdump')
base=['-mcpu=cortex-m4','-mthumb','-mfpu=fpv4-sp-d16','-mfloat-abi=hard','-Os','-ffunction-sections','-fdata-sections','-std=c11','-I'+str(r/'firmware/common/control'),'-I'+str(r/'firmware/common/protocol')]
commands=[]
def run(cmd):
 commands.append(list(map(str,cmd)));return subprocess.check_output(list(map(str,cmd)),stderr=subprocess.STDOUT)
objects={}
for name,path,flag in [('V5_before',e/'before/firmware/common/control/safety_fsm.c',0),('current_off',r/'firmware/common/control/safety_fsm.c',0),('current_on',r/'firmware/common/control/safety_fsm.c',1)]:
 p=out/(name+'.o');run([cc,*base,'-DSF_ACK_DIAGNOSTICS='+str(flag),'-c',path,'-o',p]);objects[name]=p

def sections(obj):
 lines=run([od,'-h',obj]).decode().splitlines();result={}
 for line in lines:
  f=line.split()
  if len(f)>2 and f[1].startswith('.text.') and int(f[2],16)>0:
   name=f[1];p=out/(obj.stem+name+'.bin');run([oc,'-O','binary','--only-section='+name,obj,p]);result[name]=hashlib.sha256(p.read_bytes()).hexdigest()
 return result
old=sections(objects['V5_before']);off=sections(objects['current_off']);on=sections(objects['current_on']);assert old==off,'Feature OFF instruction sections differ'
critical=['.text.sf_commit_validate','.text.sf_commit_publish'];assert all(old[n]==on[n] for n in critical)
# Unmodified runtime/worker inputs are pinned to V5, not inferred from tests.
untouched=['firmware/stm32_controller/Core/Src/runtime_foundation.c','firmware/stm32_controller/Core/Src/demo_runtime.c','firmware/stm32_controller/Core/Src/main.c','firmware/stm32_controller/Core/Src/uart_transport.c','firmware/stm32_controller/Core/Src/stm32_uart2.c','firmware/common/control/grant_engine.c','firmware/common/control/command_manager.c']
assert all(hashlib.sha256((r/p).read_bytes()).hexdigest()==v['source_sha256'][p] for p in untouched)
x={'MCU_compiler':str(cc),'feature_off_identical_text_sections':len(old),'critical_feature_on_identical':critical,'V5_sources_unchanged':untouched,'scope':'ARM unlinked .text instruction bytes; not MCU execution-time/linked-address proof. No hardware/build profiles beyond this small compile.','commands':commands};(e/'codecheck.json').write_text(json.dumps(x,indent=2)+'\n');print('PASS',len(old),'feature-OFF ARM text sections and2feature-ON atomic critical functions identical; runtime/RX32/clock/HAL/main/Grant unchanged')
