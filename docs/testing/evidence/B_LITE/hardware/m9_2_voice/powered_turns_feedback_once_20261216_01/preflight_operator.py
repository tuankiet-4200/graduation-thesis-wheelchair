"""Operator-only source/USB metadata preflight. Does not open serial or ST-Link."""
from pathlib import Path
import datetime,hashlib,json,os,shutil,stat,subprocess,sys
P=Path(__file__).resolve().parent
R=Path('/home/kietnt/Projects/graduation-thesis-wheelchair')
BRIDGE=Path('/dev/serial/by-path/pci-0000:00:14.0-usb-0:2:1.0-port0')
HAND=Path('/dev/serial/by-path/pci-0000:00:14.0-usb-0:4:1.0-port0')
def utc():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def sha(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def save(n,x):
    with (P/n).open('x') as f:json.dump(x,f,indent=2);f.write('\n')
def readcmd(argv):
    return subprocess.check_output(argv,text=True,timeout=5,env={**os.environ,'LC_ALL':'C'}).strip()
def usb_probe():
    target=BRIDGE.resolve(strict=True)
    if not stat.S_ISCHR(target.stat().st_mode):raise RuntimeError('Expected Bridge by-path is not a character device; stop, no remap')
    hand_target=HAND.resolve(strict=True) if HAND.exists() else None
    if hand_target==target:raise RuntimeError('Bridge and Hand resolve to same device; stop')
    if not shutil.which('fuser'):raise RuntimeError('fuser unavailable; USB ownership not verified; stop')
    argv=['fuser',str(BRIDGE)]
    r=subprocess.run(argv,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=3)
    if r.returncode!=1 or r.stdout.strip() or r.stderr.strip():
        raise RuntimeError('Bridge port busy or ownership query inconclusive; do not open: '+r.stdout+r.stderr)
    return {'host_utc':utc(),'Bridge_by_path':str(BRIDGE),'Bridge_target':str(target),'Hand_by_path':str(HAND),
        'Hand_target':None if hand_target is None else str(hand_target),'fuser_argv':argv,'fuser_exit':r.returncode,
        'fuser_stdout':r.stdout,'fuser_stderr':r.stderr,'scope':'Metadata only; no serial open/remap/reset; Hand is not accessed'}
def validate():
    approval=json.loads((P/'operator_powered_approval.json').read_text())
    assert approval.get('approved') is True and approval.get('session')==P.name,'Separate powered approval required'
    assert os.getuid()!=0,'Run C scripts as normal user; sudo is used only for packet recorder/cleanup'
    for tool in ('/usr/bin/tcpdump','/usr/bin/timeout','/usr/bin/sudo','/bin/sh','/bin/kill'):assert Path(tool).is_file(),tool
    c=json.loads((P/'compatibility.json').read_text());v=Path(c['PC_production_root'])
    for tool,h in c['passive_capture']['tool_hashes'].items():assert sha(tool)==h,tool
    assert readcmd(['git','-C',str(v),'rev-parse','HEAD'])==c['PC_checkpoint_commit']
    assert readcmd(['git','-C',str(v),'rev-parse',c['PC_checkpoint_tag']+'^{}'])==c['PC_checkpoint_commit']
    assert not readcmd(['git','-C',str(v),'status','--porcelain']),'Voice worktree changed'
    for f,h in c['PC_source_hashes'].items():assert sha(f)==h,f
    assert sha(R/'docs/testing/evidence/B_LITE/HAND_INTERACTIVE_V2/two_stage_20261215_01/final_manifest.json')==c['manifest_sha256']
    for x in [*c['artifacts'].values(),*c['reused_deployment_identity'].values()]:assert sha(R/x['path'])==x['sha256']
    w=Path(c['whisper']['root'])
    assert sha(w/'build/bin/whisper-cli')==c['whisper']['binary_sha256']
    assert sha(w/'models/ggml-tiny.en.bin')==c['whisper']['model_sha256']
    for n,h in json.loads((P/'session_file_hashes.json').read_text()).items():assert sha(P/n)==h,n
    assert (P/'pc').is_dir() and not list((P/'pc').iterdir())
    assert not any((P/n).exists() for n in ('home_ready.json','usb_preflight.json','console_once.json','console_ended.json','ABORT.json','capture','operator_finished.json','offline_inventory.json','capture_budget.json','power_once.json','powered_idle.json','vm_disconnected.json','network'))
    python=Path('/home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python')
    assert python.is_file() and any(python.parent.parent.glob('lib/python*/site-packages/serial/__init__.py'))
    cli=next(Path('/opt/st/stm32cubeide_2.2.0/plugins').glob('com.st.stm32cube.ide.mcu.externaltools.cubeprogrammer.*/tools/bin/STM32_Programmer_CLI'))
    assert cli.is_file()
    return {'PC_commit':c['PC_checkpoint_commit'],'PC_tag':c['PC_checkpoint_tag'],'manifest_sha256':c['manifest_sha256'],
        'serial_python':str(python),'programmer_CLI_file':str(cli),'configured_STLink_SN':'37FF71064E57343643E71443','STLink_live_probe':'NOT RUN; no reset/readback'}
def main():
    save('preflight_once.json',{'host_utc':utc(),'scope':'one operator source/USB preflight; failure retained, no automatic retry'})
    try:
        software=validate();usb=usb_probe()
        current=readcmd(['nmcli','--escape','no','-g','GENERAL.CONNECTION','device','show','wlo1'])
        assert current in ('FPT Telecom','wheelchair-b-lite'),'Unexpected current Wi-Fi'
        power=readcmd(['nmcli','-g','802-11-wireless.powersave','connection','show','id','wheelchair-b-lite'])
        sys.path.insert(0,str(P));from session_support import powersave_disabled
        assert powersave_disabled(power),'AP profile must have powersave disabled'
        print('ONE APPROVED unloaded powered rehearsal; start VM OFF. Bridge connected/free; VM physically disconnected; Hand released/Neutral; firmware unchanged. Enter PREPARED:',flush=True)
        with open('/dev/tty') as tty:assert tty.readline().strip()=='PREPARED'
        save('usb_preflight.json',usb)
        save('home_ready.json',{'host_utc':utc(),'home_connection':'FPT Telecom','current_connection':current,'wifi_device':'wlo1',
            'profile_powersave':power,'VM':'PHYSICALLY DISCONNECTED','firmware_unchanged_operator_attested':True,'software':software,
            'scope':'ONE powered raised-wheel persistent mic rehearsal; no ground/rider operation'})
        print('SOURCE/USB PREFLIGHT PASS. Open B once, wait fresh actual VOICE ACK, then A. Keep all commands ready before AP.',flush=True)
    except BaseException as exc:
        error=type(exc).__name__+': '+str(exc)
        save('preflight_failure.json',{'host_utc':utc(),'error':error,'scope':'setup/source preflight failed before serial/ST-Link/UDP; no retry'})
        sys.path.insert(0,str(P));from session_support import latch
        latch(P,'C0',error);raise
if __name__=='__main__':main()
