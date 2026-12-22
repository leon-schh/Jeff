import random
import time
from datetime import datetime
from itertools import groupby
from zoneinfo import ZoneInfo

import discord
from discord import app_commands

from .render import render_card
from .riot import SOLO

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


def recap_text(rows):
    blocks = []
    for _, group in groupby(rows, key=lambda row: row["id"]):
        group = list(group)
        lines = [f"**{discord.utils.escape_markdown(group[0]['game_name'])}**"]
        for row in group:
            queue = "Solo/Duo" if row["queue"] == SOLO else "Flex"
            winrate = round(100 * row["wins"] / (row["wins"] + row["losses"]))
            lp = "LP inconnus" if row["lp"] is None else f"**{row['lp']:+d} LP**"
            lines.append(f"{queue} : {row['wins']} V / {row['losses']} D ({winrate} %) · {lp}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks)[:4096]


def recap_roasts(rows):
    lines = []
    phrases = random.sample(ROASTS, len(ROASTS))
    for _, group in groupby(rows, key=lambda row: row["id"]):
        group = list(group)
        wins = sum(row["wins"] for row in group)
        losses = sum(row["losses"] for row in group)
        winrate = 100 * wins / (wins + losses)
        if winrate < ROAST_BELOW:
            lines.append(phrases[len(lines) % len(phrases)].format(
                m=f"<@{group[0]['discord_id']}>", w=wins, l=losses, p=int(winrate)
            ))
    return "\n".join(lines[:MAX_ROASTS])


@app_commands.command(name="recap", description="Récapitulatif des parties classées")
@app_commands.describe(periode="day : aujourd'hui (par défaut), week : 7 derniers jours")
@app_commands.choices(periode=[
    app_commands.Choice(name="day", value="day"),
    app_commands.Choice(name="week", value="week"),
])
@app_commands.guild_only()
async def recap(interaction: discord.Interaction, periode: str = "day"):
    await interaction.response.defer()
    rows = interaction.client.db.ranked_totals(interaction.guild_id, period_start(periode, int(time.time())))
    title = "Récap des 7 derniers jours" if periode == "week" else "Récap du jour"
    text = recap_text(rows)
    card = await render_card("recap.html", f"{title}\n{text}", title=title, rows=rows) if rows else None
    if card:
        message = await interaction.followup.send(file=card, wait=True)
    else:
        embed = discord.Embed(
            title=title,
            description=text or "Aucune partie classée sur cette période.",
            color=discord.Color.blurple(),
        )
        embed.set_footer(text="Les LP sont comptés à partir de l'ajout du joueur avec /add.")
        message = await interaction.followup.send(embed=embed, wait=True)
    roasts = recap_roasts(rows)
    if roasts:
        await interaction.client.post(interaction.channel_id, content=roasts, reference=message)
