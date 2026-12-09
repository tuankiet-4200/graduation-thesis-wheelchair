# M7.3B wheel odometry (host only)

Run `make -B -C tests/wheel_odometry test` and `sanitize` from repository root.
ASan/UBSan/float-cast-overflow; no hardware or deployment geometry.

Tests cover equal/opposite/unequal and asymmetric measured displacement,
unwrapped multiple turns, reference/reset, duplicate and stale/order/gap/epoch/
delta errors, checked int64 arithmetic and finite/precision accumulation,
actual existing encoder_count 16/32-bit wraps/half-range, and100000 paired samples.
Synthetic common fixture: D=.043m, CPR=1400, b=.172m (not measured hardware).

Small analytic tests use absolute1e-12 + relative1e-9 tolerance. Long accumulated
reference uses the same stated bound relative to total distance, not a physical
position accuracy criterion. Results count CHECK executions, not unique coverage.
Odometry does not integrate RPM or speed-estimator overlapping window deltas.
A failed stream remains invalid until explicit fresh re-reference; reset means
new local zero, not physical calibration. No planar x/y or slip measurement.
