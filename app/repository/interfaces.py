from abc import ABC
from typing import Any


class Repository(ABC):
    @classmethod
    async def list(cls, skip: int, take: int) -> list[Any]:
        pass

    @classmethod
    async def get(cls, uid: int) -> Any:
        pass

    @classmethod
    async def create(cls, record: Any) -> Any:
        pass

    @classmethod
    async def update(cls, uid: int, record: Any) -> Any:
        pass

    @classmethod
    async def delete(cls, uid: int) -> Any:
        pass
