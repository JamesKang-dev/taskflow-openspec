from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

TaskStatus = Literal["TODO", "DOING", "DONE"]


# ── Auth ──────────────────────────────────────────────
class SignupIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    team_id: int | None

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    token: str
    user: UserOut


# ── Team ──────────────────────────────────────────────
class TeamCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=30)


class TeamJoinIn(BaseModel):
    invite_code: str

    @field_validator("invite_code")
    @classmethod
    def normalize(cls, v: str) -> str:
        return v.strip().upper()


class TeamOut(BaseModel):
    id: int
    name: str
    invite_code: str
    owner_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class MemberOut(BaseModel):
    id: int
    email: str
    role: Literal["owner", "member"]
    created_at: datetime


# ── Task ──────────────────────────────────────────────
class TaskCreateIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    assignee_id: int | None = None


class TaskUpdateIn(BaseModel):
    title: str = Field(min_length=1, max_length=100)
    assignee_id: int | None = None


class TaskStatusIn(BaseModel):
    status: TaskStatus


class TaskOut(BaseModel):
    id: int
    team_id: int
    title: str
    status: TaskStatus
    creator_id: int
    assignee_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


# ── Chat ──────────────────────────────────────────────
class MessageCreateIn(BaseModel):
    # max_length is intentionally not enforced here - the router raises a
    # dedicated 400 TOO_LONG error so the API contract matches specs/chat/spec.md
    content: str = Field(min_length=1)


class MessageOut(BaseModel):
    id: int
    team_id: int
    user_id: int
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}
