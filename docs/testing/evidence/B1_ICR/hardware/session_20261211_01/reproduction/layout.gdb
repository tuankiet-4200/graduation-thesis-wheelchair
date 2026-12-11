set pagination off
set auto-load off
ptype /o icr_stm32_status_t
ptype /o icr_runtime_t
ptype /o icr_packet_t
python
import gdb,json
types={}
for name in ('icr_stm32_status_t','icr_runtime_t','icr_packet_t','momentary_button_t','icr_parser_t'):
 t=gdb.lookup_type(name).strip_typedefs();types[name]={'size':int(t.sizeof),'fields':{f.name:{'offset':int(f.bitpos)//8,'size':int(f.type.sizeof),'type':str(f.type)} for f in t.fields()}}
symbols={n:int(gdb.parse_and_eval('&'+n)) for n in ('g_icr_stm32','g_icr_build','runtime','recovery','parser','head','tail','rx_error','tx_busy')}
print('ICR_LAYOUT_JSON='+json.dumps({'types':types,'symbols':symbols,'build_length':int(gdb.lookup_global_symbol('g_icr_build').type.sizeof)}))
end
