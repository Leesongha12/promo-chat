from typing import Literal

from pydantic import BaseModel, Field, field_validator


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=8, max_length=128)
# 아이디와 비밀번호의 허용 형식을 검사한다.


class ChatInput(BaseModel):
    channel: Literal["shorts", "instagram", "x"]
    question: str = Field(min_length=1, max_length=3000)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value):
        return value.strip() if isinstance(value, str) else value
# 질문의 앞뒤 공백을 지운 뒤 채널과 질문 길이를 검사한다.
