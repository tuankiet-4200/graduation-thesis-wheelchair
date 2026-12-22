"""Read-only actual central status; separate nonce, never refreshes motion health."""
import json
import secrets
import socket
import time
from .pc_protocol import _load, _dump, ProtocolError


def validate_control(r, session, request, operation='QUERY_STATUS'):
    keys={'v','kind','session','request','type','status','reason','mode','state','epoch','report',
          'stationary','output_off','authority','fault','hand_released'}
    if (not isinstance(r,dict) or set(r)!=keys or r['v']!=2 or r['kind']!='B_LITE_CONTROL' or
        r['session']!=session or r['request']!=request or r['type']!=operation or
        r['status'] not in ('ACK','REJECT') or r['mode'] not in ('HAND','VOICE','OFF','UNKNOWN') or
        r['state'] not in ('IDLE','ACTIVE','FAULT','UNKNOWN') or
        not isinstance(r['epoch'],str) or len(r['epoch'])!=16 or any(c not in '0123456789abcdef' for c in r['epoch']) or
        type(r['report']) is not int or not 0<=r['report']<=0xffffffff or
        any(type(r[k]) is not bool for k in ('stationary','output_off','authority','fault','hand_released'))):
        raise ProtocolError('Invalid central control/status response')
    return r


class ControlClient:
    def __init__(self,host='192.168.4.1',port=8765,timeout=.15):
        self.host,self.port,self.timeout=host,port,timeout
        self.session=secrets.token_hex(16);self.request=0;self.sock=None;self.pending=None
        self.last=None;self.last_at=0.;self.due=0.
    def _socket(self):
        if self.sock is None:
            self.sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);self.sock.connect((self.host,self.port));self.sock.setblocking(False)
        return self.sock
    def poll(self,now=None,send=True):
        now=time.monotonic() if now is None else now
        if self.pending and now>=self.pending[1]:self.pending=None;self.last=None
        for _ in range(8):
            if self.sock is None:break
            try:raw=self.sock.recv(513)
            except BlockingIOError:break
            if not self.pending:continue
            try:r=validate_control(_load(raw),self.session,self.pending[0])
            except ProtocolError:continue
            self.pending=None
            self.last=r if r['status']=='ACK' else None;self.last_at=now
        if send and not self.pending and now>=self.due:
            self.request+=1
            if self.request>0xffffffff:raise ProtocolError('Status request counter exhausted')
            self._socket().send(_dump(dict(v=2,type='QUERY_STATUS',source='VOICE',session=self.session,request=self.request)))
            self.pending=(self.request,now+self.timeout);self.due=now+.5
        return self.last if self.last is not None and now-self.last_at<1 else None
    def query(self):
        deadline=time.monotonic()+self.timeout+.01
        while time.monotonic()<deadline:
            r=self.poll()
            if r:return r
            time.sleep(.002)
        raise ProtocolError('Actual central status unavailable; no STOP polling/retry')
    def close(self):
        if self.sock:self.sock.close();self.sock=None
