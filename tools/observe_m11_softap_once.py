"""Operator-only: one 20s Bridge RX descriptor; scans before/during/after close.
No UART TX, reset API, UDP, Hand/SWD access, mode command or admission verdict.
Opening/closing a USB UART can electrically reset a board despite requested lines;
that is observed, never described as guaranteed reset-free.
"""
from pathlib import Path
import hashlib,json,re,signal,subprocess,tempfile,time
import m10_rf5_serial_rx as rx

ROOT=Path(__file__).resolve().parents[1]
AP_BSSID='38:3E:51:CB:11:DD'
BOOT=re.compile(r'rst:0x|POWERON_RESET|SPI_FAST_FLASH_BOOT|B_LITE_BRIDGE|BT_READY|Brownout|Guru Meditation|Rebooting|abort\(')

def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def event(p,kind,**v):
    row=dict(monotonic_s=time.monotonic(),wall_ns=time.time_ns(),kind=kind,**v)
    with (p/'events.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')

def open_bridge():
    # Preserve the initial partial line/backlog; no wrong-baud staging or flush.
    import serial,termios
    import m10_rf5_deploy as d
    class PreserveInput(serial.Serial):
        def _reset_input_buffer(self):pass
    s=PreserveInput(port=None,baudrate=115200,timeout=0,bytesize=8,parity='N',stopbits=1,
                    xonxoff=False,rtscts=False,dsrdtr=False,exclusive=True)
    s.dtr=False;s.rts=False;s.port=d.PORT['bridge']
    try:
        s.open()
        a=termios.tcgetattr(s.fileno());a[2]&=~termios.HUPCL
        termios.tcsetattr(s.fileno(),termios.TCSANOW,a)
        rx.serial_settings(s)
        return s
    except BaseException:s.close();raise

class Hardware:
    now=staticmethod(time.monotonic);sleep=staticmethod(time.sleep)
    def preflight(self):return rx.Hardware().preflight('bridge')
    def open(self):return open_bridge()
    def settings(self,s):return rx.serial_settings(s)
    def presence(self,usb):
        return {name:Path(usb[name]).exists() for name in ('expected_by_path','resolved')}
    def interface(self):
        q=subprocess.run(['nmcli','-t','-f','DEVICE,TYPE','device','status'],capture_output=True,text=True,timeout=3,check=True)
        devices=[line.rsplit(':',1)[0] for line in q.stdout.splitlines() if line.endswith(':wifi')]
        if len(devices)!=1 or not re.fullmatch(r'[A-Za-z0-9_.-]+',devices[0]):raise RuntimeError('Need exactly one unambiguous Wi-Fi interface')
        return devices[0]
    def scan(self,p,name,interface,pump):
        argv=['nmcli','--wait','8','--escape','no','-f','IN-USE,SSID,BSSID,CHAN,SIGNAL',
              'device','wifi','list','ifname',interface,'--rescan','yes']
        event(p,'scan_start',name=name,argv=argv);begin=self.now();timed_out=False
        with (p/(name+'.txt')).open('wb') as out:
            process=subprocess.Popen(argv,stdout=out,stderr=subprocess.STDOUT)
            try:
                while process.poll() is None:
                    pump()
                    if self.now()-begin>=10:
                        timed_out=True;process.terminate();break
                    self.sleep(.02)
                process.wait(timeout=1)
            finally:
                if process.poll() is None:process.kill();process.wait(timeout=1)
        text=(p/(name+'.txt')).read_text(errors='replace')
        rows=[line for line in text.splitlines() if re.match(r'^\s*(?:\*\s+)?wheelchair-b-lite\s+[0-9A-Fa-f]{2}:',line)]
        result=dict(exit=process.returncode,timed_out=timed_out,ssid_seen=bool(rows),
                    expected_BSSID=AP_BSSID,bssid_seen=AP_BSSID in text.upper(),ap_rows=rows)
        event(p,'scan_end',name=name,**result);return result

