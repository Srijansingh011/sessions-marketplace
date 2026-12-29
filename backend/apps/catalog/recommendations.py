"""Ranks sessions for one person. Plain scoring rules, so every pick can be explained."""

import re
from dataclasses import dataclass

from apps.accounts.models import User

from .models import Session

Interest = User.Interest
Category = Session.Category

TITLE_POINTS = 3  # an interest's words appear in the title or summary
TEXT_POINTS = 1  # they appear only in the longer description
FAVOURITE_POINTS = 3  # taught by someone they saved
HISTORY_POINTS = 2  # same category as something they booked before
MIN_POINTS = 2  # below this the link is too weak to call a recommendation


@dataclass(frozen=True)
class Rule:
    reason: str
    categories: dict  # category -> points
    words: str  # word beginnings, as a regex alternation

    def score(self, session):
        points = self.categories.get(session.category, 0)
        if self._mentioned(f"{session.title} {session.summary}"):
            points += TITLE_POINTS
        elif self._mentioned(session.description):
            points += TEXT_POINTS
        return points

    def _mentioned(self, text):
        return re.search(rf"\b(?:{self.words})", text, re.IGNORECASE) is not None


RULES = {
    Interest.MEDITATION: Rule(
        "Based on your interest in meditation",
        {Category.MEDITATION: 4},
        "meditat|mindful|awareness",
    ),
    Interest.YOGA: Rule(
        "Based on your interest in yoga",
        {Category.YOGA: 4},
        "yoga|hatha|vinyasa|asana",
    ),
    Interest.STRESS: Rule(
        "Matches your goal: stress management",
        {Category.BREATHWORK: 3, Category.SOUND: 2, Category.MEDITATION: 1},
        "stress|relax|calm|tension|unwind|burnout",
    ),
    Interest.SLEEP: Rule(
        "Matches your goal: better sleep",
        {Category.SOUND: 1},
        "sleep|nidra|deep rest|insomnia|bedtime",
    ),
    Interest.MENTAL_WELLNESS: Rule(
        "Matches your goal: mental wellness",
        {Category.MEDITATION: 3, Category.BREATHWORK: 2, Category.SOUND: 1},
        r"mind\b|mental|anxi|emotion|mood",
    ),
    Interest.SPIRITUAL: Rule(
        "Matches your goal: spiritual growth",
        {Category.PHILOSOPHY: 4, Category.MEDITATION: 1},
        "spirit|gita|sutra|vedant|upanishad|mantra|chant",
    ),
    Interest.FITNESS: Rule(
        "Matches your goal: fitness",
        {Category.YOGA: 2},
        "fitness|strength|stretch|mobility|flexib|hatha|vinyasa|hips",
    ),
}


def rank(sessions, interests, booked_categories, favourite_creators=frozenset()):
    """Best match first, then soonest. Returns (session, reason) pairs."""
    ranked = []
    for session in sessions:
        matches = [(RULES[i].score(session), RULES[i].reason) for i in interests if i in RULES]
        if session.category in booked_categories:
            label = Category(session.category).label.lower()
            matches.append((HISTORY_POINTS, f"Because you booked {label} before"))
        if session.creator_id in favourite_creators:
            matches.append((FAVOURITE_POINTS, "From a teacher you saved"))
        total = sum(points for points, _ in matches)
        if total >= MIN_POINTS:
            # The strongest single match is the honest explanation.
            reason = max(matches, key=lambda match: match[0])[1]
            ranked.append((total, session, reason))
    ranked.sort(key=lambda item: (-item[0], item[1].starts_at, item[1].pk))
    return [(session, reason) for _, session, reason in ranked]
