# M9 runtime trace — 10/12/2026

[Báo cáo và giới hạn](../../M9_DEMO_RUNTIME_TRACE.md).
Chỉ Git/source/ELF offline; không firmware edits, build hay hardware access.

- `verification.json`: source/artifact/profile/flags/symbol checks, branch/HEAD.
- `accepted_compile_commands.txt`:39 C commands trích từ build log M9 đã dùng;
  không phải build mới. Startup assembler không nằm trong tập C/-Os này.
- `symbols_current_stm32.txt`: nm mới trên artifact ELF đã kiểm hash.
- `git_1.txt`: checkpoint dates; `git_2.txt`: reflog branch;
  `git_3.txt`: commit provenance; `git_4.txt`: diff đúng runtime main→Demo.
- `operator_handoff_excerpt.txt`: quyết định26/11 từ user-supplied handoff;
  không gán ngày đó cho Git commit29/11.
- `manifest.json`: SHA256/size của các file evidence ở đây, trừ chính manifest.

Hardware session trước đó đã đóng riêng, giữ nguyên2210-file manifest:
[M9 three-board closeout](../../M9_THREE_BOARD_HARDWARE_CLOSEOUT.md).
