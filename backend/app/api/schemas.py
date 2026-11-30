"""Pydantic schemas matching Appendix A.2 and A.3 of the build plan."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class CreateSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: str


class AnswerRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    card_id: str
    chip_ids: list[str] | None = None
    drawing_png_base64: str | None = None
    reveal: bool | None = None


class ClueRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    card_id: str


class SessionMeta(BaseModel):
    session_id: UUID
    topic: str
    state: Literal["step", "next_cards"]
    step: int | None
    total_steps: int


class ImageOut(BaseModel):
    url: str
    credit: str
    alt: str


class ChipOut(BaseModel):
    id: str
    label: str
    own_idea: bool = False


class CardInput(BaseModel):
    kind: Literal["draw", "chips", "multi_chips", "ack"]
    min: int | None = None
    max: int | None = None
    chips: list[ChipOut] = []


class CluesInfo(BaseModel):
    available: int
    used: int
    reveal_available: bool


class AIComment(BaseModel):
    praise: str
    question: str


class NextCardChoice(BaseModel):
    id: str
    label: str
    image: ImageOut | None = None
    topic_id: str | None = None


class Card(BaseModel):
    session_id: UUID
    topic: str
    state: Literal["step", "next_cards"]
    step: int | None
    total_steps: int
    card_id: str
    text: str
    image: ImageOut | None = None
    input: CardInput | None = None
    clues: CluesInfo
    ai_comment: AIComment | None = None
    is_fallback: bool
    next_cards: list[NextCardChoice] | None = None


class CreationOut(BaseModel):
    text: str
    image: ImageOut | None = None


class AnswerResult(BaseModel):
    accepted: bool
    state: Literal["step", "next_cards"]
    step: int | None
    feedback: str | None = None
    creation: CreationOut | None = None
    next_topic: str | None = None


class ClueResult(BaseModel):
    level: int
    text: str
    used: int
    remaining: int
    reveal_available: bool


class Summary(BaseModel):
    session_id: UUID
    topic: str
    steps_done: int
    completed: bool
    own_ideas: int
    guesses_tapped: int
    clues_used: int
    fallbacks: int


class Health(BaseModel):
    status: Literal["ok", "degraded"]
    db: str
    topics: list[str]
    gemini_configured: bool


class ErrorDetail(BaseModel):
    code: str
    message: str
    reason: str | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
