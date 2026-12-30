import asyncio

import pytest

from jeff.announce import announcement
from jeff.db import Database
from jeff.riot import SOLO, Game, Rank, RiotError
from jeff.tracker import Tracker

NOW = 1_000_000


def game(match_id, ended_at=NOW, win=True):
    return Game(match_id, SOLO, ended_at, win, "Ahri", 5, 2, 7, "Faker", "KR1")


def gold(lp, played):
    return Rank("GOLD", "II", lp, played, 0)


class FakeRiot:
    def __init__(self):
        self.games = {}
        self.entries = {}
        self.puuid = "puuid"

    def play(self, *games):
        self.games.update({g.match_id: g for g in games})

    async def match_ids(self, puuid, start_time):
        if puuid != self.puuid:
            raise RiotError(400)
        return list(self.games)

    async def game(self, match_id, puuid):
        return self.games[match_id]

    async def ranks(self, puuid):
        return self.entries

    async def account(self, game_name, tag_line):
        return {"puuid": self.puuid, "gameName": game_name, "tagLine": tag_line}


@pytest.fixture
def env():
    db, riot = Database(":memory:"), FakeRiot()
    account = {"puuid": "puuid", "gameName": "Faker", "tagLine": "KR1"}
    db.add_player(1, 2, 3, account, NOW - 1000, {SOLO: gold(50, 10)})
    tracker = Tracker(db, riot)
    return db, riot, lambda now=NOW: asyncio.run(tracker.check(db.players()[0], now))


def test_announces_once_with_lp_delta(env):
    db, riot, check = env
    riot.play(game("A"))
    riot.entries = {SOLO: gold(70, 11)}
    [result] = check()
    assert result.lp_delta == 20
    message = announcement(db.players()[0], result)
    assert "<@3>" in message["content"]
    assert [f.value for f in message["embed"].fields] == [
        "⚔️ **5 / 2 / 7**\nratio 6.0", "📈 **+20 LP**", "🟡 Or II · **70 LP**",
    ]
    assert check() == []


def test_waits_for_league_update_then_gives_up(env):
    _, riot, check = env
    riot.play(game("A"))
    riot.entries = {SOLO: gold(50, 10)}
    assert check() == []
    [result] = check(NOW + 601)
    assert result.lp_delta is None


def test_games_before_add_are_stored_silently(env):
    db, riot, check = env
    riot.play(game("A", NOW - 5000), game("B", NOW - 4000, win=False))
    assert check() == []
    [row] = db.ranked_totals(1, 0, NOW + 1)
    assert (row["wins"], row["losses"], row["lp"]) == (1, 1, None)


def test_batch_puts_total_delta_on_last_game(env):
    db, riot, check = env
    riot.play(game("A", NOW - 10), game("B", NOW, win=False))
    riot.entries = {SOLO: gold(48, 12)}
    first, last = check()
    assert (first.lp_delta, last.lp_delta, last.lp_games) == (None, -2, 2)
    assert db.ranked_totals(1, 0, NOW + 1)[0]["lp"] == -2


def test_cancelled_game_is_announced_but_not_counted(env):
    db, riot, check = env
    riot.play(game("A", NOW - 10, win=None), game("B"))
    cancelled, played = check()
    assert (cancelled.game.match_id, played.game.match_id) == ("A", "B")
    assert (played.lp_delta, played.rank) == (None, None)
    message = announcement(db.players()[0], cancelled)
    assert "Partie annulée" in message["embed"].title
    announcement(db.players()[0], played)
    [row] = db.ranked_totals(1, 0, NOW + 1)
    assert (row["wins"], row["losses"]) == (1, 0)
    assert check() == []


def test_puuid_is_refreshed_after_key_change(env):
    db, riot, check = env
    riot.puuid = "new"
    assert check() == []
    assert db.players()[0]["puuid"] == "new"
