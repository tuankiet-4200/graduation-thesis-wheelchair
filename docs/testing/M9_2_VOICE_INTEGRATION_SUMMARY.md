**17December current state:** reviewed integration merged locally into develop
at5757e4af644f5f14102efea3b86b8dbd51677005, no push/main merge.
[Merge/preservation/test closeout](M9_2_VOICE_DEVELOP_MERGE_CLOSEOUT.md),
[mandatory M10 work versus optional optimization](M10_COMPLETION_PLAN.md).
Pending-merge instructions below retain their historical review scope; raw
functional verdicts and limitations remain unchanged.

**17December operator acceptance recorded:** unloaded-wheel Forward, Backward,
Left, Right and active spoken STOP functional scopes accepted as documented.
Raw campaigns remain ABORT/FAIL where recorded; no repetition for clean verdict.
Selective local Git integration is on review branch only, develop merge pending:
[branch review](M9_2_VOICE_GIT_INTEGRATION_REVIEW.md).

# M9.2 Voice integration —16December scoped functional summary

**English Voice V3 → explicit confirmation → UDPv2/Bridge → central motion is
functionally verified for all four directions on a secured, unloaded raised-wheel
fixture. Active spoken STOP is independently supported for Forward and Backward.**
This is not whole-system safety, communication reliability, loaded/ground motion
or physical90-degree turning acceptance. Original failed campaigns remain failures.
Do not repeat completed direction tests just to obtain a clean campaign result.

## Evidence supporting each scope

All session names below are under
`docs/testing/evidence/B_LITE/hardware/m9_2_voice/`.

| Scope | Session / supported result | Original overall status and limits |
|---|---|---|
| Text VM-OFF logical chain | text_vmoff_20261216_01: one confirmed Forward; ARM→START/ACCEPTED→KEEP→200ms timer STOP; settled output-off | Scoped logical PASS; raw operator-interrupted capture retained. No microphone/motor acceptance |
| Spoken VM-OFF chain | spoken_indoor_v3_vmoff_20261216_01: READY, pending/cancel STOP, idle STOP, one confirmed Forward+timer STOP,495 samples | Scoped VM-OFF functional support; raw planned Ctrl+C retained |
| Physical Forward + active spoken STOP | powered_spoken_stop_v3_20261216_01: gen5,+30/+30RPM;11325026→11327697=2671ms; genuine active speech Stop→STOPPED11327703, preceding proof expiry/RUN_LIMIT; physical motors rotate/stop per operator | Campaign ABORT due fixed capture budget; C4 incomplete.969 samples and223s settled tail support function separately |
| Physical Backward + active spoken STOP | powered_remaining_directions_v3_20261216_01: gen6,−30/−30RPM;13162234→13164609=2375ms; ASR Stop→STOPPED13164616 before proof expiry/RUN_LIMIT; operator reports correct Backward/stop,7s gate PASS | Campaign ABORT on following Left startup calibration rejection;301 samples; no Left/Right START there |
| Physical Left + central completion | powered_turns_feedback_once_20261216_01: gen2,+30/−30RPM;4484167→4486097=1930ms; actual COMPLETED4486110; correct wheel directions per operator | Campaign ABORT at final supervisor; raw function independently supported |
| Physical Right + central completion | Same persistent microphone campaign: gen3,−30/+30RPM;4539912→4541833=1921ms; actual COMPLETED4541867; pause/independent settled/manual resume before Right | Same ABORT;53 final settled samples16.327s; C4/result markers incomplete |

The first powered Forward session powered_voice_v3_20261216_01 also has operator
Forward observation and central4s LIMIT, followed by prohibited repeated START
and guard ABORT. It remains ABORT and is not the evidence for active spoken STOP.
The subsequent focused STOP evidence is sufficient; no repetition is required.

Detailed retained closeouts:

- [Text logical transport](B_LITE_VOICE_TEXT_VM_OFF_CLOSEOUT.md).
- [Spoken VM-OFF](B_LITE_VOICE_SPOKEN_VM_OFF_CLOSEOUT.md).
- [Powered Forward and active spoken STOP](B_LITE_VOICE_POWERED_SPOKEN_STOP_CLOSEOUT.md).
- [Powered Backward and Left startup diagnostics](B_LITE_VOICE_POWERED_BACKWARD_CLOSEOUT.md).
- [Powered Left/Right, packets and final failures](B_LITE_VOICE_POWERED_TURNS_CLOSEOUT.md).
- [Previous feedback silence incident](B_LITE_VOICE_TURN_FEEDBACK_SILENCE_REVIEW.md).

## Retained implementation and limitations

Keep deployed RF4: Hand772608/f5dfbd47…, Bridge811344/d17b2971…,
STM32 OptionC38092/1bfef681… and PC indoor V3854c032c/demo-voice-pc-indoor-v3.
All62 pinned PC files unchanged, including bounded indoor calibration, DC/
saturation rejection, startup/inference deadlines, restrictive STOP priority,
confirmation, fail-closed workers and transport. Communication guards,4s motion
cap, Monitor/watchdogs and independent physical cutoff remain mandatory. No
automatic movement restart. V1/V2/V3 tags and archives remain preserved.

V3 historical203/203 software tests and seven retained PCM utterances (including
three STOP) remain software/fixture evidence. Actual microphone startup and
functional commands are now supported within the sessions above. Neither a
single recording nor these manual trials establish statistical ASR/STOP latency
or startup reliability. Left calibration previously rejected measured required
threshold0.0219309 above unchanged0.020 cap, with DC within bounds; physical source
of audio energy remains unisolated. Latest idle2s inference timeout recovered
once under V3 rules; several nonmatching/incomplete utterances were rejected.
No further VAD optimization or blind timeout increase is justified by this review.

Communication reliability remains limited. Prior148ms central-feedback-silence
UNCERTAIN is unresolved at UDP/Bridge/PC boundary; later successful packet gaps
do not repair its unknown cause. Latest soft+2 are proven post-completion
expiries, not active communication failures. Current function can be closed
without claiming reliability or commissioning an additional diagnostic campaign.

Two host tooling defects remain: persistent-turn supervisor misses actual idle
timeout event names and rejects its cumulative recovered count only on shutdown;
recorder classifies cleanup GNU timeout124 as non-normal without signal/monotonic
provenance. Original ABORT, actual PC−2, recorder124, missing Right result/C4 and
unknown physical VM-disconnection timestamp remain recorded. Any later tooling
correction must be separately reviewed/tested, leaving consumed evidence immutable.

No rider/ground testing, measured90deg body angle/traction, standalone operation,
obstacle coverage, complete cross-source/communication-loss/fault-injection safety
matrix, statistical reliability or whole B2 safety acceptance follows. Continue
to treat independent cutoff and secured fixture as necessary controls. VM stays
physically disconnected; no further powered campaign is proposed here.

Next work is [selective Git integration review](M9_2_VOICE_GIT_INTEGRATION_PROPOSAL.md),
with source, tests, documentation and raw success/failure evidence separated from
generated executables/models and temporary outputs. No commit, merge or push has
been performed for this closeout.
