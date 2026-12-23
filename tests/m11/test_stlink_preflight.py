"""Retained exit0/DEV_USB_COMM_ERR listing; no hardware/probe access."""
from pathlib import Path
import contextlib,hashlib,io,json,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'))
import continue_stm32_final as stm
import deploy_m11_candidate as m
import test_deployment as deployment
old=deployment.old
FIX=Path(__file__).parent/'fixtures/stlink_list_usb_comm_err.txt'

class Tests(unittest.TestCase):
    def test_exact_retained_raw_is_USB_error_not_a_serial(self):
        raw=FIX.read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),'d0734c7bc1bcc177c8d99564b379fcb9e2eab836b2c1586ebf2cd0b31a11b203')
        self.assertIn(b'ST-LINK SN  : -',raw)
        with self.assertRaisesRegex(RuntimeError,'DEV_USB_COMM_ERR.*no target access'):stm.listed_expected_probe(raw.decode())
    def test_canonical_ANSI_CRLF_and_exact_reversible_serial_remain_supported(self):
        raw=b'7\xc3\xbfq\x06NW46C\xc3\xa7\x14C'
        for text in ('ST-LINK SN : '+stm.d.SN,'Serial number : '+stm.d.SN.lower()+'\r\n','\x1b[90m\tSTLink SN\t: '+stm.d.SN+'\x1b[0m\r\n','ST-LINK SN : '+raw.decode('utf-8')):
            with self.subTest(text=repr(text)):self.assertEqual(stm.listed_expected_probe(text),[stm.d.SN])
        self.assertEqual(stm.d.normalize_stlink_serial(raw+b'\n'),stm.d.SN)
    def test_error_never_ignored_even_with_valid_SN(self):
        for detail in ('ST-LINK error (DEV_USB_COMM_ERR)','ST-LINK error (OTHER_ERROR)','ST-LINK error'):
            with self.subTest(detail=detail),self.assertRaisesRegex(RuntimeError,'communication failed'):
                stm.listed_expected_probe(detail+'\nST-LINK SN : '+stm.d.SN)
    def test_unavailable_wrong_duplicate_and_malformed_reject(self):
        texts=['ST-LINK SN : -','ST-LINK SN :\r\nST-LINK FW : V2','No ST-LINK detected','ST-LINK SN : '+'0'*24,'ST-LINK SN : '+stm.d.SN+'\nST-LINK SN : '+stm.d.SN,'ST-LINK SN : MALFORMED','ST-LINK SN : \ufffd']
        for text in texts:
            with self.subTest(text=repr(text)),self.assertRaises(RuntimeError):stm.listed_expected_probe(text)
    def test_actual_failure_in_exact_launcher_precedes_all_board_commands(self):
        with tempfile.TemporaryDirectory(dir=R/'.m11-deps') as t:
            p=Path(t)/'session'
            class HW(old.Hardware):
                def preflight(self,role):
                    result=super().preflight(role)
                    if role=='stm32':stm.listed_expected_probe(FIX.read_text())
                    return result
                def connect(self,*args):raise AssertionError('ROM forbidden before probe PASS')
                def cli(self,*args):raise AssertionError('Target access forbidden before probe PASS')
            hw=HW(p)
            with patch.object(sys,'argv',['tool','deploy','--session',str(p)]),patch.object(m,'Hardware',return_value=hw),patch('builtins.input',return_value='DEPLOY M11'),patch('serial.Serial',side_effect=AssertionError('Physical serial forbidden')),contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError,'DEV_USB_COMM_ERR'):m.main()
            self.assertTrue((p/'ABORT.json').is_file());self.assertFalse((p/'deployment.once').exists())
            self.assertFalse((p/'bridge/write.once').exists());self.assertFalse((p/'stm32/write.once').exists())
            events=[json.loads(line) for q in p.glob('mock_*.jsonl') for line in q.read_text().splitlines()]
            self.assertEqual([e['role'] for e in events],['bridge','stm32'])
    def test_replacement_pin_is_exact_not_a_general_bypass(self):
        m.inputs()
        with patch.object(m,'PREFLIGHT_REVIEWED_SHA','0'*64),self.assertRaisesRegex(RuntimeError,'Deployment dependency changed'):m.inputs()
        with patch.object(m,'PREFLIGHT_ORIGINAL_SHA','0'*64),self.assertRaisesRegex(RuntimeError,'Original preflight dependency pin changed'):m.inputs()

    def test_wrong_STM32_UID_still_blocks_programming(self):
        p,_=deployment.Tests.run_case(self,'wrong_uid')
        events=deployment.Tests.trace(self,p)
        commands=[e['args'] for e in events if e['op']=='CubeProgrammer']
        self.assertEqual(commands,[['-r32','0x1FFF7A10','12']])
        self.assertTrue((p/'ABORT.json').exists())
