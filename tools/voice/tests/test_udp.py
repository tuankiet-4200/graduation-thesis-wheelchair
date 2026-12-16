"""Deterministic authority tests plus actual loopback UDP, no physical controllers."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import select
import socket
import subprocess
import sys
import threading
import time
import unittest
from voice_control.core import Command, Intent, Parser, Session
from voice_control.pc_protocol import (MAX_PACKET, ProtocolError, decode_request, decode_response,
                                      encode_request, encode_response)
from voice_control.fake_bridge import FakeBridge, FakeSTM32, UDPServer, LEASE_S, SESSION_S
from voice_control.udp_transport import UDPClient, UDPSink, TransportError

SID = "a" * 32
TOKEN = "b" * 32
COMMANDS = ["forward", "backward", "turn left", "turn right"]


def request(kind, rid=1, sid=SID, source="VOICE", **extra):
    return dict(v=1, type=kind, source=source, session=sid, request=rid, **extra)


class ProtocolTests(unittest.TestCase):
    def test_golden_open_and_all_commands(self):
        r = request("OPEN")
        self.assertEqual(encode_request(r),
                         b'{"request":1,"session":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","source":"VOICE","type":"OPEN","v":1}')
        for phrase in COMMANDS:
            r = request("START", 2, token=TOKEN, command=Parser().parse(phrase).as_dict())
            self.assertEqual(decode_request(encode_request(r)), r)
        self.assertEqual(decode_request(encode_request(request("STOP"))), request("STOP"))

    def test_packet_boundaries_and_bad_json(self):
        for data in (b"", b"{", b"{}", b"[1]", b"x" * (MAX_PACKET+1),
                     b'{"v":1,"v":1}', b'{"x":NaN}', b'\xff', b"["*1100+b"]"*1100):
            with self.subTest(data=data[:30]), self.assertRaises(ProtocolError):
                decode_request(data)
        data = encode_request(request("OPEN"))
        self.assertEqual(decode_request(data + b" "*(MAX_PACKET-len(data))), request("OPEN"))
        with self.assertRaises(ProtocolError):
            decode_request(data + b" "*(MAX_PACKET+1-len(data)))

    def test_headers_version_and_extra_fields(self):
        for key, value in (("v",2),("v",True),("session","0"*32),("source","STM32"),
                           ("request",True),("request",1.0),("request",0),("request",2**32),
                           ("type","MODE"),("mode","VOICE")):
            r=request("OPEN");r[key]=value
            with self.subTest(key=key,value=value), self.assertRaises(ProtocolError):
                encode_request(r)

    def test_invalid_command_payloads(self):
        for command in ({"intent":"FORWARD"},{"intent":"FORWARD","continuous":1},
                        {"intent":"FORWARD","continuous":True,"distance_mm":500},
                        {"intent":"BACKWARD","continuous":False},
                        {"intent":"TURN_LEFT","angle_deg":45},
                        {"intent":"TURN_RIGHT","angle_deg":180},
                        {"intent":"TURN_RIGHT","angle_deg":True},
                        {"intent":"STOP"},{"intent":"UNKNOWN"}):
            with self.subTest(command=command), self.assertRaises(ProtocolError):
                encode_request(request("START",2,token=TOKEN,command=command))

    def test_keep_requires_identity_and_token(self):
        for extra in ({"token":"","active":2},{"token":TOKEN,"active":True},
                      {"token":TOKEN,"active":0},{"token":TOKEN,"active":2,"command":{}}):
            with self.assertRaises(ProtocolError):
                encode_request(request("KEEP",3,**extra))

    def test_response_is_explicitly_simulated(self):
        response=FakeSTM32().response(request("STOP"),"STOPPED")
        self.assertEqual(decode_response(encode_response(response)),response)
        for key,value in (("kind","REAL"),("bridge","EXECUTED"),("status","SUCCESS"),
                          ("active",True),("token","bad"),("state","MOVING_REAL")):
            r={**response,key:value}
            with self.assertRaises(ProtocolError):
                encode_response(r)


class ControllerTests(unittest.TestCase):
    def setUp(self):
        self.now=100.0
        self.controller=FakeSTM32(clock=lambda:self.now)
        self.bridge=FakeBridge(self.controller)
        self.peer=("127.0.0.1",32100)

    def send(self,r,peer=None):
        return decode_response(self.bridge.receive(encode_request(r),peer or self.peer))

    def open(self,mode="VOICE",source="VOICE",sid=SID):
        self.controller.set_mode(mode)
        return self.send(request("OPEN",sid=sid,source=source))

    def start(self,phrase="forward",source="VOICE",mode="VOICE"):
        opened=self.open(mode,source)
        r=request("START",2,source=source,token=opened["token"] or TOKEN,
                  command=Parser().parse(phrase).as_dict())
        return r,self.send(r)

    def test_boot_off_and_wrong_source(self):
        self.assertEqual(self.controller.mode,"OFF")
        _,r=self.start(mode="OFF")
        self.assertEqual(r["reason"],"WRONG_MODE")
        self.assertIsNone(self.controller.active)
        self.controller.set_mode("HAND")
        self.assertEqual(self.send(request("START",3,token=TOKEN,command=Parser().parse("forward").as_dict()))["reason"],"WRONG_MODE")

    def test_authorized_hand_and_voice_are_mutually_exclusive(self):
        _,r=self.start(mode="HAND",source="HAND")
        self.assertEqual(r["authority"],"ACCEPTED")
        opened=self.send(request("OPEN",sid="c"*32))
        self.assertEqual(opened["authority"],"NOT_AUTHORIZED")
        self.assertEqual(self.controller.active["source"],"HAND")
        r=self.send(request("START",2,sid="c"*32,token=TOKEN,command=Parser().parse("backward").as_dict()))
        self.assertEqual(r["reason"],"WRONG_MODE")
        self.assertEqual(self.controller.execution_count,1)

    def test_all_five_commands(self):
        for i,phrase in enumerate(COMMANDS):
            sid=f"{i+1:032x}"
            self.controller.set_mode("VOICE")
            opened=self.send(request("OPEN",sid=sid))
            response=self.send(request("START",2,sid=sid,token=opened["token"],command=Parser().parse(phrase).as_dict()))
            self.assertEqual(response["authority"],"ACCEPTED")
            self.assertEqual(self.controller.active["command"],Parser().parse(phrase).as_dict())
            stopped=self.send(request("STOP",3,sid=sid))
            self.assertEqual(stopped["authority"],"STOPPED")
            self.assertIsNone(self.controller.active)
        self.assertEqual(self.controller.execution_count,4)

    def test_mode_change_revokes_and_requires_fresh_authorization(self):
        _,r=self.start()
        old=r["token"]
        self.controller.set_mode("HAND")
        self.assertIsNone(self.controller.active)
        self.controller.set_mode("VOICE")
        r=self.send(request("START",3,token=old,command=Parser().parse("forward").as_dict()))
        self.assertEqual(r["reason"],"STALE_AUTHORIZATION")
        self.assertEqual(self.controller.execution_count,1)
        opened=self.send(request("OPEN",sid="d"*32))
        r=self.send(request("START",2,sid="d"*32,token=opened["token"],command=Parser().parse("backward").as_dict()))
        self.assertEqual(r["authority"],"ACCEPTED")

    def test_duplicate_and_reused_id_do_not_repeat(self):
        sent,r=self.start("turn left")
        deadline=self.controller.active["deadline"]
        self.now+=0.1
        self.assertEqual(self.send(sent)["reason"],"DUPLICATE")
        changed={**sent,"command":Parser().parse("turn right").as_dict()}
        self.assertEqual(self.send(changed)["reason"],"ID_REUSE")
        self.assertEqual(self.controller.execution_count,1)
        self.assertEqual(self.controller.active["deadline"],deadline)
        self.assertEqual(self.send(request("KEEP",4,active=2,token=r["token"]))["authority"],"CONTINUING")
        self.assertEqual(self.send(request("KEEP",3,active=2,token=r["token"]))["reason"],"STALE_REQUEST")

    def test_keep_never_starts_or_changes_a_target(self):
        opened=self.open()
        r=self.send(request("KEEP",2,active=9,token=opened["token"]))
        self.assertEqual(r["reason"],"NO_MATCHING_ACTIVE_REQUEST")
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.controller.execution_count,0)

    def test_missing_keep_timeout_and_no_cached_restart(self):
        _,started=self.start()
        self.now+=LEASE_S
        self.controller.poll()
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.controller.last_revocation,"FRESHNESS_TIMEOUT")
        r=self.send(request("KEEP",3,active=2,token=started["token"]))
        self.assertEqual(r["status"],"REJECT")
        self.assertEqual(self.controller.execution_count,1)

    def test_invalid_keep_does_not_extend_deadline(self):
        _,r=self.start()
        deadline=self.controller.active["deadline"]
        self.now+=0.4
        for rid,active,token in ((3,2,TOKEN),(4,999,r["token"])):
            self.assertEqual(self.send(request("KEEP",rid,active=active,token=token))["status"],"REJECT")
        self.assertEqual(self.controller.active["deadline"],deadline)
        self.now=deadline
        self.controller.poll()
        self.assertIsNone(self.controller.active)

    def test_delayed_keep_is_anchored_to_token_issue_time(self):
        _,r=self.start()
        self.now+=0.49
        r=self.send(request("KEEP",3,active=2,token=r["token"]))
        self.assertEqual(r["authority"],"CONTINUING")
        self.assertEqual(self.controller.active["deadline"],100.5)
        self.now=100.5
        self.controller.poll()
        self.assertIsNone(self.controller.active)

    def test_old_token_cannot_refresh(self):
        _,r=self.start()
        self.now+=0.1
        good=self.send(request("KEEP",3,active=2,token=r["token"]))
        deadline=self.controller.active["deadline"]
        self.assertNotEqual(good["token"],r["token"])
        self.assertEqual(self.send(request("KEEP",4,active=2,token=r["token"]))["reason"],"STALE_AUTHORIZATION")
        self.assertEqual(self.controller.active["deadline"],deadline)

    def test_expired_session_and_replayed_open(self):
        self.open()
        self.now+=SESSION_S
        self.assertEqual(self.send(request("START",2,token=TOKEN,command=Parser().parse("forward").as_dict()))["reason"],"STALE_SESSION")
        self.assertEqual(self.send(request("OPEN"))["reason"],"DUPLICATE")
        self.send(request("OPEN",sid="e"*32))
        self.assertEqual(self.send(request("OPEN"))["reason"],"STALE_SESSION")

    def test_stop_cancels_active_and_authorization(self):
        _,started=self.start()
        # Restrictive STOP works even without the current session/selected source.
        r=self.send(request("STOP",sid="f"*32,source="HAND"))
        self.assertEqual(r["authority"],"STOPPED")
        self.assertIsNone(self.controller.active)
        r=self.send(request("START",3,token=started["token"],command=Parser().parse("forward").as_dict()))
        self.assertEqual(r["reason"],"STALE_AUTHORIZATION")

    def test_bridge_restart_invalidates_session(self):
        _,r=self.start()
        self.bridge.restart()
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.send(request("KEEP",3,active=2,token=r["token"]))["status"],"REJECT")
        self.assertEqual(self.send(request("OPEN"))["reason"],"STALE_SESSION")

    def test_controller_restart_boots_off(self):
        _,r=self.start()
        self.controller.restart()
        self.assertEqual(self.controller.mode,"OFF")
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.send(request("KEEP",3,active=2,token=r["token"]))["reason"],"STALE_SESSION")
        opened=self.send(request("OPEN",sid="1"*32))
        self.assertEqual(opened["authority"],"NOT_AUTHORIZED")

    def test_new_session_stops_without_replay(self):
        self.start()
        opened=self.send(request("OPEN",sid="2"*32))
        self.assertEqual(opened["authority"],"AUTHORIZED")
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.controller.execution_count,1)

    def test_turn_keep_and_completion_execute_only_once(self):
        original,r=self.start("turn right")
        self.now+=0.1
        r=self.send(request("KEEP",3,active=2,token=r["token"]))
        self.assertEqual(self.controller.execution_count,1)
        self.assertTrue(self.controller.complete_turn())
        self.assertEqual(self.send(original)["reason"],"DUPLICATE")
        self.assertEqual(self.send(request("KEEP",4,active=2,token=r["token"]))["status"],"REJECT")
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.controller.execution_count,1)

    def test_bridge_validates_before_forwarding_and_binds_peer(self):
        for packet in (b"{",b"x"*(MAX_PACKET+1)):
            self.assertIsNone(self.bridge.receive(packet,self.peer))
        bad=request("START",2,token=TOKEN,command={"intent":"FLY"})
        response=decode_response(self.bridge.receive(json.dumps(bad).encode(),self.peer))
        self.assertEqual(response["reason"],"BAD_PACKET")
        self.assertEqual(self.bridge.forwarded,0)
        self.open()
        r=self.send(request("START",2,token=self.controller.bindings["VOICE"].token,
                            command=Parser().parse("forward").as_dict()),("127.0.0.1",32101))
        self.assertEqual(r["reason"],"PEER_MISMATCH")
        self.assertIsNone(self.controller.active)

    def test_controller_revalidates_direct_input(self):
        self.open()
        malformed=request("START",2,token=TOKEN,command={"intent":"TURN_LEFT","angle_deg":45})
        with self.assertRaises(ProtocolError):
            self.controller.handle(malformed)
        self.assertEqual(self.controller.execution_count,0)

    def test_close_revokes(self):
        self.start()
        self.assertEqual(self.send(request("CLOSE",3))["authority"],"CLOSED")
        self.assertIsNone(self.controller.active)
        self.assertEqual(self.send(request("OPEN"))["reason"],"STALE_SESSION")


@contextmanager
def running_server(mode="VOICE"):
    controller=FakeSTM32();controller.set_mode(mode)
    server=UDPServer(port=0,bridge=FakeBridge(controller))
    stop=threading.Event()
    thread=threading.Thread(target=server.serve,args=(stop,))
    thread.start()
    try:
        yield server
    finally:
        stop.set();thread.join(2);server.close()
        if thread.is_alive():
            raise AssertionError("UDP server failed to stop")


def wait_for(predicate):
    deadline=time.monotonic()+1
    while not predicate() and time.monotonic()<deadline:
        time.sleep(0.005)
    if not predicate():
        raise AssertionError("condition not observed")


class UDPTests(unittest.TestCase):
    def test_real_udp_confirmation_boundary_all_commands(self):
        with running_server() as server:
            for phrase in COMMANDS:
                client=UDPClient(*server.address,timeout=0.2)
                s=Session(sink=UDPSink(client))
                before=server.bridge.received
                s.recognize(phrase)
                self.assertEqual(server.bridge.received,before)
                self.assertEqual(server.bridge.controller.execution_count,COMMANDS.index(phrase))
                self.assertTrue(s.confirm(s.pending_id),s.error)
                self.assertEqual(s.sink.events[-1]["authority"],"ACCEPTED")
                self.assertEqual(client.keep()["authority"],"CONTINUING")
                s.stop()
                self.assertEqual(s.sink.events[-1]["authority"],"STOPPED")
                client.close()

    def test_off_hand_reject_voice(self):
        for mode in ("OFF","HAND"):
            with running_server(mode) as server:
                client=UDPClient(*server.address,timeout=0.2)
                try:
                    s=Session(sink=UDPSink(client));s.recognize("forward")
                    self.assertFalse(s.confirm(s.pending_id))
                    self.assertEqual(client.state,"REJECTED")
                    self.assertEqual(server.bridge.controller.execution_count,0)
                finally: client.close()

    def test_stop_without_open_or_confirmation(self):
        with running_server("OFF") as server:
            client=UDPClient(*server.address,timeout=0.2)
            try:
                s=Session(sink=UDPSink(client));s.recognize("stop")
                self.assertEqual(s.state,"MOCK_OUTPUT")
                self.assertEqual(client.request,1)
                self.assertEqual(s.sink.events[-1]["authority"],"STOPPED")
            finally: client.close()

    def test_cancel_and_expired_confirmation_send_no_packet(self):
        with running_server() as server:
            client=UDPClient(*server.address,timeout=0.2)
            try:
                now=[0.0];s=Session(sink=UDPSink(client),clock=lambda:now[0])
                s.recognize("forward");s.cancel();self.assertFalse(s.confirm(s.pending_id))
                s.recognize("backward");now[0]=10;self.assertFalse(s.confirm(s.pending_id))
                self.assertEqual(server.bridge.received,0)
                self.assertIsNone(client.socket)
            finally: client.close()

    def test_lost_start_response_is_uncertain_and_no_replay(self):
        with running_server() as server:
            client=UDPClient(*server.address,timeout=0.05)
            try:
                client.open();server.drop_responses=1
                with self.assertRaises(TransportError):
                    client.start(Parser().parse("forward"))
                self.assertEqual(client.state,"UNCERTAIN")
                wait_for(lambda:server.bridge.controller.active is None)
                self.assertEqual(server.bridge.controller.execution_count,1)
                old=client.session
                client.reconnect()
                self.assertNotEqual(client.session,old)
                self.assertEqual(client.state,"READY")
                self.assertIsNone(server.bridge.controller.active)
                self.assertEqual(server.bridge.controller.execution_count,1)
            finally: client.close()

    def test_absent_peer_is_uncertain_never_success(self):
        sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM);sock.bind(("127.0.0.1",0))
        client=UDPClient(*sock.getsockname(),timeout=0.03)
        try:
            s=Session(sink=UDPSink(client));s.recognize("forward")
            self.assertFalse(s.confirm(s.pending_id))
            self.assertEqual(s.state,"ERROR")
            self.assertEqual(client.state,"UNCERTAIN")
            self.assertEqual(s.sink.events[-1]["authority"],"NOT_CONFIRMED")
        finally: client.close();sock.close()

    def test_lost_keep_response_revokes_without_retry(self):
        with running_server() as server:
            client=UDPClient(*server.address,timeout=0.05)
            try:
                client.start(Parser().parse("forward"));server.drop_responses=1
                with self.assertRaises(TransportError): client.keep()
                self.assertEqual(client.state,"UNCERTAIN")
                wait_for(lambda:server.bridge.controller.active is None)
                self.assertEqual(server.bridge.controller.execution_count,1)
                with self.assertRaises(TransportError): client.keep()
            finally: client.close()

    def test_stop_available_at_request_counter_exhaustion(self):
        with running_server() as server:
            client=UDPClient(*server.address,timeout=0.2)
            try:
                client.request=0xffffffff
                self.assertEqual(client.stop()["authority"],"STOPPED")
            finally: client.close()

    def test_socket_shutdown_stops_motion(self):
        with running_server() as server:
            client=UDPClient(*server.address,timeout=0.2)
            client.start(Parser().parse("backward"));client.close()
            wait_for(lambda:server.bridge.controller.active is None)
            self.assertIsNone(client.socket)

    def test_oversized_real_datagram_dropped(self):
        with running_server() as server:
            sock=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
            try:
                sock.sendto(b"x"*2000,server.address)
                wait_for(lambda:server.bridge.malformed==1)
                self.assertEqual(server.bridge.forwarded,0)
            finally: sock.close()

    def test_two_process_text_cli_e2e(self):
        env={**os.environ,"PYTHONPATH":str(Path(__file__).resolve().parents[1]),"PYTHONDONTWRITEBYTECODE":"1"}
        server=subprocess.Popen([sys.executable,"-B","-m","voice_control.fake_bridge","--port","0","--mode","VOICE"],
                                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
        try:
            self.assertTrue(select.select([server.stdout],[],[],3)[0],"fake server startup deadline")
            first=server.stdout.readline()
            header=json.loads(first)
            self.assertEqual(header["boot_mode"],"OFF")
            host,port=header["endpoint"]
            client=subprocess.run([sys.executable,"-B","-m","voice_control","--text","Forward.","--udp",f"{host}:{port}"],
                                  input="/confirm 1\n/stop\n",capture_output=True,text=True,timeout=5,env=env)
            self.assertEqual(client.returncode,0,client.stdout+client.stderr)
            self.assertIn('"authority": "ACCEPTED"',client.stdout)
            result=json.loads(client.stdout.splitlines()[-1])
            self.assertEqual(result["transport_state"],"STOPPED")
            self.assertEqual(result["outputs"][-1]["authority"],"STOPPED")
            self.assertTrue(all(e["kind"]=="MOCK_ONLY" for e in result["outputs"]))
        finally:
            try: server.communicate("/quit\n",timeout=2)
            except (subprocess.TimeoutExpired,BrokenPipeError): server.kill();server.communicate()

    def test_two_process_cli_keep_observes_mode_change(self):
        env={**os.environ,"PYTHONPATH":str(Path(__file__).resolve().parents[1]),"PYTHONDONTWRITEBYTECODE":"1"}
        server=subprocess.Popen([sys.executable,"-B","-m","voice_control.fake_bridge","--port","0","--mode","VOICE"],
                                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
        child=None
        try:
            self.assertTrue(select.select([server.stdout],[],[],3)[0])
            host,port=json.loads(server.stdout.readline())["endpoint"]
            child=subprocess.Popen([sys.executable,"-B","-m","voice_control","--text","Backward.","--udp",f"{host}:{port}"],
                                   stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env)
            timer=threading.Timer(5,child.kill);timer.start()
            lines=[]
            try:
                for line in child.stdout:
                    lines.append(line)
                    if line.startswith("PENDING_CONFIRMATION:"):
                        child.stdin.write("/confirm 1\n");child.stdin.flush()
                    if line.startswith("UDP MOCK_ONLY ACTIVE:"):
                        server.stdin.write("/mode OFF\n");server.stdin.flush()
                self.assertEqual(child.wait(),2,"".join(lines))
                result=json.loads(lines[-1])
                self.assertEqual(result["state"],"ERROR")
                self.assertEqual(result["transport_state"],"REJECTED")
                self.assertEqual(result["outputs"][-1]["authority"],"NOT_CONFIRMED")
                self.assertIn("WRONG_MODE",result["error"])
            finally: timer.cancel()
        finally:
            if child:
                if child.poll() is None:child.kill()
                child.wait();child.stdin.close();child.stdout.close()
            try: server.communicate("/quit\n",timeout=2)
            except (subprocess.TimeoutExpired,BrokenPipeError): server.kill();server.communicate()


if __name__ == "__main__":
    unittest.main()
