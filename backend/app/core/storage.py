import os
import shutil
import uuid
from pathlib import Path
from typing import Optional, List, Dict, Any
import aiofiles
from app.config import get_settings

settings = get_settings()

STORAGE_PATH = Path(settings.storage_path)


def ensure_storage_dirs():
    for subdir in ["documents", "crawls", "exports", "temp"]:
        (STORAGE_PATH / subdir).mkdir(parents=True, exist_ok=True)


def get_storage_path(entity_type: str, filename: str) -> Path:
    ensure_storage_dirs()
    return STORAGE_PATH / entity_type / filename


async def save_upload(file, filename: str, entity_type: str = "documents") -> str:
    ensure_storage_dirs()
    unique_name = f"{uuid.uuid4()}_{filename}"
    file_path = STORAGE_PATH / entity_type / unique_name
    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)
    return str(file_path)


def delete_file(file_path: str):
    path = Path(file_path)
    if path.exists():
        path.unlink()


def get_file_size(file_path: str) -> int:
    path = Path(file_path)
    if path.exists():
        return path.stat().st_size
    return 0


def list_files(entity_type: str) -> List[Dict[str, Any]]:
    ensure_storage_dirs()
    dir_path = STORAGE_PATH / entity_type
    files = []
    for f in dir_path.iterdir():
        if f.is_file():
            files.append({
                "path": str(f),
                "name": f.name,
                "size": f.stat().st_size,
                "modified": f.stat().st_mtime,
            })
    return files


def cleanup_temp(older_than_days: int = 7) -> int:
    import time
    ensure_storage_dirs()
    temp_dir = STORAGE_PATH / "temp"
    cutoff = time.time() - (older_than_days * 86400)
    deleted = 0
    for f in temp_dir.iterdir():
        if f.is_file() and f.stat().st_mtime < cutoff:
            f.unlink()
            deleted += 1
    return deleted
