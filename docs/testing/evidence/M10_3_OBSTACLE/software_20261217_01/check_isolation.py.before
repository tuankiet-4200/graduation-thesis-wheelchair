"""Read-only source/profile boundary. Does not build/load STM32 artifacts."""
from pathlib import Path
import re
import runpy
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
fw = root / "firmware/stm32_controller"
checkpoint = "c1a839602145bc69385b118c932dba8fc3cd85ff"
for name in (".cproject", "STM32_GPIO_Register.ioc"):
    path = fw / name
    baseline = subprocess.check_output(["git", "show", f"{checkpoint}:{path.relative_to(root)}"], cwd=root)
    assert path.read_bytes() == baseline, path
configs = ET.parse(fw / ".cproject").findall("./storageModule/cconfiguration")
assert len(configs) == 23
for c in configs:
    entries = c.findall(".//sourceEntries/entry")
    assert entries
    for e in entries:
        source = Path(e.get("name", ""))
        assert str(source) not in (".", "ObstacleMonitor", "SensorMeasurement"), e.attrib
        assert not (fw / "ObstacleMonitor").is_relative_to(fw / source), e.attrib
    assert "ObstacleMonitor" not in ET.tostring(c).decode()
for path in (fw / "ObstacleMonitor").rglob("*.[ch]"):
    text = path.read_text()
    for token in ("HAL_", "stm32f4xx", "malloc(", "calloc(", "realloc(", "FreeRTOS"):
        assert token not in text, (path, token)
    assert not re.search(r"core\s*\[[^]]+\]\s*\.", text), path
runpy.run_path(str(root / "tests/motion_monitor/check_isolation.py"))
print("PASS ObstacleMonitor: absent from all23 profiles; cproject/ioc byte-identical to checkpoint; public sm_* only")
