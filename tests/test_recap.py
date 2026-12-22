from datetime import datetime

from jeff.recap import PARIS, period_start, recap_text


def test_day_starts_at_midnight_in_paris():
    now = int(datetime(2026, 12, 22, 0, 30, tzinfo=PARIS).timestamp())
    assert period_start("day", now) == now - 1800
    assert period_start("week", now) == now - 7 * 86400


def test_recap_groups_queues_by_player():
    rows = [
        {"id": 1, "game_name": "Faker", "queue": 420, "wins": 3, "losses": 1, "lp": 38},
        {"id": 1, "game_name": "Faker", "queue": 440, "wins": 0, "losses": 2, "lp": None},
    ]
    assert recap_text(rows) == (
        "**Faker**\nSolo/Duo : 3 V / 1 D (75 %) · **+38 LP**\nFlex : 0 V / 2 D (0 %) · LP inconnus"
    )
    assert recap_text([]) == ""
