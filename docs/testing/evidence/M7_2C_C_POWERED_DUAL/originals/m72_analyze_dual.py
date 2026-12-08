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

mapping = {"right_a": -1, "left_b": 1}

assert targets["right_a"] == targets["left_b"]
assert abs(targets["right_a"]) == 30

direction = 1 if targets["right_a"] > 0 else -1
target = abs(targets["right_a"])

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

low = 0.9 * target
high = 1.1 * target

print("=== TRACE HEADER ===")
print(json.dumps(h, indent=2))

print("\n=== DUAL MOTOR RESPONSE ===")

print(
    f"{'t(ms)':>6} {'RPM_A':>8} {'RPM_B':>8} "
    f"{'DutyA%':>8} {'DutyB%':>8} "
    f"{'PosA':>9} {'PosB':>9}"
)

for i, r in enumerate(records):
    if t(r) <= 500 or i % 5 == 0 \
            or i == len(records) - 1:
        a, b = r["right_a"], r["left_b"]

        print(
            f"{t(r):6d} "
            f"{a['measured']:8.2f} "
            f"{b['measured']:8.2f} "
            f"{a['logical_duty']/10:8.2f} "
            f"{b['logical_duty']/10:8.2f} "
            f"{a['position']:9d} "
            f"{b['position']:9d}"
        )

metrics = {}

for k in wheels:
    speeds = [
        direction * r[k]["measured"] for r in steady
    ]

    all_speeds = [
        direction * r[k]["measured"] for r in running
    ]

    mean = st.mean(speeds)

    settling = next(
        (
            t(r) for i, r in enumerate(updated)
            if len(updated[i:]) >= 25
            and all(
                low <= direction * x[k]["measured"] <= high
                for x in updated[i:]
            )
        ),
        None
    )

    first5 = next(
        (
            t(r) for r in updated
            if direction * r[k]["measured"] >= 5
        ),
        None
    )

    metrics[k] = {
        "samples": len(speeds),
        "target_rpm": targets[k],
        "signed_mean_rpm": direction * mean,
        "minimum_directional_rpm": min(speeds),
        "maximum_directional_rpm": max(speeds),
        "relative_mean_error_pct":
            100 * abs(target - mean) / target,
        "std_rpm": st.pstdev(speeds),
        "rmse_rpm": math.sqrt(st.mean(
            (v - target)**2 for v in speeds
        )),
        "overshoot_pct":
            100 * max(0, max(all_speeds) - target) / target,
        "settling_time_ms": settling,
        "first_5rpm_ms": first5,
        "mean_duty_pct": st.mean(
            abs(r[k]["logical_duty"]) / 10
            for r in steady
        ),
        "max_duty_pct": max(
            abs(r[k]["logical_duty"])
            for r in records
        ) / 10,
        "max_compare": max(
            r[k]["compare"] for r in records
        ),
        "samples_within_tolerance_pct":
            100 * sum(
                low <= v <= high for v in speeds
            ) / len(speeds),
        "integration_blocked_samples": sum(
            bool(r[k]["pi_flags"] & 2)
            for r in running
        ),
    }

    print(f"\n=== TRACKING: {k} ===")

    for name, value in metrics[k].items():
        print(name, round(value, 6)
              if isinstance(value, float) else value)

print("\n=== WHEEL SPEED MISMATCH ===")

differences = [
    direction * (
        r["right_a"]["measured"]
        - r["left_b"]["measured"]
    )
    for r in steady
]

print("Signed mean mismatch RPM:",
      round(st.mean(differences), 6))

print("Mean absolute mismatch RPM:",
      round(st.mean(map(abs, differences)), 6))

print("Maximum absolute mismatch RPM:",
      round(max(map(abs, differences)), 6))

print("Mismatch RMSE RPM:",
      round(math.sqrt(st.mean(
          d*d for d in differences
      )), 6))

print("Mean absolute mismatch (% of target):",
      round(100 * st.mean(map(abs, differences))
            / target, 6))

a5 = metrics["right_a"]["first_5rpm_ms"]
b5 = metrics["left_b"]["first_5rpm_ms"]

print("Startup difference A-B (ms):",
      a5 - b5 if a5 is not None
      and b5 is not None else None)

print("\n=== POSITION AND SHUTDOWN ===")

for k in wheels:
    start = records[0][k]["position"]
    term = post[0][k]["position"]
    last = records[-1][k]["position"]

    print(k, {
        "initial_position": start,
        "termination_position": term,
        "final_position": last,
        "running_counts": term - start,
        "post_counts": last - term,
        "max_feedback_age_ms": max(
            r[k]["age_ms"] for r in records
        ),
    })

checks = {
    "ABI/profile":
        h["version"] == 459266
        and h["profile_id"] == 2
        and h["allow_vm"] == 1,

    "Trace integrity":
        h["complete"] == 1
        and h["dropped"] == 0
        and h["count"] == len(records) == 226,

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

    "Fresh feedback samples":
        all(
            b[k]["sample_count"] > a[k]["sample_count"]
            for a, b in zip(updated, updated[1:])
            for k in wheels
        ),

    "Direction mapping":
        all(
            0 <= direction * r[k]["logical_duty"] <= 200
            and r[k]["electrical_duty"]
                == mapping[k] * r[k]["logical_duty"]
            for r in records for k in wheels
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
                r[k]["proportional"],
                (h["kp_right"] if k == "right_a"
                 else h["kp_left"]) *
                (target - direction * r[k]["measured"]),
                abs_tol=0.001
            )
            for r in updated for k in wheels
        ),

    "Both motors moving":
        any(
            all(direction * r[k]["measured"] >= 5
                for k in wheels)
            for r in running
        ),

    "Correct encoder direction":
        all(
            (post[0][k]["position"]
             - records[0][k]["position"])
            * mapping[k] * direction > 0
            for k in wheels
        ),

    "Post-termination reset":
        bool(post) and all(
            r["state"] == 0
            and r["authorization"] == 0
            and r[k]["pi_flags"] == 0
            and r[k]["integral"] == 0
            and r[k]["logical_duty"] == 0
            and r[k]["electrical_duty"] == 0
            and r[k]["applied_permille"] == 0
            and r[k]["compare"] == 0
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

tracking_pass = len(steady) == 100 and all(
    metrics[k]["samples_within_tolerance_pct"] == 100
    and metrics[k]["settling_time_ms"] is not None
    for k in wheels
)

print("\n=== TRACKING EVALUATION ===")
print("Both wheels tracking PASS:", tracking_pass)
print("Invariant result:",
      "PASS" if all(checks.values()) else "FAIL")

if not all(checks.values()) or not tracking_pass:
    sys.exit(1)
