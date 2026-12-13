"""Offline decoding of saved reads only; this script cannot connect to hardware."""
from pathlib import Path
import json,struct,sys
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'));import b2_hardware as hw
def summarize(path):
 layout=json.loads((O/'layout.json').read_text())
 def words(name,addr,n):return hw.decode((path/(name+'.txt')).read_text(),addr,n)
 def typed(name,symbol):
  desc=layout[symbol];data=struct.pack('<'+'I'*(desc['size']//4),*words(name,desc['address'],desc['size']//4))
  return {k:int.from_bytes(data[f['offset']:f['offset']+f['size']],'little') for k,f in desc['fields'].items()}
 a,b=[typed(n,'g_icr_stm32') for n in ['icr_before','icr_after']];u=typed('uart_handle','huart2')
 sr=[words(n,0x40004400,1)[0] for n in ['sr_before','sr_after']];br,cr1,cr2,cr3=words('uart_control',0x40004408,4)
 enabled=bool(words('nvic_enable',0xE000E104,1)[0]&64);pending=bool(words('nvic_pending',0xE000E204,1)[0]&64)
 flags=struct.pack('<2I',*words('rx_flags',0x20000190,2));rx_error=flags[3]
 delta={k:b[k]-a[k] for k in ['tick','loops','rx_bytes','uart_errors','runtime.accepted','runtime.rejected']}
 armed=bool(cr1&0x2000 and cr1&4 and cr1&32 and cr3&1 and enabled and u['RxState']==0x22 and u['RxXferCount']==1 and not rx_error)
 if delta['rx_bytes']>0:decision='RX progress observed; inspect source admission/session/freshness. No automatic recovery/START approval.'
 elif all(s&32 for s in sr):decision='RXNE observed at both ends without RX progress; inspect receive/interrupt servicing. Live reads are not atomic.'
 elif armed and not any(s&0x2F for s in sr):decision='Receive appears armed, no pending/error data sampled. Bridge silence/hold versus physical signal absence is NOT uniquely distinguished.'
 else:decision='Receive state inactive, error-bearing or mixed at sampled instants; review flags/rearm/IRQ before any firmware decision. No retry/reset.'
 result={'scope':'One read-only live bundle, non-atomic; no hardware acceptance inferred','manifest_sha256':layout['manifest_sha256'],'delta':delta,'SR_hex':[hex(s) for s in sr],'BRR_CR1_CR2_CR3_hex':[hex(x) for x in [br,cr1,cr2,cr3]],'HAL':u,'USART2_NVIC_enabled':enabled,'USART2_NVIC_pending':pending,'rx_error':rx_error,'tx_busy':flags[2],'head':int.from_bytes(flags[6:8],'little'),'tail':int.from_bytes(flags[4:6],'little'),'receive_armed_sample':armed,'icr_before':a,'icr_after':b,'decision':decision,'files':{p.name:{'bytes':p.stat().st_size,'sha256':hw.sha(p)} for p in path.iterdir() if p.is_file() and p.name!='summary.json'}}
 (path/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
 print('RX delta',delta['rx_bytes'],'UART error delta',delta['uart_errors'],'loops delta',delta['loops'])
 print('SR',result['SR_hex'],'CR1/CR3',hex(cr1),hex(cr3),'HAL RxState',hex(u['RxState']),'count',u['RxXferCount'],'NVIC enabled',enabled,'rx_error',rx_error)
 print('Latest packet type/source/bridge:',b['last_packet.type'],b['last_packet.source'],b['last_packet.bridge'],'runtime.bridge:',b['runtime.bridge'])
 print(decision)
 return result
if __name__=='__main__':summarize(Path(sys.argv[1]))
