import asyncio
from datetime import datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock

from jeff.db import Database
from jeff.recap import PARIS, period_start, post_daily_recaps, recap, recap_roasts, recap_text
from jeff.riot import SOLO, Game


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


def test_daily_recap_covers_yesterday_in_the_main_channel():
    db = Database(":memory:")
    for player_id, channel_id in ((1, 5), (2, 6), (3, 6)):
        account = {"puuid": str(player_id), "gameName": f"J{player_id}", "tagLine": "EUW"}
        db.add_player(1, channel_id, player_id * 10, account, 0, {})
    midnight = int(datetime(2026, 12, 30, tzinfo=PARIS).timestamp())
    for match_id, ended_at, win in (
        ("avant", midnight - 86401, True), ("debut", midnight - 86400, False),
        ("fin", midnight - 1, False), ("apres", midnight, True),
    ):
        db.add_game(1, Game(match_id, SOLO, ended_at, win, "Ahri", 0, 0, 0, "", ""))
    bot = SimpleNamespace(db=db, post=AsyncMock())

    asyncio.run(post_daily_recaps(bot, midnight + 60))

    recap_call, roast_call = bot.post.await_args_list
    assert recap_call.args == roast_call.args == (6,)
    assert recap_call.kwargs["embed"].title.endswith("du 29/12")
    assert "0 V / 2 D" in recap_call.kwargs["embed"].description
    assert "<@10>" in roast_call.kwargs["content"]
    assert roast_call.kwargs["reference"] is bot.post.return_value
