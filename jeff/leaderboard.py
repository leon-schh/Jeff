import asyncio

import discord
from discord import app_commands

from .render import render_card
from .riot import SOLO

MAX_ROWS = 25


def by_rank(standings):
    return sorted(standings, key=lambda s: s[1].score if s[1] else -1, reverse=True)[:MAX_ROWS]


def leaderboard_table(ordered):
    lines = [f"{'#':>2} {'Joueur':<16} {'Rang':<13} {'LP':>4} {'V/D':>9} {'WR':>4}"]
    for position, (name, rank) in enumerate(ordered, 1):
        name = name.replace("`", "'")
        if rank is None:
            lines.append(f"{position:>2} {name:<16} Non classé")
            continue
        record = f"{rank.wins}/{rank.losses}"
        winrate = f"{round(100 * rank.wins / rank.played)}%" if rank.played else "-"
        lines.append(f"{position:>2} {name:<16} {rank.label:<13} {rank.lp:>4} {record:>9} {winrate:>4}")
    return "```\n" + "\n".join(lines) + "\n```"


@app_commands.command(name="leaderboard", description="Classement Solo/Duo des joueurs supervisés")
@app_commands.guild_only()
async def leaderboard(interaction: discord.Interaction):
    bot = interaction.client
    players = bot.db.players(interaction.guild_id)
    if not players:
        await interaction.response.send_message("Aucun joueur supervisé, commence par `/add`.", ephemeral=True)
        return
    await interaction.response.defer()
    ranks = await asyncio.gather(*(bot.riot.ranks(player["puuid"]) for player in players))
    standings = by_rank([(p["game_name"], r.get(SOLO)) for p, r in zip(players, ranks)])
    table = leaderboard_table(standings)
    card = await render_card("leaderboard.html", table.strip("`\n"), standings=standings)
    if card:
        await interaction.followup.send(file=card)
        return
    await interaction.followup.send(
        embed=discord.Embed(title="Leaderboard Solo/Duo", description=table, color=discord.Color.gold())
    )
