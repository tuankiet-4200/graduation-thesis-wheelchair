"""Offline source/config preparation and SDK interface checks, no firmware build."""
import hashlib
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('m10_prepare',ROOT/'tools/prepare_m10_obstacle.py')
prepare=importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)
SOURCE=prepare.ROOT

class Preparation(unittest.TestCase):
    def test_isolated_vmoff_configuration(self):
        original=(SOURCE/'firmware/stm32_controller/.cproject').read_bytes()
        with tempfile.TemporaryDirectory(prefix='m10_obstacle_prepare_') as t:
            path=Path(t)/'candidate'
            result=prepare.prepare(path,policy='DEMO_DEGRADED',front=100,rear=100,margin=50,stale=500,io_2v8=True)
            self.assertEqual(result['B2_ALLOW_VM'],0)
            self.assertEqual(result['definitions']['B2_HAND_DEMO_MS'],30000)
            self.assertTrue(all(hashlib.sha256((path/n).read_bytes()).hexdigest()==h for n,h in result['files'].items()))
            x=ET.parse(path/'firmware/stm32_controller/.cproject')
            names=[n.get('name') for n in x.findall('.//configuration') if n.get('name')]
            self.assertEqual(names,['M10_Obstacle_VMOff'])
            sources={n.get('name') for n in x.findall('.//sourceEntries/entry')}
            self.assertTrue(set(prepare.EXTRA)<=sources)
            values=[n.get('value') for n in x.findall('.//listOptionValue')]
            for entry in ['B2_ALLOW_VM=0','STM32_OBSTACLE=1','OBSTACLE_POLICY=1','ICR_HAND_INTERACTIVE_V2=1']:
                self.assertIn(entry,values)
            with self.assertRaises(ValueError):
                prepare.prepare(path,policy='DEMO_DEGRADED',front=100,rear=100,margin=50,stale=500,io_2v8=True)
        self.assertEqual(original,(SOURCE/'firmware/stm32_controller/.cproject').read_bytes())

    def test_invalid_policy_and_values_before_creation(self):
        with tempfile.TemporaryDirectory() as t:
            for policy,front,stale in [('AUTO',100,500),('DEMO_DEGRADED',0,500),('FAIL_CLOSED',100,2**31)]:
                path=Path(t)/'rejected'
                with self.assertRaises(ValueError):prepare.prepare(path,policy=policy,front=front,rear=100,margin=50,stale=stale,io_2v8=True)
                self.assertFalse(path.exists())

    def test_hal_memory_it_no_busy_wait(self):
        upstream=(SOURCE/'firmware/stm32_controller/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c.c').read_text()
        for name in ['HAL_I2C_Mem_Read_IT','HAL_I2C_Mem_Write_IT']:
            block=upstream.split('HAL_StatusTypeDef '+name+'(',1)[1].split('\n}\n',1)[0]
            self.assertNotIn('while (',block)
            self.assertIn('return HAL_BUSY;',block)

    def test_sdk_syntax_only(self):
        fw=SOURCE/'firmware/stm32_controller'
        inc=[fw/'M6Bench/Vendor/Inc',fw/'Core/Inc',fw/'Drivers/STM32F4xx_HAL_Driver/Inc',fw/'Drivers/CMSIS/Device/ST/STM32F4xx/Include',fw/'Drivers/CMSIS/Include']
        inc+=sorted(p for p in fw.glob('*/Inc') if p not in inc)
        inc += [SOURCE/'firmware/common'/n for n in ['icr','input','protocol']]
        defs=['STM32F407xx','USE_HAL_DRIVER','HAL_TIM_MODULE_ENABLED','STM32_ICR_RUNTIME=1','STM32_ICR_MOTION=1','STM32_OBSTACLE=1',
              'ICR_LITE=1','ICR_HAND_INTERACTIVE_V2=1','OBSTACLE_POLICY=1','OBSTACLE_FRONT_BLOCK_MM=100',
              'OBSTACLE_REAR_BLOCK_MM=100','OBSTACLE_CLEAR_MARGIN_MM=50','OBSTACLE_STALE_MS=500','OBSTACLE_IO_2V8=1']
        files=['Core/Src/main.c','ICR/Src/icr_stm32.c','ICRMotion/Src/icr_motion_hw.c',
               'ObstacleIntegration/Src/obstacle_hw.c','ObstacleIntegration/Src/obstacle_owner.c',
               'ObstacleAcquisition/Src/obstacle_acquisition.c','ObstacleMonitor/Src/obstacle_monitor.c',
               'Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c.c','Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_i2c_ex.c']
        args=['gcc','-fsyntax-only','-std=c11','-Wall','-Wextra','-Werror','-Wno-int-to-pointer-cast','-Wno-pointer-to-int-cast']
        result=subprocess.run(args+['-D'+d for d in defs]+['-I'+str(p) for p in inc]+[str(fw/p) for p in files],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__':unittest.main(verbosity=2)
