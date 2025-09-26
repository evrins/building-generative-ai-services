from typing import List

from sqlalchemy import select

from app.entities import Message
from app.repository.interfaces import Repository


class MessageRepository(Repository):
    def __init__(self, session):
        self.session = session

    async def list(self, skip: int, take: int) -> List[Message]:
        result = await self.session.execute(
            select(Message).offset(skip).limit(take)
        )
        return [r for r in result.scalars().all()]

    async def get(self, uid: int) -> Message | None:
        result = await self.session.execute(
            select(Message).where(Message.id == uid)
        )
        return result.scalars().first()

    async def create(self, message: Message) -> Message:
        self.session.add(message)
        await self.session.commit()
        await self.session.refresh(message)
        return message

    async def update(self, uid: int, message_update: Message) -> Message:
        message = await self.get(uid)
        if not message:
            return None

        for k, v in message_update.model_dump().items():
            setattr(message, k, v)

        await self.session.commit()
        await self.session.refresh(message)

        return message

    async def delete(self, uid: int):
        message = await self.get(uid)
        if not message:
            return
        await self.session.delete(message)
        await self.session.commit()
