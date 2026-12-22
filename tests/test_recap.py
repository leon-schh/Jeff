import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from jeff.recap import PARIS, period_start, recap, recap_roasts, recap_text


def test_day_starts_at_midnight_in_paris():
    now = int(datetime(2026, 12, 22, 0, 30, tzinfo=PARIS).timestamp())
    assert period_start("day", now) == now - 1800
    assert period_start("week", now) == now - 7 * 86400


def row(player_id, wins, losses, lp=None):
    return {
        "id": player_id, "discord_id": player_id * 10, "game_name": f"J{player_id}",
        "wins": wins, "losses": losses, "lp": lp,
    }


def test_recap_text():
    assert recap_text([row(1, 3, 1, 38), row(2, 0, 2)]) == (
        "### J1\n3 V / 1 D · 📈 **+38 LP**\n🟩🟩🟩🟩🟩🟩🟩🟩🟥🟥 75 %\n"
        "### J2\n0 V / 2 D · LP inconnus\n🟥🟥🟥🟥🟥🟥🟥🟥🟥🟥 0 %"
    )
    assert recap_text([]) == ""


def test_roasts_only_players_below_30_percent():
    roasts = recap_roasts([row(1, 3, 3), row(2, 3, 7), row(3, 2, 5)])
    assert "<@30>" in roasts
    assert len(roasts.splitlines()) == 1


def test_roast_replies_to_the_recap_message():
    client = SimpleNamespace(db=SimpleNamespace(ranked_totals=lambda *_: [row(3, 0, 5)]), post=AsyncMock())
    interaction = SimpleNamespace(client=client, guild_id=1, channel_id=2, response=AsyncMock(), followup=AsyncMock())
    asyncio.run(recap.callback(interaction, "week"))
    call = client.post.await_args
    assert call.args == (2,)
    assert "<@30>" in call.kwargs["content"]
    assert call.kwargs["reference"] is interaction.followup.send.return_value
