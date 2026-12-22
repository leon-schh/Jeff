import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id INTEGER PRIMARY KEY,
    guild_id INTEGER NOT NULL,
    channel_id INTEGER NOT NULL,
    discord_id INTEGER NOT NULL,
    game_name TEXT NOT NULL,
    tag_line TEXT NOT NULL,
    puuid TEXT NOT NULL,
    added_at INTEGER NOT NULL,
    backfilled INTEGER NOT NULL DEFAULT 0,
    UNIQUE (guild_id, puuid)
);
CREATE TABLE IF NOT EXISTS ranks (
    player_id INTEGER NOT NULL REFERENCES players(id),
    queue INTEGER NOT NULL,
    score INTEGER NOT NULL,
    played INTEGER NOT NULL,
    PRIMARY KEY (player_id, queue)
);
CREATE TABLE IF NOT EXISTS games (
    player_id INTEGER NOT NULL REFERENCES players(id),
    match_id TEXT NOT NULL,
    queue INTEGER NOT NULL,
    ended_at INTEGER NOT NULL,
    win INTEGER,
    lp_delta INTEGER,
    PRIMARY KEY (player_id, match_id)
);
CREATE TABLE IF NOT EXISTS live_games (
    player_id INTEGER PRIMARY KEY REFERENCES players(id),
    game_id INTEGER NOT NULL
);
"""


class Database:
    def __init__(self, path):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    def _write(self, sql, args):
        with self.conn:
            return self.conn.execute(sql, args)

    def add_player(self, guild_id, channel_id, discord_id, account, added_at, ranks):
        with self.conn:
            player_id = self.conn.execute(
                "INSERT INTO players (guild_id, channel_id, discord_id, game_name, tag_line, puuid, added_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (guild_id, channel_id, discord_id, account["gameName"], account["tagLine"], account["puuid"], added_at),
            ).lastrowid
            for queue, rank in ranks.items():
                self.conn.execute(
                    "INSERT INTO ranks VALUES (?, ?, ?, ?)", (player_id, queue, rank.score, rank.played)
                )
        return player_id

    def remove_player(self, player_id):
        with self.conn:
            self.conn.execute("DELETE FROM games WHERE player_id = ?", (player_id,))
            self.conn.execute("DELETE FROM live_games WHERE player_id = ?", (player_id,))
            self.conn.execute("DELETE FROM ranks WHERE player_id = ?", (player_id,))
            self.conn.execute("DELETE FROM players WHERE id = ?", (player_id,))

    def players(self, guild_id=None):
        if guild_id is None:
            return self.conn.execute("SELECT * FROM players ORDER BY id").fetchall()
        return self.conn.execute("SELECT * FROM players WHERE guild_id = ? ORDER BY id", (guild_id,)).fetchall()

    def link_member(self, guild_id, puuid, discord_id):
        self._write("UPDATE players SET discord_id = ? WHERE guild_id = ? AND puuid = ?", (discord_id, guild_id, puuid))

    def set_puuid(self, player_id, puuid):
        self._write("UPDATE players SET puuid = ? WHERE id = ?", (puuid, player_id))

    def set_name(self, player_id, game_name, tag_line):
        self._write("UPDATE players SET game_name = ?, tag_line = ? WHERE id = ?", (game_name, tag_line, player_id))

    def set_backfilled(self, player_id):
        self._write("UPDATE players SET backfilled = 1 WHERE id = ?", (player_id,))

    def rank(self, player_id, queue):
        return self.conn.execute(
            "SELECT score, played FROM ranks WHERE player_id = ? AND queue = ?", (player_id, queue)
        ).fetchone()

    def set_rank(self, player_id, queue, rank):
        if rank is None:
            self._write("DELETE FROM ranks WHERE player_id = ? AND queue = ?", (player_id, queue))
        else:
            self._write("REPLACE INTO ranks VALUES (?, ?, ?, ?)", (player_id, queue, rank.score, rank.played))

    def live_game(self, player_id):
        row = self.conn.execute("SELECT game_id FROM live_games WHERE player_id = ?", (player_id,)).fetchone()
        return row["game_id"] if row else None

    def set_live_game(self, player_id, game_id):
        self._write("REPLACE INTO live_games VALUES (?, ?)", (player_id, game_id))

    def known_games(self, player_id):
        rows = self.conn.execute("SELECT match_id FROM games WHERE player_id = ?", (player_id,))
        return {row["match_id"] for row in rows}

    def add_game(self, player_id, game, lp_delta=None):
        self._write(
            "INSERT INTO games VALUES (?, ?, ?, ?, ?, ?)",
            (player_id, game.match_id, game.queue, game.ended_at, game.win, lp_delta),
        )

    def ranked_totals(self, guild_id, since):
        return self.conn.execute(
            "SELECT p.id, p.discord_id, p.game_name, g.queue, SUM(g.win) AS wins, SUM(1 - g.win) AS losses,"
            " SUM(g.lp_delta) AS lp"
            " FROM players p JOIN games g ON g.player_id = p.id"
            " WHERE p.guild_id = ? AND g.ended_at >= ? AND g.win IS NOT NULL AND g.queue IN (420, 440)"
            " GROUP BY p.id, g.queue ORDER BY p.id, g.queue",
            (guild_id, since),
        ).fetchall()
