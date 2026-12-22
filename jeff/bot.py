import logging
import os

import aiohttp
import discord
from discord import app_commands

from .add import add
from .db import Database
from .riot import RiotAuthError, RiotClient, RiotError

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

    async def setup_hook(self):
        self.session = aiohttp.ClientSession()
        self.riot = RiotClient(self.session, os.environ["RIOT_API_KEY"], os.getenv("RIOT_PLATFORM", "euw1"))
        self.tree.add_command(add)
        await self.tree.sync()

    async def close(self):
        await super().close()
        if self.session:
            await self.session.close()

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
