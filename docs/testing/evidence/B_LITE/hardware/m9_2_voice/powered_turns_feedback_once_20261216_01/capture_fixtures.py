"""Synthetic pcap fixtures ONLY; never opens sockets or an interface."""
import ipaddress,json,struct

def global_header():return b'\xd4\xc3\xb2\xa1'+struct.pack('<HHIIII',2,4,0,0,262144,1)
def packet_record(value,direction,ns):
    src,dst,sp,dp=('192.168.4.2','192.168.4.1',40000,8765) if direction=='PC_TO_DEVICE' else ('192.168.4.1','192.168.4.2',8765,40000)
    payload=json.dumps(value,separators=(',',':')).encode();udp=struct.pack('!HHHH',sp,dp,len(payload)+8,0)+payload
    ip=bytearray(20);ip[0]=0x45;ip[2:4]=struct.pack('!H',len(udp)+20);ip[8]=64;ip[9]=17;ip[12:16]=ipaddress.IPv4Address(src).packed;ip[16:20]=ipaddress.IPv4Address(dst).packed
    frame=b'\0'*12+b'\x08\x00'+bytes(ip)+udp
    return struct.pack('<IIII',ns//1000000000,(ns%1000000000)//1000,len(frame),len(frame))+frame

def stop_pair():
    request=dict(v=2,type='STOP',source='VOICE',session='1'*32,request=1)
    reply=dict(v=2,kind='B_LITE_DEVICE',bridge='RECEIVED',session='1'*32,request=1,source='VOICE',status='ACK',authority='STOPPED',reason='OK',mode='VOICE',state='IDLE',active=0,token='',epoch='1'*16,elapsed=0,report=100)
    return request,reply
