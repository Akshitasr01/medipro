import os
from pathlib import Path
from typing import Protocol

from app.config import settings


class FileStorage(Protocol):
    async def upload(self, key: str, content: bytes) -> None: ...
    async def download(self, key: str) -> bytes: ...
    async def exists(self, key: str) -> bool: ...


class LocalFileStorage:
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

    async def upload(self, key: str, content: bytes) -> None:
        file_path = self.base_path / key
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_bytes(content)

    async def download(self, key: str) -> bytes:
        file_path = self.base_path / key
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {key}")
        return file_path.read_bytes()

    async def exists(self, key: str) -> bool:
        return (self.base_path / key).exists()


_storage: FileStorage | None = None


def get_file_storage() -> FileStorage:
    global _storage
    if _storage is None:
        if settings.file_storage_type == "local":
            _storage = LocalFileStorage(settings.file_storage_local_path)
        else:
            raise ValueError(f"Unsupported storage type: {settings.file_storage_type}")
    return _storage
