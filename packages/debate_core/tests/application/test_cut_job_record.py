"""The cut job's record: its ids, its deadlines, its two lifetimes and what it accepts (`v1-e42-t02`)."""

from __future__ import annotations

from dataclasses import replace
from datetime import timedelta

import pytest

from debate_core.application.cut_jobs.record import (
    CutCost,
    CutFailure,
    CutJob,
    CutState,
    InvalidCutRequest,
    checked_link,
    checked_sentence,
    failure_message,
    is_job_id,
    job_id_for,
    standing,
    standing_for_its_student,
)
from debate_core.testing.contracts.cut_job_store import CREATED_AT, a_cut_job

DAY, MINUTE, INSTANT = timedelta(days=1), timedelta(minutes=1), timedelta(milliseconds=1)
TOKEN = "a-submission-token-0001"


def state_at(job: CutJob, after: timedelta) -> tuple[CutState, CutFailure | None] | None:
    now = standing(job, CREATED_AT + after)
    return None if now is None else (now.state, now.failure)


@pytest.mark.parametrize("state", list(CutState))
def test_a_cut_job_is_its_students_for_seven_days_and_kept_for_ninety(state: CutState) -> None:
    job = replace(a_cut_job(), state=state, started_at=CREATED_AT)

    def kept(after: timedelta) -> tuple[bool, bool]:
        now = CREATED_AT + after
        return standing_for_its_student(job, now) is not None, standing(job, now) is not None

    assert kept(7 * DAY - INSTANT) == (True, True)
    assert kept(7 * DAY) == (False, True)
    assert kept(90 * DAY - INSTANT) == (False, True)
    assert kept(90 * DAY) == (False, False)


def test_a_cut_job_nobody_claims_has_failed_after_eleven_minutes() -> None:
    assert state_at(a_cut_job(), 11 * MINUTE - INSTANT) == (CutState.QUEUED, None)
    assert state_at(a_cut_job(), 11 * MINUTE) == (CutState.FAILED, CutFailure.NEVER_STARTED)


def test_a_cut_job_whose_worker_stopped_has_failed_sixteen_minutes_after_it_started() -> None:
    running = a_cut_job().claimed("claim", CREATED_AT + 5 * MINUTE)

    assert state_at(running, 21 * MINUTE - INSTANT) == (CutState.RUNNING, None)
    assert state_at(running, 21 * MINUTE) == (CutState.FAILED, CutFailure.WORKER_STOPPED)


def test_a_cut_job_id_is_one_submissions_and_says_nothing_of_it() -> None:
    job_id = job_id_for("subject-one", TOKEN)

    assert job_id == job_id_for("subject-one", TOKEN)
    assert is_job_id(job_id)
    assert job_id != job_id_for("subject-two", TOKEN)
    assert job_id != job_id_for("subject-one", TOKEN + "2")


@pytest.mark.parametrize("token", ["", "short", "a" * 65, "sixteen characters with spaces", TOKEN + "\n"])
def test_a_cut_job_id_needs_a_token_the_page_makes(token: str) -> None:
    with pytest.raises(InvalidCutRequest):
        job_id_for("subject", token)


@pytest.mark.parametrize(
    "text", ["", "f" * 31, "f" * 33, "F" * 32, "g" * 32, "f" * 32 + "\n", "../" + "f" * 29]
)
def test_other_text_is_not_a_cut_job_id(text: str) -> None:
    assert not is_job_id(text)


def test_a_cut_jobs_sentence_is_one_line_of_15_to_300_characters() -> None:
    assert checked_sentence("  War   is\tvery near" + chr(0xA0) + " us\n") == "War is very near us"
    assert checked_sentence("x" * 300) == "x" * 300
    for refused in (
        "",
        "   ",
        "x" * 14,
        "x" * 301,
        "one whole line\nand a second one",
        "a sentence with a \x00null",
        "a sentence turned" + chr(0x202E) + "round",
    ):
        with pytest.raises(InvalidCutRequest) as problem:
            checked_sentence(refused)
        assert not refused.strip() or refused not in str(problem.value)


def test_a_cut_jobs_link_is_a_web_address_or_nothing() -> None:
    assert checked_link(None) is None
    assert checked_link("  ") is None
    assert checked_link(" https://example.org/a?b=1 ") == "https://example.org/a?b=1"
    for refused in (
        "example.org/a",
        "ftp://example.org/a",
        "javascript:alert(1)",
        "file:///etc/passwd",
        "https://",
        "https://[::1",
        "https://example.org/a b",
        "https://example.org/a\nb",
        "https://example.org/" + "a" * 2_048,
        "https://someone:secret@example.org/a",
        "https://example.org:8443/a",
    ):
        with pytest.raises(InvalidCutRequest) as problem:
            checked_link(refused)
        assert "example.org" not in str(problem.value)


def test_a_cut_jobs_cost_is_rounded_up_and_an_unknown_one_is_never_zero() -> None:
    assert CutCost.of_usd(0.1) == CutCost(100_000)
    assert CutCost.of_usd(0.0000001) == CutCost(1)
    assert CutCost.of_usd(0) == CutCost(0)
    assert CutCost.of_usd(None) == CutCost(None)
    assert not CutCost.of_usd(None).known
    with pytest.raises(ValueError, match="never negative"):
        CutCost(-1)


def test_every_way_a_cut_job_fails_has_a_sentence_a_student_can_read() -> None:
    for failure in CutFailure:
        message = failure_message(failure)
        assert message.endswith(".")
        assert failure.value not in message
        assert "$" not in message


@pytest.mark.parametrize(
    ("failure", "message"),
    [
        (
            CutFailure.MODEL_DECLINED,
            "The AI declined this request. Try another article or sentence, or ask your coach.",
        ),
        (
            CutFailure.ARTICLE_IN_PDF,
            "The article on this page is inside a PDF. Try the PDF's own link, or pick another article.",
        ),
        (
            CutFailure.ARTICLE_DOES_NOT_SUPPORT,
            "This article does not support your sentence. Reword the sentence, or try another article.",
        ),
        (
            CutFailure.MODEL_LIMIT_REACHED,
            "Card cutting has used up this month's money. Tell your coach.",
        ),
        (CutFailure.MODEL_NOT_SET_UP, "Card cutting is not set up right now. Tell your coach."),
    ],
)
def test_a_failure_the_student_can_act_on_has_the_words_that_were_approved(
    failure: CutFailure, message: str
) -> None:
    assert failure_message(failure) == message


def test_a_cite_not_confirmed_is_said_as_a_passage_that_matched_and_no_part_of_the_cite_by_name() -> None:
    message = failure_message(CutFailure.CITE_NOT_CONFIRMED)

    assert message == (
        "A passage was found, and it matches its article. But part of the cite, such as who wrote the "
        "article or when it was published, could not be confirmed, so no card is shown. Try another article. "
        "If you gave a link, you can also show it to your coach."
    )


def test_a_cut_jobs_repr_leaves_out_what_the_student_typed() -> None:
    shown = repr(a_cut_job(link="https://example.org/private"))

    assert "Autonomous" not in shown
    assert "private" not in shown
    assert "debater.one" not in shown
