import json
import math
import statistics as st
import sys
from pathlib import Path

trace = json.loads(Path(sys.argv[1]).read_text())
final = json.loads(Path(sys.argv[2]).read_text())["status"]

h = trace["header"]
records = trace["records"]

wheels = ("right_a", "left_b")
targets = {
    "right_a": h["target_right"],
    "left_b": h["target_left"],
}

active_wheels = [k for k in wheels if targets[k] != 0]
assert len(active_wheels) == 1, "Expected single motor trial"

active = active_wheels[0]
inactive = next(k for k in wheels if k != active)

target = targets[active]
direction = 1 if target > 0 else -1
magnitude = abs(target)

mapping = -1 if active == "right_a" else 1
kp = h["kp_right"] if active == "right_a" else h["kp_left"]

def t(r):
    return r["tick_ms"] - h["start_ms"]

running = [r for r in records if r["state"] == 2]

updated = [
    r for r in running
    if r["control_dt_ms"] > 0
]

steady = [
    r for r in updated
    if 2000 <= t(r) < 4000
]

post = [
    r for r in records
    if r["tick_ms"] >= h["termination_ms"]
]

speeds = [direction * r[active]["measured"] for r in steady]
all_speeds = [
    direction * r[active]["measured"] for r in running
]

duties = [
    abs(r[active]["logical_duty"]) / 10 for r in steady
]

low = 0.9 * magnitude
high = 1.1 * magnitude

mean = st.mean(speeds)
std = st.pstdev(speeds)
rmse = math.sqrt(st.mean(
    (v - magnitude)**2 for v in speeds
))

print("=== TRACE HEADER ===")
print(json.dumps(h, indent=2))

print("\n=== ACTIVE MOTOR ===")
print("Active:", active)
print("Inactive:", inactive)
print("Signed target RPM:", target)
print("Electrical mapping:", mapping)

print("\n=== SPEED RESPONSE ===")

print(
    f"{'t(ms)':>6} {'RPM':>8} {'P':>8} "
    f"{'I':>8} {'Logic':>7} {'Elec':>7} "
    f"{'CCR':>6} {'Position':>10}"
)

for i, r in enumerate(records):
    if t(r) <= 500 or i % 5 == 0 \
            or i == len(records) - 1:
        a = r[active]

        print(
            f"{t(r):6d} "
            f"{a['measured']:8.2f} "
            f"{a['proportional']:8.2f} "
            f"{a['integral']:8.2f} "
            f"{a['logical_duty']:7d} "
            f"{a['electrical_duty']:7d} "
            f"{a['compare']:6d} "
            f"{a['position']:10d}"
        )

settling = next(
    (
        t(r) for i, r in enumerate(updated)
        if len(updated[i:]) >= 25
        and all(
            low <= direction * x[active]["measured"] <= high
            for x in updated[i:]
        )
    ),
    None
)

within = 100 * sum(
    low <= v <= high for v in speeds
) / len(speeds)

print("\n=== TRACKING METRICS ===")

metrics = {
    "samples": len(speeds),
    "target_rpm": target,
    "signed_mean_rpm": direction * mean,
    "mean_speed_magnitude": mean,
    "minimum_directional_rpm": min(speeds),
    "maximum_directional_rpm": max(speeds),
    "peak_running_rpm": max(all_speeds),
    "mean_error_rpm": magnitude - mean,
    "relative_mean_error_pct":
        100 * abs(magnitude - mean) / magnitude,
    "std_rpm": std,
    "rmse_rpm": rmse,
    "peak_to_peak_rpm": max(speeds) - min(speeds),
    "mean_duty_pct": st.mean(duties),
    "overshoot_pct":
        100 * max(0, max(all_speeds) - magnitude) / magnitude,
    "settling_time_ms": settling,
    "samples_within_tolerance_pct": within,
}

for k, v in metrics.items():
    print(k, round(v, 6) if isinstance(v, float) else v)

