"""Replayable file replacements for the node tool. The lock is tree.workspace_lock."""
import hashlib
import json
import os
import tempfile
from pathlib import Path


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def replace(path, data):
    if not path.parent.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        sync_dir(path.parent.parent)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        name = Path(tmp.name)
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            name.unlink(missing_ok=True)
            raise
    try:
        if path.exists():
            os.chmod(name, path.stat().st_mode & 0o777)
        os.replace(name, path)
        sync_dir(path.parent)
    finally:
        name.unlink(missing_ok=True)


def stored(root, relative):
    path = root / relative
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"path outside investigation: {relative}")
    return path


def checksum(path):
    return digest(path.read_bytes()) if path.exists() else None


def recover(root):
    journal = root / '.handoff/journal.json'
    if not journal.exists():
        return
    entries = json.loads(journal.read_text())
    for relative, before, content in entries:
        path = stored(root, relative)
        current = checksum(path)
        if content is None:  # a deletion
            if current is None:
                continue
            if current != before:
                raise ValueError(f"pending handoff conflicts with a manual edit to {relative}; "
                                 "save the edit and restore the pre-update file before retrying")
            path.unlink()
            sync_dir(path.parent)
            continue
        data = content.encode()
        if current == digest(data):
            continue
        if current != before:
            raise ValueError(f"pending handoff conflicts with a manual edit to {relative}; "
                             "save the edit and restore the pre-update file before retrying")
        replace(path, data)
    journal.unlink()
    sync_dir(journal.parent)


def commit(root, writes):
    entries = []
    for relative, content in writes.items():
        before = checksum(stored(root, relative))
        if content is None:
            if before is not None:
                entries.append([relative, before, None])
        elif before != digest(content.encode()):
            entries.append([relative, before, content])
    replace(root / '.handoff/journal.json', json.dumps(entries).encode())
    recover(root)
