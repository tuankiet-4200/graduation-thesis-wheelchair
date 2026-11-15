"""Guard the real Cube main startup boundary; C tests exercise reset/binding.

This checks source ordering, not ARM execution time or a WCET guarantee.
"""
from pathlib import Path
import re
import unittest


class StartupOrder(unittest.TestCase):
    def test_trace_reset_precedes_runtime_anchor_and_late_binding(self):
        root = Path(__file__).resolve().parents[2]
        main = (root / "firmware/stm32_controller/Core/Src/main.c").read_text()
        startup = main.split("/* USER CODE BEGIN 2 */", 1)[1].split(
            "/* USER CODE END 2 */", 1
        )[0]
        startup = re.sub(r"/\*.*?\*/|//[^\n]*", "", startup, flags=re.S)
        expected = (
            r"RBT_CALL\s*\(\s*rbt_reset\s*\(\s*\)\s*\)\s*;",
            r"stm32_runtime_init\s*\(\s*\)\s*;",
            r"stm32_uart2_init\s*\(\s*&huart2\s*\)\s*;",
            r"runtime_work\s*=\s*stm32_runtime_work_hooks\s*\(\s*\)\s*;",
            r"stm32_uart2_set_work_hooks\s*\(\s*runtime_work\s*\)\s*;",
        )
        positions = []
        for pattern in expected:
            matches = list(re.finditer(pattern, startup))
            self.assertEqual(len(matches), 1, pattern)
            positions.append(matches[0].start())
        self.assertEqual(positions, sorted(positions))


if __name__ == "__main__":
    unittest.main()
