# Local checkpoint — deployed terminal feedback correction và powered spoken STOP

Theo EVIDENCE_RETENTION/M9_2_VOICE_GIT_ARCHIVE: source/tests/tools/docs và identity/
acceptance metadata trong Git; bulky raw/artifacts trong local verified archive,
original paths không đổi/xóa/untrack. No push. Whole intermittent stability OPEN.

- Bridge816864 SHA2a6da194…dec22c đã deployed/full-readback PASS; STMdiagnostic39084
  SHA2bc85095…49dea; Handdiagnosticf463b1d8…475ee56. Voice4threads/ASR2s giữ.
- Firmware source checkpoint hóa đúng files đã build/test/deploy; build manifest
  vẫn ghi ed3eb76c +dirty source hashes, không sửa provenance thành commit mới.
- Source includes reviewed diagnostic base (STM/Bridge counters) và Bridge-only
  restrictive terminal-query/socket correction. Chỉ diag/display/network guards
  thay đổi PC since prior4thread checkpoint; feedback148ms/STOP150ms/source300ms,
  motion limits, manual confirmation, authority và fault monitoring không đổi.
- [Scoped successful closeout](M10_VOICE_CONTINUATION_CLOSEOUT_VI.md). Originals
  session ABORT/FAIL/INTERRUPTED trước giữ nguyên; one success không close reliability.
- `archives/m10_voice_operational_20261221_01/voice_operational_payload.tar.gz`:
 678 members,24211084bytes, SHA256
 `d4ade9cb60cd39f72d7a37da0f9a7ddf682ff3013982bdd3fa0ed3cb1bbd6546`.
 Actual full temporary restore/members/SHA PASS; source/artifact originals rehashed.
- Tracked inventory/verifier tại
 `docs/testing/evidence/M10_VOICE_TERMINAL_FIX/checkpoint_20261221_01/`.
 Restore với existing no-overwrite verifier; phải copy archive khi chuyển máy.
 Build work/cache directories excluded; current/rollback artifacts included.
- Các helper cũ/historical restored payload không liên quan không stage để làm
 status đẹp; giữ nguyên local và list before/after. No destructive cleanup/reset.

```bash
python3 -B docs/testing/evidence/M10_VOICE_TERMINAL_FIX/checkpoint_20261221_01/verify_archive.py \
 --report /tmp/m10_voice_restore_review_01.json
```

Checkpoint chỉ offline Git/file action. Không rebuild, flash, reset, new readback
hoặc hardware execution. Bước tiếp: một practical elevated-wheel VOICE/HAND/VOICE
sequence, không first-stop trace requirement; chỉ sau review PASS mới đề xuất đóng
operational blocker và tiếp tục approved Hand improvements, không tự triển khai.
