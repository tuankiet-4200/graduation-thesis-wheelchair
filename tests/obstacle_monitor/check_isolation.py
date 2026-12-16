"""Read-only source/profile boundary. Does not build/load STM32 artifacts."""
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

root = Path(__file__).resolve().parents[2]
fw = root / "firmware/stm32_controller"
checkpoint = "58669631916e8823651fe96f563121804d02f39d"
for name in (".cproject", "STM32_GPIO_Register.ioc"):
    path = fw / name
    baseline = subprocess.check_output(["git", "show", f"{checkpoint}:{path.relative_to(root)}"], cwd=root)
    assert path.read_bytes() == baseline, path
configs = ET.parse(fw / ".cproject").findall("./storageModule/cconfiguration")
assert configs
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
# M10 now integrates the actual owner in an isolated candidate. The old M8
#23-profile/mock-only whole-project assertion predates verified RF4/Voice.
# Keep exact reviewed profile identity and unchanged reusable core dependencies.
for module in ("SensorMeasurement", "MotionMonitor"):
    for path in (fw / module).rglob("*.[ch]"):
        baseline = subprocess.check_output(["git", "show", f"{checkpoint}:{path.relative_to(root)}"], cwd=root)
        assert path.read_bytes() == baseline, path
print(f"PASS ObstacleMonitor: pure core; absent from {len(configs)} retained profiles; cproject/ioc and SensorMeasurement/MotionMonitor unchanged from reviewed M10 base")
