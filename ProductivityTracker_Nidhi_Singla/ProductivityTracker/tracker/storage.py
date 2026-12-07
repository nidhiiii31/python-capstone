"""JSON / CSV persistence with safe (atomic) writes and corruption handling."""
import csv
import json
import os
import shutil
import tempfile

from .exceptions import StorageError
from .models import FIELDS


class JsonStorage:
    def __init__(self, path):
        self.path = path

    def load(self):
        """Return list of task dicts. Missing file -> empty list."""
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                content = fh.read().strip()
                data = json.loads(content) if content else []
        except json.JSONDecodeError:
            backup = self.path + ".corrupt"
            shutil.copy2(self.path, backup)
            raise StorageError(
                f"'{self.path}' is not valid JSON. A backup was saved as '{backup}'."
            )
        except OSError as exc:
            raise StorageError(f"Cannot read '{self.path}': {exc}")
        if not isinstance(data, list):
            raise StorageError(f"'{self.path}' must contain a JSON list of tasks.")
        return data

    def save(self, tasks):
        """Write atomically: temp file first, then replace, so a crash never half-writes."""
        folder = os.path.dirname(os.path.abspath(self.path))
        try:
            os.makedirs(folder, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=folder, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(tasks, fh, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError as exc:
            raise StorageError(f"Cannot write '{self.path}': {exc}")


def export_csv(tasks, path):
    """Export tasks to CSV (handy for Excel / sharing)."""
    try:
        with open(path, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS)
            writer.writeheader()
            writer.writerows(tasks)
    except OSError as exc:
        raise StorageError(f"Cannot write '{path}': {exc}")
    return path
