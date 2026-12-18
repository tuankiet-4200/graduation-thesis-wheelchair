# M10 held-source checkpoint payload

Existing evidence-retention policy applies: originals remain at their paths; no
move, deletion, untracking, reset or cleanup. Raw success/failure/generated payload
is kept locally, with tracked inventories/manifests and verified restoration.
A Git clone alone needs this payload AND the existing archive chain to restore.
No remote/off-machine backup is claimed.

checkpoint_payload.tar.gz:92198337 bytes,16962 regular files.
SHA256c445e6115c5bd0293c8bcfc360c53f70cf1d2996f4d20b113d9aa89ec12d3265.
Every member extracted into a fresh temporary directory and compared by bytes,
SHA256 and exact archived mode. Safe tar extraction normalizes writable modes;
the verifier restores modes ONLY on those temporary regular-file copies. Original
.gitignore664 and all original bytes remain recoverable. The first verifier's
mode-normalization failure receipt is retained, not overwritten as PASS.

Includes all6642 pre-task visible untracked files except already-existing archives
(which are separately hash/restore verified), all original modified tracked files,
all75 restored historical payloads, current M10 success/failure/mock raw evidence,
relevant firmware artifacts and explicit build configuration dependencies.
Work/cache directories were not copied wholesale; they remain at original paths
and in the before-inventory. Prior RF5 candidate/source, RF4 and Voice archives
remain required and unchanged. Referenced build configurations are explicitly in
this payload even if located under work/.

inventory.json binds each path/size/SHA256/mode. manifest.json binds archive and
inventory identity. Restore into a NEW empty directory, never over live evidence
or reviewed current source; this is also a snapshot of earlier uncommitted tools.
Historical75 filenames retain their existing provenance/decisions and are not
primary source to stage. Narrow ignore rules change visibility only after proof.

Later F-01 overlays are separately immutable: f01_preparation_payload.tar.gz
(first unused preparation,110757bytes) and f01_final_payload.tar.gz (final EOF-safe
source/mock and session06, including empty prepared directories). Each has its own
member inventory/manifest and complete temporary restore verification. Keep all
three archives; never overwrite current source with the earlier before-state.
The final Git source plus matching local artifact/evidence payload is authoritative.
