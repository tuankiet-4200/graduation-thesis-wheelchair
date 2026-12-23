"""Existing fault reader against accepted deployed images, independent of new source edits.
Never treats a newly built candidate as deployed; no reset/serial/flash or motion.
"""
import read_m11_mode_fault as read
from pathlib import Path
d=read.d;R=read.R

def deployed_inputs():
    mode=read.retained.mode
    d.need(d.sha(mode.MANIFEST)==mode.MANIFEST_SHA,'Accepted deployment manifest changed')
    m=d.load(mode.MANIFEST)
    # Full retained bytes/identity, not a claim about the current dirty source.
    read.retained.acceptance(read.SOURCE,m)
    mode.receipt(read.retained.SOURCE,'stm32',m['stm32']['30'])
    mode.receipt(read.retained.SOURCE,'bridge',m['bridge'])
    layout=read.PREP/'runtime_layout.json'
    d.need(d.sha(layout)=='239eb94c10ebbc2b9359263d987da714d837f1f5a1ed737bbaea5c10eb0bab94','Deployed RAM layout changed')
    v=d.load(R/m['builds']['stm32']['30']);l=d.load(layout)
    d.need(d.sha(R/l['elf']['path'])==l['elf']['sha256'] and v['snapshot']['version']==0xB2000003,'Deployed ELF/layout changed')
    return v,l

if __name__=='__main__':
    read.inputs=deployed_inputs
    raise SystemExit(read.main())
