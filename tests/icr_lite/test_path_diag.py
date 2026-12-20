"""Newly compiled instrumented native fixture; fake peripherals/network only."""
import ctypes
import json
from pathlib import Path
import re
import unittest
from test_voice_session import VoiceSessionTests
from voice_control.pc_protocol import decode_response,ProtocolError

R=Path(__file__).resolve().parents[2]
header=(R/'firmware/common/icr/voice_path_diag.h').read_text()
def layout(name):
    part=next(s for s in re.findall(r'typedef struct \{(.*?)\} (\w+);',header,re.S) if s[1]==name)[0]
    names=[n.strip() for line in re.findall(r'uint32_t ([^;]+);',part) for n in line.split(',')]
    return type(name,(ctypes.Structure,),{'_fields_':[(n,ctypes.c_uint32) for n in names]})
STM=layout('vpd_stm32_t');BR=layout('vpd_bridge_t')
class DiagnosticsTests(VoiceSessionTests):
    # Select only new methods below, not inherited suite again.
    def test_diag_idle_has_real_TX_completions_and_zero_START(self):
        n,c=self.network(profile=0);n.advance(.2)
        d=STM.in_dll(n.lib,'g_vpd_stm32')
        self.assertEqual(d.magic,0x56504431);self.assertEqual(d.words*4,ctypes.sizeof(STM))
        self.assertGreater(d.status_started,3);self.assertGreater(d.status_done,3)
        self.assertLessEqual(d.status_started-d.status_done,1)
        self.assertLessEqual(d.tx_duration_max,5);self.assertEqual(d.hal_error,0)
        self.assertEqual(d.starts,0);self.assertFalse(n.lib.vs_output())
    def test_diag_held_TX_does_not_fabricate_completion(self):
        n,c=self.network(profile=0);n.advance(.04)
        d=STM.in_dll(n.lib,'g_vpd_stm32');before=d.status_done
        n.lib.vs_hold_tx(1);n.advance(.25)
        self.assertEqual(d.status_done,before);self.assertGreater(d.busy_age,148)
        self.assertLessEqual(d.main_gap_max,1);self.assertEqual(d.starts,0)
        n.lib.vs_hold_tx(0);n.advance(.06)
        self.assertGreater(d.tx_duration_max,200);self.assertGreater(d.status_done,before)
    def test_diag_active_eligibility_and_reset_preserve_original_control_schema(self):
        n,c=self.network();self.start(n,c);self.drive(n,c,.2)
        d=BR.in_dll(n.lib,'g_vpd_bridge');self.assertGreater(d.eligible,0);self.assertGreater(d.feedback_selected,0)
        r=c.stop();self.assertEqual(r['authority'],'STOPPED');self.assertEqual(d.cause,2)
        self.assertGreater(d.reset_count,0);self.assertEqual(n.lib.vs_starts(),1)
        self.assertNotIn('diagnostic',r);self.assertNotIn('kind_OBS',r)
    def test_diag_wrap_and_observer_not_control_feedback(self):
        n,c=self.network(profile=0,tick=0xfffffff0);n.advance(.2)
        d=STM.in_dll(n.lib,'g_vpd_stm32');self.assertLess(d.status_begin_gap_max,80)
        with self.assertRaises(ProtocolError):
            decode_response(json.dumps({'kind':'OBSERVATION_ONLY','q':1,'beacon':42}).encode(),'B_LITE_DEVICE')

if __name__=='__main__':
    names=[n for n in DiagnosticsTests.__dict__ if n.startswith('test_diag_')]
    result=unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(DiagnosticsTests(n) for n in names))
    raise SystemExit(not result.wasSuccessful())
