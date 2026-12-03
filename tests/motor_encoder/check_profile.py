"""Read-only isolation checks. No device or firmware VM authorization."""
from pathlib import Path
import subprocess
import re
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
project = root / 'firmware/stm32_controller'
path = 'firmware/stm32_controller/.cproject'
old = ET.fromstring(subprocess.check_output(['git', 'show', 'HEAD:' + path], cwd=root))
new = ET.parse(project / '.cproject').getroot()
def configs(tree):
    return {c.find('storageModule').get('name'): c for c in tree.findall('./storageModule/cconfiguration')}
before, after = configs(old), configs(new)
for name, config in before.items():
    assert ET.canonicalize(ET.tostring(config).decode(), strip_text=True) == ET.canonicalize(
        ET.tostring(after[name]).decode(), strip_text=True), name
bench = after['M6_Motor_Encoder_Bench']
values = [v.get('value', '') for v in bench.findall('.//listOptionValue')]
assert 'STM32_M6_MOTOR_ENCODER_BENCH=1' in values
assert [v for v in values if v.startswith('M6_BENCH_ALLOW_VM=')] == ['M6_BENCH_ALLOW_VM=0'] * 3
assert 'STM32_DEMO_RUNTIME=1' not in values
entries = {e.get('name'): e for e in bench.findall('.//sourceEntries/entry')}
assert set(entries) == {'Core', 'Drivers', 'M6Bench', 'M6EncoderBench', 'M6MotorEncoderBench'}
assert entries['M6Bench'].get('excluding') == 'Src/bench_main.c'
assert set(entries['M6EncoderBench'].get('excluding').split('|')) == {'Src/encoder_main.c', 'Src/encoder_bench.c'}
for src in (project / 'Core/Src').glob('*.c'):
    if src.name not in {'system_stm32f4xx.c', 'syscalls.c', 'sysmem.c'}:
        assert 'Src/' + src.name in entries['Core'].get('excluding').split('|'), src
for name, config in after.items():
    if name not in {'M6_Motor_Encoder_Bench', 'M6_Motor_Encoder_Powered_Bench'}:
        assert all(e.get('name') != 'M6MotorEncoderBench' for e in config.findall('.//sourceEntries/entry'))
for rel in ['M6Bench', 'M6EncoderBench', 'Core']:
    for f in (project / rel).rglob('*'):
        if f.is_file() and f.suffix in {'.c', '.h'}:
            name = str(f.relative_to(root))
            assert f.read_bytes() == subprocess.check_output(['git', 'show', 'HEAD:' + name], cwd=root), name
ioc = 'firmware/stm32_controller/STM32_GPIO_Register.ioc'
assert (root / ioc).read_bytes() == subprocess.check_output(['git', 'show', 'HEAD:' + ioc], cwd=root)
app = (project / 'M6MotorEncoderBench/Src/motor_encoder_bench.c').read_text()
assert not re.search(r'\bencoder_bench_(?:force_safe|step)\s*\(', app)
main = (project / 'M6MotorEncoderBench/Src/motor_encoder_main.c').read_text()
for bad in ('HAL_Delay(', 'HAL_UART_Init(', 'stm32_runtime_init(', 'stm32_app_init('):
    assert bad not in app + main
print('PASS isolated integrated VM=0 profile, original configs/MCU sources/ioc unchanged, no encoder-only isolation loop')

powered = after['M6_Motor_Encoder_Powered_Bench']
pvalues = [v.get('value', '') for v in powered.findall('.//listOptionValue')]
assert [v for v in pvalues if v.startswith('M6_BENCH_ALLOW_VM=')] == ['M6_BENCH_ALLOW_VM=1'] * 3
assert pvalues.count('STM32_M6_MOTOR_ENCODER_POWERED_BENCH=1') == 3
assert 'STM32_M6_MOTOR_ENCODER_POWERED_BENCH=1' not in values
pentries = {e.get('name'): e for e in powered.findall('.//sourceEntries/entry')}
assert {k: e.attrib for k,e in pentries.items()} == {k: e.attrib for k,e in entries.items()}
for name, config in after.items():
    if name not in {'M6_Motor_Bench', 'M6_Motor_Encoder_Powered_Bench'}:
        assert all(v.get('value') != 'M6_BENCH_ALLOW_VM=1' for v in config.findall('.//listOptionValue')), name
print('PASS explicitly powered VM=1 profile shares existing sources; VM-OFF remains0; other profiles unaffected')
