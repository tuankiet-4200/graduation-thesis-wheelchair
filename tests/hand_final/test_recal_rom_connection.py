"""Automatic reset/baud connection only; no actual USB, serial or flash."""
from pathlib import Path
from types import SimpleNamespace
import contextlib
import io
import json
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_hand_recalibration as x


class Tests(unittest.TestCase):
    def test_connection_order_failure_closure_and_no_flash(self):
        real_modules=x.d.modules()
        for case in ('pass','sync_fail','wrong_mac','baud_fail','post_baud_mac'):
            with self.subTest(case=case),tempfile.TemporaryDirectory() as directory:
                events=[];folder=Path(directory);(folder/'hand').mkdir()
                class Port:
                    def __init__(self,**kw):
                        self.baudrate=kw['baudrate'];self.closed=False;self.port=kw['port'];events.append(('construct',kw))
                    def open(self):events.append(('open',self.baudrate))
                    def get_settings(self):return dict(baudrate=self.baudrate)
                    def close(self):self.closed=True;events.append(('close',))
                    def read(self,*args,**kw):return b'boot:0x3 waiting for download\n'
                    def write(self,raw):return len(raw)
                class Reset:
                    def __init__(self,port):self.port=port;self.reset_delay=.05
                    def reset(self):events.append(('classic_reset',self.port.baudrate))
                class ROM:
                    sync_stub_detected=False
                    def __init__(self,port,baud):self._port=port;self.mac_calls=0;self._port.name='/dev/MOCK_ONLY'
                    def connect(self,mode,attempts):
                        events.append(('sync',mode,attempts,self._port.baudrate))
                        strategies=self._construct_reset_strategy_sequence(mode);assert len(strategies)==1
                        strategies[0]();self._port.read(100);self._port.write(b'ROM_SYNC_ONLY')
                        if case=='sync_fail':raise RuntimeError('Mock invalid packet0x20')
                    def read_mac(self):
                        self.mac_calls+=1;events.append(('MAC',self._port.baudrate))
                        return bytes.fromhex('000000000001' if case=='wrong_mac' or (case=='post_baud_mac' and self.mac_calls==2) else x.d.MAC['hand'].replace(':',''))
                    def change_baud(self,baud):
                        events.append(('change_baud',self._port.baudrate,baud))
                        if case=='baud_fail':raise RuntimeError('Mock baud-change failure')
                        self._port.baudrate=baud
                hw=x.Hardware(x.d.PORT['hand']);hw.session=folder
                with patch('serial.Serial',Port),patch('esptool.reset.ClassicReset',Reset),\
                     patch.object(x.d,'modules',return_value=(*real_modules[:3],ROM)),\
                     patch.object(hw,'settings',side_effect=lambda chip:chip._port.get_settings()),contextlib.redirect_stdout(io.StringIO()):
                    if case=='pass':chip=hw.connect();self.assertFalse(chip._port.closed)
                    else:
                        with self.assertRaises(RuntimeError):hw.connect()
                receipt=json.loads((folder/'hand/rom_connect_1.json').read_text())
                self.assertEqual(sum(e[0]=='sync' for e in events),1)
                self.assertEqual(sum(e[0]=='classic_reset' for e in events),1)
                self.assertEqual(events[1],('open',115200));self.assertFalse(receipt['flash_IO'])
                if case=='pass':
                    self.assertEqual(receipt['status'],'ROM115200_TO19200_IDENTITY_PASS')
                    self.assertEqual([e for e in events if e[0] in ('MAC','change_baud')],
                        [('MAC',115200),('change_baud',115200,19200),('MAC',19200)])
                else:self.assertEqual(events[-1],('close',));self.assertIn('error',receipt)
                if case in ('sync_fail','wrong_mac'):self.assertFalse(any(e[0]=='change_baud' for e in events))
                self.assertTrue((folder/'hand/rom_sync_1.jsonl').exists())
    def test_actual_installed_ESP32_ROM_baud_command(self):
        x.original.sdk();_,_,_,rom=x.d.modules()
        device=object.__new__(rom);events=[]
        device.get_rom_cal_crystal_freq=lambda:39500000
        device.command=lambda opcode,data:events.append(('command',opcode,struct.unpack('<II',data)))
        device._set_port_baudrate=lambda baud:events.append(('host_baud',baud))
        device.flush_input=lambda:events.append(('flush_after_change',))
        with patch('time.sleep'),contextlib.redirect_stdout(io.StringIO()):device.change_baud(19200)
        self.assertEqual(events,[('command',device.ESP_CHANGE_BAUDRATE,(18960,0)),('host_baud',19200),('flush_after_change',)])
    def test_plan_file_only_and_existing_session_rejected_before_backend(self):
        with patch('serial.Serial',side_effect=AssertionError('No hardware')),patch.object(x.Hardware,'connect',side_effect=AssertionError('No device')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(x.main(['plan']),0)
            with self.assertRaisesRegex(RuntimeError,'Fresh continuation'):x.main(['deploy','--session',str(x.original.ROOT)])
    def test_original_sector_entrypoint_real_backend_handoff_and_receipt(self):
        with tempfile.TemporaryDirectory(dir=x.PREP,prefix='mock_only_') as directory:
            p=Path(directory)/'session';saved=x.original.Hardware;calls=[]
            def entry(args):
                calls.append(args);self.assertIs(x.original.Hardware,x.Hardware)
                p.mkdir();x.d.save(p/'pins.json',dict(mock_only=True));return 1
            with patch.object(x.original,'main',side_effect=entry),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(x.main(['deploy','--session',str(p)]),1)
            self.assertIs(x.original.Hardware,saved);self.assertEqual(calls,[['deploy','--session',str(p.resolve())]])
            receipt=x.d.load(p/'pins.json');self.assertTrue(receipt['mock_only'])
            self.assertEqual(receipt['connection_method'],'CLASSIC_ROM115200_TO19200')


if __name__=='__main__':unittest.main(verbosity=2)
