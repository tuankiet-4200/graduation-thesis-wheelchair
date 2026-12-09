# M7.3B normalization and differential drive (host only)

Run `make -B -C tests/differential_drive test` and `sanitize` from repository root.
C11, strict warnings as errors; ASan/UBSan/float-cast-overflow, no HAL/probe.

Synthetic fixture only: D_R=D_L=0.043m, CPR=1400, track=0.172m. The track is
NOT a measured/deployed geometry value. No geometry defaults in the firmware core.
Tests cover all demo signs/STOP, positive/negative int64/int32 normalization,
invalid paired metadata, actual existing speed estimator with sign+1/+1,
invalid geometry/numerics, proportional two-wheel limiting and10000 twist cases.
The normalizer accepts RAW electrical samples only. Its normalized output goes
to speed with sign+1; applying the normalizer twice is a caller convention error,
not a detectable electrical auto-calibration. Existing wheel_speed_defaults
A−1/B+1 remain unchanged and are tested independently.
Targets are math references, never hardware/Grant authority. No physical claim.
