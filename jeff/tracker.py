import logging
from collections import defaultdict
from dataclasses import dataclass

from .riot import RANKED, Game, Rank, RiotError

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
        if not player["backfilled"]:
            self.db.set_backfilled(player["id"])
        if not live:
            return []

        live.sort(key=lambda game: game.ended_at)
        latest = live[-1]
        if latest.game_name and (latest.game_name, latest.tag_line) != (player["game_name"], player["tag_line"]):
            self.db.set_name(player["id"], latest.game_name, latest.tag_line)

        results = await self._resolve_lp(player, live, now)
        return [
            r for r in sorted(results, key=lambda r: r.game.ended_at)
            if r.game.win is not None and now - r.game.ended_at < MAX_ANNOUNCE_AGE
        ]

    async def _new_match_ids(self, player, now):
        week_ago = now - HISTORY
        # startTime filtre sur le début de partie : la marge couvre une partie en cours lors du /add
        ids = await self.riot.match_ids(player["puuid"], max(week_ago, player["added_at"] - 7200))
        if not player["backfilled"]:
            ids += await self.riot.match_ids(player["puuid"], week_ago, ranked_only=True)
        known = self.db.known_games(player["id"])
        return [match_id for match_id in dict.fromkeys(ids) if match_id not in known]

    async def _resolve_lp(self, player, games, now):
        results = []
        ranked = defaultdict(list)
        for game in games:
            if game.queue in RANKED.values() and game.win is not None:
                ranked[game.queue].append(game)
            else:
                self.db.add_game(player["id"], game)
                results.append(Result(game))
        if not ranked:
            return results

        ranks = await self.riot.ranks(player["puuid"])
        for queue, batch in ranked.items():
            rank = ranks.get(queue)
            before = self.db.rank(player["id"], queue)
            counted = rank.played - before["played"] if rank and before else None
            # league-v4 peut être en retard sur match-v5 : on retente au prochain passage
            if counted is not None and 0 <= counted < len(batch) and now - batch[-1].ended_at < LEAGUE_LAG:
                continue
            delta = rank.score - before["score"] if counted is not None and counted > 0 else None
            for game in batch[:-1]:
                self.db.add_game(player["id"], game)
                results.append(Result(game, rank))
            self.db.add_game(player["id"], batch[-1], delta)
            results.append(Result(batch[-1], rank, delta, len(batch)))
            self.db.set_rank(player["id"], queue, rank)
        return results
