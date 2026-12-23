"""Short plain Hand RX log, existing single-descriptor console setup.
No Bridge console/SWD/UDP/TX/reopen or firmware operation. Not an admission campaign.
"""
import tempfile,time
from pathlib import Path
import read_m11_mode_fault as retained
from m10_rf5_console_init import open_console
from m10_rf5_serial_rx import clean,bad_bytes
d=retained.d;R=retained.R

def capture(p,port,seconds=60,clock=time.monotonic,pause=time.sleep):
    start=clock();buf=b'';last_status=start-5;counts=dict(bytes=0,boot_records=0,corrupt_chunks=0)
    code=0;status='RX_BUDGET_COMPLETE_OBSERVATION_ONLY'
    try:
        with (p/'hand.bin').open('xb') as raw_file:
            while clock()-start<seconds:
                raw=port.read(4096)
                if raw:
                    now=clock();raw_file.write(raw);raw_file.flush();counts['bytes']+=len(raw)
                    d.append(p/'rx.jsonl',dict(utc=d.UTC(),monotonic_s=now,elapsed_s=now-start,hex=raw.hex()))
                    counts['corrupt_chunks']+=int(bool(bad_bytes(raw)));buf+=raw
                    while b'\n' in buf:
                        line,buf=buf.split(b'\n',1);text=clean(line)
                        d.append(p/'lines.jsonl',dict(utc=d.UTC(),elapsed_s=now-start,line=text))
                        if any(x in text for x in ('rst:','ESP-ROM:','boot: ESP-IDF')):counts['boot_records']+=1
                        important=any(x in text for x in ('hand_mode','manual_cal','icr_hand: HAND','Guru Meditation','Brownout','panic','Rebooting','rst:'))
                        if important or ('CONTROL_INPUT' in text and now-last_status>=5):
                            print(f'[+{now-start:5.1f}s] {text}',flush=True)
                            if 'CONTROL_INPUT' in text:last_status=now
                    if len(buf)>65536:buf=b'' # Incomplete/garbled bytes remain in hand.bin/rx.jsonl.
                pause(.02)
    except KeyboardInterrupt:code=130;status='INTENTIONAL_OPERATOR_CLOSURE'
    except BaseException as exc:code=1;status=type(exc).__name__+': '+str(exc)
    finally:
        port.close()
        if buf:(p/'partial_tail.bin').write_bytes(buf)
        d.save(p/'result.json',dict(status=status,actual_exit=code,**counts,host_UART_TX_bytes=0,
            auto_reopen=False,reset_requested=False,Bridge_SWD_UDP_access=False,
            functional_verdict='OFFLINE_REVIEW_REQUIRED; REQUEST log is intent, not RF TX receipt',ended_utc=d.UTC()))
        print('RX closed; hostTX=0. Evidence:',p,flush=True)
    return code

def main():
    retained.inputs() # Local accepted3-board artifacts/receipts only.
    print('VM RỜI/cutoff OFF; cả3board có nguồn. APK chỉ xem mode, Listening OFF; PC Voice đóng. Không calibration/giữ3s/BOOT/EN/K0. Chỉ mở Hand RX60s, không mở Bridge.',flush=True)
    d.need(input('Enter xác nhận VM rời và cho phép nghe Hand RX: ')== '', 'No RX authorization')
    root=R/'docs/testing/evidence/B_LITE/hardware/m11';p=Path(tempfile.mkdtemp(prefix='triple_voice_hand_rx_',dir=root))
    print('Evidence:',p,flush=True)
    try:
        d.save(p/'usb.json',d.Hardware().preflight('hand'))
        port=open_console('hand')
    except BaseException as exc:
        d.save(p/'result.json',dict(status='OPEN_FAILED',error=type(exc).__name__+': '+str(exc),host_UART_TX_bytes=0));raise
    d.save(p/'settings.json',dict(settings=port.get_settings(),connection_setup=port.m10_connection_setup))
    print('RX READY — nếu Hand boot/NVS RESTORED, chờ cal=1. APK phải IDLE/fault0.\nTrong60s: HAND→VOICE bằng Triple Click để có Hand RESULT actual=4; thả≥1s; rồi VOICE→HAND bằng3click ngắn đúng1lần. Nếu đang VOICE, chọn HAND bằng APK để chuẩn bị. Không giữ press3. Dừng thao tác sau kết quả; không retry.',flush=True)
    return capture(p,port)

if __name__=='__main__':raise SystemExit(main())
