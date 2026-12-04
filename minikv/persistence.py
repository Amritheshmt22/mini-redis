"""Save and load snapshots of the store as JSON."""

import json
import os
import tempfile


def save_snapshot(store, path):
    """Write the snapshot atomically so a crash never leaves a half file."""
    state = store.export_state()
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".minikv-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle)
        os.replace(tmp_path, path)
    except BaseException:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def load_snapshot(store, path):
    """Load a snapshot if the file exists. Returns True when loaded."""
    if not os.path.exists(path):
        return False
    with open(path, "r", encoding="utf-8") as handle:
        store.import_state(json.load(handle))
    return True
