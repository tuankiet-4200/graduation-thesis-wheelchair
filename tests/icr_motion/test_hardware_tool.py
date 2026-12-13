"""Software-only parser/stop-condition tests: never invokes a device tool."""
from pathlib import Path
import importlib.util
p=Path(__file__).resolve().parents[2]/'tools/b2_hardware.py';s=importlib.util.spec_from_file_location('b2_hw',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
assert m.decode('0x20000100 : 00000001 FFFFFFFF\n',0x20000100,2)==[1,0xffffffff]
for bad in ['0x20000104 : 00000001\n','error/no dump']:
 try:m.decode(bad,0x20000100,1)
 except ValueError:pass
 else:raise AssertionError('Malformed dump accepted')
a={'version':0xB2000002,'profile':1,'ccr1':0,'ccr2':0,'stby':0,'output_inhibited':1,'authorized':0,'pi_enabled_mask':0,'drive_permit':0,'faults':0,'icr_fault':0}
assert m.safe_snapshot(a,'vmoff') is None
assert m.safe_snapshot({**a,'version':0xB2000003},'vmoff',0xB2000003) is None
old={**a,'version':0xB2000001}
assert m.safe_snapshot(old,'vmoff') and m.safe_snapshot(old,'vmoff',0xB2000001) is None
for k,value in [('stby',1),('ccr1',161),('output_inhibited',0),('pi_enabled_mask',3),('version',0)]:
 b={**a,k:value};assert m.safe_snapshot(b,'vmoff')
print('PASS B2 hardware helper:decode bounds/profile/output stop conditions; no subprocess/device calls')
