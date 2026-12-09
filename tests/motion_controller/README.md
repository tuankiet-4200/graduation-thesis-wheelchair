# M7.3C portable motion supervisor (host only)

Run `make -B -C tests/motion_controller test` and `sanitize` from repository root.
Normal target also runs read-only `check_isolation.py` for all19 existing profiles.
ASan/UBSan/float-cast-overflow; no HAL/output adapter or powered operation.

Tests cover safe boot, four intent signs, explicit ARM/START/STOP, deadline/lease,
relative unwrapped90° goals, crossing/coasting/final overshoot, bounded settling,
STOP/revoke/invalid-feedback priority, repeated START/reversal rejection,
explicit fault recovery and generation/request watermarks across clock/ID wraps.
Single-wheel and one-count-only pivots fail the per-wheel contribution rule.
Asymmetric geometry tests use100% contribution; default50% boundary is tested.
A synthetic Gen9-like continuous-forward replay has A/right stationary and
B/left moving with fault flags0; it times out safely, but does NOT detect the
startup fault early, identify the real cause or constitute hardware evidence.
Existing PI instances are exercised with Kp4/Ki10/cap200 and sign+1 speed input.

Default software policy: max run4000ms; fixed authorization deadline≤5000ms;
stationary200ms of fresh samples, zero acquisition deltas and zero measured RPM;
settle timeout1000ms. These values are provisional unloaded bench policy,
not experimentally validated physical stopping limits. Tests mostly use synthetic
speed results; the separate pipeline case calls existing speed and PI modules.
Fixture track.172m and asymmetric track.16m are synthetic, never deployed values.

No controller output can move hardware here. A future owner must force output off
before external STOP handling, update/get speed at the SAME now timestamp,
apply lifecycle once per new run generation, and recheck restrictions before apply.
A stalled main loop is not physically protected by a host-only deadline check.
