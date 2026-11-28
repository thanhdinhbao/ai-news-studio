import shutil
import hashlib
from pathlib import Path
from typing import Optional

def compute_file_hash(file_path: Path) -> str:
    """Compute sha256 checksum of a file."""
    if not file_path.exists():
        return ""
    hasher = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            hasher.update(chunk)
    return hasher.hexdigest()

def ensure_clean_dir(path: Path) -> None:
    """Ensure directory exists and is empty."""
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True, exist_ok=True)

def safe_delete_file(path: Path) -> bool:
    """Safely delete a file if exists."""
    try:
        if path.exists():
            path.unlink()
            return True
    except Exception:
        pass
    return False
