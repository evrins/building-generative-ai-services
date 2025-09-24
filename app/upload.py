import os
import aiofiles
from aiofiles.os import makedirs
from fastapi import UploadFile

DEFAULT_CHUNK_SIZE = 1024 * 1024 * 50  # 50MB

async def save_file(file: UploadFile) -> str:
    await makedirs("uploads", exist_ok=True)
    fileapth = os.path.join("uploads", file.filename)
    async with aiofiles.open(fileapth, 'wb') as f:
        while chunk := await file.read(1024):  # Read file in chunks
            await f.write(chunk)
    return fileapth
