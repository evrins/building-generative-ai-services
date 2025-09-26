from typing import Annotated, List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select

from app.database import DBSessionDep
from app.entities import Conversation
from app.schemas import (
    ConversationCreate,
    ConversationOut,
    ConversationUpdate,
    MessageOut,
)
from app.service.conversations import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])


async def get_conversation(id: int, session: DBSessionDep) -> Conversation:
    async with session.begin():
        result = await session.execute(
            select(Conversation).where(Conversation.id == id)
        )
        conversation = result.scalars().first()

        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )

        return conversation


GetConversationDep = Annotated[Conversation, Depends(get_conversation)]


@router.get("")
async def list_conversations(
    session: DBSessionDep, skip: int = 0, take: int = 100
) -> List[ConversationOut]:
    async with session.begin():
        result = await session.execute(select(Conversation).offset(skip).limit(take))
        return [ConversationOut.model_validate(it) for it in result.scalars().all()]


@router.get("/{id}")
async def get_conversation(conversation: GetConversationDep) -> ConversationOut:
    return ConversationOut.model_validate(conversation)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation: ConversationCreate,
    session: DBSessionDep,
) -> ConversationOut:
    new_conversation = Conversation(**conversation.model_dump())
    async with session.begin():
        session.add(new_conversation)
        await session.commit()
        await session.refresh(new_conversation)
    return ConversationOut.model_validate(new_conversation)


@router.put("/{id}", status_code=status.HTTP_202_ACCEPTED)
async def update_conversation(
    update: ConversationUpdate,
    conversation: GetConversationDep,
    session: DBSessionDep,
) -> ConversationOut:
    for k, v in update.model_dump().items():
        setattr(conversation, k, v)

    async with session.begin():
        await session.commit()
        await session.refresh(conversation)

    return ConversationOut.model_validate(conversation)


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation: GetConversationDep,
    session: DBSessionDep,
):
    async with session.begin():
        await session.delete(conversation)
        await session.commit()

@router.get("/{id}/messages")
async def list_conversation_messages(
    conversation: GetConversationDep,
        session: DBSessionDep,
) -> List[MessageOut]:
    messages = await ConversationService(session).list_messages(conversation.id)
    return [MessageOut.model_validate(m) for m in messages]