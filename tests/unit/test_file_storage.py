"""Tests for the file storage service."""

import tempfile

import pytest

from app.services.file_storage import LocalFileStorage


@pytest.mark.asyncio
async def test_local_storage_upload_download():
    with tempfile.TemporaryDirectory() as tmpdir:
        storage = LocalFileStorage(tmpdir)

        content = b"test file content"
        await storage.upload("test/file.txt", content)

        assert await storage.exists("test/file.txt") is True
        assert await storage.exists("nonexistent.txt") is False

        downloaded = await storage.download("test/file.txt")
        assert downloaded == content


@pytest.mark.asyncio
async def test_local_storage_nested_dirs():
    with tempfile.TemporaryDirectory() as tmpdir:
        storage = LocalFileStorage(tmpdir)

        await storage.upload("patients/123/docs/456/file.pdf", b"pdf content")
        assert await storage.exists("patients/123/docs/456/file.pdf") is True


@pytest.mark.asyncio
async def test_local_storage_download_nonexistent():
    with tempfile.TemporaryDirectory() as tmpdir:
        storage = LocalFileStorage(tmpdir)

        with pytest.raises(FileNotFoundError):
            await storage.download("does/not/exist.txt")
