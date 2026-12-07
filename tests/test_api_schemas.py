"""Request-body validation (pydantic only; runs without FastAPI installed)."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from kenya_rain.api.schemas import AnswerIn, OutcomeIn, QuestionIn, RatingIn

TODAY = date.today()


def test_outcome_ok_and_normalised():
    o = OutcomeIn(town=" Nairobi ", target_date=TODAY, outcome="yes")
    assert o.town == "nairobi"


@pytest.mark.parametrize(
    "bad",
    [
        {"town": "Nairobi!", "target_date": TODAY, "outcome": "yes"},
        {"town": "nairobi", "target_date": TODAY - timedelta(days=40), "outcome": "yes"},
        {"town": "nairobi", "target_date": TODAY + timedelta(days=30), "outcome": "yes"},
        {"town": "nairobi", "target_date": TODAY, "outcome": "maybe"},
        {"town": "../etc", "target_date": TODAY, "outcome": "no"},
    ],
)
def test_outcome_rejects_bad_input(bad):
    with pytest.raises(ValidationError):
        OutcomeIn(**bad)


def test_rating_bounds_and_tags():
    assert RatingIn(town="nairobi", target_date=TODAY, stars=5, tag="spot_on").stars == 5
    assert RatingIn(town="nairobi", target_date=TODAY, stars=1).tag is None
    for bad in ({"stars": 0}, {"stars": 6}, {"stars": 3, "tag": "rude"}):
        with pytest.raises(ValidationError):
            RatingIn(town="nairobi", target_date=TODAY, **bad)


def test_question_cleaned_and_limited():
    q = QuestionIn(town="", text="  why   66%?  ")
    assert q.town is None and q.text == "why 66%?"
    with pytest.raises(ValidationError):
        QuestionIn(text="x" * 501)
    with pytest.raises(ValidationError):
        QuestionIn(text="  ab ")


def test_answer_required():
    with pytest.raises(ValidationError):
        AnswerIn(answer="")
