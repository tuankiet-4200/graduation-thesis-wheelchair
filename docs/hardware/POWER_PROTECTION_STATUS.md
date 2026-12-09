# Power protection — operator timeline updated 2026-12-10

**Timeline, superseding the pre-Stage-B readiness statement:**

- Before Stage B, operator clarified that no external fuse had ever been installed:
  M6–M7.3 and M7.4 Stage A were performed without an external fuse. The historical
  3A-installed statement was incorrect and remains explicitly corrected.
- Operator now confirms **fuse installation before M7.4 Stage B**, whose unloaded
  results are audited in the [M7.4 closeout](../testing/M7_4_MOTION_MONITOR_CLOSEOUT.md).
  Installation is operator-reported; rating/type/location/coordination and dynamic
  protection response were not supplied or independently verified.
- Do not retroactively add a fuse to earlier tests. A/B design/readiness reports
  retain their original pre-installation status. Functional classifications and
  original raw logs/manifests remain unchanged.

This is a documentation correction, not a change to functional trial outcomes.
Original acquisition bytes/manifests/operator logs remain unchanged, including any
historically reported configuration. Do not treat those old labels as current
physical verification. M6.3C's source-protection procedural deviation is retained.

The battery supplier advertises overcharge, overdischarge and short-circuit
protection. The pack is not described as completely unprotected. Discharge
overcurrent threshold/response, maximum continuous current and protection adequacy
for the complete battery→LM2596→driver→motor path remain unverified. Module current
rating, dynamic rail sag/current and thermal/coordination margins are not established
by the prior7V/1kΩ measurements or unloaded functional trials.

**Current gate:** M8 initial sensor/logic development and VM-OFF preparation is permitted with motor VM physically disconnected.
Powered unloaded verification needs Stage A evidence review, an explicitly reviewed
source-protection arrangement and fresh operator readiness confirmation. An installed fuse
alone is not a certification of the path. Verify the installed fuse/source arrangement
and resolve MOTOR-STARTUP-01 before loaded/ground or full powered system integration;
none is authorized by the M7.4 closeout. Accessible independent physical power removal remains required.
