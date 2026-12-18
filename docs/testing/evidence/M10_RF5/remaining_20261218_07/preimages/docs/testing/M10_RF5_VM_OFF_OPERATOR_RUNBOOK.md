# M10 RF5 — current operator entry point: session06

Use [the complete numbered session06 runbook](M10_RF5_VM_OFF_RESUME_RUNBOOK.md).
It contains one required fresh RX window, then P0 → C0 → B → A → C1 → C2 →
A fault → C3 → C4 → C5. Same full-identity verified RF5/F-01/V3; no build, flash,
reset, readback or powered operation. Motor VM remains physically disconnected.

[Confirmed C1 powersave formatting correction](M10_RF5_NM_POWERSAVE_CLOSEOUT.md):
profile `disable` and numeric2 mean the same explicit disabled enum. Full known
representations are parsed strictly, then actual runtime off and UDP STOP remain
mandatory. No NetworkManager setting/deadline/guard is changed or bypassed.

B's reduced display and read-only terminal_status.sh are retained unchanged.
Wait for READY / VOICE ACK CONFIRMED before A; never Ctrl+C B for copying.
Sessions01–05, their markers and all diagnostic outcomes remain unchanged.
Original session01 may share the formatting cause, but its absent raw profile
value prevents a conclusive attribution. Do not reuse any consumed wrapper.
