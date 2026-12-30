import random

import discord
from discord.utils import escape_markdown

from .announce import QUEUE_NAME, SPLASH
from .riot import SOLO
from .roasts import LIVE

MAX_ELAPSED = 600


async def new_live_game(db, riot, player):
    """Renvoie le champion joué si une partie Solo/Duo vient de commencer et n'a pas encore été annoncée."""
    game = await riot.live_game(player["puuid"])
    if game is None or game.queue != SOLO or game.game_id == db.live_game(player["id"]):
        return None
    champion = await riot.champion(game.champion_id)
    db.set_live_game(player["id"], game.game_id)
    return champion if game.elapsed < MAX_ELAPSED else None


def live_announcement(player, champion):
    champion_id, champion_name = champion
    embed = discord.Embed(
        title=f"🎮 En partie · {champion_name}",
        description=f"**{escape_markdown(player['game_name'])}** · {QUEUE_NAME}",
        color=discord.Color.blue(),
    )
    embed.set_image(url=SPLASH.format(champion_id))
    return {
        "content": random.choice(LIVE).format(m=f"<@{player['discord_id']}>", c=champion_name),
        "embed": embed,
        "allowed_mentions": discord.AllowedMentions.none(),
    }
