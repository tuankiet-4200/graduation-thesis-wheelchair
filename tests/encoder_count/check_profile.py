"""No board access: profile selection and compile-time safety checks."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
project = root / "firmware/stm32_controller"
current = ET.parse(project / ".cproject").getroot()
baseline = ET.fromstring(subprocess.check_output(["git", "show", "HEAD:firmware/stm32_controller/.cproject"], cwd=root))
def configs(tree):
    return {c.find("storageModule").get("name"): c for c in tree.findall("./storageModule/cconfiguration")}
for name, config in configs(baseline).items():
    if name != "M6_Encoder_Bench":
        assert ET.canonicalize(ET.tostring(config).decode(), strip_text=True) == ET.canonicalize(
            ET.tostring(configs(current)[name]).decode(), strip_text=True), name
bench = configs(current)["M6_Encoder_Bench"]
values = [v.get("value", "") for v in bench.findall(".//listOptionValue")]
assert "STM32_M6_ENCODER_BENCH=1" in values and "HAL_TIM_MODULE_ENABLED" in values
assert "M6_BENCH_ALLOW_VM=0" in values and "M6_BENCH_ALLOW_VM=1" not in values
assert "STM32_DEMO_RUNTIME=1" not in values
entries = {e.get("name"): e for e in bench.findall(".//sourceEntries/entry")}
assert set(entries) == {"Core", "Drivers", "M6Bench", "M6EncoderBench"}
assert set(entries["M6Bench"].get("excluding").split("|")) == {"Src/bench_main.c", "Src/m6_bench.c"}
for src in (project / "Core/Src").glob("*.c"):
    if src.name not in {"system_stm32f4xx.c", "syscalls.c", "sysmem.c"}:
        assert "Src/" + src.name in entries["Core"].get("excluding").split("|"), src
for name, config in configs(current).items():
    if name not in {"M6_Encoder_Bench", "M6_Motor_Encoder_Bench", "M6_Motor_Encoder_Powered_Bench", "M6_Dual_Motor_Encoder_Bench", "M6_Dual_Motor_Encoder_Powered_Bench", "M7_Encoder_Calibration_Bench", "M7_Encoder_Calibration_Powered_Bench", "M7_Encoder_Speed_Observation_Bench", "M7_Dual_Wheel_Speed_Powered_Bench", "M72_PI_Logic_Bench", "M72_PI_Powered_Bench","M73_Motion_Logic_Bench","M73_Motion_Powered_Bench"}:
        assert all(e.get("name") != "M6EncoderBench" for e in config.findall(".//sourceEntries/entry"))
result = subprocess.run(["gcc", "-E", "-x", "c", "-", "-I" + str(project / "M6EncoderBench/Inc"),
                         "-DM6_BENCH_ALLOW_VM=1"], input='#include "encoder_bench.h"\n', text=True, capture_output=True)
assert result.returncode != 0 and "Encoder_bench_requires_VM_OFF" in result.stderr
print("PASS encoder profile VM=0, powered flag rejected, isolated entry point, old configs unchanged")
