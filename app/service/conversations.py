from sqlalchemy import select

from app.entities import Message
from app.repository.conversations import ConversationRepository


class ConversationService(ConversationRepository):
    async def list_messages(self, uid: int) -> list[Message]:
        result = await self.session.execute(
            select(Message).where(Message.conversation_id == uid)
        )
        return [m for m in result.scalars().all()]
