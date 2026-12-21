# MODE_WAIT software verification — 21 December

Software/mock PASS only; operator UX result is pending. No hardware operations,
firmware compilation, timing change, commit or push. Current code hashes/results:
`verification.json`. `before.json` +local before_*.py preserve task entry source.
`retained_fixture.json` extracts original confirm11 and prior ACTIVE UNCERTAIN with
source SHA256; originals and verified normal-pair archive are unchanged. No raw
exit/ABORT status rewritten. New tests use this compact tracked fixture.

Focused reproduction (no hardware):

```bash
PYTHONPATH=tools/voice:tools/voice/tests /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -m unittest test_mode_wait test_interactive test_udp.ProtocolTests test_feedback_retained test_ready_launcher -v
M92_VOICE_ROOT="$PWD" M92_SESSION_FIXTURE_DIR="$PWD/docs/testing/evidence/M10_VOICE_TERMINAL_FIX/software_20261221_01/host_rf5_v2" PYTHONPATH=tools/voice:tests/icr_lite /home/kietnt/.espressif/python_env/idf5.4_py3.14_env/bin/python -B -m unittest test_voice_session.VoiceSessionTests.test_OFF_and_HAND_exclude_Voice_ARM test_voice_session.VoiceSessionTests.test_ARM_alone_never_moves_and_expires_500ms test_voice_session.VoiceSessionTests.test_close_invalidates_unused_ARM_nonce test_voice_session.VoiceSessionTests.test_stationary_mode_roundtrips_require_new_confirmed_session_and_reject_old_source -v
```

Native fixtures already exist locally/in the verified operational archive; use
established restore procedure on another checkout, do not let tests rebuild target
firmware. These are cached executable checks, not newly built verification.
The wrapper uses existing normal mic application. See M10_VOICE_MODE_WAIT_VI.md
for the short operator procedure and staged checkpoint/HAND follow-up decision.
