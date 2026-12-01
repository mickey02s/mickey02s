"""Build into a staging directory, validate, then swap into place. Failures keep the previous output."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Callable, List

PUBLISHED = ("assets", "data", "README.md")


def publish(staging: Path, root: Path, items=PUBLISHED, replace: Callable[[Path, Path], None] = os.replace) -> None:
    """Move ``items`` from staging into root. Either every item is swapped or none is."""
    backup = root / ".refresh-backup"
    if backup.exists():
        shutil.rmtree(backup)
    backup.mkdir()
    moved_out: List[str] = []
    moved_in: List[str] = []
    try:
        for item in items:
            if not (staging / item).exists():
                raise FileNotFoundError(f"staging is missing {item}")
        for item in items:
            if (root / item).exists():
                replace(root / item, backup / item)
                moved_out.append(item)
        for item in items:
            replace(staging / item, root / item)
            moved_in.append(item)
    except BaseException:
        for item in moved_in:
            target = root / item
            shutil.rmtree(target) if target.is_dir() else target.unlink()
        for item in moved_out:
            os.replace(backup / item, root / item)
        raise
    finally:
        shutil.rmtree(backup, ignore_errors=True)
