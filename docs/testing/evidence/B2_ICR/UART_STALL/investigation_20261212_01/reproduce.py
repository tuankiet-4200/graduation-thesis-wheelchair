#!/usr/bin/env python3
"""HOST ONLY, no target build: execute extracted HAL error/abort/rearm branches.
Assumes initial SR.ORE=1/RXNE=0 and no further input. No claim this state was
measured on hardware. The unreachable receive-data helper aborts if called.
"""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[6];O=Path(__file__).resolve().parent
src=R/'firmware/stm32_controller/Drivers/STM32F4xx_HAL_Driver/Src/stm32f4xx_hal_uart.c'
hal=src.read_text();adapter=R/'firmware/stm32_controller/ICR/Src/icr_stm32.c'
def function(text,name):
 import re
 start=re.search(r'^(?:static )?(?:void|HAL_StatusTypeDef) '+re.escape(name)+r'\([^;]*?\)\s*\{',text,re.M).start()
 brace=text.index('{',start);depth=1;end=brace+1
 while depth:
  if text[end]=='{':depth+=1
  if text[end]=='}':depth-=1
  end+=1
 return text[start:end]
irq=function(hal,'HAL_UART_IRQHandler');irq=irq[:irq.index('  } /* End if some error occurs */')]+ '  }\n}\n'
prefix=r'''
#include <stdint.h>
#include <stdbool.h>
#include <stdlib.h>
#include <stdio.h>
#include <assert.h>
#include <string.h>
#define USE_HAL_UART_REGISTER_CALLBACKS 0
#define USART_SR_PE 1u
#define USART_SR_FE 2u
#define USART_SR_NE 4u
#define USART_SR_ORE 8u
#define USART_SR_RXNE 32u
#define USART_CR1_PEIE 256u
#define USART_CR1_RXNEIE 32u
#define USART_CR1_IDLEIE 16u
#define USART_CR3_EIE 1u
#define USART_CR3_DMAR 64u
#define HAL_UART_ERROR_NONE 0u
#define HAL_UART_ERROR_PE 1u
#define HAL_UART_ERROR_NE 2u
#define HAL_UART_ERROR_FE 4u
#define HAL_UART_ERROR_ORE 8u
#define HAL_UART_ERROR_DMA 16u
#define HAL_UART_STATE_READY 0x20u
#define HAL_UART_STATE_BUSY_RX 0x22u
#define HAL_UART_RECEPTION_STANDARD 0u
#define HAL_UART_RECEPTION_TOIDLE 1u
#define HAL_DMA_ERROR_TIMEOUT 1u
#define UART_PARITY_NONE 0u
#define UART_IT_PE 1u
#define UART_IT_ERR 2u
#define UART_IT_RXNE 3u
#define USART2_IRQn 38u
#define ICR_TRANSPORT 2u
#define RESET 0u
#define ATOMIC_CLEAR_BIT(reg,bits) ((reg)&=~(bits))
#define HAL_IS_BIT_SET(reg,bits) (((reg)&(bits))==(bits))
typedef int HAL_StatusTypeDef;
enum { HAL_OK,HAL_ERROR,HAL_BUSY,HAL_TIMEOUT };
typedef struct { volatile uint32_t SR,DR,CR1,CR3; } USART_TypeDef;
typedef struct DMA_HandleTypeDef { void (*XferAbortCallback)(struct DMA_HandleTypeDef *); } DMA_HandleTypeDef;
typedef struct { USART_TypeDef *Instance; uint8_t *pRxBuffPtr; uint16_t RxXferSize,RxXferCount;uint32_t ErrorCode,RxState,ReceptionType;struct {uint32_t Parity;} Init; DMA_HandleTypeDef *hdmarx; } UART_HandleTypeDef;
typedef struct { unsigned unused; } icr_parser_t;
static USART_TypeDef regs;static UART_HandleTypeDef handle,*port=&handle;
static struct { unsigned uart_errors; } g_icr_stm32;
static volatile bool rx_error;static uint8_t rx_byte;static uint16_t head,tail;
static icr_parser_t parser;static unsigned runtime,off_calls,sr_reads,unexpected_dr_paths;
static uint32_t observed_read(volatile uint32_t *reg) { if(reg==&regs.SR) ++sr_reads;return *reg; }
#define READ_REG(reg) observed_read(&(reg))
static void enable_it(UART_HandleTypeDef *u,unsigned it) { if(it==UART_IT_PE)u->Instance->CR1|=USART_CR1_PEIE;else if(it==UART_IT_ERR)u->Instance->CR3|=USART_CR3_EIE;else u->Instance->CR1|=USART_CR1_RXNEIE; }
#define __HAL_UART_ENABLE_IT(u,it) enable_it(u,it)
static HAL_StatusTypeDef HAL_DMA_Abort(DMA_HandleTypeDef *u) { (void)u;abort(); }
static unsigned HAL_DMA_GetError(DMA_HandleTypeDef *u) { (void)u;abort(); }
static HAL_StatusTypeDef HAL_DMA_Abort_IT(DMA_HandleTypeDef *u) { (void)u;abort(); }
static void UART_DMAAbortOnError(DMA_HandleTypeDef *u) { (void)u;abort(); }
static HAL_StatusTypeDef UART_Receive_IT(UART_HandleTypeDef *u) { (void)u;++unexpected_dr_paths;abort(); }
static void HAL_NVIC_DisableIRQ(unsigned irq) { assert(irq==USART2_IRQn); }
static void HAL_NVIC_EnableIRQ(unsigned irq) { assert(irq==USART2_IRQn); }
static uint32_t lock(void) { return 0; }
static void unlock(uint32_t m) { (void)m; }
static void icr_fault(unsigned *r,unsigned f) { *r=f; }
static void inhibit(void) { ++off_calls; }
static void UART_EndRxTransfer(UART_HandleTypeDef *);
HAL_StatusTypeDef UART_Start_Receive_IT(UART_HandleTypeDef *,uint8_t *,uint16_t);
void HAL_UART_ErrorCallback(UART_HandleTypeDef *);
'''
main=r'''
static void reset(uint32_t sr) {
 memset(&regs,0,sizeof regs);memset(&handle,0,sizeof handle);
 regs.SR=sr;handle.Instance=&regs;handle.RxState=HAL_UART_STATE_READY;
 g_icr_stm32.uart_errors=0;sr_reads=unexpected_dr_paths=off_calls=0;rx_error=false;
 assert(HAL_UART_Receive_IT(port,&rx_byte,1)==HAL_OK);
}
int main(void) {
 reset(0);
 for(unsigned n=0;n<10000;++n)HAL_UART_IRQHandler(port);
 assert(g_icr_stm32.uart_errors==0 && !rx_error && unexpected_dr_paths==0);
 reset(USART_SR_ORE);
 for(unsigned n=0;n<10000;++n) {
  HAL_UART_IRQHandler(port);
  assert(g_icr_stm32.uart_errors==n+1 && rx_error);
  assert(!(regs.CR1&USART_CR1_RXNEIE) && !(regs.CR3&USART_CR3_EIE));
  assert(handle.RxState==HAL_UART_STATE_READY && handle.ErrorCode==HAL_UART_ERROR_ORE);
  repair();
  assert(regs.SR==USART_SR_ORE && (regs.CR1&USART_CR1_RXNEIE) && (regs.CR3&USART_CR3_EIE));
  assert(!rx_error && handle.ErrorCode==0 && handle.RxState==HAL_UART_STATE_BUSY_RX);
 }
 assert(sr_reads==10000 && unexpected_dr_paths==0 && off_calls==10000);
 printf("PASS conditional ORE/RXNE0: 10000 callbacks from one unchanged SR condition; 10000 repairs; no receive-data path; safe restriction called. Control without flags: 0 errors. No physical rate or hardware cause inferred.\n");
 return 0;
}
'''
records=[]
for label,path in [('v2',R/'docs/testing/evidence/B2_ICR/COMM_POLICY/software_20261212_01/before/firmware/stm32_controller/ICR/Src/icr_stm32.c'),('v3',adapter)]:
 code=prefix+'\n'+ '\n'.join(function(hal,n) for n in ['UART_Start_Receive_IT','HAL_UART_Receive_IT','HAL_UART_AbortReceive','UART_EndRxTransfer'])+'\n'+irq+'\n'+function(path.read_text(),'HAL_UART_ErrorCallback')+'\n'+function(path.read_text(),'repair')+'\n'+main
 dest=O/(label+'_conditional.c');dest.write_text(code);exe=O/(label+'_conditional')
 for name,cmd in [('compile',['gcc','-std=c11','-O0','-Wall','-Wextra','-Werror',str(dest),'-o',str(exe)]),('run',[str(exe)])]:
  p=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=30);(O/(label+'_'+name+'.txt')).write_bytes(p.stdout)
  records.append({'label':label,'operation':name,'argv':cmd,'exit_code':p.returncode,'log':label+'_'+name+'.txt'})
  if p.returncode:raise SystemExit(p.stdout.decode())
 print(label,(O/(label+'_run.txt')).read_text().strip())
out={'status':'CONDITIONAL HOST REPRODUCTION PASS','assumed_initial_state':'SR ORE=1, RXNE=0, no new input; RxState READY then Receive_IT','hardware_evidence':False,'limitations':'Executes exact extracted HAL error branch and adapter repair/callback. Register model only; DMA, normal RX, NVIC scheduling and physical wall-clock rate NOT modeled. This state was NOT recorded on target. Receive-data helper is unreachable and asserts by aborting if called.','HAL_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'commands':records}
(O/'reproduction.json').write_text(json.dumps(out,indent=2)+'\n')
