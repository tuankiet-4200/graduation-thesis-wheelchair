from pathlib import Path
import hashlib,json,subprocess,sys
R=Path(__file__).resolve().parents[7];E=Path(__file__).resolve().parent.parent
prep=json.loads((E/'preparation.json').read_text());assert prep['physical_confirmation'];rec=prep['records']['stm32']
for a in rec['artifacts']:assert hashlib.sha256((R/a['path']).read_bytes()).hexdigest()==a['sha256']
elf=R/next(a['path'] for a in rec['artifacts'] if a['path'].endswith('.elf'));binary=next(a for a in rec['artifacts'] if a['path'].endswith('.bin'));out=E/'raw/stm32_new_readback.bin'
cli=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
argv=[cli,'-c','port=SWD','sn=37FF71064E57343643E71443','mode=NORMAL','reset=SWrst','freq=4000','-d',elf,'-v','-u','0x08000000',str(binary['bytes']),out,'-rst']
subprocess.run([sys.executable,E/'reproduction/run.py','flash_stm32',*map(str,argv)],cwd=R,check=True)
assert out.read_bytes()==(R/binary['path']).read_bytes()
(E/'stm32_readback_verification.json').write_text(json.dumps({'bytes':binary['bytes'],'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'matches_selected_bin':True,'flashed_once':True,'reset':'authorized programming/reset only'},indent=2)+'\n');print('STM32 FLASH/VERIFY/READBACK PASS')
