"""Device/audio-free tests of the operator gate only, not firmware acceptance."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools'))
import rf4_hand_rehearsal as r

RAW=ROOT/'docs/testing/evidence/B_LITE/hardware/hand_interactive_v2/two_stage_20261215_01/readiness_once/capture_06y6734t'

class Sim:
    def __init__(self):
        self.s=json.loads((RAW/'snapshots.jsonl').read_text().splitlines()[0])['snapshot']
        self.d=json.loads((RAW/'hand_diagnostics.jsonl').read_text().splitlines()[0])['diagnostics']
        self.j=r.Judge();self.now=100.;self.s['stationary_ms']=500;self.records=[]
    def step(self,commands=()):
        commands=tuple(r.control_command(self.j.status,c,self.now+.01) if isinstance(c,str) else c for c in commands)
        self.now+=.35;self.s['tick']+=350;self.s['ack']+=1
        self.s['rx_bytes']+=512;self.d['accepted']+=15
        self.d.update(tick=self.s['tick'],ack=self.s['ack'],accepted_beacon=self.s['tick']-40,accepted_rx_at=self.s['tick']-5,received_at=self.s['tick']-5)
        done=self.j.step(self.s,self.d,self.now,commands)
        self.records.append((copy.deepcopy(self.s),copy.deepcopy(self.d),self.now,commands))
        return done
    def admit(self):
        for _ in range(31):self.step()
        assert self.j.phase=='VM_READY'
    def idle(self):
        self.admit();self.step(('VM_ON',))
        for _ in range(31):self.step()
        assert self.j.phase=='IDLE_ACK'
        self.step(('IDLE_OK',))
    def press(self):
        self.d.update(control=1,neutral=1,flags=7)
        self.step()
    def move(self,cmd):
        self.s.update(authorized=1,command=cmd,drive_permit=1,stby=1,ccr1=80,ccr2=80,pi_enabled_mask=3,output_inhibited=0,monitor_state=2,motion_state=cmd+1,icr_state=2,stationary_ms=0,start_ms=self.s['tick']+350)
        self.s['starts']+=1;self.s['icr_starts']+=1;self.s['generation']+=1
        signs={1:(1,1),2:(-1,-1),3:(1,-1),4:(-1,1)}[cmd]
        self.s['target_right_millirpm']=18000*signs[0];self.s['target_left_millirpm']=18000*signs[1]
        self.d.update(neutral=0,command=cmd,flags=7)
        self.step();self.step();self.step();self.step()
    def stopped(self):
        self.s.update(authorized=0,command=0,drive_permit=0,stby=0,ccr1=0,ccr2=0,pi_enabled_mask=0,output_inhibited=1,monitor_state=0,motion_state=1,icr_state=1,stationary_ms=220,stop_ms=self.s['tick']+350)
        self.s['icr_stops']+=1
    def neutral(self):
        self.stopped();self.d.update(command=0,neutral=1);self.step()
    def release(self):
        self.stopped();self.s['session_lo']+=1;self.s['comm_resyncs']+=1
        self.d.update(control=0,neutral=0,released=1,flags=1,command=0,stop_source=1,stop_at=self.s['tick']+350,packet_session_lo=self.s['session_lo'])
        self.step()

    def retire(self,soft=False):
        self.s['session_lo']+=1;self.s['icr_stops']+=1;self.s['comm_resyncs']+=1
        if soft:self.s['comm_soft']+=1
        self.d.update(packet_session_lo=self.s['session_lo'],stop_source=2,stop_at=self.s['tick']+300)
        self.step()

class GateTests(unittest.TestCase):
    def test_live_ten_seconds_and_complete_sequence(self):
        q=Sim();q.idle();q.press()
        for cmd in (1,2,3):q.move(cmd);q.neutral()
        q.move(4);self.assertEqual(q.j.phase,'REL1')
        q.release();self.assertEqual(q.j.phase,'ARM2')
        q.press();q.move(1);q.release()
        self.assertEqual(q.j.phase,'CUT');self.assertTrue(q.step(('CUT',)))
        self.assertEqual([x['command'] for x in q.j.moves],[1,2,3,4,1])
        self.assertEqual(q.j.releases,2);self.assertEqual(len(q.j.paused_generations),3)

    def test_no_elapsed_only_admission(self):
        q=Sim()
        for _ in range(29):q.step()
        self.assertEqual(q.j.phase,'ADMIT')
        with self.assertRaises(r.CommandRejected):q.step(('VM_ON',))

    def test_bad_admission_samples_abort_not_reset(self):
        for field,value in [('comm_hold',1),('faults',1),('stby',1),('authorized',1),('first_valid',1)]:
            with self.subTest(field=field):
                q=Sim();q.step();q.s[field]=value
                with self.assertRaises(r.Abort):q.step()

    def test_live_progress_pairing_and_identity_required(self):
        changes=[lambda q:q.d.update(accepted=q.d['accepted']-15),
                 lambda q:q.d.update(accepted_beacon=q.d['accepted_beacon']+350),
                 lambda q:q.d.update(packet_hand_lo=77),
                 lambda q:q.s.update(initialized=0),
                 lambda q:q.d.update(accepted_live=0)]
        for change in changes:
            q=Sim();q.step();change(q)
            # Proof is assigned by Sim.step; directly feed for this case.
            if change is changes[1]:
                q.now+=.35;q.s['tick']+=350;q.s['ack']+=1;q.d['ack']=q.s['ack'];q.d['tick']=q.s['tick'];q.d['accepted']+=15;q.s['rx_bytes']+=512
                # Restore same proof as previous pair.
                q.d['accepted_beacon']=q.j.prev[1]['accepted_beacon']
                with self.assertRaises(r.Abort):q.j.step(q.s,q.d,q.now)
            else:
                with self.assertRaises(r.Abort):q.step()

    def test_capture_gap_and_clock_gap_abort(self):
        for which in ('host','MCU'):
            q=Sim();q.step()
            if which=='host':q.now+=2
            else:q.s['tick']+=2000
            with self.assertRaises(r.Abort):q.step()

    def test_bridge_stop_without_soft_increment_pauses_idle(self):
        q=Sim();q.step();q.d['stop_at']+=1;q.step()
        self.assertEqual(q.j.phase,'PAUSED');self.assertEqual(len(q.j.incidents),1)

    def test_wrong_direction_and_restart_abort(self):
        q=Sim();q.idle();q.press()
        with self.assertRaises(r.Abort):q.move(2)
        q=Sim();q.idle();q.press();q.move(1);q.neutral()
        q.s['starts']+=1;q.s['command']=1
        with self.assertRaises(r.Abort):q.step()

    def test_release_does_not_excuse_bridge_loss_or_output(self):
        for kind in ('Bridge','soft','output','extra session'):
            q=Sim();q.idle();q.press()
            for cmd in (1,2,3):q.move(cmd);q.neutral()
            q.move(4)
            if kind=='Bridge':q.d['stop_at']+=1
            elif kind=='soft':q.s['comm_soft']+=1
            elif kind=='output':
                q.release();q.s['stby']=1
            else:q.s['session_lo']+=2
            with self.assertRaises(r.Abort):q.step()

    def test_real_failed_baseline_not_hidden(self):
        ss=[json.loads(x)['snapshot'] for x in (RAW/'snapshots.jsonl').read_text().splitlines()]
        dd=[json.loads(x)['diagnostics'] for x in (RAW/'hand_diagnostics.jsonl').read_text().splitlines()]
        j=r.Judge()
        with self.assertRaisesRegex(r.Abort,'Idle source/proof invalid'):
            for n,(s,d) in enumerate(zip(ss,dd)):j.step(s,d,n*.36)
        self.assertEqual(n,130)

    def test_audio_queue_bounded_and_failure_detected_without_audio(self):
        with patch.object(r.shutil,'which',return_value='/mock/spd-say'),patch.object(r.subprocess,'Popen') as popen:
            process=popen.return_value;process.poll.return_value=None
            speech=r.Speech()
            for _ in range(100):speech.say('Latest cue')
            speech.poll();self.assertEqual(popen.call_count,1)
            speech.say('Neutral');speech.say('Release')
            self.assertEqual(speech.pending,'Release');speech.poll()
            self.assertEqual(popen.call_count,1)
            process.poll.return_value=1;process.returncode=1
            with self.assertRaises(r.Abort):speech.poll()

    def test_retirement_before_vm_on_requires_explicit_renewal(self):
        q=Sim();q.admit();old_epoch=q.j.admission_epoch;q.retire()
        self.assertEqual(q.j.phase,'PAUSED');self.assertGreater(q.j.admission_epoch,old_epoch)
        for _ in range(31):q.step()
        self.assertEqual(q.j.phase,'PAUSED');self.assertEqual(q.j.renewals,0)
        q.step(('REQUALIFY_OFF',));self.assertEqual(q.j.phase,'ADMIT')
        for _ in range(28):q.step()
        self.assertEqual(q.j.phase,'ADMIT')
        for _ in range(3):q.step()
        self.assertEqual(q.j.phase,'VM_READY');self.assertEqual(q.j.renewals,1)
        self.assertEqual(q.j.anchor[0]['comm_resyncs']+1,q.s['comm_resyncs'])

    def test_vm_ack_racing_retirement_is_observation_not_permission(self):
        q=Sim();q.admit();pending=r.control_command(q.j.status,'VM_ON',q.now+.01)
        q.s['session_lo']+=1;q.s['icr_stops']+=1;q.s['comm_resyncs']+=1
        q.d.update(packet_session_lo=q.s['session_lo'],stop_at=q.s['tick']+100,stop_source=2)
        q.step((pending,))
        self.assertEqual(q.j.phase,'PAUSED');self.assertEqual(q.j.vm,'ON')
        self.assertEqual(len(q.j.rejections),1);self.assertFalse(q.j.strict)
        q.step(('REQUALIFY_ON',))
        for _ in range(28):q.step()
        self.assertEqual(q.j.phase,'IDLE')
        for _ in range(3):q.step()
        self.assertEqual(q.j.phase,'IDLE_ACK')
        self.assertFalse(q.j.strict)
        q.step(('IDLE_OK',));self.assertTrue(q.j.strict)

    def test_powered_idle_retirement_and_full_renewed_sequence(self):
        q=Sim();q.admit();q.step(('VM_ON',))
        for _ in range(5):q.step()
        q.retire(soft=True);self.assertEqual(q.j.phase,'PAUSED')
        q.step(('REQUALIFY_ON',))
        for _ in range(31):q.step()
        q.step(('IDLE_OK',));q.press()
        for cmd in (1,2,3):q.move(cmd);q.neutral()
        q.move(4);q.release();q.press();q.move(1);q.release();q.step(('CUT',))
        self.assertEqual(q.j.phase,'DONE');self.assertEqual(len(q.j.incidents),1)
        self.assertEqual(q.j.releases,2)

    def test_renewal_count_and_fixed_budget(self):
        q=Sim();q.admit()
        for _ in range(2):
            q.retire();q.step(('REQUALIFY_OFF',))
            for _ in range(31):q.step()
        with self.assertRaisesRegex(r.Abort,'Two renewed'):q.retire()
        q=Sim();q.admit();q.retire();q.step(('REQUALIFY_ON',))
        while q.now-q.j.start<89:q.step()
        with self.assertRaisesRegex(r.Abort,'90s'):
            for _ in range(5):q.step()

    def test_stale_control_after_pause_abort_and_old_epoch(self):
        q=Sim();q.admit();old=r.control_command(q.j.status,'VM_ON',q.now+.01)
        q.retire()
        with self.assertRaises(r.CommandRejected):r.control_command(q.j.status,'VM_ON',q.now+.01)
        with self.assertRaises(r.Abort):r.control_command(q.j.status,'REQUALIFY_OFF',q.now+.01,True)
        with self.assertRaises(r.Abort):r.control_command({**q.j.status,'abort_latched':True},'REQUALIFY_OFF',q.now+.01)
        aborted={**q.j.status,'phase':'ABORT'}
        with self.assertRaises(r.Abort):r.control_command(aborted,'REQUALIFY_OFF',q.now+.01)
        q.step((old,));self.assertEqual(q.j.phase,'PAUSED');self.assertEqual(q.j.renewals,0)
        q.step(('REQUALIFY_OFF',))
        for _ in range(31):q.step()
        q.step((old,));self.assertEqual(q.j.phase,'VM_READY');self.assertEqual(len(q.j.rejections),2)

    def test_stale_command_without_retirement_rejected_by_A(self):
        q=Sim();q.admit();old=r.control_command(q.j.status,'VM_ON',q.now+.01)
        for _ in range(4):q.step()
        q.step((old,));self.assertEqual(q.j.phase,'VM_READY');self.assertEqual(len(q.j.rejections),1)

    def test_retirement_at_or_after_press_cue_aborts(self):
        q=Sim();q.admit();q.step(('VM_ON',))
        for _ in range(31):q.step()
        pending=r.control_command(q.j.status,'IDLE_OK',q.now+.01)
        q.s['session_lo']+=1;q.s['icr_stops']+=1;q.s['comm_resyncs']+=1
        q.d.update(packet_session_lo=q.s['session_lo'],stop_at=q.s['tick']+100)
        q.step((pending,));self.assertEqual(q.j.phase,'PAUSED');self.assertFalse(q.j.strict)
        for moment in ('cue','held','active','neutral'):
            q=Sim();q.idle()
            if moment!='cue':q.press()
            if moment in ('active','neutral'):q.move(1)
            if moment=='neutral':q.neutral()
            with self.assertRaises(r.Abort):q.retire()

    def test_unsafe_or_stale_evidence_always_aborts_even_paused(self):
        for field,value in [('authorized',1),('intent',1),('generation',1),('starts',1),('ccr1',1),('output_inhibited',0),('faults',1),('stationary_ms',0)]:
            q=Sim();q.admit();q.retire();q.s[field]=value
            with self.assertRaises(r.Abort):q.step()
        q=Sim();q.admit();q.retire();q.now+=1.1
        with self.assertRaises(r.Abort):q.step()
        q=Sim();q.admit();q.retire();q.d['accepted_live']=0
        with self.assertRaises(r.Abort):q.step()
        with self.assertRaises(r.Abort):r.control_command(q.j.status,'REQUALIFY_OFF',q.now+2)

    def test_previous_rehearsal_is_preserved_and_now_classified_idle_pause(self):
        root=RAW.parents[1]/'limited_powered_once_20261215_01'
        cap=root/'capture/capture_tl44e_53'
        before=(root/'rehearsal_result.json').read_bytes()
        j=r.Judge()
        ss=[json.loads(x)['snapshot'] for x in (cap/'snapshots.jsonl').read_text().splitlines()]
        dd=[json.loads(x)['diagnostics'] for x in (cap/'hand_diagnostics.jsonl').read_text().splitlines()]
        jj=[json.loads(x) for x in (root/'judgments.jsonl').read_text().splitlines()]
        for s,d,v in zip(ss,dd,jj):j.step(s,d,v['mono'])
        self.assertEqual(j.phase,'PAUSED');self.assertEqual(len(j.incidents),1)
        self.assertEqual(j.renewals,0);self.assertEqual(before,(root/'rehearsal_result.json').read_bytes())
        self.assertIn('ABORT/INCOMPLETE',json.loads(before)['status'])

    def test_cancel_obsolete_permission_speech_before_pause_cue(self):
        with patch.object(r.shutil,'which',return_value='/mock/spd-say'),patch.object(r.subprocess,'Popen') as popen:
            speech=r.Speech();speech.say('VM permission');speech.poll();old=speech.p
            old.poll.return_value=None
            speech.replace('Paused. Do not press.');old.terminate.assert_called_once()
            cancel=speech.cancel;self.assertEqual(popen.call_args.args[0],['spd-say','-C'])
            old.poll.return_value=-15;old.returncode=-15
            cancel.poll.return_value=0;cancel.returncode=0
            speech.poll()
            self.assertEqual(popen.call_args.args[0][-1],'Paused. Do not press.')
            self.assertIsNone(speech.pending)

    def test_published_pause_and_abort_latch_precede_audio_without_devices(self):
        q=Sim();q.admit();q.retire()
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'fake_capture';out.mkdir()
            r.save(root/'operator_setup.json',{'prepared':True,'audio_heard':True,'manifest_sha256':r.M_SHA,'created_mono':1})
            r.save(root/'hand_ack.json',{'host_mono':2,'outcome':10,'selected':1,'state':0})
            clock={'now':100,'d':None}
            def fake_capture(on_snapshot):
                self.assertIn('--capture',sys.argv);self.assertNotIn('--flash',sys.argv)
                for s,d,now,commands in q.records:
                    clock.update(now=now,d=d)
                    on_snapshot({'snapshot':s,'host_utc':'synthetic','host_elapsed_s':now-100,'sample_delay_bound_s':.1},out,lambda _: 'synthetic raw')
                status=json.loads((root/'live_status.json').read_text())
                self.assertEqual(status['phase'],'PAUSED')
                self.assertGreater(status['admission_epoch'],1)
                raise RuntimeError('Injected capture termination')
            def alarm_check():
                self.assertTrue((root/'abort.json').exists())
                status=json.loads((root/'live_status.json').read_text())
                self.assertEqual(status['phase'],'ABORT');self.assertTrue(status['abort_latched'])
                with self.assertRaises(r.Abort):r.control_command(status,'VM_ON',clock['now'])
            with patch.object(r,'SESSION',root),patch.object(r,'Speech') as speech,patch.object(r.capture.hw,'main',side_effect=fake_capture),patch.object(r.capture,'unpack',side_effect=lambda *_:clock['d']),patch.object(r.time,'monotonic',side_effect=lambda:clock['now']),patch('builtins.print'):
                speech.return_value.alarm.side_effect=alarm_check
                with self.assertRaises(SystemExit):r.acquire()
            result=json.loads((root/'rehearsal_result.json').read_text())
            self.assertIn('ABORT/INCOMPLETE',result['status'])
            self.assertEqual(result['previous_rehearsal'],'FAIL/INTERRUPTED, unchanged')

    def test_stationary_wheel_observation_required_before_press(self):
        q=Sim();q.admit();q.step(('VM_ON',))
        for _ in range(31):q.step()
        c=r.control_command(q.j.status,'IDLE_OK',q.now+.01);c['stationary_observed']=False
        with self.assertRaisesRegex(r.Abort,'Stationary wheels'):q.step((c,))

    def test_capture_command_metadata_and_full_sequence_without_devices(self):
        q=Sim();q.admit();q.step(('VM_ON',));q.retire();q.step(('REQUALIFY_ON',))
        for _ in range(31):q.step()
        q.step(('IDLE_OK',));q.press()
        for cmd in (1,2,3):q.move(cmd);q.neutral()
        q.move(4);q.release();q.press();q.move(1);q.release();q.step(('CUT',))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'fake_capture';out.mkdir()
            r.save(root/'operator_setup.json',{'prepared':True,'audio_heard':True,'manifest_sha256':r.M_SHA,'created_mono':1})
            r.save(root/'hand_ack.json',{'host_mono':2,'outcome':10,'selected':1,'state':0})
            clock={'now':100,'d':None}
            def fake_capture(on_snapshot):
                for s,d,now,commands in q.records:
                    clock.update(now=now,d=d)
                    if commands:
                        with (root/'operator_commands.jsonl').open('a') as f:
                            for c in commands:f.write(json.dumps(c)+'\n')
                    done=on_snapshot({'snapshot':s,'host_utc':'synthetic','host_elapsed_s':now-100,'sample_delay_bound_s':.1},out,lambda _: 'synthetic raw')
                    if done is False:break
                self.assertEqual(json.loads((root/'live_status.json').read_text())['phase'],'DONE')
            with patch.object(r,'SESSION',root),patch.object(r,'Speech') as speech,patch.object(r.capture.hw,'main',side_effect=fake_capture),patch.object(r.capture,'unpack',side_effect=lambda *_:clock['d']),patch.object(r.time,'monotonic',side_effect=lambda:clock['now']),patch('builtins.print'):
                r.acquire();speech.return_value.alarm.assert_not_called()
            result=json.loads((root/'rehearsal_result.json').read_text())
            sequence=json.loads((root/'sequence.json').read_text())
            self.assertIsNone(result['error']);self.assertEqual(result['phase'],'DONE')
            self.assertEqual(sequence['renewals'],1);self.assertEqual(sequence['command_rejections'],[])
            judgments=[json.loads(x) for x in (root/'judgments.jsonl').read_text().splitlines()]
            self.assertTrue(all('admission_epoch' in c for j in judgments for c in j['commands']))

    def test_offline_review_replays_raw_logs_without_devices(self):
        q=Sim();q.idle();q.press()
        for cmd in (1,2,3):q.move(cmd);q.neutral()
        q.move(4);q.release();q.press();q.move(1);q.release();q.step(('CUT',))
        fm=json.loads(r.MANIFEST.read_text());layout=fm['profiles']['powered']['snapshot'];dl=fm['profiles']['powered']['hand_diagnostics']
        image=next(a for a in fm['profiles']['powered']['artifacts'] if a['path'].endswith('.bin'))
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);out=root/'capture';out.mkdir();commands=[]
            ss=[];dd=[];jj=[]
            for s,d,now,actions in q.records:
                ss.append({'snapshot':s,'sample_delay_bound_s':.1})
                dd.append({'diagnostics':d,'read_elapsed_s':.04});jj.append({'ack':s['ack'],'mono':now,'commands':actions})
                for values,address,fields in ((s,layout['addresses']['g_b2_snapshot'],layout['fields']),(d,dl['address'],dl['fields'])):
                    raw=[values[name]&0xffffffff for _,name in fields]
                    log=out/f'cli_{len(commands):04d}.txt'
                    log.write_text('\n'.join(f'0x{address+i*4:08X} : '+' '.join(f'{v:08X}' for v in raw[i:i+4]) for i in range(0,len(raw),4)))
                    commands.append({'argv':['cli','mode=HOTPLUG','-r32',hex(address),str(len(raw)*4)],'log':log.name,'sha256':r.capture.hw.sha(log),'exit_code':0})
            def lines(p,rows):p.write_text(''.join(json.dumps(x)+'\n' for x in rows))
            lines(out/'snapshots.jsonl',ss);lines(out/'hand_diagnostics.jsonl',dd);lines(root/'judgments.jsonl',jj)
            lines(root/'operator_commands.jsonl',[c for v in jj for c in v['commands']])
            (out/'stm32_readback.bin').write_bytes((ROOT/image['path']).read_bytes())
            r.save(out/'manifest.json',{'status':'CAPTURE COMPLETE','started_manifest_sha256':r.M_SHA,'firmware_identity':{'bytes':image['bytes'],'sha256':image['sha256']},'commands':commands,'files':{}})
            r.save(root/'rehearsal_result.json',{'error':None,'phase':'DONE','VM_cut_operator_reported':True,'files':{},'capture':str(out)})
            with patch.object(r,'SESSION',root),patch('builtins.print'):
                r.review()
            reviewed=json.loads((root/'offline_review.json').read_text())
            self.assertEqual(reviewed['software_scoped_checks'],'PASS')
            self.assertIn('NOT CLOSED',reviewed['overall_acceptance'])
            self.assertEqual(reviewed['baseline120'],'FAIL, unchanged')

if __name__=='__main__':unittest.main()
