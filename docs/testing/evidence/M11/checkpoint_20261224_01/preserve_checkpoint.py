"""One approved local checkpoint preservation; no Git mutation/device/build IO.

Reuse the repository's indexed regular-file archive verifier. Originals remain;
work/build/toolchain caches are inventoried by path/size only, not qualified as
firmware or copied into payload. Required artifacts and closed raw sessions stay.
"""
from pathlib import Path
import collections
import gzip
import hashlib
import importlib.util
import json
import os
import stat
import subprocess
import tarfile
import tempfile

R = Path(__file__).resolve().parents[5]
P = Path(__file__).parent
A = R / 'archives/m11_hand_voice_checkpoint_20261224_01'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    with Path(path).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=R)


def main():
    assert not A.exists(), 'Fresh archive only; never overwrite'
    before = json.loads(Path('/tmp/m11_checkpoint_untracked_before.json').read_text())
    ignored = json.loads(Path('/tmp/m11_checkpoint_ignored_before.json').read_text())
    modified = [p.decode() for p in git('diff', '--name-only', '-z').split(b'\0') if p]
    staged = [p.decode() for p in git('diff', '--cached', '--name-only', '-z').split(b'\0') if p]
    assert not staged, 'Preserve unexpected index; review first'
    save(P / 'before_counts.json', dict(modified_tracked=len(modified), staged=0,
                                       visible_untracked=len(before), ignored_untracked=len(ignored),
                                       tracked_paths=len([p for p in git('ls-files', '-z').split(b'\0') if p])))
    save(P / 'git_before.json', dict(HEAD=git('rev-parse', 'HEAD').decode().strip(),
                                    branch=git('branch', '--show-current').decode().strip(),
                                    refs=git('for-each-ref', '--format=%(refname) %(objectname)', 'refs/heads', 'refs/tags').decode().splitlines(),
                                    worktrees=git('worktree', 'list', '--porcelain').decode()))
    selected = {R / p for p in before + modified}
    for prefix in ('docs/testing/evidence/M11', 'docs/testing/evidence/B_LITE/hardware/m11'):
        for folder, dirs, files in os.walk(R / prefix):
            dirs[:] = [n for n in dirs if n not in ('work', 'build', '__pycache__', '.git', 'serial_bin')]
            for name in files:
                p = Path(folder) / name
                if not p.is_relative_to(P):
                    selected.add(p)
    history = json.loads((R / 'docs/testing/evidence/M9_2_VOICE_MERGE/session_20261217_01/local_payload.json').read_text())
    assert history['count'] == 75
    for row in history['files']:
        p = R / row['path']
        assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256'], row['path']
        selected.add(p)
    selected = sorted(p for p in selected if p.is_file() and not p.is_relative_to(P))
    assert all(not p.is_symlink() for p in selected)
    print('HASHING — selected raw/artifacts/source; generated caches not payload', flush=True)
    files = {str(p.relative_to(R)): dict(bytes=p.stat().st_size, sha256=sha(p),
                                        mode=stat.S_IMODE(p.stat().st_mode)) for p in selected}
    prior = []
    for p in sorted((R / 'archives').rglob('*.tar.gz')):
        prior.append(dict(path=str(p.relative_to(R)), bytes=p.stat().st_size, sha256=sha(p)))
    save(P / 'prior_archives.json', prior)
    save(P / 'historical75.json', dict(count=75, status='ALL_SIZE_SHA256_PASS', files=history['files']))
    cache = []
    for name in ignored:
        p = R / name
        if p.is_file() and name not in files:
            cache.append(dict(path=name, bytes=p.stat().st_size, mode=stat.S_IMODE(p.stat().st_mode),
                              qualification='PATH_SIZE_ONLY_NOT_HASH_VERIFIED_PAYLOAD'))
    A.mkdir()
    with gzip.open(A / 'excluded_cache_paths.json.gz', 'wt') as stream:
        json.dump(cache, stream, separators=(',', ':'))
    archive = A / 'payload.tar.gz'
    print('ARCHIVING —', len(files), 'files,', sum(v['bytes'] for v in files.values()), 'uncompressed bytes', flush=True)
    with tarfile.open(archive, 'w:gz', compresslevel=1) as tar:
        for name in files:
            tar.add(R / name, arcname=name, recursive=False)
    inventory = dict(archive=str(archive.relative_to(R)), archive_bytes=archive.stat().st_size,
                     archive_sha256=sha(archive), files=files)
    save(A / 'inventory.json', inventory)
    verifier = R / 'docs/testing/evidence/M9_2_VOICE_GIT_INTEGRATION/session_20261216_01/verify_archive.py'
    spec = importlib.util.spec_from_file_location('existing_archive_verifier', verifier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    print('RESTORING — full independent temporary extraction and SHA/mode checks', flush=True)
    with tempfile.TemporaryDirectory(prefix='m11-checkpoint-restore-', dir='/tmp') as target:
        report = module.verify(Path(target), A / 'inventory.json')
        for name, row in files.items():
            p = Path(target) / name
            assert stat.S_IMODE(p.stat().st_mode) == row['mode'], name
    print('REHASHING — all selected originals and previous archives', flush=True)
    for name, row in files.items():
        p = R / name
        assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256'], name
    for row in prior:
        p = R / row['path']
        assert p.stat().st_size == row['bytes'] and sha(p) == row['sha256'], row['path']
    save(A / 'verification.json', dict(**report, modes_verified=True, originals_rehashed=True,
                                      previous_archives_unchanged=len(prior), historical75_SHA256_PASS=True))
    save(A / 'manifest.json', dict(archive=inventory['archive'], bytes=inventory['archive_bytes'],
                                  sha256=inventory['archive_sha256'], members=len(files),
                                  inventory_sha256=sha(A / 'inventory.json'),
                                  actual_full_restore_rehash_PASS=True, originals_retained=True,
                                  excluded_cache_paths_sha256=sha(A / 'excluded_cache_paths.json.gz')))
    print('PASS —', len(files), 'members;', archive.stat().st_size, 'archive bytes;',
          len(prior), 'previous archives unchanged; historical75 intact', flush=True)


if __name__ == '__main__':
    main()
