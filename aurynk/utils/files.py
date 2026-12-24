"""Safe handling of the files Aurynk saves."""

import json
import os
import shutil
import tempfile


def write_json_atomic(path, data, **dump_args):
    """Write JSON so a crash leaves either the old file or the new one."""
    path = os.path.realpath(path)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, **dump_args)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def keep_unreadable_copy(path):
    """Keep a copy of a file that could not be loaded, before it gets overwritten."""
    try:
        shutil.copy2(path, f"{path}.corrupt")
    except OSError:
        pass
