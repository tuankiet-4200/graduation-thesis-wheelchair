"""Synthetic observer validation; real hardware main is always replaced."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import compare_capture as c


class CompareTest(unittest.TestCase):
    def sample(self,flags=1):
        s={k:0 for k in ('starts','authorized','drive_permit','stby','ccr1','ccr2','pi_enabled_mask','icr_fault','faults','first_valid')}
        s.update(tick=100,ack=7)
        d={n:0 for _,n in c.LAYOUT['fields']};d.update(version=c.LAYOUT['version'],tick=100,ack=7,selected=1,flags=flags)
        words=list(d.values());lines=[]
        for i in range(0,len(words),4):
            lines.append(f"0x{c.LAYOUT['address']+i*4:08X} : "+' '.join(f'{v:08X}' for v in words[i:i+4]))
        return s,'\n'.join(lines)

    def run_fake(self,flags):
        with tempfile.TemporaryDirectory() as folder:
            s,text=self.sample(flags);calls=[]
            def fake_main(on_snapshot):
                def fake_read(args):
                    calls.append(args);return text
                self.assertIs(on_snapshot({'snapshot':s,'host_utc':'2026-12-15T00:00:00+00:00','host_elapsed_s':.1},Path(folder),fake_read),False)
            with patch.object(c.hw,'main',fake_main):
                records=c.observe(Path(folder))
            self.assertEqual(records[0]['diagnostics']['ack'],7)
            self.assertEqual(calls,[['-r32',hex(c.LAYOUT['address']),116]])
            self.assertEqual(len((Path(folder)/'hand_diagnostics.jsonl').read_text().splitlines()),1)

    def test_single_snapshot_stops_without_motion(self):
        self.run_fake(1)

    def test_held_button_aborts_instead_of_running_sequence(self):
        with self.assertRaisesRegex(RuntimeError,'released valid Neutral'):
            self.run_fake(5)

    def test_counter_comparison_and_reset_rejection(self):
        s,unused=self.sample();s.update(comm_soft=3,comm_resyncs=3,icr_stops=0,uart_errors=0,parse_errors=0,overflows=0,rx_bytes=50)
        d=dict(accepted=10,rejected=0,comm_cause=1,comm_at=50,service_gap_max=17,stop_source=2,stop_at=40,
            packet_bridge_lo=2,packet_bridge_hi=0,packet_hand_lo=3,packet_hand_hi=0)
        a=dict(snapshot=s,diagnostics=d,host_utc='2026-12-15T00:00:00+00:00')
        b=dict(snapshot={**s,'tick':60100,'comm_soft':5,'rx_bytes':250},diagnostics={**d,'accepted':110},host_utc='2026-12-15T00:01:00+00:00')
        r=c.interval(a,b);self.assertEqual(r['soft_events_per_STM_minute'],2);self.assertTrue(r['source_progressed'])
        b['diagnostics']['packet_hand_lo']=4
        with self.assertRaisesRegex(RuntimeError,'Peer boot'):c.interval(a,b)


if __name__=='__main__':unittest.main()
