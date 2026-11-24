"""Add-on Ideas: mostly-Jira Ideas are framed as Marketplace apps in every prompt about them."""

import pytest

from ideafinder.db.models import FitProfile
from ideafinder.pipeline import briefing, fit
from ideafinder.pipeline.addon import ADDONS, addon_for
from ideafinder.pipeline.extract import Chunk, render_chunk
from ideafinder.pipeline.summary import summarize

JIRA = ADDONS["jira_atlassian"]


async def idea_from(evidence, jira: int, other: int):
    ids = [await evidence.signal(None, f"j{i}", source="jira_atlassian") for i in range(jira)]
    ids += [await evidence.signal(None, f"h{i}") for i in range(other)]
    return await evidence.idea(ids, state="inbox")


@pytest.mark.db
async def test_an_idea_is_an_addon_idea_when_most_evidence_is_from_jira(session, evidence):
    assert await addon_for(session, (await idea_from(evidence, 2, 2)).id) is JIRA  # half counts
    assert await addon_for(session, (await idea_from(evidence, 1, 2)).id) is None
    assert await addon_for(session, (await idea_from(evidence, 0, 0)).id) is None


@pytest.mark.db
async def test_summary_fit_check_and_briefing_are_told_the_product_shape(
    session, llm, fake, evidence
):
    jira_idea = await idea_from(evidence, 3, 1)
    hn_idea = await idea_from(evidence, 0, 3)
    profile = FitProfile(id=fit.PROFILE_ID, version=1, deal_breakers=["needs custom hardware"])
    for idea in (jira_idea, hn_idea):
        await summarize(session, llm, idea, None)
        fake.answer("fit_check", deal_breakers=[], fit=0.5, b2b=True, solo_buildable=0.5, notes="")
        await fit.check(session, llm, idea, profile)

    jira_summary, hn_summary = fake.prompts["summary"]
    jira_fit, hn_fit = fake.prompts["fit_check"]
    assert (
        f"Product shape: {JIRA.note}" in jira_summary and f"Product shape: {JIRA.note}" in jira_fit
    )
    assert "Product shape" not in hn_summary and "Product shape" not in hn_fit

    jira_brief = await briefing.build_prompt(session, jira_idea, None, None)
    assert f"## Product shape\n\n{JIRA.note}\n\n{JIRA.briefing}" in jira_brief
    assert "## Product shape" not in await briefing.build_prompt(session, hn_idea, None, None)


def test_jira_extraction_only_counts_problems_an_app_could_solve():
    text = render_chunk(Chunk("jira_atlassian", "T", []))
    assert "Marketplace app can add reports" in text
