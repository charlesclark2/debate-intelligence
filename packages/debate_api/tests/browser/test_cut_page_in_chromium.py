"""The Cut a card pages in Chromium, at a Chromebook's sizes and a phone's (`v1-e42-t04`).

What only a browser shows: the script sends the form and goes to the cut's page, that page follows the job
and loads the card by itself, Copy card's write is allowed, the removal asks first, and every page passes the
checks the search pages pass (the edge's CSP, no sideways scroll, axe). The browser and the app are
`test_search_pages_in_chromium.py`'s. Everything on the pages is made up.

Marked `slow`, as that file is.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any, Final

import pytest
from playwright.sync_api import Browser, expect, sync_playwright

from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import CutFailure, CutStage, failure_message
from debate_core.application.cut_jobs.spending import WEB_CUT_CAPS
from debate_core.domain import CitationField, VerificationStatus
from debate_core.evidence.card_types import CardType
from debate_core.retrieval.passage_check import MissingCount, PassageCounts, TextKind
from debate_core.testing.builders import build_card, build_citation

from ..test_cut_job_routes import TOPICS, OpenCutting
from .test_search_pages_in_chromium import VIEWPORTS, Pilot

pytestmark = pytest.mark.slow
expect.set_options(timeout=8_000)

SENTENCE: Final = "Granite quarries close early in windy years"


@pytest.fixture(scope="module")
def chromium() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="chromium")
        yield browser
        browser.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_a_student_cuts_watches_copies_and_removes_on_the_cut_pages(
    auth_world: Any, chromium: Browser, viewport: str
) -> None:
    cutting = OpenCutting(auth_world)
    cutting.choices = CutChoices(
        topics=TOPICS, card_types=(CardType.LINK, CardType.IMPACT), sent_to=ModelCompany.ANTHROPIC
    )
    pilot = Pilot(auth_world, chromium, dict(VIEWPORTS[viewport]))
    page = pilot.page
    page.set_default_timeout(8_000)
    try:
        pilot.sign_in_as_student("debater.one", "card-cutting")
        page.goto(pilot.origin + "/account")
        page.get_by_role("link", name="Cut a card").click()
        pilot.check_page()

        cut = page.locator("main").get_by_role("button", name="Cut a card")
        page.get_by_label("Your sentence").fill(SENTENCE)
        page.get_by_label("Topic").select_option(TOPICS[0].topic_id)
        cut.click()
        assert cutting.jobs.jobs == {}, "the form does not go without a type"
        page.get_by_label("Impact").check()
        cut.click()
        page.wait_for_url("**/cut/*")
        (job_id,) = cutting.jobs.jobs
        progress = page.locator("[data-tub-cut-status]")
        expect(progress).to_have_text("Waiting to start.")
        pilot.check_page()

        cutting.jobs.failing.add("read")
        expect(progress).to_contain_text("could not be looked up")
        cutting.jobs.failing.clear()
        cutting.jobs.claim(job_id, claim_id="a-claim", now=auth_world.clock())
        cutting.jobs.record_stage(job_id, claim_id="a-claim", stage=CutStage.CHECKING)
        expect(progress).to_contain_text("Checking the card's words")

        card = build_card(verification_status=VerificationStatus.VERIFIED)
        lacking = PassageCounts((MissingCount(TextKind.HEADING, 1, 30),))
        cutting.end(job_id, card=card, passage=lacking, every_word_underlined=True)
        expect(page.get_by_role("heading", name=card.tag)).to_be_visible(timeout=8_000)
        expect(page.get_by_text("This card is missing 1 section heading from the article.")).to_be_visible()
        expect(page.get_by_text("Every word of this card is underlined")).to_be_visible()
        pilot.check_page()

        # By keyboard the warning's link comes first, then the box, which is read out with the card's tag.
        page.locator(".back-link a").focus()
        for reached in ("Open the article (opens in a new tab)", "Copy card"):
            page.keyboard.press("Tab")
            expect(page.locator(":focus")).to_have_text(reached)
        expect(page.get_by_role("group", name=card.tag).locator(":focus")).to_have_count(1)
        page.keyboard.press("Enter")
        expect(page.locator("[data-tub-copy-message]")).to_contain_text("Copied.")
        assert pilot.read_clipboard()["text"].endswith(card.evidence_text)

        asked: list[str] = []
        answers = iter([False, True])

        def answer(dialog: Any) -> None:
            asked.append(dialog.message)
            if next(answers):
                dialog.accept()
            else:
                dialog.dismiss()

        page.on("dialog", answer)
        remove = page.get_by_role("button", name="Remove from my list")
        remove.click()
        assert cutting.jobs.jobs[job_id].removed_at is None, "the student said no"
        remove.click()
        page.wait_for_url("**/cut?done=removed")
        assert asked == ["Remove this cut from your list? You can't bring it back."] * 2
        assert cutting.jobs.jobs[job_id].removed_at is not None
        expect(page.get_by_text("The cut is off your list.")).to_be_visible()
        first = job_id

        page.get_by_label("Your sentence").fill(SENTENCE)
        page.get_by_label("Topic").select_option(TOPICS[0].topic_id)
        page.get_by_label("Impact").check()
        cut.click()
        page.wait_for_url("**/cut/*")
        (job_id,) = cutting.jobs.jobs.keys() - {first}
        cutting.end(job_id, failure=CutFailure.CITE_NOT_CONFIRMED)
        expect(page.get_by_role("heading", name="No card was cut")).to_be_visible(timeout=8_000)
        expect(page.get_by_text(failure_message(CutFailure.CITE_NOT_CONFIRMED))).to_be_visible()
        pilot.check_page()
        assert pilot.foreign == []
    finally:
        pilot.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_the_coach_refused_at_the_limit_keeps_what_was_typed_and_chooses_one_more_cut(
    auth_world: Any, chromium: Browser, viewport: str
) -> None:
    """`v1-e42-t18`. The hour's six are used from another tab once the form is open."""
    cutting = OpenCutting(auth_world, caps=WEB_CUT_CAPS["dev"])
    pilot = Pilot(auth_world, chromium, dict(VIEWPORTS[viewport]))
    page = pilot.page
    page.set_default_timeout(8_000)
    try:
        pilot.sign_in_as_student("coach.one", "coach")
        subject = auth_world.session_for("coach.one").subject
        page.goto(pilot.origin + "/cut")
        choice = page.get_by_label("Cut one more card past my limit")
        expect(choice).to_be_hidden()
        page.get_by_label("Your sentence").fill(SENTENCE)
        page.get_by_label("Topic").select_option(TOPICS[0].topic_id)
        for _ in range(6):
            cutting.jobs.count_submission(subject, auth_world.clock())
        cut = page.locator("main").get_by_role("button", name="Cut a card")
        cut.click()

        expect(choice).to_be_focused()
        expect(choice).to_have_accessible_description(re.compile("your limit of 6 requests an hour"))
        expect(choice).not_to_be_checked()
        expect(page.get_by_label("Your sentence")).to_have_value(SENTENCE)
        pilot.check_page()
        cut.click()
        assert cutting.jobs.jobs == {}, "the form does not go without the choice"
        choice.check()
        cut.click()
        page.wait_for_url("**/cut/*")
        (job,) = cutting.jobs.jobs.values()
        assert (job.sentence, job.past_limit) == (SENTENCE, True)
        cutting.end(job.job_id, failure=CutFailure.CITE_NOT_CONFIRMED)

        page.goto(pilot.origin + "/cut")
        expect(choice).to_be_visible()
        expect(choice).not_to_be_checked()
        pilot.check_page()
        assert pilot.foreign == []
    finally:
        pilot.close()


