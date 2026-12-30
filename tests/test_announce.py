import pytest

from jeff.announce import announcement
from jeff.riot import SOLO, Game
from jeff.tracker import Result


@pytest.mark.parametrize("win, kills, deaths, here", [
    (False, 2, 10, True),
    (True, 2, 10, False),
    (False, 2, 5, False),
    (False, 9, 10, True),
    (False, 10, 10, False),
    (False, 20, 10, False),
])
def test_here_only_on_defeat_with_kda_below_one(win, kills, deaths, here):
    game = Game("A", SOLO, 100, win, "Ahri", kills, deaths, 0, "Faker", "KR1")
    message = announcement({"discord_id": 3, "game_name": "Faker"}, Result(game))
    assert message["content"].startswith("@here ") is here
    assert "<@3>" in message["content"]
    assert ("allowed_mentions" in message) is here
    if here:
        assert message["allowed_mentions"].to_dict()["parse"] == ["everyone", "users"]
