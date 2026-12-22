import asyncio

import discord
from discord import app_commands

from .riot import SOLO

MAX_ROWS = 25
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def by_rank(standings):
    return sorted(standings, key=lambda s: s[1].score if s[1] else -1, reverse=True)[:MAX_ROWS]


def leaderboard_text(ordered):
    lines = []
    for position, (name, rank) in enumerate(ordered, 1):
        lines.append(f"{MEDALS.get(position, f'`{position}`')} **{discord.utils.escape_markdown(name)}**")
        if rank is None:
            lines.append("-# Non classé")
            continue
        winrate = round(100 * rank.wins / (rank.played or 1))
        lines.append(rank.badge)
        lines.append(f"-# {rank.wins} V / {rank.losses} D · {winrate} % de winrate")
    return "\n".join(lines)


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
    await interaction.followup.send(
        embed=discord.Embed(
            title="🏆 Leaderboard Solo/Duo", description=leaderboard_text(standings), color=discord.Color.gold()
        )
    )