@pytest.mark.parametrize("viewport", list(VIEWPORTS))
def test_a_student_finishes_the_cite_of_a_cut_after_a_refusal_that_keeps_what_was_typed(
    auth_world: Any, chromium: Browser, viewport: str
) -> None:
    """`v1-e42-t27`. Each sentence is beside its own field and read out with it, and the first is focused."""
    cutting = OpenCutting(auth_world)
    lacking = CitationField[Any]()
    cite = build_citation().evolve(authors=lacking, published_at=lacking)
    card = build_card(verification_status=VerificationStatus.UNVERIFIED, citation=cite)
    pilot = Pilot(auth_world, chromium, dict(VIEWPORTS[viewport]))
    page = pilot.page
    page.set_default_timeout(8_000)
    try:
        pilot.sign_in_as_student("debater.one", "card-cutting")
        job_id = cutting.submitted(cutting.student("debater.one"))
        cutting.end(job_id, card=card, cite_gaps=("authors", "published_at"))
        page.goto(f"{pilot.origin}/cut/{job_id}")
        expect(page.get_by_role("heading", name="Finish the cite")).to_be_visible()
        expect(page.get_by_role("button", name="Copy card")).to_have_count(0)
        pilot.check_page()

        author, year = page.get_by_label("Author", exact=True), page.get_by_label("Year")
        author.fill("Una Marsh; Ivo Reed")
        page.get_by_label("The article names no author").check()
        page.get_by_role("button", name="Save the cite").click()
        both = "You typed an author and also said that the article names none. Choose one."
        expect(author).to_have_accessible_description(re.compile(re.escape(both)))
        expect(author).to_be_focused()
        expect(year).to_have_accessible_description(re.compile("Fill in the year, or say that"))
        expect(author).to_have_value("Una Marsh; Ivo Reed")
        pilot.check_page()

        page.get_by_label("The article names no author").uncheck()
        year.fill("2019")
        page.get_by_label("Month").select_option("February")
        page.get_by_label("Day").fill("30")
        page.get_by_role("button", name="Save the cite").click()
        expect(page.get_by_text("That isn't a date an article can have. Check it.")).to_be_visible()
        expect(page.get_by_text(both)).to_have_count(0)
        expect(author).not_to_have_attribute("aria-invalid", "true")
        expect(page.get_by_label("Month")).to_have_value("2")

        page.get_by_label("Day").fill("28")
        page.get_by_role("button", name="Save the cite").click()
        value = page.locator("dd", has_text="Una Marsh, Ivo Reed").bounding_box()
        mark = page.get_by_text("Added by you, not confirmed").first.bounding_box()
        assert value and mark and value["x"] == mark["x"], "who added it stands under it, not under its name"
        page.get_by_text("Change what you added").click()
        expect(author).to_have_value("Una Marsh; Ivo Reed")
        expect(page.get_by_label("Day")).to_have_value("28")
        pilot.check_page()
        page.get_by_role("button", name="Copy card").click()
        expect(page.locator("[data-tub-copy-message]")).to_contain_text("Copied.")
        assert "Marsh and Reed 19 [" in pilot.read_clipboard()["text"]
        assert pilot.foreign == []
    finally:
        pilot.close()
