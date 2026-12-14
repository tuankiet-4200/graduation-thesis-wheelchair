#!/usr/bin/env python3
"""Byte-compare retained Hand wire3 messages against pinned M9.1 source; no device."""
from pathlib import Path
import hashlib, json, subprocess, tempfile
R=Path(__file__).resolve().parents[2]
BASE='2f39dd5b612830e4f30d7abc00a0d7b085a2eedf'
program=r'''
#include "icr.h"
#include <stdio.h>
static void emit(icr_packet_t p){uint8_t raw[ICR_RAW_SIZE];if(!icr_encode(&p,raw))return;
for(unsigned i=0;i<ICR_RAW_SIZE;++i)printf("%02x",raw[i]);puts("");}
int main(void){icr_packet_t p={.type=ICR_COMMAND,.source=ICR_HAND,.session=10,.bridge=33,.hand=44,
.seq=11,.beacon=120,.age=20};
for(unsigned flags=0;flags<8;++flags)for(unsigned command=0;command<=4;++command){
p.flags=(uint8_t)flags;p.command=(uint8_t)command;p.intent=(flags&ICR_ENABLE)?2u:0u;emit(p);}
emit((icr_packet_t){.type=ICR_STOP,.source=ICR_HAND});
for(unsigned state=0;state<=ICR_FAULT;++state)emit((icr_packet_t){.type=ICR_STATUS,.source=ICR_STM32,
.session=10,.bridge=33,.hand=44,.beacon=120,.state=(uint8_t)state});return 0;}
'''
with tempfile.TemporaryDirectory(prefix='m92-hand-compat-') as d:
    d=Path(d);(d/'golden.c').write_text(program);outputs=[]
    for label in ('retained','current'):
        src=d/label;src.mkdir()
        for name in ('icr.c','icr_lite.c','icr.h'):
            relative='firmware/common/icr/'+name
            data=subprocess.check_output(['git','show',BASE+':'+relative],cwd=R) if label=='retained' else (R/relative).read_bytes()
            (src/name).write_bytes(data)
        cmd=['cc','-std=c11','-DICR_LITE=1','-I'+str(src),'-I'+str(R/'firmware/common/input'),
             '-I'+str(R/'firmware/common/protocol'),str(d/'golden.c'),str(src/'icr.c'),str(src/'icr_lite.c'),
             str(R/'firmware/common/protocol/protocol.c'),str(R/'firmware/common/protocol/cobs.c'),'-o',str(src/'golden')]
        subprocess.run(cmd,check=True);outputs.append(subprocess.check_output([src/'golden']))
    assert outputs[0]==outputs[1], 'Hand wire bytes changed'
    print(json.dumps({'status':'PASS','baseline':BASE,'hand_frames':len(outputs[0].splitlines()),
        'golden_sha256':hashlib.sha256(outputs[0]).hexdigest(),'hardware_access':False}))
