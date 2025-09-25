import asyncio
from typing import AsyncGenerator

import ollama
from dotenv import load_dotenv
from starlette.websockets import WebSocket

load_dotenv()


class OllamaChatClient:
    def __init__(self):
        self.aclient = ollama.AsyncClient()

    async def chat_stream(
            self,
            prompt: str,
            mode: str = 'sse',
    ) -> AsyncGenerator[str, None]:
        stream = await self.aclient.chat(
            model='qwen3-coder:480b-cloud',
            messages=[
                {
                    'role': 'user',
                    'content': prompt,
                }
            ],
            stream=True,
        )

        async for chunk in stream:
            content = chunk.message.content
            yield f'data: {content or ''}\n\n' if mode == 'sse' else content
            await asyncio.sleep(0.05)

        if mode == 'sse':
            yield f'data: [DONE]\n\n'


ollama_chat_client = OllamaChatClient()


class WSConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, ws: WebSocket):
        self.active_connections.append(ws)

    async def disconnect(self, ws: WebSocket):
        self.active_connections.remove(ws)

    @staticmethod
    async def receive(ws: WebSocket) -> str:
        return await ws.receive_text()

    @staticmethod
    async def send(
            message: str | bytes | list | dict,
            ws: WebSocket):
        if isinstance(message, str):
            await ws.send_text(message)
        elif isinstance(message, bytes):
            await ws.send_bytes(message)
        else:
            await ws.send_json(message)

    async def broadcast(self, message: str | bytes | list | dict):
        for conn in self.active_connections:
            await self.send(message, conn)


ws_manager = WSConnectionManager()