def observe(p,hw):
    s=None;buffer=b'';received=0;start=None;next_settings=0;last_presence=None;last_presence_at=-1
    result=dict(scope='OBSERVATION ONLY; no readiness/safety PASS',UART_TX_bytes=0,explicit_resets=0)
    def pump():
        nonlocal buffer,received,next_settings,last_presence,last_presence_at
        if s is None:return
        now=hw.now();data=s.read(4096)
        if data:
            received+=len(data)
            with (p/'bridge.bin').open('ab') as f:f.write(data)
            event(p,'RX',hex=data.hex(),bad_bytes=rx.bad_bytes(data))
            if received>1000000:raise RuntimeError('RX cap1MB reached; stop')
            buffer+=data
            while b'\n' in buffer:
                line,buffer=buffer.split(b'\n',1);text=rx.clean(line)
                event(p,'line',text=text)
                if BOOT.search(text):print('RX — '+text[:240],flush=True)
            if len(buffer)>16384:
                event(p,'unterminated_fragment',hex=buffer.hex());buffer=b''
        if now>=next_settings:
            event(p,'serial_settings',settings=hw.settings(s));next_settings=now+5
        if now-last_presence_at>=.5:
            state=hw.presence(result['USB']);last_presence_at=now
            if state!=last_presence:event(p,'USB_presence',**state);last_presence=state
    try:
        result['USB']=hw.preflight();interface=hw.interface();result['interface']=interface
        print('WAIT — scan trước mở port; không chạm EN/BOOT/USB.',flush=True)
        result['before_open']=hw.scan(p,'before_open',interface,lambda:None)
        event(p,'serial_open_begin');s=hw.open();event(p,'serial_open_end')
        start=hw.now()
        print('WAIT — RX115200/8N1 trong20s; GIỮ NGUYÊN nguồn/nút/USB. Có thể thấy boot do mở port.',flush=True)
        while hw.now()-start<6:pump();hw.sleep(.02)
        result['port_held_open']=hw.scan(p,'port_held_open',interface,pump)
        while hw.now()-start<20:pump();hw.sleep(.02)
        pump();event(p,'serial_close_begin');s.close();s=None;event(p,'serial_close_end')
        if buffer:event(p,'final_partial_line',hex=buffer.hex())
        print('WAIT — port đã đóng; scan sau đóng, không reset thêm.',flush=True)
        hw.sleep(2)
        result['after_close']=hw.scan(p,'after_close',interface,lambda:None)
        result.update(status='CAPTURE_COMPLETE',received_bytes=received)
    except BaseException as e:
        result.update(status='INTERRUPTED' if isinstance(e,KeyboardInterrupt) else 'CAPTURE_FAILED',error=type(e).__name__+': '+str(e))
        raise
    finally:
        if s is not None:
            event(p,'cleanup_close_begin')
            try:s.close();event(p,'cleanup_close_end')
            except BaseException as e:result['close_error']=str(e)
        result['files']={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in p.iterdir() if f.is_file() and f.name!='result.json'}
        save(p/'result.json',result)
        print('Evidence: '+str(p),flush=True)
    print('DONE — thu dữ liệu xong; KHÔNG phải AP/binding PASS. VM vẫn RỜI.',flush=True)
    return result

def main():
    input('VM RỜI/cutoff OFF, Hand thả/Neutral; đóng app Voice/console/debugger. Không nhấn/reset/rút USB trong lượt này. Enter: ')
    parent=ROOT/'docs/testing/evidence/B_LITE/hardware/m11';parent.mkdir(parents=True,exist_ok=True)
    p=Path(tempfile.mkdtemp(prefix='softap_correlated_',dir=parent))
    event(p,'operator_VM_OFF_attestation');save(p/'tool.json',dict(path=__file__,sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    def expired(*_):raise TimeoutError('Fixed55s overall observation deadline')
    old=signal.signal(signal.SIGALRM,expired);signal.alarm(55)
    try:observe(p,Hardware())
    finally:signal.alarm(0);signal.signal(signal.SIGALRM,old)
if __name__=='__main__':main()
