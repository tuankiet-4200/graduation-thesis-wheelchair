"""Host-only console-reader fixtures: PTY/mock I/O, never USB/serial hardware."""
from pathlib import Path
import contextlib,copy,fcntl,io,json,os,pty,sys,tempfile,termios,threading,time,unittest
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import capture_b_lite_hand as h

def line(raw=1,db=1,why=5,q=1,intent=0,cal=1,state='NEUTRAL',need=0):
 return (f'\x1b[0;32mI (81234) gesture: CONTROL_INPUT pitch_rel=0.4 roll_rel=-0.7 state={state} reason=OK cal={cal} need_neutral={need} map=VERIFIED refP=0.0 refR=0.0 collecting=0 '
         f'btn[ok/raw/db/why/q/intent/age]=1/{raw}/{db}/{why}/{q}/{intent}/1\x1b[0m\r\n').encode()

class Tests(unittest.TestCase):
 def test_profile_config_historical_port_and_mac_without_device(self):
  with patch.object(h.os,'open',side_effect=AssertionError('No device open')):
   p=h.profile()
  self.assertEqual(p['baud'],115200);self.assertEqual(p['console_uart'],0);self.assertEqual(p['historical_mac'],h.MAC);self.assertEqual(p['port'],h.PORT)
 def test_parse_existing_format_and_unavailable_wire_bits(self):
  r=h.parse(line().decode());self.assertEqual(r['state'],'NEUTRAL');self.assertEqual(r['pitch_rel'],.4);self.assertEqual(r['roll_rel'],-.7)
  self.assertEqual((r['raw'],r['db'],r['why'],r['q']),(1,1,5,1));self.assertEqual(r['why_name'],'WAIT_PRESS');self.assertEqual(r['esp_log_ms'],81234)
  self.assertIsNone(r['VALID_wire_bit']);self.assertIsNone(r['ENABLE_wire_bit']);self.assertEqual(r['NOT_RELEASED_from_diag'],0)
 def test_not_released_semantics(self):
  for raw,db,want in [(0,2,1),(1,0,1),(1,1,0)]:self.assertEqual(h.parse(line(raw=raw,db=db).decode())['NOT_RELEASED_from_diag'],want)
 def test_unavailable_diagnostic_not_false_release(self):
  r=h.parse(line().decode().replace('=1/1/1/5/1/0/1','=0/1/1/5/1/0/1'));self.assertIsNone(r['NOT_RELEASED_from_diag'])
 def test_stable_gate_all_required_qualifiers(self):
  rows=[dict(h.parse(line().decode()),elapsed_s=t) for t in [8.5,9,9.5]];self.assertTrue(h.qualified(rows,10))
  for edit in [dict(cal=0),dict(need_neutral=1),dict(state='AMBIGUOUS'),dict(raw=0),dict(db=0),dict(q=0),dict(intent=1),dict(why=8),dict(diag_age_ms=41),dict(diag_ok=0)]:
   data=copy.deepcopy(rows);data[-1].update(edit);self.assertFalse(h.qualified(data,10),edit)
  self.assertFalse(h.qualified(rows,12));self.assertFalse(h.qualified(rows[:1],10))
 def test_mock_fixed_press_release_cues_only_when_safe(self):
  for calibrated in [True,False]:
   with self.subTest(calibrated=calibrated),tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
    clock=[100.0]
    def select_(read,w,e,timeout):clock[0]+=.5;return (read,[],[])
    def read_(fd,n):
     self.assertEqual(fd,444)
     at=clock[0]-100
     if not calibrated:return line(cal=0,state='INVALID',need=1,q=0,why=2,db=0)
     if 10<at<=11:return line(raw=0,db=2,why=6,q=0,intent=1)
     return line()
    attrs=[0,0,termios.CS8|termios.CREAD|termios.CLOCAL,0,termios.B115200,termios.B115200,[0]*32]
    with patch.object(h.os,'open',return_value=444) as opened,patch.object(h.os,'close') as closed,patch.object(h.os,'read',side_effect=read_),patch.object(h.os,'write',side_effect=AssertionError('No serial write')),patch.object(h.fcntl,'flock'),patch.object(h.fcntl,'ioctl') as ioctl,patch.object(h,'modem_state',return_value=None),patch.object(h.termios,'tcgetattr',return_value=attrs),patch.object(h.termios,'tcsetattr'),patch.object(h.select,'select',side_effect=select_),patch.object(h.time,'monotonic',side_effect=lambda:clock[0]):
     out=h.record('HOST FIXTURE',Path(tmp),20,True)
    self.assertEqual(out['button_cue_sent'],calibrated);self.assertEqual(out['serial_bytes_written'],0);self.assertFalse(out['error'])
    self.assertEqual([call.args[1] for call in ioctl.call_args_list],[termios.TIOCEXCL]);closed.assert_called_once_with(444)
    flags=opened.call_args.args[1];self.assertEqual(flags&os.O_ACCMODE,os.O_RDONLY)
    events=out['events'];self.assertIn('WAIT:',events[0]['text'])
    if calibrated:
     self.assertTrue(any(e['text'].startswith('PRESS DEAD-MAN NOW') and e['elapsed_s']==10 for e in events))
     self.assertTrue(any(e['text'].startswith('RELEASE DEAD-MAN NOW') and e['elapsed_s']==11 for e in events))
    else:self.assertTrue(any('NO PRESS' in e['text'] for e in events));self.assertFalse(any(e['text'].startswith('PRESS') for e in events))
 def pty_capture(self,data):
  master,slave=pty.openpty();name=os.ttyname(slave);os.close(slave);write=os.write;real_ioctl=fcntl.ioctl
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   def send():time.sleep(.02);write(master,data)
   thread=threading.Thread(target=send);thread.start()
   try:
    with patch.object(h.fcntl,'ioctl',wraps=real_ioctl) as calls,patch.object(h.os,'write',side_effect=AssertionError('Reader must never write')):
     result=h.record(name,Path(tmp),.12,False)
    thread.join();saved=(Path(tmp)/'raw.bin').read_bytes();summary=json.loads((Path(tmp)/'summary.json').read_text())
    self.assertFalse(any(c.args[1] in [termios.TIOCMBIS,termios.TIOCMBIC,termios.TIOCMSET] for c in calls.call_args_list))
    return result,saved,summary
   finally:os.close(master)
 def test_pty_raw_bytes_preserved_no_modem_writes(self):
  result,saved,summary=self.pty_capture(line());self.assertEqual(saved,line());self.assertEqual(len(result['rows']),1);self.assertFalse(summary['reset_requested']);self.assertEqual(summary['modem_control_writes'],0)
 def test_boot_banner_aborts_no_retry(self):
  result,saved,_=self.pty_capture(b'rst:0x1 (POWERON_RESET),boot:0x13\r\n');self.assertIn('Boot/reset banner',result['error']);self.assertIn(b'rst:0x1',saved);self.assertFalse(result['button_cue_sent'])
 def test_open_failure_preserves_summary(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(h.os,'open',side_effect=PermissionError('HOST FIXTURE')),contextlib.redirect_stdout(io.StringIO()):
   result=h.record('HOST FIXTURE',Path(tmp));self.assertIn('HOST FIXTURE',result['error']);self.assertTrue((Path(tmp)/'summary.json').exists())
 def test_existing_reader_only_metadata(self):
  with tempfile.NamedTemporaryFile() as f:self.assertEqual(h.existing_reader(f.name),os.getpid())
 def test_cli_local_verification_no_capture(self):
  with patch.object(sys,'argv',['capture_b_lite_hand','--verify-local']),patch.object(h,'record',side_effect=AssertionError('No device')),contextlib.redirect_stdout(io.StringIO()):h.main()
 def test_explicit_candidate_forwarded_without_capture(self):
  manifest=h.R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/candidate_manifest.json'
  with patch.object(sys,'argv',['reader','--verify-local','--manifest',str(manifest)]),patch.object(h,'profile',return_value={'port':h.PORT}) as profile,patch.object(h,'record',side_effect=AssertionError('No device')),contextlib.redirect_stdout(io.StringIO()):h.main()
  profile.assert_called_once_with(manifest)
 def test_new_candidate_effective_Hand_image_identity(self):
  manifest=h.R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/candidate_manifest.json'
  with patch.object(h.os,'open',side_effect=AssertionError('No port')):p=h.profile(manifest)
  self.assertEqual(p['manifest_sha256'],h.sha(manifest));self.assertNotEqual(p['image']['sha256'],h.profile()['image']['sha256']);self.assertEqual(p['baud'],115200)
 def test_duration_bound_before_device(self):
  with patch.object(sys,'argv',['capture_b_lite_hand','--seconds','21']),patch.object(h,'profile',side_effect=AssertionError('No preflight')),contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit):h.main()
 def test_parse_sensor_frame_raw_units_and_signs(self):
  raw='I (91234) mpu6050: addr=0x68 ax=-0.34g ay=0.02g az=-0.94g gx=12.0dps gy=-3.2dps gz=0.1dps samples=1234'
  r=h.parse_imu(raw);self.assertEqual(r['accel_g'],[-.34,.02,-.94]);self.assertEqual(r['gyro_dps'],[12,-3.2,.1]);self.assertEqual(r['esp_log_ms'],91234);self.assertEqual(r['sample_count'],1234)
  self.assertIsNone(h.parse_imu(line().decode()))
 def test_orientation_modes_are_exclusive_and_fixed_duration(self):
  for args in [['--orientation-check','--button-check'],['--orientation-check','--seconds','20']]:
   with self.subTest(args=args),patch.object(sys,'argv',['capture',*args]),patch.object(h,'profile',side_effect=AssertionError('No preflight')),contextlib.redirect_stderr(io.StringIO()):
    with self.assertRaises(SystemExit):h.main()
 def test_raw_liveness_rejects_backlog_frozen_or_missing_timestamp(self):
  rows=[dict(elapsed_s=t,esp_log_ms=int(t*1000)+80000,sample_count=int(t*50)) for t in [4.5,5,5.5]]
  self.assertTrue(h.raw_live(rows,6))
  for change in [{'esp_log_ms':80001},{'sample_count':0},{'esp_log_ms':90000}]:
   data=copy.deepcopy(rows);data[-1].update(change);self.assertFalse(h.raw_live(data,6))
  data=copy.deepcopy(rows);del data[0]['esp_log_ms'];self.assertFalse(h.raw_live(data,6));self.assertFalse(h.raw_live(rows,8))
 def orientation_mock(self,mode='normal'):
  with tempfile.TemporaryDirectory() as tmp,contextlib.redirect_stdout(io.StringIO()):
   clock=[100.0]
   def select_(read,w,e,timeout):
    clock[0]+=1.5 if mode=='delayed' and clock[0]==105.5 else .5
    return read,[],[]
   def read_(fd,n):
    t=clock[0]-100
    data=line(raw=0 if mode=='pressed' and t>=18 else 1,db=0,why=2,q=0,state='INVALID',need=1)
    if mode=='no_raw':return data
    count=1 if mode=='backward_counter' and t>=9 else 1000+int(t*50)
    return data+f'I ({80000+int(t*1000)}) mpu6050: addr=0x68 ax=0.00g ay=0.00g az=-1.00g gx=0.0dps gy=0.0dps gz=0.0dps samples={count}\r\n'.encode()
   attrs=[0,0,termios.CS8|termios.CREAD|termios.CLOCAL,0,termios.B115200,termios.B115200,[0]*32]
   with patch.object(h.os,'open',return_value=444) as opened,patch.object(h.os,'close'),patch.object(h.os,'read',side_effect=read_),patch.object(h.os,'write',side_effect=AssertionError('No serial write')),patch.object(h.fcntl,'flock'),patch.object(h.fcntl,'ioctl') as ioctl,patch.object(h,'modem_state',return_value=None),patch.object(h.termios,'tcgetattr',return_value=attrs),patch.object(h.termios,'tcsetattr'),patch.object(h.select,'select',side_effect=select_),patch.object(h.time,'monotonic',side_effect=lambda:clock[0]):
    result=h.record('HOST ORIENTATION FIXTURE',Path(tmp),44,False,True)
   self.assertEqual(opened.call_args.args[1]&os.O_ACCMODE,os.O_RDONLY)
   self.assertEqual([c.args[1] for c in ioctl.call_args_list],[termios.TIOCEXCL])
   self.assertTrue((Path(tmp)/'raw.bin').exists());self.assertTrue((Path(tmp)/'summary.json').exists())
   return result,json.loads((Path(tmp)/'orientation.json').read_text())
 def test_orientation_cues_all_poses_released_even_with_invalid_classifier(self):
  result,summary=self.orientation_mock()
  self.assertIsNone(result['error']);self.assertTrue(summary['coverage_complete']);self.assertFalse(summary['mapping_verified']);self.assertFalse(summary['rotation_selected'])
  self.assertEqual(len(result['events']),len(h.ORIENTATION_PLAN));self.assertFalse(result['button_cue_sent']);self.assertEqual(result['serial_bytes_written'],0)
  self.assertTrue(all(not e['text'].startswith('PRESS') for e in result['events']))
  self.assertEqual(summary['phases']['FORWARD']['accel_median_g'],[0,0,-1])
 def test_orientation_no_raw_stops_before_first_tilt(self):
  result,_=self.orientation_mock('no_raw');self.assertIn('not established',result['error']);self.assertEqual(len(result['events']),1)
 def test_orientation_button_press_aborts_and_keeps_partial_raw(self):
  result,summary=self.orientation_mock('pressed');self.assertIn('Button press/intent',result['error']);self.assertFalse(summary['coverage_complete']);self.assertGreater(len(result['imu_rows']),0)
 def test_orientation_bad_counter_or_delayed_cue_stops_no_rushed_actions(self):
  for mode,reason in [('backward_counter','counter duplicate/backward'),('delayed','cue missed/delayed')]:
   with self.subTest(mode=mode):result,_=self.orientation_mock(mode);self.assertIn(reason,result['error'])
 def test_orientation_summary_requires_held_samples_for_each_main_pose(self):
  self.assertFalse(h.orientation_summary([])['coverage_complete'])
  with self.assertRaises(ValueError):h.record('NEVER OPENED',Path('/tmp'),20,False,True)
if __name__=='__main__':unittest.main(verbosity=2)
