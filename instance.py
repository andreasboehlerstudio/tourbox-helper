"""One writer per library, including while a detached browser tab is open."""
from __future__ import annotations

import os
from contextlib import contextmanager


@contextmanager
def lock_library(directory):
    directory.mkdir(parents=True, exist_ok=True)
    stream = (directory / "session.lock").open("a+b")
    try:
        try:
            if os.name == "nt":
                import msvcrt
                stream.seek(0, os.SEEK_END)
                if stream.tell() == 0:
                    stream.write(b"0")
                    stream.flush()
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            yield False
        else:
            yield True
    finally:
        stream.close()
