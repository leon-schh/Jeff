import random
import time
from collections import Counter, defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands

PARIS = ZoneInfo("Europe/Paris")
WEEK = 7 * 86400
ROAST_BELOW = 30
MAX_ROASTS = 15

ROASTS = [
    "{m}, {w} V / {l} D. À {p} % de winrate, même le bouton « Jouer » a honte.",
    "{m}, {p} % de winrate : Riot devrait te facturer les dégâts.",
    "{m}, {w} V / {l} D… Tes coéquipiers demandent une cellule psychologique.",
    "{m}, à {p} % de winrate, lancer une pièce serait déjà un énorme progrès.",
    "{m}, {l} défaites. À ce stade, c'est du bénévolat pour l'équipe d'en face.",
    "{m}, {p} % de winrate. Le Démineur recrute, si jamais.",
]


def period_start(period, now):
    if period == "week":
        return now - WEEK
    return int(datetime.fromtimestamp(now, PARIS).replace(hour=0, minute=0, second=0, microsecond=0).timestamp())


def winrate_bar(winrate):
    filled = round(winrate / 10)
    return "🟩" * filled + "🟥" * (10 - filled)


def recap_text(rows):
    lines = []
    for row in rows:
        winrate = round(100 * row["wins"] / (row["wins"] + row["losses"]))
        if row["lp"] is None:
            lp = "LP inconnus"
        else:
            lp = f"{'📈' if row['lp'] >= 0 else '📉'} **{row['lp']:+d} LP**"
        lines.append(f"### {discord.utils.escape_markdown(row['game_name'])}")
        lines.append(f"{row['wins']} V / {row['losses']} D · {lp}")
        lines.append(f"{winrate_bar(winrate)} {winrate} %")
    return "\n".join(lines)[:4096]


def recap_roasts(rows):
    lines = []
    phrases = random.sample(ROASTS, len(ROASTS))
    for row in rows:
        winrate = 100 * row["wins"] / (row["wins"] + row["losses"])
        if winrate < ROAST_BELOW:
            lines.append(phrases[len(lines) % len(phrases)].format(
                m=f"<@{row['discord_id']}>", w=row["wins"], l=row["losses"], p=int(winrate)
            ))
    return "\n".join(lines[:MAX_ROASTS])


def recap_embed(title, rows):
    embed = discord.Embed(
        title=f"📅 Récap Solo/Duo {title}",
        description=recap_text(rows) or "Aucune partie Solo/Duo sur cette période.",
        color=discord.Color.blurple(),
    )
    return embed.set_footer(text="Les LP sont comptés à partir de l'ajout du joueur avec /add.")


async def reply_roasts(bot, channel_id, message, rows):
    roasts = recap_roasts(rows)
    if roasts:
        await bot.post(channel_id, content=roasts, reference=message)


async def post_daily_recaps(bot, now):
    """Publie le récap de la veille dans le salon le plus utilisé de chaque serveur."""
    until = period_start("day", now)
    since = period_start("day", until - 1)
    day = datetime.fromtimestamp(since, PARIS)
    channels = defaultdict(Counter)
    for player in bot.db.players():
        channels[player["guild_id"]][player["channel_id"]] += 1
    for guild_id, counter in channels.items():
        channel_id = counter.most_common(1)[0][0]
        rows = bot.db.ranked_totals(guild_id, since, until)
        message = await bot.post(channel_id, embed=recap_embed(f"du {day:%d/%m}", rows))
        if message:
            await reply_roasts(bot, channel_id, message, rows)


@app_commands.command(name="recap", description="Récapitulatif des parties classées Solo/Duo")
@app_commands.describe(periode="day : aujourd'hui (par défaut), week : 7 derniers jours")
@app_commands.choices(periode=[
    app_commands.Choice(name="day", value="day"),
    app_commands.Choice(name="week", value="week"),
])
@app_commands.guild_only()
async def recap(interaction: discord.Interaction, periode: str = "day"):
    await interaction.response.defer()
    now = int(time.time())
    rows = interaction.client.db.ranked_totals(interaction.guild_id, period_start(periode, now), now + 1)
    title = "des 7 derniers jours" if periode == "week" else "du jour"
    message = await interaction.followup.send(embed=recap_embed(title, rows), wait=True)
    await reply_roasts(interaction.client, interaction.channel_id, message, rows)
