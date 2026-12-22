import random
from datetime import UTC, datetime

import discord
from discord.utils import escape_markdown

from .riot import RANKED

SPLASH = "https://ddragon.leagueoflegends.com/cdn/img/champion/splash/{}_0.jpg"

QUEUES = {
    400: "Normale Draft", 420: "Classée Solo/Duo", 430: "Normale Blind", 440: "Classée Flex",
    450: "ARAM", 480: "Swiftplay", 490: "Partie rapide", 700: "Clash", 1700: "Arena", 1710: "Arena", 1750: "Arena",
}

ROASTS = {
    "loss": [
        "{m}, le Nexus adverse va bien, merci de t'en être soucié.",
        "{m}, encore la faute du jungler, évidemment.",
        "{m}, même les sbires avaient un plan de jeu plus clair que toi.",
        "{m}, ton {c} vient de demander son transfert.",
        "{m}, tu as essayé d'allumer l'écran ?",
        "{m}, techniquement tu as fini deuxième.",
    ],
    "feed": [
        "{m}, {d} morts : l'écran gris, c'est ton fond d'écran ?",
        "{m}, {d} morts sur {c}. L'équipe adverse te remercie pour les golds.",
        "{m}, {d} morts… la fontaine t'a proposé un abonnement.",
        "{m}, à {d} morts, ce n'est plus du feed, c'est du mécénat.",
    ],
    "win": [
        "{m}, bien joué ! Enfin, surtout aux quatre autres.",
        "{m}, une victoire ? Même une horloge cassée donne l'heure deux fois par jour.",
        "{m}, profite, la loser queue t'attend juste derrière.",
        "{m}, ton {c} a gagné. Toi, tu étais là.",
        "{m}, screenshot vite, personne ne va te croire.",
    ],
    "carried": [
        "{m}, {k}/{d}/{a} et ça gagne quand même. Ton dos va bien ? Celui de ton équipe, non.",
        "{m}, gagner avec {d} morts, c'est plus un carry, c'est un déménagement.",
        "{m}, pense à envoyer des fleurs à ton équipe pour ce {k}/{d}/{a}.",
    ],
}


def queue_name(queue):
    return QUEUES.get(queue, "Autre mode")


def roast(game, mention):
    fed = game.deaths >= 8 and game.kills + game.assists < 2 * game.deaths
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


def announcement(player, result):
    game = result.game
    ratio = (game.kills + game.assists) / max(game.deaths, 1)
    embed = discord.Embed(
        title=f"{'🏆 Victoire' if game.win else '💀 Défaite'} · {game.champion}",
        description=f"**{escape_markdown(game.game_name or player['game_name'])}** · {queue_name(game.queue)}",
        color=discord.Color.green() if game.win else discord.Color.red(),
        timestamp=datetime.fromtimestamp(game.ended_at, UTC),
    )
    embed.add_field(name="KDA", value=f"⚔️ **{game.kills} / {game.deaths} / {game.assists}**\nratio {ratio:.1f}")
    if game.queue in RANKED.values():
        embed.add_field(name="LP", value=lp_text(result))
        embed.add_field(name="Rang actuel", value=result.rank.badge if result.rank else "Non classé")
    embed.set_image(url=SPLASH.format(game.champion))
    return {"content": roast(game, f"<@{player['discord_id']}>"), "embed": embed}
