import pathlib,re,struct,json,sys
root=pathlib.Path('/home/kietnt/Projects/graduation-thesis-wheelchair/docs/testing/evidence/M9_THREE_BOARD_HARDWARE/session_20261210_01')
def decode(label):
 p=root/(label+'.txt');text=re.sub(r'\x1b\[[0-9;]*[A-Za-z]','',p.read_text());mem={}
 for line in text.splitlines():
  m=re.match(r'0x([0-9A-Fa-f]+)\s*:\s*((?:[0-9A-Fa-f]{8}\s*)+)$',line.strip())
  if m:
   addr=int(m[1],16)
   for i,x in enumerate(m[2].split()):
    for j,b in enumerate(struct.pack('<I',int(x,16))):mem[addr+i*4+j]=b
 def data(a,n):return bytes(mem[a+i] for i in range(n))
 def words(a,n):return struct.unpack('<'+'I'*n,data(a,n*4))
 out={'source':label+'.txt','observation':'live SWD read; not an atomic frozen snapshot'}
 if 0x200001cf in mem:
  a=data(0x20000190,64);u=lambda o:struct.unpack_from('<I',a,o)[0]
  out['app']={'tick_ms':u(12),'state':a[17],'reason':a[18],'faults':u(20),'epoch':hex(struct.unpack_from('<Q',a,24)[0]),'armed':u(36),'motor_enabled':u(40),'left':struct.unpack_from('<i',a,44)[0],'right':struct.unpack_from('<i',a,48)[0],'inhibited':u(56),'decision_motion_permit':u(60)}
 if 0x20001e27 in mem:
  out['uart']=dict(zip(['rx_bytes','rx_packets','rx_rejected','rx_overflow','rx_arm_errors','hal_errors','last_hal_error','tx_queued','tx_start','tx_tc','tx_fail','tx_busy','stale_callbacks','recoveries','recovery_failures','tx_event_overflow','faults_latched','rx_high_water'],words(0x20001de0,18)))
 if 0x20001e97 in mem:out['recovery_causes']=list(words(0x20001e40+52,9))
 if 0x20001ebf in mem:
  a=data(0x20001ea4,28);out['ACK']=dict(zip(['polls','presses','releases','delivered','rejected_context','state'],struct.unpack_from('<6I',a)))
  out['ACK'].update(initialized=bool(a[24]),held=bool(a[25]))
 if 0x20000d07 in mem:
  a=data(0x20000c68,160); out['runtime']={n:struct.unpack_from('<I',a,o)[0] for n,o in [('time_faults',60),('missed_deadlines',68),('max_safety_ms',56)]}
 if 0x40021013 in mem:out['PE4_high']=bool(words(0x40021010,1)[0]&16)
 (root/(label+'.decoded.json')).write_text(json.dumps(out,indent=2)+'\n');return out
if __name__=='__main__':
 for label in sys.argv[1:]:print(json.dumps(decode(label),indent=2))
