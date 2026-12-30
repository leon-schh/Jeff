import asyncio
from dataclasses import dataclass
from urllib.parse import quote

import aiohttp
from yarl import URL

SOLO = 420
RANKED = {"RANKED_SOLO_5x5": SOLO}

DDRAGON = "https://ddragon.leagueoflegends.com"

REGIONS = {
    "euw1": "europe", "eun1": "europe", "tr1": "europe", "ru": "europe", "me1": "europe",
    "na1": "americas", "br1": "americas", "la1": "americas", "la2": "americas",
    "kr": "asia", "jp1": "asia",
    "oc1": "sea", "sg2": "sea", "tw2": "sea", "vn2": "sea",
}

TIERS = {
    "IRON": "Fer", "BRONZE": "Bronze", "SILVER": "Argent", "GOLD": "Or",
    "PLATINUM": "Platine", "EMERALD": "Émeraude", "DIAMOND": "Diamant",
    "MASTER": "Maître", "GRANDMASTER": "Grand Maître", "CHALLENGER": "Challenger",
}
TIER_ICONS = {
    "IRON": "⚫", "BRONZE": "🟤", "SILVER": "⚪", "GOLD": "🟡", "PLATINUM": "🔵", "EMERALD": "🟢",
    "DIAMOND": "💎", "MASTER": "🟣", "GRANDMASTER": "🔴", "CHALLENGER": "👑",
}
APEX = ("MASTER", "GRANDMASTER", "CHALLENGER")
DIVISIONS = ("IV", "III", "II", "I")


class RiotError(Exception):
    def __init__(self, status, message=""):
        super().__init__(f"Riot API {status} {message}".strip())
        self.status = status


class RiotAuthError(RiotError):
    pass


@dataclass(frozen=True)
class Rank:
    tier: str
    division: str
    lp: int
    wins: int
    losses: int

    @property
    def played(self):
        return self.wins + self.losses

    @property
    def score(self):
        if self.tier in APEX:
            return len(TIERS.keys() - set(APEX)) * 400 + self.lp
        return list(TIERS).index(self.tier) * 400 + DIVISIONS.index(self.division) * 100 + self.lp

    @property
    def label(self):
        name = TIERS[self.tier]
        return name if self.tier in APEX else f"{name} {self.division}"

    @property
    def badge(self):
        return f"{TIER_ICONS[self.tier]} {self.label} · **{self.lp} LP**"


@dataclass(frozen=True)
class Game:
    match_id: str
    queue: int
    ended_at: int
    win: bool | None
    champion: str
    kills: int
    deaths: int
    assists: int
    game_name: str
    tag_line: str


@dataclass(frozen=True)
class LiveGame:
    game_id: int
    queue: int
    champion_id: int
    elapsed: int


def parse_match(match, puuid):
    info = match["info"]
    # Les parties interrompues par Riot (endOfGameResult "Abort_*") peuvent avoir des données incomplètes
    me = next((p for p in info["participants"] if p["puuid"] == puuid), {})
    aborted = (info.get("endOfGameResult") or "").startswith("Abort")
    cancelled = not me or aborted or me.get("gameEndedInEarlySurrender", False)
    return Game(
        match_id=match["metadata"]["matchId"],
        queue=info["queueId"],
        ended_at=(info.get("gameEndTimestamp") or info.get("gameCreation") or 0) // 1000,
        win=None if cancelled else me["win"],
        champion=me.get("championName") or "",
        kills=me.get("kills", 0),
        deaths=me.get("deaths", 0),
        assists=me.get("assists", 0),
        game_name=me.get("riotIdGameName") or "",
        tag_line=me.get("riotIdTagline") or "",
    )


class RiotClient:
    def __init__(self, session, api_key, platform="euw1"):
        self.session = session
        self.api_key = api_key
        self.platform = platform
        self.region = REGIONS[platform]
        self.champions = {}

    async def _get(self, host, path, **params):
        url = URL(f"https://{host}.api.riotgames.com{path}", encoded=True).with_query(params)
        for attempt in range(4):
            try:
                async with self.session.get(
                    url,
                    headers={"X-Riot-Token": self.api_key},
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    status = response.status
                    if status == 200:
                        return await response.json()
                    delay = int(response.headers.get("Retry-After", 2**attempt))
            except (aiohttp.ClientError, asyncio.TimeoutError) as error:
                status, delay = type(error).__name__, 2**attempt
            if status in (401, 403):
                raise RiotAuthError(status)
            if isinstance(status, int) and status != 429 and status < 500:
                break
            if attempt < 3:
                await asyncio.sleep(delay)
        raise RiotError(status, path.split("/by-")[0])

    async def account(self, game_name, tag_line):
        # account-v1 n'est pas servi par l'hôte "sea"
        host = "asia" if self.region == "sea" else self.region
        return await self._get(
            host,
            f"/riot/account/v1/accounts/by-riot-id/{quote(game_name, safe='')}/{quote(tag_line, safe='')}",
        )

    async def ranks(self, puuid):
        entries = await self._get(self.platform, f"/lol/league/v4/entries/by-puuid/{puuid}")
        return {
            RANKED[e["queueType"]]: Rank(e["tier"], e["rank"], e["leaguePoints"], e["wins"], e["losses"])
            for e in entries
            if e["queueType"] in RANKED
        }

    async def match_ids(self, puuid, start_time):
        params = {"startTime": start_time, "count": 100, "queue": SOLO}
        return await self._get(self.region, f"/lol/match/v5/matches/by-puuid/{puuid}/ids", **params)

    async def game(self, match_id, puuid):
        return parse_match(await self._get(self.region, f"/lol/match/v5/matches/{match_id}"), puuid)

    async def live_game(self, puuid):
        try:
            data = await self._get(self.platform, f"/lol/spectator/v5/active-games/by-summoner/{puuid}")
        except RiotError as error:
            if error.status != 404:
                raise
            return None
        # Le mode streamer peut masquer le puuid du joueur
        me = next((p for p in data["participants"] if p.get("puuid") == puuid), None)
        if me is None:
            return None
        return LiveGame(data["gameId"], data.get("gameQueueConfigId", 0), me["championId"], data["gameLength"])

    async def champion(self, champion_id):
        """Renvoie l'identifiant Data Dragon et le nom français du champion."""
        if champion_id not in self.champions:
            version = (await self._ddragon("/api/versions.json"))[0]
            data = (await self._ddragon(f"/cdn/{version}/data/fr_FR/champion.json"))["data"]
            self.champions = {int(c["key"]): (c["id"], c["name"]) for c in data.values()}
        return self.champions[champion_id]

    async def _ddragon(self, path):
        async with self.session.get(
            DDRAGON + path, timeout=aiohttp.ClientTimeout(total=15), raise_for_status=True
        ) as response:
            return await response.json()
