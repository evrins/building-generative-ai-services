from typing import AsyncGenerator

import ollama


class OllamaChatClient:
    def __init__(self):
        self.aclient = ollama.AsyncClient()

    async def chat_stream(
            self,
            prompt: str,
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
            yield content
            # await asyncio.sleep(0.05)


ollama_chat_client = OllamaChatClient()
