# Missing M10 system host cases

`python3 -B tests/m10_system/run.py --out <fresh-evidence-path>` creates a temporary
source tree from reviewed develop58669631.176 production C/H records are compared
to the actual RF4 Option C build receipt;62 PC files are compared to V3 git blobs.
It never compiles the unbuilt M10.3 obstacle candidate with a deployed label.
No target build, serial/ST-Link/USB, microphone/model, Wi-Fi or UDP socket access.

Actual UART/Core/B2/Hand publisher and RF4 STOP codec/Bridge RF core run with
modeled peripherals, acquisition and radio delivery. HAL stubs are not silicon
proof. Four freshly compiled native binaries cover two output profiles and normal/
ASan+UBSan modes. Six acceptance scenarios pass in each; two characterization
scenarios reproduce F-01 in each. Those eight successful reproductions are NOT
Voice fault-recovery PASS. Five pure fake-client/clock PC cases exercise frozen
V3 pending/pause/resume/revocation coordination and its no-mode-subscription limit.

Every run gets a fresh receipt namespace; earlier fixture/debug failures remain.
Source/runtime behavior and deadlines are unchanged. Tests deliberately advance
modeled encoders in active mode cases; they do not prove manual active VM-OFF
hardware tests fit the unchanged440ms startup Monitor. The hardware plan addresses
that physical constraint separately. F-01 correction requires review; no patch is
made here. No new system commit/push or hardware execution is implied.
