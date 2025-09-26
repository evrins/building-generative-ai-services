import csv
import os
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from io import BytesIO
from typing import AsyncIterator, Awaitable, Callable
from uuid import uuid4

import asyncstdlib
import httpx
import ollama
from dotenv import load_dotenv
from fastapi import (
    BackgroundTasks,
    FastAPI,
    File,
    HTTPException,
    Request,
    Response,
    status,
)
from fastapi.responses import StreamingResponse
from openai import OpenAI
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import DBSessionDep, engine
from app.entities import Conversation, Message
from app.models import (
    generate_3d_geometry,
    generate_audio,
    generate_image,
    generate_text,
    generate_video,
    load_3d_model,
    load_audio_model,
    load_image_model,
    load_text_model,
    load_video_model,
)
from app.repository.conversations import ConversationRepository
from app.repository.messages import MessageRepository
from app.router.conversations import router as conversations_router
from app.schemas import (
    ConversationCreate,
    ConversationUpdate,
    VoicePresets,
)
from app.stream import ollama_chat_client
from app.utils import (
    audio_array_to_buffer,
    export_to_video_buffer,
    img_to_bytes,
    mesh_to_obj_buffer,
)

load_dotenv()

openai_client = OpenAI(
    api_key=os.environ.get("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)


async def store_message(
        prompt_content: str,
        response_content: str,
        conversation_id: int,
        session: AsyncSession,
):
    message = Message(
        conversation_id=conversation_id,
        prompt_content=prompt_content,
        response_content=response_content,
    )
    await MessageRepository(session=session).create(message)


async def update_conversation(
        init_prompt: str,
        uid: int,
        session: AsyncSession,
) -> Conversation:
    response = ollama.chat(
        model='qwen3-coder:480b-cloud',
        messages=[
            {
                'role': 'system',
                'content': 'give a single simple title for the conversation based on the user prompt',
            },
            {
                'role': 'user',
                'content': init_prompt,
            }
        ]
    )

    title = response.message.content
    conversation_update = ConversationUpdate(
        title=title,
        model_type='ollama',
    )

    return await ConversationRepository(session=session).update(uid, conversation_update)


system_prompt = "You are a helpful assistant."

models = {}


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    models["text2image"] = load_image_model()
    yield

    ...  # Run cleanup code here

    models.clear()
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

csv_header = [
    "Request ID",
    "Datetime",
    "Endpoint Triggered",
    "Client IP Address",
    "Response Time",
    "Status Code",
    "Successful",
]


@app.middleware("http")
async def monitor_service(
        req: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    request_id = uuid4().hex
    request_datetime = datetime.now(timezone.utc).isoformat()
    start_time = time.perf_counter()
    response: Response = await call_next(req)
    response_time = round(time.perf_counter() - start_time, 4)
    response.headers["X-Response-Time"] = str(response_time)
    response.headers["X-API-Request-ID"] = request_id
    with open("usage.csv", "a", newline="") as file:
        writer = csv.writer(file)
        if file.tell() == 0:
            writer.writerow(csv_header)
        writer.writerow(
            [
                request_id,
                request_datetime,
                req.url,
                req.client.host,
                response_time,
                response.status_code,
                response.status_code < 400,
            ]
        )
    return response


@app.get("/")
def root_controller():
    return {"status": "healthy"}


@app.get("/chat")
def chat_controller(prompt: str = "Inspire me") -> dict:
    response = openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt},
        ],
    )
    statement = response.choices[0].message.content
    return {"statement": statement}


@app.get("/generate/text")
def serve_language_model_controller(prompt: str) -> str:
    pipe = load_text_model()
    output = generate_text(pipe, prompt)
    return output


@app.get(
    "/generate/audio",
    responses={status.HTTP_200_OK: {"content": {"audio/wav": {}}}},
    response_class=StreamingResponse,
)
def serve_text_to_audio_model_controller(
        prompt: str,
        preset: VoicePresets = "v2/en_speaker_1",
):
    processor, model = load_audio_model()
    output, sample_rate = generate_audio(processor, model, prompt, preset)
    return StreamingResponse(
        audio_array_to_buffer(output, sample_rate), media_type="audio/wav"
    )


@app.get(
    "/generate/image",
    responses={status.HTTP_200_OK: {"content": {"image/png": {}}}},
    response_class=Response,
)
def serve_text_to_image_model_controller(prompt: str):
    output = generate_image(models["text2image"], prompt)
    return Response(content=img_to_bytes(output), media_type="image/png")


@app.post(
    "/generate/video",
    responses={status.HTTP_200_OK: {"content": {"video/mp4": {}}}},
    response_class=StreamingResponse,
)
def serve_image_to_video_model_controller(
        image: bytes = File(...), num_frames: int = 25
):
    image = Image.open(BytesIO(image))
    model = load_video_model()
    frames = generate_video(model, image, num_frames)
    return StreamingResponse(export_to_video_buffer(frames), media_type="video/mp4")


@app.get(
    "/generate/3d",
    responses={status.HTTP_200_OK: {"content": {"model/obj": {}}}},
    response_class=StreamingResponse,
)
def serve_text_to_3d_model_controller(prompt: str, num_inference_steps: int = 25):
    model = load_3d_model()
    mesh = generate_3d_geometry(model, prompt, num_inference_steps)
    response = StreamingResponse(mesh_to_obj_buffer(mesh), media_type="model/obj")
    response.headers["Content-Disposition"] = f"attachment; filename={prompt}.obj"
    return response


@app.get(
    "/generate/bentoml/image",
    responses={status.HTTP_200_OK: {"content": {"image/png": {}}}},
    response_class=Response,
)
async def serve_bentoml_text_to_image_controller(prompt: str):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:5000/generate", json={"prompt": prompt}
        )
    return Response(content=response.content, media_type="image/png")


@app.get("/generate/openai/text")
def serve_openai_language_model_controller(prompt: str) -> str | None:
    response = openai_client.chat.completions.create(
        model="gpt-3.5-turbo",
        messages=[
            {"role": "system", "content": f"{system_prompt}"},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content


@app.get("/generate/text/stream")
async def stream_ollama(
        prompt: str,
        background_task: BackgroundTasks,
        session: DBSessionDep,
        conversation_id: int | None = None,
) -> StreamingResponse:
    if conversation_id is None:
        conversation = await ConversationRepository(session).create(
            ConversationCreate(title=prompt, model_type='ollama'))
        background_task.add_task(
            update_conversation, prompt, conversation.id, session
        )
    else:
        conversation = await ConversationRepository(session).get(conversation_id)
        if conversation is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    response = ollama_chat_client.chat_stream(prompt)

    stream_1, stream_2 = asyncstdlib.tee(response)
    background_task.add_task(
        store_message, prompt, ''.join([it async for it in stream_1]), conversation.id, session
    )
    return StreamingResponse(stream_2)


app.include_router(conversations_router)
