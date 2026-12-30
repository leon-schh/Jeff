import pytest

from jeff import roasts
from jeff.recap import MAX_ROASTS

MENTION = "<@1234567890123456789>"
GAME = {"m": MENTION, "c": "Aurelion Sol", "k": 10, "d": 12, "a": 10}


@pytest.mark.parametrize("phrases, values", [
    (roasts.LIVE, {"m": MENTION, "c": "Aurelion Sol"}),
    (roasts.LOSS, GAME),
    (roasts.FEED, GAME),
    (roasts.WIN, GAME),
    (roasts.CARRIED, GAME),
    (roasts.RECAP, {"m": MENTION, "w": 10, "l": 30, "p": 25}),
])
def test_phrases_are_valid(phrases, values):
    assert len(set(phrases)) == len(phrases)
    assert all(MENTION in phrase.format(**values) for phrase in phrases)


def test_longest_recap_fits_in_a_message():
    lines = sorted((p.format(m=MENTION, w=10, l=30, p=25) for p in roasts.RECAP), key=len, reverse=True)
    assert len("\n".join(lines[:MAX_ROASTS])) <= 2000
