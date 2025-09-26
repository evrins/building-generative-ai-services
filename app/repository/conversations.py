from typing import List

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.entities import Conversation
from app.repository.interfaces import Repository
from app.schemas import ConversationCreate, ConversationUpdate


class ConversationRepository(Repository):
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list(self, skip: int, take: int) -> List[Conversation]:
        result = await self.session.execute(
            select(Conversation).offset(skip).limit(take)
        )
        return [r for r in result.scalars().all()]

    async def get(self, uid: int) -> Conversation | None:
        result = await self.session.execute(
            select(Conversation).where(Conversation.id == uid)
        )
        return result.scalars().first()

    async def create(self, conversation: ConversationCreate) -> Conversation:
        new_conversation = Conversation(**conversation.model_dump())
        self.session.add(new_conversation)
        await self.session.commit()
        await self.session.refresh(new_conversation)
        return new_conversation

    async def update(
        self, uid: int, conversation_update: ConversationUpdate
    ) -> Conversation | None:
        conversation = await self.get(uid)
        if not conversation:
            return None

        for k, v in conversation_update.model_dump().items():
            setattr(conversation, k, v)

        await self.session.commit()
        await self.session.refresh(conversation)

        return conversation

    async def delete(self, uid: int) -> None:
        conversation = await self.get(uid)
        if not conversation:
            return
        await self.session.delete(conversation)
        await self.session.commit()
