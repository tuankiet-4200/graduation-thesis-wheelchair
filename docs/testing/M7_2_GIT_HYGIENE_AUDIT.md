# M7.2 — Git hygiene and controlled checkpoint audit (M7.2D)

08/12/2026 · Branch `feature/demo-runtime`, HEAD
`a0a2ea8d4508c6de590d3f281aea9c7720b64a6f`. M7.2D validates and stages the
accepted A/B/C-A/C-B/C-C work plus D validation records. **Checkpoint pending
commit at staged review**. No commit/push or destructive cleanup is authorized.

## Baseline and scope

D entry: 13 tracked modifications, 1815 visible untracked files, empty index,
2495 C-C include paths and 668 ignored official RAM BINs. Earlier C-B/C-C count
snapshots remain historical and byte-identical. New D logs/reports and two scoped
ignore files explain the final count increase. Six accepted firmware sources,
17 tests/tool files and three accepted build/ignore files predate D; D does not
modify them. All 3174 baseline files outside five current documents match hashes.

[Final per-path inventory](evidence/M7_2D_FINAL_VALIDATION/git_hygiene_final.json)
classifies all visible changes and summarizes supplemental ignored outputs. Sizes
are whole-file apparent bytes, not Git pack size or diff additions. Metadata for
ignored paths is saved at the local path/hash in that JSON. No cleanup performed.

## Inclusion and exclusions

[Final exact include list](evidence/M7_2D_FINAL_VALIDATION/checkpoint_include_paths.txt)
contains the 2495 approved C-C paths plus D report, validation records/logs, two
archive-local ignore files and an exact-path evidence whitespace policy. All C-A/B/C-C manifest originals are included, with
failed gen9, gen12 discrepancy, partial trials, carryover and duplicate evidence.
The 128 D logs include initial environment failures and unchanged successful
reruns, build/scanner logs, verifier outputs and 55 exact accepted A log sources
resolving all 58 historical target references. These are official verification
records, not disposable runtime logs. JSON, log and BIN extensions alone do not
determine disposability. Generated caches inside evidence trees remain excluded.

[Exclusions](evidence/M7_2D_FINAL_VALIDATION/checkpoint_exclude_paths.txt) preserve
IDE metadata, general STM32/ESP32/test build outputs, temporary acquisitions,
Python caches, editor files and local isolated-build/protected-baseline folders.
Exact tested working ELF/BINs remain byte-identical; 72 copies are protected outside
Git. Required evidence RAM BINs are distinct from executable firmware/build BINs.
No unrelated or unexpected visible changes were found.

**Do not stage/revert** `firmware/stm32_controller/.settings/language.settings.xml`:
13935 bytes, SHA-256 `3197efdc687714d71dea9ebdc27a49778e54d1fab78b34e3eaa9bb3fee23a0e8`.
Its existing tracked modification remains the sole visible exclusion.

## Scoped ignore policy

Root `*.bin` was overly broad for official RAM evidence. Under explicit M7.2D
section 10 authorization, two new archive-local `.gitignore` files now contain
**668 exact anchored manifest paths**: 338 C-B and 330 C-C. No wildcard/global
unignore and no blanket log/JSON/BIN rules were added; no force-add is required.
Existing root/STM32/C-A ignore bytes and historical proposals remain unchanged.
`git check-ignore --no-index --stdin -z` confirms all 668 originals are visible;
negative controls (generic ELF/BIN, fake-status BIN and unrelated archive BIN)
remain ignored. [Policy proof](evidence/M7_2D_FINAL_VALIDATION/ignore_policy.json).

Existing build/profile/cache rules cover observed generated outputs. Harmless
redundant Debug/Release, `.DS_Store` and launch patterns are unchanged cleanup
candidates. The large official evidence count is intentional; broad extension
ignores would hide required provenance. Compiler logs under build trees remain
excluded while selected manifested D verification copies are included.

## Immutable evidence whitespace policy

Initial `git diff --cached --check` returned 2 with 1434 blank-at-eol/EOF warnings
in 1083 manifested original evidence/log files, and none in source/tests/authored
documents. Raw bytes were not trimmed. New `docs/testing/evidence/.gitattributes`
disables only those two style checks on the exact 1083 SHA-checked paths plus the byte-exact diagnostic output; no
wildcards, global policy, EOL conversion or source/test exception. Other whitespace
checks remain active. The initial output, exact paths/hashes and policy are in
[whitespace_policy.json](evidence/M7_2D_FINAL_VALIDATION/whitespace_policy.json).
Both mandatory whitespace commands PASS with the explicit scoped policy.

## Controlled staging gate

After all software/build/artifact/archive gates pass, only the exact NUL-safe
allowlist is staged. No `git add .`, `git add -A` or tree-wide force-add.
[Staged review](evidence/M7_2D_FINAL_VALIDATION/staged_review.json) records actual
index count/whole-blob bytes, evidence size impact, exact allowlist equality and
byte equality of every staged blob to its worktree file. Both cached and working
`git diff --check` must pass. Cached stat/name-status/status are reviewed locally.
No commit/push. Final milestone is Conditional Hardware PASS for unloaded bench
single/dual closed-loop PI only; startup/ground/production limitations remain.

<!-- FINAL_INVENTORY_TABLE_START -->
| Category | Visible files / bytes | Ignored files / bytes | Git handling |
|---|---:|---:|---|
| 1. Intentional firmware source | 6 / 36,422 | 0 / 0 | Include accepted A/B sources; unchanged by D |
| 2. Intentional tests and tooling | 17 / 114,043 | 0 / 0 | Include accepted tests/tooling; unchanged by D |
| 3. Required build configuration | 6 / 472,401 | 0 / 0 | Include 2 accepted config edits, C-A archive policy, 2 new BIN policies + exact evidence whitespace policy |
| 4. Documentation | 14 / 254,240 | 0 / 0 | Include status/roadmap/reports and historical proposals |
| 5. Official hardware evidence and verification records | 2606 / 19,238,913 | 0 / 0 | Include original evidence, failures, manifests and official verification logs |
| 6. Temporary generated files | 0 / 0 | 20 / 606,748 | Exclude and preserve; no cleanup |
| 7. Build artifacts | 0 / 0 | 45586 / 4,424,783,266 | Exclude general builds; preserve exact tested artifacts |
| 8. Automatically modified IDE metadata | 1 / 13,935 | 4 / 28,047 | Exclude and preserve unstaged/unreverted |
| 9. Unrelated or unexpected | 0 / 0 | 0 / 0 | Review; no unexpected visible changes found |

Final allowlist: **2649 paths**. Visible exclusions: **1 IDE metadata file**. Full index result is in staged_review.json.

<!-- FINAL_INVENTORY_TABLE_END -->
