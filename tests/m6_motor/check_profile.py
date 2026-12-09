"""Read-only build isolation checks, not a target/hardware test."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
project = root / "firmware/stm32_controller"
path = "firmware/stm32_controller/.cproject"
old = ET.fromstring(subprocess.check_output(["git", "show", "HEAD:" + path], cwd=root))
new = ET.parse(project / ".cproject").getroot()
def configs(tree):
    return {c.find("storageModule").get("name"): c for c in tree.findall("./storageModule/cconfiguration")}
before, after = configs(old), configs(new)
for name, config in before.items():
    if name == "M6_Motor_Bench":
        continue
    assert ET.canonicalize(ET.tostring(config).decode(), strip_text=True) == ET.canonicalize(
        ET.tostring(after[name]).decode(), strip_text=True), name
bench = after["M6_Motor_Bench"]
values = [v.get("value") for v in bench.findall(".//listOptionValue")]
assert "HAL_TIM_MODULE_ENABLED" in values and "STM32_M6_MOTOR_BENCH=1" in values
assert "STM32_DEMO_RUNTIME=1" not in values
# The user-confirmed powered M6.1 checkpoint explicitly enables VM only in
# the bench C configuration. Keep the header fallback at signal-only.
cflags = [v.get("value") for tool in bench.findall(".//tool")
          if tool.get("superClass", "").endswith(".tool.c.compiler")
          for option in tool.findall("option") if option.get("valueType") == "definedSymbols"
          for v in option.findall("listOptionValue")]
assert [v for v in cflags if v.startswith("M6_BENCH_ALLOW_VM=")] == ["M6_BENCH_ALLOW_VM=1"]
for name, config in after.items():
    if name == "M6_Motor_Encoder_Powered_Bench":
        assert [v.get("value") for v in config.findall(".//listOptionValue")
                if v.get("value", "").startswith("M6_BENCH_ALLOW_VM=")] == ["M6_BENCH_ALLOW_VM=1"] * 3
    elif name in {"M6_Encoder_Bench", "M6_Motor_Encoder_Bench"}:
        assert not any(v.get("value", "").startswith("M6_BENCH_ALLOW_VM=") and
                       v.get("value") != "M6_BENCH_ALLOW_VM=0"
                       for v in config.findall(".//listOptionValue")), name
    elif name != "M6_Motor_Bench":
        assert not any(v.get("value", "").startswith("M6_BENCH_ALLOW_VM=")
                       for v in config.findall(".//listOptionValue")), name
macros = subprocess.check_output([
    "gcc", "-dM", "-E", "-x", "c", "-", "-Ifake_hal",
    "-I" + str(project / "M6Bench/Inc"), "-include", "m6_bench.h"
], input=b"", cwd=Path(__file__).parent).decode()
assert "#define M6_BENCH_ALLOW_VM 0" in macros
entries = {e.get("name"): e for e in bench.findall(".//sourceEntries/entry")}
assert set(entries) == {"Core", "Drivers", "M6Bench"}
excluded = entries["Core"].get("excluding").split("|")
for src in (project / "Core/Src").glob("*.c"):
    if src.name not in {"system_stm32f4xx.c", "syscalls.c", "sysmem.c"}:
        assert "Src/" + src.name in excluded, src
for name, config in before.items():
    if name in {"M6_Motor_Bench", "M6_Encoder_Bench", "M6_Motor_Encoder_Bench", "M6_Motor_Encoder_Powered_Bench", "M6_Dual_Motor_Encoder_Bench", "M6_Dual_Motor_Encoder_Powered_Bench", "M7_Encoder_Calibration_Bench", "M7_Encoder_Calibration_Powered_Bench", "M7_Encoder_Speed_Observation_Bench", "M7_Dual_Wheel_Speed_Powered_Bench", "M72_PI_Logic_Bench", "M72_PI_Powered_Bench","M73_Motion_Logic_Bench","M73_Motion_Powered_Bench"}:
        continue
    assert all(e.get("name") != "M6Bench" for e in config.findall(".//sourceEntries/entry"))
ioc = "firmware/stm32_controller/STM32_GPIO_Register.ioc"
assert (root / ioc).read_bytes() == subprocess.check_output(["git", "show", "HEAD:" + ioc], cwd=root)
main = (project / "M6Bench/Src/bench_main.c").read_text()
assert main.index("g_m6_bench_input.stop = 1") < main.index("m6_bench_init(&bench")
assert main.index("g_m6_bench_input.request = 0") < main.index("m6_bench_init(&bench")
for bad in ("HAL_Delay(", "stm32_runtime_init(", "stm32_app_init(", "HAL_UART_Init("):
    assert bad not in main
print("PASS M6 isolation: original configurations/ioc unchanged, bench-only VM=1, header fallback VM=0")
