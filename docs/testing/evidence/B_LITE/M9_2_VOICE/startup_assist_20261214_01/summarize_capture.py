#!/usr/bin/env python3
"""Offline sampled startup/mismatch/overshoot report; stdout only, no device IO."""
from pathlib import Path
import argparse
import json

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("--capture",type=Path,required=True)
a=p.parse_args()
events=[json.loads(line) for line in (a.capture/"snapshots.jsonl").read_text().splitlines()]
generation=max(e["snapshot"]["generation"] for e in events)
rows=[]
for e in events:
    s=e["snapshot"]
    if s["generation"]!=generation or not s["authorized"] or not s["feedback_valid"]:
        continue
    age=(s["tick"]-s["start_ms"])&0xffffffff
    rows.append({"host_utc":e["host_utc"],"tick":s["tick"],"age_ms":age,
        "rpm_A":s["speed_right_millirpm"]/1000,"rpm_B":s["speed_left_millirpm"]/1000,
        "target_A":s["target_right_millirpm"]/1000,"target_B":s["target_left_millirpm"]/1000,
        **{k:s[k] for k in ["raw_a","raw_b","duty_right","duty_left","ccr1","ccr2",
            "integral_right_milli","integral_left_milli","monitor_state","monitor_reason"]}})
if not rows:raise SystemExit("No active valid samples in final generation; keep raw, do not infer zero mismatch/overshoot")
def metrics(values):
    if not values:return {"samples":0,"limitation":"No saved samples in this interval"}
    return {"samples":len(values),"max_absolute_mismatch_RPM":max(abs(r["rpm_A"]-r["rpm_B"]) for r in values),
        "max_A_lead_RPM":max(max(0,r["rpm_A"]-r["rpm_B"]) for r in values),
        "max_A_target_overshoot_RPM":max(max(0,r["rpm_A"]-r["target_A"]) for r in values),
        "max_B_target_overshoot_RPM":max(max(0,r["rpm_B"]-r["target_B"]) for r in values),
        "peak_RPM_A":max(r["rpm_A"] for r in values),"peak_RPM_B":max(r["rpm_B"] for r in values)}
print(json.dumps({"scope":"SAMPLED ONLY; estimator RPM, not tachometer/true transient peaks or physical STOP latency",
    "capture":str(a.capture),"generation":generation,
    "startup_0_to_440ms":metrics([r for r in rows if r["age_ms"]<=440]),
    "entire_active_pulse":metrics(rows),"rows":rows,
    "limitations":"SWD polling may miss target crossing, assist release and transient overshoot. Zero sampled overshoot does not prove no overshoot. Post-STOP/coast excluded."},indent=2))
