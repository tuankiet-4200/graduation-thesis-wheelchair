#define main prior_demo_main
#include "/home/kietnt/Projects/graduation-thesis-wheelchair/tests/demo_runtime/test_demo.c"
#undef main
int main(int argc,char **argv)
{
    CHECK(argc==2); unsigned gap=(unsigned)strtoul(argv[1],NULL,10);
    logical_mode=true; session(); reply(PROTO_STOP,0); valid_ack();
    wait_grant(PROTO_PROBE);
    uint8_t wire[2*PROTO_UART_MAX]; size_t a=0,b=0;
    proto_packet_t h=hello(UINT64_C(0x1112131415161718)),p=report(UINT64_C(0x2122232425262728));
    CHECK(proto_uart_encode(&h,wire,sizeof wire,&a)==PROTO_OK);
    CHECK(proto_uart_encode(&p,wire+a,sizeof wire-a,&b)==PROTO_OK);
    printf("BURST bytes=%zu+%zu interval=%u ms\n",a,b,gap);
    uint32_t start=tick;size_t pos=0;
    for(unsigned i=1;i<=20;++i) {
        at(start+i);
        /* 115200/8N1: floor(t * 11.52) bytes have arrived at each ms. */
        size_t arrived=(size_t)(i*1152u/100u);if(arrived>a+b)arrived=a+b;
        while(pos<arrived) {receive(wire[pos]);++pos;}
        if(tx_storage && (uint32_t)(tick-tx_started)>=3u) {tx_storage=NULL;stm32_uart2_irq_begin();HAL_UART_TxCpltCallback(&uart);stm32_uart2_irq_end();}
        if(i%gap==0)step();
    }
    printf("RESULT state=%s reason=%u backlog=%u recovery=%u highwater=%u timefault=%u bytes=%u\n",sf_state_name(g_stm32_app_status.state),(unsigned)g_stm32_app_status.reason,g_stm32_grant_status.backlog_events,g_usart2_status.native_counters->recoveries,g_usart2_status.native_counters->rx_high_water,g_stm32_runtime_status.runtime.time_faults,g_usart2_status.native_slice->bytes);
    return 0;
}
