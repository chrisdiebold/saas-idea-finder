"""Add-on Ideas: Ideas whose evidence comes mostly from a platform vendor's own feedback channel.

The people in Atlassian's public Jira are customers of Jira and Confluence asking Atlassian for
features. A solo founder can't replace those products, but can sell an app that works inside
them. Left alone, the Summary, Fit check and Briefing treat "no product has been chosen yet" as
licence to propose a better Jira; this tells them the product is a Marketplace app.
"""

from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ideafinder.db.models import IdeaSignal, Item, Signal, Source

# The share of an Idea's Signals that must come from the Source for the Idea to count as an
# add-on Idea. Below it the problem shows up elsewhere too, so a standalone product is fair game.
MAJORITY = 0.5


@dataclass(frozen=True)
class Addon:
    note: str  # for every prompt about the Idea: what kind of product it is
    briefing: str  # extra instructions for the Briefing's research


ADDONS = {
    "jira_atlassian": Addon(
        note=(
            "Most of this Idea's evidence comes from Atlassian's public suggestion tracker, "
            "written by customers of Jira and Confluence. The product to consider is an "
            "Atlassian Marketplace app (built on Forge or Connect) that works inside Jira or "
            "Confluence. Building a replacement for Jira or Confluence is not an option for "
            "this founder. If only Atlassian could fix the problem (a bug, performance, pricing "
            "or licensing, or behaviour an app can't change), say so plainly."
        ),
        briefing=(
            "Write the whole Briefing about that app. Competitors are the existing Marketplace "
            "apps for this problem (with their Marketplace pricing and install counts where "
            "shown) and whether Atlassian has it on its public roadmap. Reach starts with the "
            "Marketplace listing. Build covers what the app platform's APIs allow, and says "
            "plainly if they can't do what the MVP needs."
        ),
    ),
}


async def addon_for(session: AsyncSession, idea_id: int) -> Addon | None:
    """The add-on framing for the Source most of the Idea's Signals come from, if it has one."""
    rows = (
        await session.execute(
            select(Source.key, func.count())
            .join(Item, Item.source_id == Source.id)
            .join(Signal, Signal.item_id == Item.id)
            .join(IdeaSignal, IdeaSignal.signal_id == Signal.id)
            .where(IdeaSignal.idea_id == idea_id)
            .group_by(Source.key)
        )
    ).all()
    total = sum(n for _, n in rows)
    for key, n in rows:
        if key in ADDONS and n / total >= MAJORITY:
            return ADDONS[key]
    return None
