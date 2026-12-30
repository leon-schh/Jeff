import logging
from dataclasses import dataclass

from .riot import SOLO, Game, Rank, RiotError

log = logging.getLogger(__name__)

HISTORY = 7 * 86400
LEAGUE_LAG = 600
MAX_ANNOUNCE_AGE = 6 * 3600


@dataclass(frozen=True)
class Result:
    game: Game
    rank: Rank | None = None
    lp_delta: int | None = None
    lp_games: int = 1


class Tracker:
    def __init__(self, db, riot):
        self.db = db
        self.riot = riot

    async def check(self, player, now):
        """Enregistre les nouvelles parties du joueur et renvoie celles à annoncer."""
        try:
            ids = await self._new_match_ids(player, now)
        except RiotError as error:
            if error.status != 400:
                raise
            # Les PUUID sont chiffrés par clé API : ils deviennent invalides si la clé change d'application
            account = await self.riot.account(player["game_name"], player["tag_line"])
            self.db.set_puuid(player["id"], account["puuid"])
            return []

        live = []
        for match_id in ids:
            try:
                game = await self.riot.game(match_id, player["puuid"])
            except RiotError as error:
                if error.status != 404:
                    raise
                continue
            if game.ended_at <= player["added_at"]:
                self.db.add_game(player["id"], game)
            else:
                live.append(game)
        if not live:
            return []

        live.sort(key=lambda game: game.ended_at)
        latest = live[-1]
        if latest.game_name and (latest.game_name, latest.tag_line) != (player["game_name"], player["tag_line"]):
            self.db.set_name(player["id"], latest.game_name, latest.tag_line)

        played = [game for game in live if game.win is not None]
        cancelled = [game for game in live if game.win is None]
        results = await self._resolve_lp(player, played, now) if played else []
        for game in cancelled:
            self.db.add_game(player["id"], game)
            results.append(Result(game))
        results.sort(key=lambda result: result.game.ended_at)
        return [r for r in results if now - r.game.ended_at < MAX_ANNOUNCE_AGE]

    async def _new_match_ids(self, player, now):
        known = self.db.known_games(player["id"])
        ids = await self.riot.match_ids(player["puuid"], now - HISTORY)
        return [match_id for match_id in ids if match_id not in known]

    async def _resolve_lp(self, player, games, now):
        rank = (await self.riot.ranks(player["puuid"])).get(SOLO)
        before = self.db.rank(player["id"], SOLO)
        counted = rank.played - before["played"] if rank and before else None
        # league-v4 peut être en retard sur match-v5 : on retente au prochain passage
        if counted is not None and 0 <= counted < len(games) and now - games[-1].ended_at < LEAGUE_LAG:
            return []
        delta = rank.score - before["score"] if counted is not None and counted > 0 else None
        for game in games[:-1]:
            self.db.add_game(player["id"], game)
        self.db.add_game(player["id"], games[-1], delta)
        self.db.set_rank(player["id"], SOLO, rank)
        return [Result(game, rank) for game in games[:-1]] + [Result(games[-1], rank, delta, len(games))]
