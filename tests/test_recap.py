import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from jeff import recap as module
from jeff.recap import PARIS, period_start, recap_roasts, recap_text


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


def row(player_id, queue, wins, losses):
    return {
        "id": player_id, "discord_id": player_id * 10, "game_name": "x",
        "queue": queue, "wins": wins, "losses": losses, "lp": None,
    }


def test_roasts_only_players_below_30_percent_across_queues():
    rows = [
        row(1, 420, 0, 3), row(1, 440, 3, 0),
        row(2, 420, 3, 7),
        row(3, 420, 2, 5),
    ]
    roasts = recap_roasts(rows)
    assert "<@30>" in roasts
    assert len(roasts.splitlines()) == 1


def test_roast_replies_to_the_recap_message(monkeypatch):
    monkeypatch.setattr(module, "render_card", AsyncMock(return_value=None))
    client = SimpleNamespace(db=SimpleNamespace(ranked_totals=lambda *_: [row(3, 420, 0, 5)]), post=AsyncMock())
    interaction = SimpleNamespace(client=client, guild_id=1, channel_id=2, response=AsyncMock(), followup=AsyncMock())
    asyncio.run(module.recap.callback(interaction, "week"))
    call = client.post.await_args
    assert call.args == (2,)
    assert "<@30>" in call.kwargs["content"]
    assert call.kwargs["reference"] is interaction.followup.send.return_value
