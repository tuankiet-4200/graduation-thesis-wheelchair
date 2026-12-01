"""Explicit inhibited-bring-up fixture, using the unchanged V5.1 PC codec.

No Wi-Fi setup, flashing or STM32 integration. Requires an explicit IP address.
This sends protocol fixtures, not user-confirmed movement commands.
"""
import argparse
import ipaddress
import json
import socket
import uuid
from voice_control.core import Command, Intent
from voice_control.pc_protocol import decode_response, encode_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, type=ipaddress.IPv4Address)
    parser.add_argument("--port", default=8765, type=int)
    parser.add_argument("--inhibited-test", required=True, action="store_true",
                        help="explicitly select non-executing V5.2 protocol fixtures")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be 1..65535")
    session = uuid.uuid4().hex
    number = 0
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.connect((str(args.host), args.port))
        sock.settimeout(.5)

        def exchange(kind, expected, **extra):
            nonlocal number
            number += 1
            request = dict(v=1, type=kind, source="VOICE", session=session, request=number, **extra)
            sock.send(encode_request(request))
            reply = decode_response(sock.recv(513))
            print(json.dumps(reply), flush=True)
            assert (reply["session"], reply["request"], reply["source"]) == (session, number, "VOICE"), "echo mismatch"
            assert (reply["authority"], reply["reason"]) == expected, "unexpected authority: abort"
            assert (reply["state"], reply["active"], reply["token"]) == ("IDLE", 0, ""), "unexpected active state: abort"
            return reply

        try:
            exchange("OPEN", ("NOT_AUTHORIZED", "INHIBITED"))
            for intent in (Intent.FORWARD, Intent.BACKWARD, Intent.TURN_LEFT, Intent.TURN_RIGHT):
                command = Command(intent, continuous=True) if intent in (Intent.FORWARD, Intent.BACKWARD) else Command(intent, angle_deg=90)
                exchange("START", ("REJECTED", "INHIBITED"), token="2" * 32, command=command.as_dict())
            exchange("KEEP", ("REJECTED", "INHIBITED"), token="2" * 32, active=2)
            exchange("CLOSE", ("CLOSED", "OK"))
        finally:
            # Restrictive, local-only STOP even after lost/unexpected responses.
            exchange("STOP", ("STOPPED", "LOCAL_ONLY"))
    print("PASS: V5.2 inhibited application responses only; no STM32/motor claim")


if __name__ == "__main__":
    main()
