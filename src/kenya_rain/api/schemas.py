"""Request bodies. Pydantic only (no web framework), so they can be tested on their own."""

from __future__ import annotations

import re
from datetime import date, timedelta

from pydantic import BaseModel, Field, field_validator

TOWN_RE = re.compile(r"^[a-z][a-z0-9_-]{1,30}$")
TAGS = ("spot_on", "too_cautious", "missed_rain", "too_many_alerts")


def _check_town(v: str) -> str:
    v = v.strip().lower()
    if not TOWN_RE.match(v):
        raise ValueError("town must be a short lower-case key such as 'nairobi'")
    return v


def _check_date(v: date) -> date:
    today = date.today()
    if not (today - timedelta(days=8) <= v <= today + timedelta(days=2)):
        raise ValueError("date must be within the last week or tomorrow")
    return v


class OutcomeIn(BaseModel):
    town: str
    target_date: date
    outcome: str = Field(pattern="^(yes|no|unsure)$")

    _t = field_validator("town")(_check_town)
    _d = field_validator("target_date")(_check_date)


class RatingIn(BaseModel):
    town: str
    target_date: date
    stars: int = Field(ge=1, le=5)
    tag: str | None = None

    _t = field_validator("town")(_check_town)
    _d = field_validator("target_date")(_check_date)

    @field_validator("tag")
    @classmethod
    def _tag(cls, v: str | None) -> str | None:
        if v is not None and v not in TAGS:
            raise ValueError(f"tag must be one of {TAGS}")
        return v


class QuestionIn(BaseModel):
    town: str | None = None
    text: str = Field(min_length=3, max_length=500)

    @field_validator("town")
    @classmethod
    def _town(cls, v: str | None) -> str | None:
        return None if v is None or not v.strip() else _check_town(v)

    @field_validator("text")
    @classmethod
    def _text(cls, v: str) -> str:
        v = " ".join(v.split())
        if len(v) < 3:
            raise ValueError("question is too short")
        return v


class AnswerIn(BaseModel):
    answer: str = Field(min_length=1, max_length=1000)
