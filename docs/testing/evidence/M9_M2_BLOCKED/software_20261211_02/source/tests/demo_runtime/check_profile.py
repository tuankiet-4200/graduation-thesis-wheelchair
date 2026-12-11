"""Read-only configuration checks; no CubeIDE build or board access."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

repo = Path(__file__).resolve().parents[2]
core = repo / "firmware/stm32_controller/Core"
root = ET.parse(repo / "firmware/stm32_controller/.cproject").getroot()
configs = root.findall("./storageModule/cconfiguration")
demo = next(c for c in configs if c.find("./storageModule").get("name") == "Demo_Comm")
advanced = next(c for c in configs if c.find("./storageModule").get("name") == "Profile_Os")
for c in [demo, advanced]:
    assert c is not None
values = [v.get("value") for v in demo.findall(".//listOptionValue")]
for flag in ["STM32_DEMO_RUNTIME=1", "STM32_UART_PROFILE=0", "STM32_PREFAULT_TRACE=0",
             "STM32_RX_BACKLOG_TRACE=0", "STM32_UART_DIAGNOSTIC_MODE=0"]:
    assert flag in values, flag
    key = flag.split("=")[0] + "="
    assert all(v == flag for v in values if v and v.startswith(key)), flag
assert "STM32_DEMO_RUNTIME=1" not in [v.get("value") for v in advanced.findall(".//listOptionValue")]
entry = next(e for e in demo.findall(".//sourceEntries/entry") if e.get("name") == "Core")
assert "Src/work_budget.c" in entry.get("excluding").split("|")
assert any(o.get("value", "").endswith(".value.os") for o in demo.findall(".//option"))
for bad in ["STM32_UART_PROFILE=1", "STM32_UART_DIAGNOSTIC_MODE=1"]:
    p = subprocess.run(["gcc", "-E", "-x", "c", "-", "-I" + str(core / "Inc"),
                        "-DSTM32_DEMO_RUNTIME=1", "-D" + bad],
                       input='#include "runtime_profile.h"\n', text=True, capture_output=True)
    assert p.returncode != 0 and "Demo_Comm_requires" in p.stderr
print("PASS Demo_Comm config: -Os, runtime0, all traces OFF, WB excluded; incompatible flags rejected")

m9 = next(c for c in configs if c.find("./storageModule").get("name") == "M9_Comm_Physical")
values = [v.get("value", "") for v in m9.findall(".//listOptionValue")]
assert values.count("UT_RX_SLICE_BYTES=32") == 3
assert "STM32_M9_LOCAL_ACK=1" in values and "STM32_DEMO_RUNTIME=1" in values
assert values.count("STM32_M9_RX_CHECKPOINTS=1") == 3
for c in configs:
    if c is not m9:
        assert not any(v.get("value", "").startswith("UT_RX_SLICE_BYTES=")
                       for v in c.findall(".//listOptionValue"))
        assert not any(v.get("value", "").startswith("STM32_M9_RX_CHECKPOINTS=")
                       for v in c.findall(".//listOptionValue"))
for limit in (0, 129):
    p = subprocess.run(["gcc", "-E", "-x", "c", "-", "-I" + str(core / "Inc"),
                        "-I" + str(repo / "firmware/common/protocol"),
                        "-DUT_RX_SLICE_BYTES=" + str(limit)],
                       input='#include "uart_transport.h"\n', text=True, capture_output=True)
    assert p.returncode != 0 and "UART_RX_slice_must_fit_bounded_budget" in p.stderr
print("PASS M9-only slice32; other23 profiles keep default8; invalid slice0/129 rejected")
for flags in (["-DSTM32_M9_RX_CHECKPOINTS=1"],
              ["-DSTM32_M9_RX_CHECKPOINTS=1", "-DSTM32_DEMO_RUNTIME=1"]):
    p = subprocess.run(["gcc", "-E", "-x", "c", "-", "-I" + str(core / "Inc"), *flags],
                       input='#include "runtime_profile.h"\n', text=True, capture_output=True)
    assert p.returncode != 0 and "M9_RX_CHECKPOINTS_requires" in p.stderr
print("PASS V5 checkpoint opt-in requires inhibited M9 Demo; historical profiles keep it OFF")

assert values.count("SF_ACK_DIAGNOSTICS=1") == 3
for c in configs:
    if c is not m9:
        assert not any(v.get("value", "").startswith("SF_ACK_DIAGNOSTICS=")
                       for v in c.findall(".//listOptionValue"))
for flags in (["-DSF_ACK_DIAGNOSTICS=1"],
              ["-DSF_ACK_DIAGNOSTICS=1", "-DSTM32_DEMO_RUNTIME=1"],
              ["-DSF_ACK_DIAGNOSTICS=2"]):
    p = subprocess.run(["gcc", "-E", "-x", "c", "-", "-I" + str(core / "Inc"), *flags],
                       input='#include "runtime_profile.h"\n', text=True, capture_output=True)
    assert p.returncode != 0 and "ACK_diagnostics" in p.stderr
print("PASS ACK diagnostic opt-in isolated to inhibited M9; historical profiles OFF")

assert values.count("STM32_M9_M2_DIAGNOSTICS=1") == 3
for c in configs:
    if c is not m9:
        assert not any(v.get("value", "").startswith("STM32_M9_M2_DIAGNOSTICS=")
                       for v in c.findall(".//listOptionValue"))
for flags in (["-DSTM32_M9_M2_DIAGNOSTICS=1"],
              ["-DSTM32_M9_M2_DIAGNOSTICS=1", "-DSTM32_DEMO_RUNTIME=1", "-DSTM32_M9_LOCAL_ACK=1"],
              ["-DSTM32_M9_M2_DIAGNOSTICS=2"]):
    p = subprocess.run(["gcc", "-E", "-x", "c", "-", "-I" + str(core / "Inc"), *flags],
                       input='#include "runtime_profile.h"\n', text=True, capture_output=True)
    assert p.returncode != 0 and "M9_M2_diagnostics" in p.stderr
print("PASS M2 closure diagnostic opt-in requires M9 Demo + ACK diagnostics; 23 profiles OFF")
