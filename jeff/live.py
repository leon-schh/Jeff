import random

import discord

from .announce import SPLASH, queue_name
from .render import render_card

MAX_ELAPSED = 600

PHRASES = [
    "{m} lance une partie avec **{c}**. Préparez les mouchoirs.",
    "{m} part au combat avec **{c}**. On prie pour ses coéquipiers.",
    "{m} a verrouillé **{c}**. Trop tard pour dodge.",
    "{m} joue **{c}**. Qu'est-ce qui pourrait mal se passer ?",
    "{m} débarque avec **{c}**. L'équipe adverse sourit déjà.",
]


async def new_live_game(db, riot, player):
    """Renvoie la partie en cours si elle vient de commencer et n'a pas encore été annoncée."""
    game = await riot.live_game(player["puuid"])
    if game is None or game.game_id == db.live_game(player["id"]):
        return None
    champion = await riot.champion(game.champion_id)
    db.set_live_game(player["id"], game.game_id)
    return (game, champion) if game.elapsed < MAX_ELAPSED else None


async def live_announcement(player, game, champion):
    champion_id, champion_name = champion
    queue = queue_name(game.queue)
    splash = SPLASH.format(champion_id)
    message = {
        "content": random.choice(PHRASES).format(m=f"<@{player['discord_id']}>", c=champion_name),
        "allowed_mentions": discord.AllowedMentions.none(),
    }
    title = f"{player['game_name']} est en partie"
    card = await render_card(
        "live.html", f"{title} · {queue} · {champion_name}",
        name=player["game_name"], queue=queue, champion=champion_name, splash=splash,
    )
    if card:
        return {**message, "file": card}
    embed = discord.Embed(title=title, description=f"{queue} · {champion_name}", color=discord.Color.blue())
    embed.set_image(url=splash)
    return {**message, "embed": embed}
