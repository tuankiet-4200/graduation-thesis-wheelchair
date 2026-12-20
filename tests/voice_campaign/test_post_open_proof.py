"""Fresh post-open actual companion proof conditions; no device calls."""
import contextlib
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

R=Path(__file__).resolve().parents[2];sys.path[:0]=[str(R/'tools'),str(R/'tools/voice')]
import run_voice_active_first_stop as active


class Tests(unittest.TestCase):
    def proof(self,tick=1000,**changes):
        b=active.ram.deploy.dep.load(active.ram.BUILD/'powered/verification.json')
        s={n:0 for _,n in b['snapshot']['fields']}
        s.update(profile=2,initialized=1,output_inhibited=1,icr_state=1,tick=tick,session_lo=23,ack=1)
        d={n:0 for _,n in b['hand_diagnostics']['fields']}
        d.update(version=b['hand_diagnostics']['version'],ack=1,selected=1,released=1,flags=1,accepted_live=1,accepted_rx_at=990,accepted_beacon=960,packet_session_lo=23,packet_bridge_lo=33,seq=10,accepted=50)
        d.update(changes)
        h=active.Hardware(Path('/tmp/UNUSED'));h.build=b;h.boot_identity=33
        h.sample=lambda name:dict(snapshot=s,diagnostic={'mode':1})
        text=''
        words=[d[n] for _,n in b['hand_diagnostics']['fields']]
        for i in range(0,len(words),4):text+='0x%08X : '%(b['hand_diagnostics']['address']+i*4)+' '.join('%08X'%x for x in words[i:i+4])+'\n'
        with patch.object(active.ram.deploy.dep.Hardware,'cli',return_value=text),patch.object(active.base,'save'):
            return h.released_proof('test')[2]
    def test_current_released_proof(self):self.assertTrue(self.proof())
    def test_missing_stale_wrongepoch_peer_and_held_rejected(self):
        for changes in [dict(accepted_live=0),dict(accepted_rx_at=700),dict(accepted_beacon=700),dict(packet_session_lo=22),dict(packet_bridge_lo=34),dict(flags=5),dict(released=0),dict(ack=2),dict(source_age=41),dict(command=1)]:
            with self.subTest(changes=changes):self.assertFalse(self.proof(**changes))
    def test_wrap_correct_fresh_age(self):self.assertTrue(self.proof(tick=5,accepted_rx_at=0xfffffff0,accepted_beacon=0xfffffff0))


if __name__=='__main__':unittest.main(verbosity=2)
