import logging
import os
import time

import aiohttp
import discord
from discord import app_commands
from discord.ext import tasks

from .add import add
from .announce import announcement
from .db import Database
from .leaderboard import leaderboard
from .live import live_announcement, new_live_game
from .recap import recap
from .remove import remove
from .riot import RiotAuthError, RiotClient, RiotError
from .tracker import Tracker

log = logging.getLogger(__name__)


class Jeff(discord.Client):
    def __init__(self):
        super().__init__(
            intents=discord.Intents.default(),
            allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False),
        )
        self.tree = app_commands.CommandTree(self)
        self.tree.error(self.on_command_error)
        self.db = Database(os.getenv("DATABASE_PATH", "data/jeff.db"))
        self.session = None
        self.riot = None
        self.tracker = None
        self.key_alert_sent = False

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.riot = RiotClient(self.session, os.environ["RIOT_API_KEY"], os.getenv("RIOT_PLATFORM", "euw1"))
        self.tracker = Tracker(self.db, self.riot)
        self.tree.add_command(add)
        self.tree.add_command(remove)
        self.tree.add_command(recap)
        self.tree.add_command(leaderboard)
        await self.tree.sync()
        self.poll.start()

    async def close(self):
        await super().close()
        if self.session:
            await self.session.close()

    @tasks.loop(seconds=60)
    async def poll(self):
        for player in self.db.players():
            for step in (self.announce_finished, self.announce_live):
                try:
                    await step(player)
                    self.key_alert_sent = False
                except RiotAuthError:
                    log.error("Clé API Riot refusée")
                    await self.alert_invalid_key()
                    return
                except Exception:
                    log.exception("Échec du suivi de %s", player["game_name"])

    async def announce_finished(self, player):
        for result in await self.tracker.check(player, int(time.time())):
            await self.post(player["channel_id"], **await announcement(player, result))

    async def announce_live(self, player):
        live = await new_live_game(self.db, self.riot, player)
        if live:
            await self.post(player["channel_id"], **await live_announcement(player, *live))

    @poll.before_loop
    async def before_poll(self):
        await self.wait_until_ready()

    async def post(self, channel_id, **message):
        try:
            await self.get_partial_messageable(channel_id).send(**message)
        except (discord.DiscordException, aiohttp.ClientError):
            log.exception("Envoi impossible dans le salon %s", channel_id)

    async def alert_invalid_key(self):
        if self.key_alert_sent:
            return
        self.key_alert_sent = True
        for channel_id in {player["channel_id"] for player in self.db.players()}:
            await self.post(
                channel_id,
                content="⚠️ La clé API Riot est invalide ou expirée : le suivi reprendra dès qu'elle sera remplacée.",
            )

    async def on_command_error(self, interaction, error):
        cause = getattr(error, "original", error)
        if isinstance(cause, RiotAuthError):
            message = "La clé API Riot est invalide ou expirée."
        elif isinstance(cause, RiotError):
            message = "L'API Riot ne répond pas correctement, réessaie dans quelques minutes."
        else:
            message = "Erreur inattendue."
        log.error("Échec de /%s", interaction.command and interaction.command.name, exc_info=cause)
        if interaction.response.is_done():
            await interaction.followup.send(message)
        else:
            await interaction.response.send_message(message, ephemeral=True)
