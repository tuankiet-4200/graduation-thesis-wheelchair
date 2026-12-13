"""Host-only extension of the preserved investigation's extracted HAL model.
Real HAL branches/callbacks/repair; modeled SR->DR side effects, not target timing.
"""
from pathlib import Path
import ast,hashlib,json,os,re,subprocess
R=Path(__file__).resolve().parents[6];S=Path(__file__).resolve().parent.parent
T=S/'srdr';T.mkdir(exist_ok=True)
O=T/('attempt_'+str(len(list(T.glob('attempt_*')))+1).zfill(2));O.mkdir()
prior=R/'docs/testing/evidence/B2_ICR/UART_STALL/investigation_20261212_01/reproduce.py'
tree=ast.parse(prior.read_text());prefix=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='prefix' for t in n.targets))
def function(text,name):
 start=re.search(r'^(?:static )?(?:void|HAL_StatusTypeDef) '+re.escape(name)+r'\([^;]*?\)\s*\{',text,re.M).start();brace=text.index('{',start);depth=1;end=brace+1
 while depth:
  if text[end]=='{':depth+=1
  if text[end]=='}':depth-=1
  end+=1
 return text[start:end]
halpath=R/'firmware/stm32_controller/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c';hal=halpath.read_text()
header=(halpath.parent.parent/'Inc/stm32f4xx_hal_uart.h').read_text()
prefix=prefix.replace('uint32_t ErrorCode,RxState,ReceptionType;struct {uint32_t Parity;} Init;','uint32_t ErrorCode,RxState,ReceptionType,RxEventType;struct {uint32_t Parity,WordLength;} Init;')
prefix=prefix.replace('typedef struct { unsigned unused; } icr_parser_t;','typedef struct { unsigned used;bool collecting; } icr_parser_t;')
prefix=prefix.replace('unsigned uart_errors;','unsigned uart_errors,overflows;')
prefix=prefix.replace('static uint16_t head,tail;','static uint16_t head,tail;\ntypedef struct {uint32_t at;uint8_t byte;} rx_entry_t;static rx_entry_t ring[256];')
# The original declaration has "static volatile bool ...;static uint8_t ...;static uint16_t ...".
assert 'ring[256]' in prefix
prefix=prefix.replace('static unsigned runtime,off_calls,sr_reads,unexpected_dr_paths;','static unsigned runtime,off_calls,sr_reads,unexpected_dr_paths,dr_reads,abort_calls,arm_calls;\nstatic bool sr_seen,irq_masked,abort_fail,arm_fail;')
prefix=prefix.replace('if(reg==&regs.SR) ++sr_reads;','if(reg==&regs.SR) {++sr_reads;sr_seen=true;}')
prefix=prefix.replace('static HAL_StatusTypeDef UART_Receive_IT(UART_HandleTypeDef *u) { (void)u;++unexpected_dr_paths;abort(); }','static HAL_StatusTypeDef UART_Receive_IT(UART_HandleTypeDef *u);')
prefix=prefix.replace('assert(irq==USART2_IRQn); }','assert(irq==USART2_IRQn);irq_masked=true; }',1)
prefix=prefix.replace('static void HAL_NVIC_EnableIRQ(unsigned irq) { assert(irq==USART2_IRQn); }','static void HAL_NVIC_EnableIRQ(unsigned irq) { assert(irq==USART2_IRQn);irq_masked=false; }')
extras=r'''
#define UART_WORDLENGTH_9B 9u
#define UART_WORDLENGTH_8B 0u
#define HAL_UART_RXEVENT_TC 0u
#define UART_FLAG_IDLE 16u
#define __IO volatile
#define UNUSED(x) ((void)(x))
#define __DMB() ((void)0)
static uint32_t HAL_GetTick(void) {return 100u;}
static uint32_t read_dr(USART_TypeDef *r) {
 uint32_t value=r->DR;++dr_reads;
 if(irq_masked)assert(abort_calls && !(r->CR1&USART_CR1_RXNEIE) && !(r->CR3&USART_CR3_EIE));
 if(sr_seen)r->SR&=~(USART_SR_ORE|USART_SR_FE|USART_SR_NE|USART_SR_PE);
 r->SR&=~USART_SR_RXNE;sr_seen=false;return value;
}
static void disable_it(UART_HandleTypeDef *u,unsigned it) {
 if(it==UART_IT_PE)u->Instance->CR1&=~USART_CR1_PEIE;
 else if(it==UART_IT_ERR)u->Instance->CR3&=~USART_CR3_EIE;
 else u->Instance->CR1&=~USART_CR1_RXNEIE;
}
#define __HAL_UART_DISABLE_IT(u,it) disable_it(u,it)
#define __HAL_UART_GET_FLAG(u,f) ((READ_REG((u)->Instance->SR)&(f))!=0)
static void HAL_UARTEx_RxEventCallback(UART_HandleTypeDef *u,uint16_t n) {(void)u;(void)n;abort();}
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *);
'''
# Keep the actual HAL clear macro's order, instrumenting only hardware reads.
macro=header[header.index('#define __HAL_UART_CLEAR_PEFLAG'):header.index('  } while(0U)',header.index('#define __HAL_UART_CLEAR_PEFLAG'))+len('  } while(0U)')]
macro=macro.replace('(__HANDLE__)->Instance->SR','READ_REG((__HANDLE__)->Instance->SR)').replace('(__HANDLE__)->Instance->DR','read_dr((__HANDLE__)->Instance)')
extras+='\n'+macro+'\n#define __HAL_UART_CLEAR_OREFLAG(__HANDLE__) __HAL_UART_CLEAR_PEFLAG(__HANDLE__)\n#define __HAL_UART_CLEAR_IDLEFLAG(__HANDLE__) __HAL_UART_CLEAR_PEFLAG(__HANDLE__)\n'
irq=function(hal,'HAL_UART_IRQHandler');irq=irq[:irq.index('  } /* End if some error occurs */')]+'  }\n}\n'
receive=function(hal,'UART_Receive_IT').replace('huart->Instance->DR','read_dr(huart->Instance)')
abort=function(hal,'HAL_UART_AbortReceive').replace('HAL_UART_AbortReceive(','real_abort(',1)
arm=function(hal,'HAL_UART_Receive_IT').replace('HAL_UART_Receive_IT(','real_arm(',1)
wrappers=r'''
HAL_StatusTypeDef HAL_UART_AbortReceive(UART_HandleTypeDef *u) {
 ++abort_calls;HAL_StatusTypeDef result=real_abort(u);return abort_fail?HAL_ERROR:result;
}
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *u,uint8_t *b,uint16_t n) {
 ++arm_calls;if(arm_fail)return HAL_BUSY;return real_arm(u,b,n);
}
'''
main=r'''
static void reset(uint32_t sr) {
 memset(&regs,0,sizeof regs);memset(&handle,0,sizeof handle);memset(ring,0,sizeof ring);
 regs.SR=sr;handle.Instance=&regs;handle.RxState=HAL_UART_STATE_READY;head=tail=0;
 g_icr_stm32.uart_errors=0;g_icr_stm32.overflows=0;sr_reads=dr_reads=unexpected_dr_paths=off_calls=abort_calls=arm_calls=0;
 sr_seen=irq_masked=abort_fail=arm_fail=rx_error=false;parser=(icr_parser_t){0};
 assert(HAL_UART_Receive_IT(port,&rx_byte,1)==HAL_OK);
}
static void incoming(uint32_t flags,uint8_t data) {
 regs.SR=flags|USART_SR_RXNE;regs.DR=data;HAL_UART_IRQHandler(port);
}
int main(void) {
 reset(0);incoming(0,0xA1);assert(head==1 && tail==0 && ring[tail].byte==0xA1);
 reset(USART_SR_ORE);
#if OLD_REPAIR
 for(unsigned i=0;i<10000;++i){HAL_UART_IRQHandler(port);repair();}
 assert(g_icr_stm32.uart_errors==10000 && dr_reads==0 && head==tail && regs.SR==USART_SR_ORE);
 puts("PASS old repair: 10000 callbacks from persistent ORE/RXNE0, no DR read");
#else
 /* Discard both a pre-error queued byte and an incomplete parser frame. */
 incoming(0,0xA5);assert(head==1 && tail==0);
 regs.SR=USART_SR_ORE;regs.DR=0xFF;parser.used=7;parser.collecting=true;
 HAL_UART_IRQHandler(port);repair();
 assert(g_icr_stm32.uart_errors==1 && dr_reads==2 && head==tail && !parser.used && !parser.collecting);
 assert(!(regs.SR&0x2Fu) && !rx_error && runtime==ICR_TRANSPORT && !irq_masked);
 for(unsigned i=0;i<10000;++i)HAL_UART_IRQHandler(port);
 assert(g_icr_stm32.uart_errors==1 && head==tail);
 incoming(0,0x5A);assert(head!=tail && ring[tail].byte==0x5A && g_icr_stm32.uart_errors==1);
 repair(); /* Discard this clean queued byte too; no stale data can escape. */
 unsigned start=head;
 incoming(USART_SR_ORE,0xD1);assert(head==start && rx_error);repair();
 incoming(USART_SR_FE|USART_SR_NE,0xD2);assert(head==start && rx_error);repair();
 assert(g_icr_stm32.uart_errors==3 && head==tail);
 for(unsigned i=0;i<1000;++i){regs.SR=USART_SR_ORE;HAL_UART_IRQHandler(port);repair();assert(runtime==ICR_TRANSPORT && head==tail);}
 unsigned prior=arm_calls;abort_fail=true;regs.SR=USART_SR_ORE;HAL_UART_IRQHandler(port);
 for(unsigned i=0;i<100;++i){repair();assert(rx_error && arm_calls==prior && !irq_masked && head==tail);}
 abort_fail=false;arm_fail=true;
 for(unsigned i=0;i<100;++i){repair();assert(rx_error && !irq_masked && head==tail);}
 arm_fail=false;repair();assert(!rx_error && runtime==ICR_TRANSPORT);
 incoming(0,0x6A);assert(head!=tail && ring[tail].byte==0x6A);
 puts("PASS corrected repair: SR->DR clears stale ORE; 10000 no-input IRQ calls do not re-trigger; clean RX resumes; erroneous/cleared/queued bytes discarded; 1000 recurring errors and 100 abort + 100 rearm failures remain latched; no target timing claim");
#endif
 return 0;
}
'''
lite_support=r"""
#if ICR_LITE
static volatile bool rx_hard_error;
static bool rx_repair_failed;
static unsigned soft_calls;
static void icr_comm_interrupt(unsigned *r,uint32_t now) {(void)r;(void)now;++soft_calls;}
#endif
"""
lite_main=main[:main.index('int main(void)')]+r"""
static void lite_reset(uint32_t flags) {
 reset(flags);runtime=soft_calls=0;rx_hard_error=rx_repair_failed=false;
}
int main(void) {
 lite_reset(USART_SR_ORE);parser.used=7;parser.collecting=true;
 HAL_UART_IRQHandler(port);repair();
 assert(!runtime && soft_calls && !rx_error && !(regs.SR&0x2Fu) && !parser.used && head==tail);
 for(unsigned i=0;i<10000;++i)HAL_UART_IRQHandler(port);
 assert(g_icr_stm32.uart_errors==1 && !rx_error);
 incoming(0,0x5A);assert(head!=tail && ring[tail].byte==0x5A);
 incoming(USART_SR_FE|USART_SR_NE,0xFE);repair();assert(head==tail && !rx_error && !runtime);
 for(unsigned i=0;i<1000;++i){regs.SR=USART_SR_ORE;HAL_UART_IRQHandler(port);repair();assert(!runtime && !rx_error && head==tail);}
 for(unsigned fail=0;fail<2;++fail){
  lite_reset(USART_SR_ORE);abort_fail=fail==0;arm_fail=fail==1;HAL_UART_IRQHandler(port);repair();
  assert(runtime==ICR_TRANSPORT && rx_error && rx_repair_failed && !irq_masked);
  unsigned arms=arm_calls,aborts=abort_calls,reads=dr_reads;
  abort_fail=arm_fail=false;
  for(unsigned i=0;i<100;++i){repair();assert(rx_error && runtime==ICR_TRANSPORT && head==tail && arm_calls==arms && abort_calls==aborts && dr_reads==reads);}
 }
 lite_reset(0);handle.ErrorCode=HAL_UART_ERROR_DMA;HAL_UART_ErrorCallback(port);repair();
 assert(runtime==ICR_TRANSPORT && !rx_error && !rx_repair_failed);
 puts("PASS Lite extracted SR/DR repair: stale ORE cleared,10000 no-input IRQs quiet; clean RX resumes; erroneous/queued/partial bytes discarded;1000 line errors remain inhibited by app gate; abort/rearm each bounded to one failed attempt; unknown/DMA error remains hard. Runtime/source authorization tested separately.");
 return 0;
}
"""
records=[]
for label,path in [('old',R/'docs/testing/evidence/B2_ICR/ORE_RECOVERY/software_20261212_01/before/firmware/stm32_controller/ICR/Src/icr_stm32.c'),('corrected',R/'firmware/stm32_controller/ICR/Src/icr_stm32.c'),('lite',R/'firmware/stm32_controller/ICR/Src/icr_stm32.c')]:
 adapter=path.read_text();helpers='\n'.join(function(adapter,n) for n in ['rx_fault','mark_rx_error']) if label=='lite' else '';code=prefix+extras+lite_support+helpers+'\n'+function(hal,'UART_Start_Receive_IT')+'\n'+arm+'\n'+abort+'\n'+function(hal,'UART_EndRxTransfer')+'\n'+wrappers+irq+'\n'+receive+'\n'+'\n'.join(function(adapter,n) for n in ['HAL_UART_RxCpltCallback','HAL_UART_ErrorCallback','repair'])+'\n'+(lite_main if label=='lite' else main)
 dest=O/(label+'.c');dest.write_text(code)
 for mode in ['normal','sanitize']:
  exe=O/(label+'_'+mode);flags=['-fsanitize=address,undefined','-fno-omit-frame-pointer','-fno-pie','-no-pie'] if mode=='sanitize' else []
  for stage,cmd in [('compile',['gcc','-std=c11','-O1','-g','-Wall','-Wextra','-Werror','-DOLD_REPAIR='+('1' if label=='old' else '0'),'-DICR_LITE='+('1' if label=='lite' else '0'),*flags,str(dest),'-o',str(exe)]),('run',[str(exe)])]:
   log=O/(label+'_'+mode+'_'+stage+'.txt');p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30,env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0:halt_on_error=1','UBSAN_OPTIONS':'halt_on_error=1'});log.write_bytes(p.stdout)
   records.append({'label':label,'mode':mode,'stage':stage,'argv':cmd,'exit_code':p.returncode,'log':str(log.relative_to(R)),'sha256':hashlib.sha256(log.read_bytes()).hexdigest()})
   (O/'verification.json').write_text(json.dumps({'status':'PASS' if stage=='run' and p.returncode==0 else 'IN PROGRESS','hardware_access':False,'model':'Actual extracted HAL + adapter functions; register SR/DR side effects only; actual B2 output gate/K0 tested separately','commands':records},indent=2)+'\n')
   if p.returncode:raise SystemExit(p.stdout.decode())
  print(label,mode,log.read_text().strip())
(T/'selected.json').write_text(json.dumps({'verification':str((O/'verification.json').relative_to(R))},indent=2)+'\n')
