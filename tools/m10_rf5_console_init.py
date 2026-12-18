"""One serial-open initialization window. Pure policy; never opens hardware.

Initial USB/open transients remain in raw evidence. Only the first five seconds
may contain corruption/POWERON boot records; then require five clean seconds,
fresh repeated calibrated Neutral, and a separately requested actual VOICE ACK.
No reopening, flush, reset, movement or deadline changes are performed here.
"""
import re,time
from m10_rf5_serial_rx import HAND,bad_bytes

BOOT=re.compile(r'rst:0x[0-9a-fA-F]+|ets Jun|ESP-ROM:|boot:.*ESP-IDF|main_task: Calling app_main')
FATAL=re.compile(r'Guru Meditation|abort\(\)|FIRST_FAULT reason|UART_RECOVERY|Rebooting|Brownout')

def open_console(role):
 """One descriptor, one explicit baud edge57600 ->115200 before admission.

 Requests DTR/RTS false before open; never flushes or reopens. The intermediate
 rate forces a different termios configuration rather than reapplying an equal
 cached setting. Both states are checked; all received bytes remain available
 for raw capture and the unchanged initial5s/clean5s/bounded30s policy.
 This cannot prove the electrical baud/reset state; those remain hardware facts.
 """
 import serial,termios
 from m10_rf5_operator import PORTS
 from m10_rf5_serial_rx import serial_settings
 if serial.VERSION!='3.5':raise RuntimeError('Console open policy reviewed for installed pyserial3.5 only')
 class PreserveInput(serial.Serial):
  def _reset_input_buffer(self):pass  # Serial.open() in the installed3.5 calls this.
 port=PreserveInput(port=None,baudrate=57600,bytesize=8,parity='N',stopbits=1,timeout=0,xonxoff=False,rtscts=False,dsrdtr=False,exclusive=True)
 port.dtr=False;port.rts=False;port.port=PORTS[role]
 try:
  begin=time.monotonic();port.open()
  flags=termios.tcgetattr(port.fileno())
  if flags[4]!=termios.B57600 or flags[5]!=termios.B57600:raise RuntimeError('Initial57600 termios configuration not applied')
  flags[2]&=~termios.HUPCL;termios.tcsetattr(port.fileno(),termios.TCSANOW,flags)
  transition=time.monotonic();port.baudrate=115200
  serial_settings(port)
  port.m10_connection_setup=dict(policy='single_open_explicit_baud_edge_v1',role=role,
      opened_monotonic_s=begin,baud_transition_monotonic_s=transition,
      target_ready_monotonic_s=time.monotonic(),baud_sequence=[57600,115200],
      serial_opens=1,flush_calls=0,UART_TX_bytes=0,DTR_requested=False,RTS_requested=False)
  return port
 except BaseException:port.close();raise

class ConsoleInitialization:
 def __init__(self,start):
  self.start=start;self.clean_since=start;self.neutral=[];self.last_hand=None;self.locked=False;self.acknowledged=False
  self.disruptions=[]
 def disruption(self,now,role,kind):
  if self.locked or now-self.start>5:raise RuntimeError('Console corruption/reset after initial5s open transient window: '+role+'/'+kind)
  self.clean_since=now;self.neutral=[];self.last_hand=None
  self.disruptions.append(dict(monotonic_s=now,role=role,kind=kind))
 def raw(self,role,data,now):
  if bad_bytes(data):self.disruption(now,role,'corrupt_bytes')
 def line(self,role,line,now):
  if FATAL.search(line):raise RuntimeError('Unexpected board fault/reset/line recovery')
  if BOOT.search(line):
   if 'rst:' in line and 'POWERON_RESET' not in line:raise RuntimeError('Unexpected reset reason during console initialization')
   self.disruption(now,role,'boot_record')
  if role=='hand' and 'CONTROL_INPUT' in line:
   if self.locked and not re.search(r'\bcal=1\b',line):raise RuntimeError('Hand calibration lost after initialization')
   self.last_hand=now
   if HAND.search(line):self.neutral.append(now)
   else:self.neutral=[]
 def ready_to_request(self,now):
  if now-self.start>30:raise RuntimeError('Bounded30s console initialization expired; no reopen')
  fresh=[t for t in self.neutral if now-t<=2]
  if now-self.clean_since>=5 and len(fresh)>=3 and fresh[-1]-fresh[0]>=1 and now-fresh[-1]<=1:
   self.locked=True;return True
  return False
 def health(self,now):
  if self.locked and (self.last_hand is None or now-self.last_hand>2):raise RuntimeError('Hand console telemetry stale after initialization')
 def actual_ack(self,now):
  if not self.locked:raise RuntimeError('VOICE ACK before clean console initialization')
  self.health(now);self.acknowledged=True
