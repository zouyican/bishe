from __future__ import annotations

import hashlib
import json
import os
from contextlib import contextmanager
from pathlib import Path


def fingerprint(value) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode()).hexdigest()


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(path)


def read_jsonl(path: Path, repair_tail: bool = False) -> list[dict]:
    if not path.exists():
        return []
    result = []
    lines = path.read_bytes().splitlines(keepends=True)
    offset = 0
    for i, line in enumerate(lines):
        if not line.strip():
            offset += len(line)
            continue
        try:
            result.append(json.loads(line.decode("utf-8-sig")))
        except (json.JSONDecodeError, UnicodeDecodeError):
            if repair_tail and i == len(lines) - 1 and not line.endswith(b"\n"):
                with path.open("r+b") as f:
                    f.truncate(offset)
                break
            raise ValueError(f"Invalid JSONL at {path.name}, line {i + 1}") from None
        offset += len(line)
    if repair_tail and lines and not lines[-1].endswith(b"\n") and offset == path.stat().st_size:
        with path.open("ab") as f:
            f.write(b"\n")
    return result


def append_jsonl(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(value, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


@contextmanager
def process_lock(path: Path):
    """OS lock releases on process exit; lock-file existence is not the lock."""
    path.parent.mkdir(parents=True, exist_ok=True)
    f = path.open("a+b")
    if f.tell() == 0:
        f.write(b"0")
        f.flush()
    f.seek(0)
    locked = False
    try:
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            locked = True
        except OSError:
            raise ValueError("Another process is using this run/budget ledger. Close it and retry.") from None
        yield
    finally:
        if locked:
            f.seek(0)
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        f.close()

