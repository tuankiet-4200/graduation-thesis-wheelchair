"""Classic pcap/Ethernet IPv4 UDP reader. Files only; no sockets or device calls."""
from pathlib import Path
import ipaddress,json,struct
MAX_BYTES=64*1024*1024
DEVICE='192.168.4.1';PORT=8765
FILTER='udp and ((dst host 192.168.4.1 and dst port 8765) or (src host 192.168.4.1 and src port 8765))'
class PcapError(ValueError):pass

def header(data):
    magic={b'\xd4\xc3\xb2\xa1':('<',1000),b'\xa1\xb2\xc3\xd4':('>',1000),b'\x4d\x3c\xb2\xa1':('<',1),b'\xa1\xb2\x3c\x4d':('>',1)}
    if len(data)<24:raise PcapError('Pcap global header not complete')
    if data[:4] not in magic:raise PcapError('Unsupported pcap format')
    order,scale=magic[data[:4]];major,minor,zone,sigfigs,snaplen,link=struct.unpack(order+'HHIIII',data[4:24])
    if (major,minor,link)!=(2,4,1) or snaplen<65535:raise PcapError('Need full-snaplen Ethernet pcap2.4/DLT1 on explicit wlo1')
    return dict(byte_order=order,timestamp_fraction_ns=scale,version=[major,minor],snaplen=snaplen,linktype=link)

def frame(data):
    if len(data)<14:raise PcapError('Truncated Ethernet')
    kind=int.from_bytes(data[12:14],'big');offset=14
    for _ in range(2):
        if kind not in (0x8100,0x88a8):break
        if len(data)<offset+4:raise PcapError('Truncated VLAN')
        kind=int.from_bytes(data[offset+2:offset+4],'big');offset+=4
    if kind!=0x0800 or len(data)<offset+20:raise PcapError('Unexpected non-IPv4 traffic: filter mismatch')
    ip=data[offset:];ihl=(ip[0]&15)*4;total=int.from_bytes(ip[2:4],'big')
    if ip[0]>>4!=4 or ihl<20 or len(ip)<total or total<ihl+8:raise PcapError('Truncated/invalid IPv4')
    if int.from_bytes(ip[6:8],'big')&0x3fff:raise PcapError('Fragmented UDP not expected for bounded Voice JSON')
    if ip[9]!=17:raise PcapError('Non-UDP filter mismatch')
    src=str(ipaddress.IPv4Address(ip[12:16]));dst=str(ipaddress.IPv4Address(ip[16:20]));udp=ip[ihl:total]
    sp,dp,length,checksum=struct.unpack('!HHHH',udp[:8])
    if length<8 or length>len(udp):raise PcapError('Truncated UDP')
    if dst==DEVICE and dp==PORT:direction='PC_TO_DEVICE'
    elif src==DEVICE and sp==PORT:direction='DEVICE_TO_PC'
    else:raise PcapError('Endpoint filter mismatch')
    payload=udp[8:length];text=payload.decode('utf-8',errors='replace')
    try:value=json.loads(payload)
    except (UnicodeError,ValueError):value=None
    return dict(direction=direction,src=src,src_port=sp,dst=dst,dst_port=dp,udp_length=length,payload_hex=payload.hex(),payload_text=text,json=value,
        checksum_note='Checksum not used as admission proof; host offload can affect captured checksum fields')

def read_pcap(path,partial=False):
    with Path(path).open('rb') as f:data=f.read(MAX_BYTES+1)
    if len(data)>MAX_BYTES:raise PcapError('Capture exceeds64MiB evidence budget')
    meta=header(data);offset=24;packets=[]
    while offset<len(data):
        if len(data)-offset<16:
            if partial:break
            raise PcapError('Incomplete packet record header')
        sec,frac,incl,orig=struct.unpack_from(meta['byte_order']+'IIII',data,offset)
        if incl>meta['snaplen'] or incl>orig or frac*meta['timestamp_fraction_ns']>=1000000000:raise PcapError('Invalid packet record')
        if len(data)-offset-16<incl:
            if partial:break
            raise PcapError('Incomplete packet payload')
        if incl!=orig:raise PcapError('Packet snaplen truncation; preserve raw but no complete payload claim')
        item=frame(data[offset+16:offset+16+incl]);item.update(index=len(packets),file_offset=offset,timestamp_ns=sec*1000000000+frac*meta['timestamp_fraction_ns'],captured_length=incl,original_length=orig)
        packets.append(item);offset+=16+incl
    meta.update(bytes=len(data),complete_record_bytes=offset,pending_bytes=len(data)-offset,packet_count=len(packets))
    return meta,packets
