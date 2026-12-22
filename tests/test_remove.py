import sqlite3

import pytest

from jeff.db import Database
from jeff.remove import matching_ids
from jeff.riot import SOLO, Game, Rank


def test_remove_deletes_only_that_player():
    db = Database(":memory:")
    ranks = {SOLO: Rank("GOLD", "II", 50, 10, 0)}
    game = Game("A", SOLO, 100, True, "Ahri", 1, 1, 1, "", "")
    ids = []
    for name in ("Faker", "Caps"):
        account = {"puuid": name, "gameName": name, "tagLine": "EUW"}
        ids.append(db.add_player(1, 2, 3, account, 0, ranks))
        db.add_game(ids[-1], game)

    assert matching_ids(db.players(1), "fak") == ["Faker#EUW"]
    db.remove_player(ids[0])

    assert matching_ids(db.players(1), "") == ["Caps#EUW"]
    assert db.known_games(ids[0]) == set()
    assert db.rank(ids[0], SOLO) is None
    assert db.known_games(ids[1]) == {"A"}
    with pytest.raises(sqlite3.IntegrityError):
        db.add_game(ids[0], game)
