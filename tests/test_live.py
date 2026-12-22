import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from jeff import live
from jeff.db import Database
from jeff.riot import LiveGame, RiotClient, RiotError


@pytest.fixture
def db():
    db = Database(":memory:")
    db.add_player(1, 2, 3, {"puuid": "p", "gameName": "Faker", "tagLine": "KR1"}, 0, {})
    return db


def check(db, game):
    riot = SimpleNamespace(
        live_game=AsyncMock(return_value=game), champion=AsyncMock(return_value=("MonkeyKing", "Wukong"))
    )
    return asyncio.run(live.new_live_game(db, riot, db.players()[0]))


def test_each_live_game_is_announced_once(db):
    first, second = LiveGame(1, 420, 62, 30), LiveGame(2, 420, 62, -10)
    assert check(db, None) is None
    assert check(db, first) == (first, ("MonkeyKing", "Wukong"))
    assert check(db, first) is None
    assert check(db, second) is not None
    assert check(db, LiveGame(3, 420, 62, 1200)) is None
    db.remove_player(1)
    assert db.live_game(1) is None


def test_announcement_does_not_ping(db, monkeypatch):
    monkeypatch.setattr(live, "render_card", AsyncMock(return_value=None))
    message = asyncio.run(
        live.live_announcement(db.players()[0], LiveGame(1, 420, 62, 30), ("MonkeyKing", "Wukong"))
    )
    assert "<@3>" in message["content"] and "Wukong" in message["content"]
    assert message["allowed_mentions"].users is False
    assert "MonkeyKing_0.jpg" in message["embed"].image.url


def test_live_game_parsing():
    client = RiotClient(None, "key")
    data = {"gameId": 1, "gameQueueConfigId": 420, "gameLength": 5, "participants": [
        {"puuid": None, "championId": 1}, {"puuid": "p", "championId": 62},
    ]}
    client._get = AsyncMock(return_value=data)
    assert asyncio.run(client.live_game("p")) == LiveGame(1, 420, 62, 5)
    assert asyncio.run(client.live_game("hidden")) is None
    client._get = AsyncMock(side_effect=RiotError(404))
    assert asyncio.run(client.live_game("p")) is None
