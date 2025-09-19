import os

from fastapi import FastAPI
from fastapi.openapi.utils import status_code_ranges
from openai import OpenAI

from dotenv import load_dotenv
from pydantic import BaseModel, validator, field_validator
from starlette import status
from starlette.responses import RedirectResponse

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY")

app = FastAPI()

openai_client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key)


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs", status_code=status.HTTP_303_SEE_OTHER)

@app.get("/chat")
async def chat(prompt: str = 'inspire me'):
    response = openai_client.chat.completions.create(
        model='gpt-4o',
        messages=[
            {'role': 'system', 'content': 'You are a helpful assistant.'},
            {'role': 'user', 'content': prompt},
        ],
    )

    statement = response.choices[0].message.content
    return {'statement': statement}


class UserCreate(BaseModel):
    name: str
    password: str

    @field_validator('password')
    def validate_password(cls, value):
        if len(value) < 8:
            raise ValueError('Password must be at least 8 characters')

        if not any(c.isdigit() for c in value):
            raise ValueError('Password must contain numbers')

        if not any(c.isupper() for c in value):
            raise ValueError('Password must contain uppercase letters')

        return value


@app.post("/users")
async def create_user(user: UserCreate):
    return {
        'name': user.name,
        'message': 'Account successfully created',
    }

if __name__ == '__main__':
    import uvicorn

    uvicorn.run(app)
