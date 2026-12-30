import random
from datetime import UTC, datetime

import discord
from discord.utils import escape_markdown

SPLASH = "https://ddragon.leagueoflegends.com/cdn/img/champion/splash/{}_0.jpg"

QUEUE_NAME = "Classée Solo/Duo"

ROASTS = {
    "loss": [
        "{m}, le Nexus adverse va bien, merci de t'en être soucié.",
        "{m}, encore la faute du jungler, évidemment.",
        "{m}, même les sbires avaient un plan de jeu plus clair que toi.",
        "{m}, ton {c} vient de demander son transfert.",
        "{m}, tu as essayé d'allumer l'écran ?",
        "{m}, techniquement tu as fini deuxième.",
        "{m}, tu pues la merde c'est chaud...",
        "{m}, ta mère vient de te renier.",
        "{m}, t'as le droit d'utiliser tes bras tu sais ?",
        "{m}, tes mates auraient gagné avec Kadeem à ta place...",
        "{m}, la relève d'Hiro ?",
    ],
    "feed": [
        "{m}, {d} morts : l'écran gris, c'est ton fond d'écran ?",
        "{m}, {d} morts sur {c}. L'équipe adverse te remercie pour les golds.",
        "{m}, {d} morts… la fontaine t'a proposé un abonnement.",
        "{m}, à {d} morts, ce n'est plus du feed, c'est du mécénat.",
        "AHAHAHAHAHAHHAAHAHAHAHAHH {m} ",
    ],
    "win": [
        "{m}, bien joué ! Enfin, surtout aux quatre autres.",
        "{m}, une victoire ? Même une horloge cassée donne l'heure deux fois par jour.",
        "{m}, profite, la loser queue t'attend juste derrière.",
        "{m}, ton {c} a gagné. Toi, tu étais là.",
        "{m}, screenshot vite, personne ne va te croire.",
        "{m}, Combien t'as payé le boost ?",
    ],
    "carried": [
        "{m}, {k}/{d}/{a} et ça gagne quand même. Ton dos va bien ? Celui de ton équipe, non.",
        "{m}, gagner avec {d} morts, c'est plus un carry, c'est un déménagement.",
        "{m}, pense à envoyer des fleurs à ton équipe pour ce {k}/{d}/{a}.",
        "{m}, la lose streak te guette vu la bouse que tu viens de  lacher",
    ],
}


def has_fed(game):
    return game.deaths >= 8 and game.kills + game.assists < 2 * game.deaths


def roast(game, mention):
    fed = has_fed(game)
    if game.win:
        category = "carried" if fed else "win"
    else:
        category = "feed" if fed else "loss"
    return random.choice(ROASTS[category]).format(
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
    if has_fed(game) and not game.win:
        message["content"] = f"@here {message['content']}"
        message["allowed_mentions"] = discord.AllowedMentions(users=True, everyone=True, roles=False)
    return message
