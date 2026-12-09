from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=40, pattern=r"^[a-zA-Z0-9_-]+$")
    password: str = Field(min_length=8, max_length=128)
# 아이디와 비밀번호의 허용 형식을 검사한다.


class ChatInput(BaseModel):
    channel: Literal["shorts", "instagram", "x", "report"]
    question: str = Field(min_length=1, max_length=12000)

    @field_validator("question", mode="before")
    @classmethod
    def strip_question(cls, value):
        return value.strip() if isinstance(value, str) else value

    @model_validator(mode="after")
    def limit_draft_length(self):
        if self.channel != "report" and len(self.question) > 3000:
            raise ValueError("Draft requests must be at most 3000 characters.")
        return self


# 긴 시놉시스는 리포트에서만 받고 기존 홍보 초안의 입력 제한을 유지한다.


class WorkInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    title: str = Field(min_length=1, max_length=120)
    synopsis: str = Field(min_length=1, max_length=12000)
