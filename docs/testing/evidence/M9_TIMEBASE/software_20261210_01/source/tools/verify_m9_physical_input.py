#!/usr/bin/env python3
"""Focused physical-input software verification; no device access or flashing."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import xml.etree.ElementTree as ET
from verify_m9_hand_control import config_values

ROOT=Path(__file__).resolve().parents[1]
EVIDENCE=ROOT/"docs/testing/evidence/M9_PHYSICAL_INPUT"
SUITES=("physical_input","hand_control_input","demo_runtime","hand","bridge",
        "grant_link","control","gesture","mpu6050","espnow","protocol","bridge_isolation","observation_rf")
IDE=Path("/opt/st/stm32cubeide_2.2.0")
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--idf",type=Path,default=Path.home()/"esp/esp-idf")
    ap.add_argument("--host-only",action="store_true")
    args=ap.parse_args(); logs=EVIDENCE/"logs"; logs.mkdir(parents=True,exist_ok=True)
    result={"head":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
            "commands":[],"builds":[],"hardware_access":False}
    def save(): (EVIDENCE/"verification.json").write_text(json.dumps(result,indent=2)+"\n")
    def run(label,argv,idf=False):
        cmd=list(map(str,argv))
        if idf:
            cmd=["bash","-c",'source "$1/export.sh" >/dev/null && shift && exec "$@"',"m9-idf",str(args.idf.resolve())]+cmd
        log=logs/(label+".txt"); start=time.monotonic()
        with log.open("w") as stream:
            p=subprocess.run(cmd,cwd=ROOT,stdout=stream,stderr=subprocess.STDOUT,
                             env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
        rec={"command":cmd,"cwd":str(ROOT),"exit_code":p.returncode,
             "seconds":round(time.monotonic()-start,3),"log":str(log.relative_to(ROOT)),"sha256":sha(log)}
        result["commands"].append(rec);save();print(label,"exit",p.returncode,flush=True)
        if p.returncode: raise SystemExit(f"Failed: {log}")
        return log
    # Check existing profiles independently of generated IDE output.
    cproject=ROOT/"firmware/stm32_controller/.cproject"
    old=subprocess.check_output(["git","show","HEAD:firmware/stm32_controller/.cproject"],cwd=ROOT,text=True)
    blocks=re.findall(r'\t\t<cconfiguration id="[^"]+">[\s\S]*?</cconfiguration>',old)
    assert all(b in cproject.read_text() for b in blocks)
    tree=ET.parse(cproject); configs=tree.findall("./storageModule/cconfiguration")
    assert len(configs)==len(blocks)+1
    new=next(c for c in configs if c.find("storageModule").get("name")=="M9_Comm_Physical")
    flags=[v.get("value","") for v in new.findall(".//listOptionValue")]
    assert "STM32_M9_LOCAL_ACK=1" in flags and "STM32_DEMO_RUNTIME=1" in flags
    result["profile_isolation"]={"original_blocks_unchanged":len(blocks),"new_profile":"M9_Comm_Physical"}
    paths=subprocess.check_output(["git","ls-files","-co","--exclude-standard","--",
        "firmware/esp32_hand","firmware/esp32_bridge","firmware/esp32_components","firmware/common",
        "firmware/stm32_controller/Core","firmware/stm32_controller/M9Input",str(cproject.relative_to(ROOT)),
        "tools/verify_m9_physical_input.py","tools/verify_m9_hand_control.py"]+["tests/"+s for s in SUITES],cwd=ROOT,text=True).splitlines()
    result["source_sha256"]={p:sha(ROOT/p) for p in sorted(set(paths)) if (ROOT/p).is_file()}
    run("host_compiler",["gcc","--version"])
    run("idf_version",["idf.py","--version"],True)
    run("xtensa_compiler",["xtensa-esp32-elf-gcc","--version"],True)
    arm_bin=next((IDE/"plugins").glob("*/tools/bin/arm-none-eabi-gcc")).parent
    run("arm_compiler",[arm_bin/"arm-none-eabi-gcc","--version"])
    for suite in SUITES:
        # Physical tests include the shared fixture text; force fresh binaries
        # so an earlier interactive compile cannot retain a stale include.
        run("host_"+suite,["make"]+(["-B"] if suite=="physical_input" else [])+
            ["-C","tests/"+suite,"test","sanitize"])
    if not args.host_only:
        for board in ("hand","bridge"):
            app=ROOT/("firmware/esp32_"+board); out=app/"build/m9_physical_inputs";out.mkdir(parents=True,exist_ok=True)
            expected=config_values(app/"sdkconfig.defaults")|config_values(app/"sdkconfig.m9_hand_control")
            if board=="hand": expected|=config_values(app/"sdkconfig.m9_physical_inputs")
            config=out/"sdkconfig"
            if not config.exists(): config.write_text("\n".join(f"# {k} is not set" if v=="n" else f"{k}={v}" for k,v in expected.items())+"\n")
            assert all(config_values(config).get(k,"n")==v for k,v in expected.items())
            run("build_"+board,["idf.py","-C",app,"-B",out,"-DSDKCONFIG="+str(config),"-DIDF_TARGET=esp32","reconfigure","build"],True)
            actual=config_values(config); assert all(actual.get(k,"n")==v for k,v in expected.items())
            sym=run("symbols_"+board,["xtensa-esp32-elf-nm",next(out.glob("*.elf"))],True).read_text()
            required=("hb_step","hc_step","hp_grant","gpio_get_level") if board=="hand" else ("br_init","br_rf_receive","br_take_grant","bridge_uart_init")
            assert all(" "+s+"\n" in sym for s in required)
            assert " go_prepare\n" not in sym and " ap_sta_start\n" not in sym
            artifacts=sorted(out.glob("*.elf"))+sorted(out.glob("*.bin"))+[out/"bootloader/bootloader.bin",out/"partition_table/partition-table.bin"]
            result["builds"].append({"target":board,"config_sha256":sha(config),"required_symbols":required,
                "profile":{k:v for k,v in actual.items() if k.startswith(("CONFIG_RF_","CONFIG_HAND_","CONFIG_BRIDGE_")) or k in ("CONFIG_IDF_TARGET","CONFIG_FREERTOS_HZ")},
                "artifacts":{str(p.relative_to(ROOT)):{"bytes":p.stat().st_size,"sha256":sha(p)} for p in artifacts}});save()
        work=Path(tempfile.mkdtemp(prefix="m9_physical_stm32_")); project=work/"source/firmware/stm32_controller"
        project.mkdir(parents=True)
        original=ROOT/"firmware/stm32_controller"
        for folder in ("Core","Drivers","M9Input"):
            shutil.copytree(original/folder,project/folder)
        shutil.copytree(ROOT/"firmware/common",project.parent/"common")
        for p in [original/".cproject",original/".project"]+list(original.glob("*.ld")):
            shutil.copy2(p,project/p.name)
        log=run("build_stm32",[IDE/"headless-build.sh","-no-indexer","-configuration",work/"ide_config",
                 "-data",work/"workspace","-import",project,"-cleanBuild","STM32_GPIO_Register/M9_Comm_Physical"])
        assert "0 errors, 0 warnings" in log.read_text()
        elf=project/"M9_Comm_Physical/STM32_GPIO_Register_M9_Comm_Physical.elf"
        assert elf.exists()
        binary=elf.with_suffix(".bin")
        if not binary.exists():run("objcopy_stm32",[arm_bin/"arm-none-eabi-objcopy","-O","binary",elf,binary])
        dest=original/"build/m9_physical_inputs/artifacts"; dest.mkdir(parents=True,exist_ok=True)
        artifacts=[]
        for p in (elf,binary,elf.with_suffix(".map")):
            dst=dest/p.name;shutil.copy2(p,dst);artifacts.append(dst)
        sym=run("symbols_stm32",[arm_bin/"arm-none-eabi-nm",elf]).read_text()
        for name in ("m9_local_ack_init","m9_local_ack_poll","stm32_app_demo_ack_input","g_m9_ack_status"):
            assert " "+name+"\n" in sym
        for name in ("tb6612_motor_apply","motion_output_apply","pi_driver_apply"):
            assert " "+name+"\n" not in sym
        run("size_stm32",[arm_bin/"arm-none-eabi-size",elf])
        result["builds"].append({"target":"STM32F407VET6","profile":"M9_Comm_Physical","work":str(work),
            "permanent_output_inhibit":True,"artifacts":{str(p.relative_to(ROOT)):{"bytes":p.stat().st_size,"sha256":sha(p)} for p in artifacts}})
    assert all(sha(ROOT/p)==h for p,h in result["source_sha256"].items())
    preservation=json.loads((EVIDENCE/"preservation.json").read_text())
    for category in ("artifacts","metadata"):
        assert all(sha(ROOT/p)==h for p,h in preservation[category].items()),category
    result["preservation_verified"]={k:len(preservation[k]) for k in ("artifacts","metadata")}
    run("diff_check",["git","diff","--check"])
    result["status"]="HOST TESTED" if args.host_only else "IMPLEMENTED / HOST TESTED / BUILT; NOT FLASHED / NOT HARDWARE TESTED"
    save();print(result["status"],flush=True)
if __name__=="__main__": main()
