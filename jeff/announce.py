import random
from datetime import UTC, datetime

import discord
from discord.utils import escape_markdown

from . import roasts

SPLASH = "https://ddragon.leagueoflegends.com/cdn/img/champion/splash/{}_0.jpg"

QUEUE_NAME = "Classée Solo/Duo"

def has_fed(game, max_kda=2):
    return game.deaths >= 8 and game.kills + game.assists < max_kda * game.deaths


def roast(game, mention):
    fed = has_fed(game)
    if game.win:
        phrases = roasts.CARRIED if fed else roasts.WIN
    else:
        phrases = roasts.FEED if fed else roasts.LOSS
    return random.choice(phrases).format(
        m=mention, c=game.champion, k=game.kills, d=game.deaths, a=game.assists
    )


def lp_text(result):
    if result.lp_delta is None:
        return "Inconnu"
    icon = "📈" if result.lp_delta >= 0 else "📉"
    text = f"{icon} **{result.lp_delta:+d} LP**"
    return f"{text}\nsur {result.lp_games} parties" if result.lp_games > 1 else text


def cancelled_announcement(player, game):
    embed = discord.Embed(
        title=f"🚫 Partie annulée · {game.champion}" if game.champion else "🚫 Partie annulée",
        description=f"**{escape_markdown(game.game_name or player['game_name'])}** · {QUEUE_NAME}",
        color=discord.Color.light_grey(),
        timestamp=datetime.fromtimestamp(game.ended_at, UTC),
    )
    if game.champion:
        embed.set_image(url=SPLASH.format(game.champion))
    return {"content": f"<@{player['discord_id']}>, partie annulée : ni victoire, ni défaite.", "embed": embed}


def announcement(player, result):
    game = result.game
    if game.win is None:
        return cancelled_announcement(player, game)
    ratio = (game.kills + game.assists) / max(game.deaths, 1)
    embed = discord.Embed(
        title=f"{'🏆 Victoire' if game.win else '💀 Défaite'} · {game.champion}",
        description=f"**{escape_markdown(game.game_name or player['game_name'])}** · {QUEUE_NAME}",
        color=discord.Color.green() if game.win else discord.Color.red(),
        timestamp=datetime.fromtimestamp(game.ended_at, UTC),
    )
    embed.add_field(name="KDA", value=f"⚔️ **{game.kills} / {game.deaths} / {game.assists}**\nratio {ratio:.1f}")
    embed.add_field(name="LP", value=lp_text(result))
    embed.add_field(name="Rang actuel", value=result.rank.badge if result.rank else "Non classé")
    embed.set_image(url=SPLASH.format(game.champion))
    message = {"content": roast(game, f"<@{player['discord_id']}>"), "embed": embed}
    if has_fed(game, max_kda=1) and not game.win:
        message["content"] = f"@here {message['content']}"
        message["allowed_mentions"] = discord.AllowedMentions(users=True, everyone=True, roles=False)
    return message
