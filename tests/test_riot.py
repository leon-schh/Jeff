from jeff.riot import Rank, parse_match


def test_score_is_continuous_across_promotions():
    assert Rank("GOLD", "I", 90, 1, 1).score + 25 == Rank("PLATINUM", "IV", 15, 2, 1).score
    assert Rank("DIAMOND", "I", 90, 1, 1).score + 25 == Rank("MASTER", "I", 15, 2, 1).score
    assert Rank("CHALLENGER", "I", 900, 1, 1).score - Rank("MASTER", "I", 100, 1, 1).score == 800


def test_parse_remake():
    participant = {
        "puuid": "me", "win": False, "championName": "Ahri", "kills": 0, "deaths": 0, "assists": 0,
        "gameEndedInEarlySurrender": True,
    }
    match = {
        "metadata": {"matchId": "EUW1_1"},
        "info": {"queueId": 420, "gameEndTimestamp": 5000, "participants": [participant]},
    }
    game = parse_match(match, "me")
    assert game.win is None
    assert game.ended_at == 5


def test_parse_aborted_game_with_missing_data():
    match = {
        "metadata": {"matchId": "EUW1_1"},
        "info": {"queueId": 420, "gameCreation": 5000, "endOfGameResult": "Abort_Unexpected", "participants": []},
    }
    game = parse_match(match, "me")
    assert (game.win, game.champion, game.ended_at) == (None, "", 5)


def test_parse_aborted_game_ignores_reported_defeat():
    participant = {"puuid": "me", "win": False, "championName": "Ahri", "kills": 1, "deaths": 2, "assists": 3}
    info = {"queueId": 420, "gameEndTimestamp": 5000, "participants": [participant]}
    match = {"metadata": {"matchId": "EUW1_1"}, "info": info}
    assert parse_match(match, "me").win is False
    info["endOfGameResult"] = "Abort_AntiCheatExit"
    assert parse_match(match, "me").win is None
