#!/usr/bin/env python3
"""Loopback-only UDPv2 vehicle simulator using the existing production C fixture.

UART, encoders, motors and time service are simulated. B_LITE_DEVICE packets are
needed by the real PC app; they never imply physical STM32 acceptance here.
"""
import argparse
from collections import OrderedDict
import ctypes
import json
from pathlib import Path
import select
import shutil
import socket
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


class LaptopBridge:
    def __init__(self, fixture, port=8765):
        self.directory = tempfile.TemporaryDirectory(prefix='voice-laptop-bridge-')
        try:
            path = Path(self.directory.name)/'fixture.so'
            shutil.copyfile(fixture, path)
            self.lib = ctypes.CDLL(str(path))
            self.lib.vs_receive.argtypes = (ctypes.c_char_p, ctypes.c_size_t,
                                            ctypes.c_char_p, ctypes.c_size_t)
            self.lib.vs_receive.restype = ctypes.c_size_t
            self.lib.vs_poll.argtypes = (ctypes.c_char_p, ctypes.c_size_t)
            self.lib.vs_poll.restype = ctypes.c_size_t
            self.lib.vs_init(2000000)
            self.tick = self.lib.vs_time()
            self.initial_tick = self.tick
            self.base = time.monotonic()
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.bind(('127.0.0.1', port))
            self.address = self.socket.getsockname()
            self.peers = OrderedDict()
        except BaseException:
            if hasattr(self, 'socket'):
                self.socket.close()
            self.directory.cleanup()
            raise

    def snapshot(self):
        return dict(kind='LAPTOP_SIMULATED', starts=self.lib.vs_starts(),
                    authorized=self.lib.vs_authorized(), output=self.lib.vs_output(),
                    fault=self.lib.vs_fault(), ccr=self.lib.vs_ccr())

    def reply(self, raw):
        message = json.loads(raw)
        peer = self.peers.get(message['session'])
        if peer:
            self.socket.sendto(raw, peer)
        return message

    def step(self):
        target = int((time.monotonic()-self.base)*1000)
        while self.tick < self.initial_tick+target:
            self.tick += 1
            self.lib.vs_tick(self.tick)
        out = ctypes.create_string_buffer(513)
        for _ in range(16):
            n = self.lib.vs_poll(out, len(out))
            if not n:
                break
            self.reply(out.raw[:n])
        if select.select([self.socket], [], [], .001)[0]:
            raw, peer = self.socket.recvfrom(513)
            try:
                request = json.loads(raw)
                session = request['session']
                if not isinstance(session, str) or len(session) != 32:
                    return
                if session in self.peers and self.peers[session] != peer:
                    return
                if session not in self.peers and request.get('type') not in ('ARM', 'STOP'):
                    return
                self.peers[session] = peer
                self.peers.move_to_end(session)
                while len(self.peers) > 16:
                    self.peers.popitem(last=False)
            except (ValueError, KeyError, TypeError):
                return
            n = self.lib.vs_receive(raw, len(raw), out, len(out))
            if n:
                self.reply(out.raw[:n])

    def close(self):
        # Stop simulated authority before teardown, even if the app disappeared.
        self.lib.vs_hand_stop()
        self.lib.vs_tick(self.tick+1)
        self.socket.close()
        self.directory.cleanup()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fixture', type=Path, default=ROOT/'tests/icr_lite/build/voice_laptop/voice_session_1.so')
    p.add_argument('--port', type=int, default=8765)
    p.add_argument('--seconds', type=int, default=600)
    args = p.parse_args()
    if not 0 <= args.port <= 65535 or not 1 <= args.seconds <= 3600:
        p.error('port must be 0..65535, seconds 1..3600')
    bridge = LaptopBridge(args.fixture, args.port)
    print(json.dumps(dict(event='READY', endpoint=bridge.address, **bridge.snapshot())), flush=True)
    try:
        deadline = time.monotonic()+args.seconds
        previous = None
        while time.monotonic() < deadline:
            bridge.step()
            status = bridge.snapshot()
            state = (status['starts'], status['authorized'], status['fault'])
            if state != previous:
                print(json.dumps(dict(event='STATE', **status)), flush=True)
                previous = state
    except KeyboardInterrupt:
        pass
    finally:
        bridge.close()
        print(json.dumps(dict(event='CLOSED', **bridge.snapshot())), flush=True)


if __name__ == '__main__':
    main()
