"""Focused tooling tests with synthetic evidence/serial in temporary dirs only."""
from pathlib import Path
import contextlib,io,json,subprocess,sys,tempfile,unittest
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'tools'))
import b2_policy_retest as p
import hand_readback_resume as h
M=R/'docs/testing/evidence/B_LITE/HAND_MOUNT_V2/software_20261213_01/final_manifest.json'
MAC=p.MACS['hand'];PORT=p.PORTS['hand']

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.v=p.load(M);cls.parts,cls.args=h.parts(cls.v)
 def source(self,root):
  root.mkdir();records=[]
  def add(tail,code=0,extra=''):
   log=root/f'hand_{len(records)}.txt';log.write_text('HOST FIXTURE, NOT HARDWARE\nMAC: '+MAC+'\n'+extra)
   records.append({'argv':['fixture','--chip','esp32','--port',PORT,'--baud','38400',*map(str,tail)],'exit_code':code,'log':log.name,'sha256':h.sha(log)})
  add(['read_mac']);tail=['write_flash',*self.args['write_flash_args']]
  for part in self.parts:tail += [hex(part['address']),str(part['path'])]
  extra=''.join(f'Wrote {len(x["data"])} bytes (1 compressed) at 0x{x["address"]:08x}\nHash of data verified.\n' for x in self.parts)
  add(tail,extra=extra)
  for address,length in [(0x1000,len(self.parts[0]['data'])),(0x10000,65536),(0x20000,65536)]:
   part=next(x for x in self.parts if x['address']<=address< x['address']+len(x['data']));offset=address-part['address'];f=root/f'chunk_{address:x}.bin';f.write_bytes(part['data'][offset:offset+length]);add(['read_flash',hex(address),length,str(f)])
  # Deliberately invalid failed payload exists: it must never be trimmed/reused.
  failed=root/'failed_30000.bin';app=next(x for x in self.parts if x['address']==0x10000);failed.write_bytes(app['data'][0x20000:0x30000]+b'X'*32)
  add(['read_flash','0x30000',65536,str(failed)],2,'Read more than expected')
  (root/'hand_flash.json').write_text(json.dumps(records));(root/'result.json').write_text(json.dumps({'mode':'flash-hand-only','VM':'OFF','manifest_sha256':h.sha(M),'status':'FAIL: readback, prior write PASS'}))
  return root
 def fake(self,calls,fail=None,wrong_mac=False):
  def run(cmd,**kwargs):
   self.assertNotIn('write_flash',cmd);self.assertNotIn('erase_flash',cmd);self.assertNotIn('erase_region',cmd);self.assertNotIn(p.PORTS['bridge'],cmd)
   calls.append((cmd,kwargs));text='HOST SERIAL FIXTURE\nMAC: '+('00:00:00:00:00:00' if wrong_mac else MAC)+'\n'
   if 'read_flash' in cmd:
    at=cmd.index('read_flash');address=int(cmd[at+1],0);length=int(cmd[at+2]);self.assertLessEqual(length,32768)
    part=next(x for x in self.parts if x['address']<=address and address+length<=x['address']+len(x['data']));offset=address-part['address'];data=part['data'][offset:offset+length]
    if fail:
     result=fail(address,data,Path(cmd[at+3]),cmd)
     if result is not None:return result
    Path(cmd[at+3]).write_bytes(data)
   return subprocess.CompletedProcess(cmd,0,text.encode())
  return run
 def resume(self,source,session,runner):
  with patch.object(h.subprocess,'run',side_effect=runner),contextlib.redirect_stdout(io.StringIO()):return h.resume(self.v,M,source,session,PORT,MAC,38400,300,32768)
 def test_existing_successes_validated_and_failed_oversize_excluded(self):
  with tempfile.TemporaryDirectory() as tmp,patch.object(h.subprocess,'run',side_effect=AssertionError('Offline only')):
   source=self.source(Path(tmp)/'source');proof,chunks,excluded=h.inspect_source(self.v,M,source,MAC)
   self.assertIn('WRITE PASS',proof['status']);self.assertEqual([(c['address'],c['bytes']) for c,_ in chunks],[(0x1000,25984),(0x10000,65536),(0x20000,65536)]);self.assertEqual(excluded[0]['address'],0x30000)
 def test_resume_only_missing_32K_regions_all_full_SHA_and_original_unchanged(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=self.source(root/'source');before={f.name:h.sha(f) for f in source.iterdir()};calls=[];out=self.resume(source,root/'new',self.fake(calls))
   self.assertEqual(before,{f.name:h.sha(f) for f in source.iterdir()})
   self.assertTrue('read_mac' in calls[0][0]);reads=[c for c,_ in calls if 'read_flash' in c];self.assertEqual(int(reads[0][reads[0].index('read_flash')+1],0),0x8000)
   app=[c for c in reads if int(c[c.index('read_flash')+1],0)>=0x10000];self.assertEqual(int(app[0][app[0].index('read_flash')+1],0),0x30000)
   self.assertEqual(len(app),20)
   for part in self.parts:self.assertEqual(h.sha(out/f'hand_{hex(part["address"])}_readback.bin'),part['artifact']['sha256'])
   result=json.loads((out/'result.json').read_text());self.assertEqual(result['readback_status'],'FULL READBACK PASS');self.assertFalse(result['write_performed']);self.assertFalse(result['erase_performed']);self.assertEqual(result['completed_esp'],['hand'])
   for c,kw in calls:self.assertEqual(c[c.index('--baud')+1],'38400');self.assertEqual(kw['timeout'],300)
 def test_failed_read_preserves_chunks_then_single_new_source_resumes(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=self.source(root/'source');calls=[]
   def fail(address,data,dest,cmd):
    if address==0x38000:dest.write_bytes(data+b'X'*32);return subprocess.CompletedProcess(cmd,2,('MAC: '+MAC+'\nRead more than expected').encode())
   with self.assertRaisesRegex(RuntimeError,r'failed \(2\)'):self.resume(source,root/'new',self.fake(calls,fail))
   first=next((root/'new').glob('readback_hand_*'));s=json.loads((first/'readback_state.json').read_text());self.assertIn(0x30000,[c['address'] for c in s['chunks']]);self.assertNotIn(0x38000,[c['address'] for c in s['chunks']])
   result=json.loads((first/'result.json').read_text());self.assertEqual(result['write_status'],'PASS (verified prior write)');self.assertEqual(result['readback_status'],'INCOMPLETE')
   calls=[];out=self.resume(first,root/'again',self.fake(calls));reads=[c for c,_ in calls if 'read_flash' in c];self.assertEqual(int(reads[0][reads[0].index('read_flash')+1],0),0x38000);self.assertEqual(json.loads((out/'result.json').read_text())['readback_status'],'FULL READBACK PASS')
 def test_bad_cached_bytes_or_lengths_fail_before_any_serial(self):
  for kind in ['corrupt','oversize','short']:
   with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);source=self.source(root/'source');f=source/'chunk_20000.bin';data=f.read_bytes();f.write_bytes((b'X'+data[1:]) if kind=='corrupt' else data+b'X' if kind=='oversize' else data[:-1]);calls=[]
    with self.assertRaisesRegex(RuntimeError,'Chunk'):self.resume(source,root/'new',self.fake(calls))
    self.assertFalse(calls)
 def test_wrong_manifest_or_prior_MAC_rejected_before_serial(self):
  for key in ['manifest','MAC']:
   with self.subTest(key=key),tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp);source=self.source(root/'source')
    if key=='manifest':j=json.loads((source/'result.json').read_text());j['manifest_sha256']='wrong';(source/'result.json').write_text(json.dumps(j))
    else:
     f=source/'hand_0.txt';f.write_text('MAC: 00:00:00:00:00:00');records=json.loads((source/'hand_flash.json').read_text());records[0]['sha256']=h.sha(f);(source/'hand_flash.json').write_text(json.dumps(records))
    calls=[]
    with self.assertRaises(RuntimeError):self.resume(source,root/'new',self.fake(calls))
    self.assertFalse(calls)
 def test_live_MAC_mismatch_stops_before_read(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=self.source(root/'source');calls=[]
   with self.assertRaisesRegex(RuntimeError,'MAC mismatch'):self.resume(source,root/'new',self.fake(calls,wrong_mac=True))
   self.assertEqual(len(calls),1)
 def test_oversized_successful_new_read_is_not_trimmed_or_cached(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=self.source(root/'source');calls=[]
   def fail(address,data,dest,cmd):
    if address==0x30000:dest.write_bytes(data+b'X'*32);return subprocess.CompletedProcess(cmd,0,('MAC: '+MAC).encode())
   with self.assertRaisesRegex(RuntimeError,'length mismatch'):self.resume(source,root/'new',self.fake(calls,fail))
   out=next((root/'new').glob('readback_hand_*'));s=json.loads((out/'readback_state.json').read_text());self.assertNotIn(0x30000,[x['address'] for x in s['chunks']]);self.assertEqual((out/'hand_0x10000_chunk_00020000.bin').stat().st_size,32800)
 def test_timeout_partial_log_preserved_no_retry(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=self.source(root/'source');calls=[]
   def timeout(cmd,**kwargs):calls.append(cmd);raise subprocess.TimeoutExpired(cmd,300,output=b'partial HOST FIXTURE')
   with self.assertRaisesRegex(RuntimeError,'124'):self.resume(source,root/'new',timeout)
   out=next((root/'new').glob('readback_hand_*'));self.assertEqual((out/'hand_read_000.txt').read_bytes(),b'partial HOST FIXTURE');self.assertEqual(len(calls),1)
 def test_prior_write_log_and_artifact_arguments_are_mandatory(self):
  for kind in ['exit','hash_message','offset']:
   with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
    source=self.source(Path(tmp)/'source');records=json.loads((source/'hand_flash.json').read_text())
    if kind=='exit':records[1]['exit_code']=2
    elif kind=='offset':i=records[1]['argv'].index('0x10000');records[1]['argv'][i]='0x20000'
    else:f=source/'hand_1.txt';f.write_text(f.read_text().replace('Hash of data verified.','NOT VERIFIED'));records[1]['sha256']=h.sha(f)
    (source/'hand_flash.json').write_text(json.dumps(records))
    with self.assertRaises(AssertionError):h.inspect_source(self.v,M,source,MAC)
 def test_cli_resume_exact_defaults_routes_to_read_only_function(self):
  with patch.object(sys,'argv',['helper','--resume-hand-readback','--manifest',str(M),'--readback-from','SOURCE','--session','DEST']),patch.object(p,'load',return_value=self.v),patch.object(p,'retained_peers'),patch.object(h,'resume') as resume,patch.object(p,'flash_esp',side_effect=AssertionError('No flashing')),patch.object(p.hw,'main',side_effect=AssertionError('No STM32')):
   p.main();a=resume.call_args.args;self.assertEqual(a[6:],(38400,120,32768));self.assertEqual(a[2],Path('SOURCE'))
 def test_exact_operator_command_parameters_never_dispatch_writer(self):
  args=['helper','--resume-hand-readback','--manifest',str(M),'--readback-from','SOURCE','--esp-baud','38400','--esp-timeout','300','--esp-read-chunk','32768','--session','DEST']
  with patch.object(sys,'argv',args),patch.object(p,'load',return_value=self.v),patch.object(p,'retained_peers'),patch.object(h,'resume') as resume,patch.object(p,'flash_esp',side_effect=AssertionError('No write')),patch.object(p.hw,'main',side_effect=AssertionError('No peer')):
   p.main();a=resume.call_args.args;self.assertEqual(a[4:],(PORT,MAC,38400,300,32768))
 def test_corrupt_resume_inventory_rejected_before_serial(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);source=self.source(root/'source')
   def fail(address,data,dest,cmd):
    if address==0x38000:return subprocess.CompletedProcess(cmd,2,('MAC: '+MAC).encode())
   with self.assertRaises(RuntimeError):self.resume(source,root/'new',self.fake([],fail))
   first=next((root/'new').glob('readback_hand_*'));file=first/'hand_0x10000_chunk_00020000.bin';file.write_bytes(b'X'+file.read_bytes()[1:]);calls=[]
   with self.assertRaisesRegex(RuntimeError,'evidence changed'):self.resume(first,root/'again',self.fake(calls))
   self.assertFalse(calls)
 def test_output_inside_original_rejected_without_creating_directory(self):
  with tempfile.TemporaryDirectory() as tmp:
   source=self.source(Path(tmp)/'source');nested=source/'DO_NOT_CREATE'
   with self.assertRaisesRegex(AssertionError,'separate'),patch.object(h.subprocess,'run',side_effect=AssertionError('No device')):h.resume(self.v,M,source,nested,PORT,MAC)
   self.assertFalse(nested.exists())
 def test_cli_missing_source_oversize_or_flash_mode_rejected_before_device(self):
  for args in [['--resume-hand-readback'],['--resume-hand-readback','--manifest',str(M)],['--resume-hand-readback','--manifest',str(M),'--readback-from','X','--esp-read-chunk','65536'],['--resume-hand-readback','--flash-hand-only'],['--verify-local','--readback-from','X']]:
   with self.subTest(args=args),patch.object(sys,'argv',['helper',*args]),patch.object(p,'load',side_effect=AssertionError('No load')),patch.object(h.subprocess,'run',side_effect=AssertionError('No device')),contextlib.redirect_stderr(io.StringIO()):
    with self.assertRaises(SystemExit):p.main()

if __name__=='__main__':unittest.main()