checks = {
    "ABI/profile":
        h["version"] == 459266
        and h["profile_id"] == 2
        and h["allow_vm"] == 1,

    "Trace integrity":
        h["complete"] == 1
        and h["dropped"] == 0
        and h["count"] == len(records)
        and len(records) <= h["capacity"],

    "Run identity":
        all(
            r["generation"] == h["generation"]
            and r["run_sequence"] == h["run_sequence"]
            for r in records
        ),

    "Deadline":
        h["reason"] == 4
        and h["termination_ms"] - h["start_ms"] == 4000,

    "Recorder tail":
        h["end_ms"] - h["termination_ms"] >= 500,

    "No faults":
        all(r["faults"] == 0 for r in records),

    "Control timing":
        bool(updated) and all(
            20 <= r["control_dt_ms"] <= 50
            for r in updated
        ),

    "Feedback validity":
        all(
            r[k]["feedback_flags"] == 7
            and r[k]["age_ms"] <= 20
            for r in records for k in wheels
        ),

    "Fresh samples":
        all(
            b[k]["sample_count"] > a[k]["sample_count"]
            for a, b in zip(updated, updated[1:])
            for k in wheels
        ),

    "Direction mapping":
        all(
            0 <= direction * r[active]["logical_duty"] <= 200
            and r[active]["electrical_duty"]
                == mapping * r[active]["logical_duty"]
            for r in records
        ),

    "PWM limit":
        all(
            0 <= r[k]["compare"] <= 160
            and abs(r[k]["applied_permille"]) <= 200
            for r in records for k in wheels
        ),

    "PI proportional arithmetic":
        all(
            math.isclose(
                r[active]["proportional"],
                kp * (
                    magnitude -
                    direction * r[active]["measured"]
                ),
                abs_tol=0.001
            )
            for r in updated
        ),

    "Correct movement direction":
        bool(post) and (
            post[0][active]["position"]
            - records[0][active]["position"]
        ) * mapping * direction > 0,

    "Inactive motor":
        all(
            r[inactive]["logical_duty"] == 0
            and r[inactive]["compare"] == 0
            and r[inactive]["pi_flags"] == 0
            and r[inactive]["position"]
                == records[0][inactive]["position"]
            for r in records
        ),

    "Post-termination reset":
        bool(post) and all(
            r["state"] == 0
            and r["authorization"] == 0
            and r[k]["compare"] == 0
            and r[k]["logical_duty"] == 0
            and r[k]["integral"] == 0
            and r[k]["pi_flags"] == 0
            for r in post for k in wheels
        ),

    "Final safe stationary":
        final["state"] == 0
        and final["faults"] == 0
        and final["stationary"] == 1
        and final["driver_enabled"] == 0
        and final["stby_commanded"] == 0
        and final["run_sequence"] == h["run_sequence"]
        and final["trace_generation"] == h["generation"]
        and all(
            final[k]["pi"]["enabled"] == 0
            and final[k]["pi"]["integral_permille"] == 0
            and final[k]["compare"] == 0
            and final[k]["speed"]["rpm"] == 0
            and final[k]["speed"]["valid"] == 1
            and final[k]["speed"]["fresh"] == 1
            for k in wheels
        ),
}

print("\n=== INVARIANT CHECKS ===")

for name, passed in checks.items():
    print(f"{'PASS' if passed else 'FAIL'} | {name}")

print("Checks:", sum(checks.values()), "/", len(checks))

print("\n=== POSITION AND SHUTDOWN ===")

for k in wheels:
    start = records[0][k]["position"]
    end = post[0][k]["position"]
    last = records[-1][k]["position"]

    print(k, {
        "start_position": start,
        "termination_position": end,
        "final_position": last,
        "running_counts": end - start,
        "post_termination_counts": last - end,
        "max_compare": max(r[k]["compare"] for r in records),
        "max_feedback_age_ms": max(
            r[k]["age_ms"] for r in records
        ),
    })

print("\n=== TRACKING EVALUATION ===")
print("Mean within tolerance:", low <= mean <= high)
print("All late samples within tolerance:", within == 100)
print("Settling observed:", settling is not None)
print("Invariant result:", "PASS" if all(checks.values()) else "FAIL")

if not all(checks.values()):
    sys.exit(1)
