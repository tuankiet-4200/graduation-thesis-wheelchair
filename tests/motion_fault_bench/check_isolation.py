"""Preserve all21 accepted profile configurations, compare source bytes to HEAD."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET
R=Path(__file__).resolve().parents[2]
p='firmware/stm32_controller/.cproject'
BASELINE='ab0494c6877bf87784436733383d42da0b1ad468'
a=ET.fromstring(subprocess.check_output(['git','show',BASELINE+':'+p],cwd=R));b=ET.parse(R/p).getroot()
def configs(root):return {e.find('storageModule').get('name'):e for e in root.findall('./storageModule/cconfiguration')}
x,y=configs(a),configs(b)
assert len(x)==21 and set(y)-set(x)=={'M74_Motion_Logic_Bench','M74_Motion_Powered_Bench'}
for name,c in x.items():assert ET.canonicalize(ET.tostring(c).decode(),strip_text=True)==ET.canonicalize(ET.tostring(y[name]).decode(),strip_text=True),name
for name,c in y.items():
 entries=[e.get('name') for e in c.findall('.//sourceEntries/entry')]
 assert ('MotionMonitor' in entries)==name.startswith('M74_')
 assert ('M74MotionBench' in entries)==name.startswith('M74_')
ioc='firmware/stm32_controller/STM32_GPIO_Register.ioc'
assert (R/ioc).read_bytes()==subprocess.check_output(['git','show',BASELINE+':'+ioc],cwd=R)
changed=subprocess.check_output(['git','diff','HEAD','--name-only','--','firmware'],cwd=R).decode().splitlines()
assert set(changed)<={'firmware/stm32_controller/.cproject','firmware/stm32_controller/.gitignore','firmware/stm32_controller/.settings/language.settings.xml'},changed
print('PASS23-profile isolation:all21 accepted configurations/sources/ioc unchanged;M74 adapter+monitor only in2 new profiles')
