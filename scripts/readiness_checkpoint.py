"""Private, target-bound local checkpoints with one cooperating writer at a time."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import re
import stat
from tempfile import mkstemp

from securecloud.readiness_alert import ReadinessAlert

MAX_BYTES = 16384


def checked_fd(path, flags):
    if path.is_symlink(): raise ValueError('Checkpoint links are not supported')
    descriptor = os.open(path, flags | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    try:
        info = os.fstat(descriptor)
        if path.is_symlink() or not stat.S_ISREG(info.st_mode) or (os.name == 'posix' and info.st_mode & 0o077):
            raise ValueError('Checkpoint files must be private regular files')
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value: raise ValueError('Duplicate checkpoint field')
        value[key] = item
    return value


class Checkpoint:
    def __init__(self, path, binding):
        self._path = path
        self._binding = dict(binding)
        self._closed = False

    def _valid(self, state, recent):
        ReadinessAlert.from_checkpoint(state, fire_after=self._binding['fire_after'], resolve_after=self._binding['resolve_after'])
        if not isinstance(recent, list) or len(recent) > 120 or any(
                not isinstance(value, str) or not re.fullmatch(r'[a-f0-9]{32}', value) for value in recent) or len(set(recent)) != len(recent):
            raise ValueError('Invalid checkpoint response identifiers')

    def load(self):
        if self._closed: raise ValueError('Checkpoint is closed')
        try:
            descriptor = checked_fd(self._path, os.O_RDONLY)
        except FileNotFoundError:
            return None, []
        with os.fdopen(descriptor, 'rb') as source:
            raw = source.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES: raise ValueError('Checkpoint too large')
        try:
            value = json.loads(raw, object_pairs_hook=unique_object)
        except (ValueError, RecursionError):
            raise ValueError('Invalid checkpoint JSON') from None
        if not isinstance(value, dict) or set(value) != {'format_version', 'binding', 'alert', 'recent_request_ids'}:
            raise ValueError('Unsupported checkpoint schema')
        if type(value['format_version']) is not int or value['format_version'] != 1:
            raise ValueError('Unsupported checkpoint version')
        if json.dumps(value['binding'], sort_keys=True) != json.dumps(self._binding, sort_keys=True):
            raise ValueError('Checkpoint target or policy mismatch')
        self._valid(value['alert'], value['recent_request_ids'])
        return value['alert'], value['recent_request_ids']

    def save(self, state, recent):
        if self._closed: raise ValueError('Checkpoint is closed')
        self._valid(state, recent)
        data = json.dumps({'format_version': 1, 'binding': self._binding,
            'alert': state, 'recent_request_ids': recent}, separators=(',', ':'), allow_nan=False).encode()
        if len(data) > MAX_BYTES: raise ValueError('Checkpoint too large')
        descriptor, name = mkstemp(prefix='.readiness-checkpoint-', dir=self._path.parent)
        temporary = Path(name)
        try:
            with os.fdopen(descriptor, 'wb') as target:
                target.write(data); target.flush(); os.fsync(target.fileno())
            os.replace(temporary, self._path)
            if os.name == 'posix':
                parent = os.open(self._path.parent, os.O_RDONLY | getattr(os, 'O_DIRECTORY', 0))
                try: os.fsync(parent)
                finally: os.close(parent)
        finally:
            temporary.unlink(missing_ok=True)


@contextmanager
def checkpoint(path, *, origin, fire_after, resolve_after):
    ReadinessAlert(fire_after=fire_after, resolve_after=resolve_after)
    path = Path(path).absolute()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = checked_fd(Path(str(path) + '.lock'), os.O_RDWR | os.O_CREAT)
    store = None
    try:
        # Keep this sidecar inode: unlinking it could split concurrent lock owners.
        if os.fstat(descriptor).st_size == 0: os.write(descriptor, b'\0')
        os.lseek(descriptor, 0, os.SEEK_SET)
        try:
            if os.name == 'posix':
                import fcntl
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            elif os.name == 'nt':
                import msvcrt
                msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
            else:
                raise ValueError('Checkpoint locking is unsupported on this platform')
        except OSError:
            raise ValueError('Checkpoint is already in use or locking failed') from None
        store = Checkpoint(path, {'origin': origin, 'route': '/api/operations/readiness',
                                 'fire_after': fire_after, 'resolve_after': resolve_after})
        # Reject an existing invalid/mismatched state before any probe or replacement.
        store.load()
        yield store
    finally:
        if store is not None: store._closed = True
        os.close(descriptor)  # OS also releases the lock if this process exits/crashes.
