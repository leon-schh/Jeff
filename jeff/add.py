import sqlite3
import time

import discord
from discord import app_commands

from .riot import RiotError, SOLO


@app_commands.command(name="add", description="Supervise un compte Riot et le lie à un membre du serveur")
@app_commands.describe(riot_id="Riot ID complet, ex : Pseudo#EUW", membre="Membre du serveur à qui appartient ce compte")
@app_commands.guild_only()
async def add(interaction: discord.Interaction, riot_id: str, membre: discord.Member):
    game_name, _, tag_line = (part.strip() for part in riot_id.rpartition("#"))
    if not game_name or not tag_line:
        await interaction.response.send_message("Format attendu : `Pseudo#TAG`.", ephemeral=True)
        return

    await interaction.response.defer()
    bot = interaction.client
    try:
        account = await bot.riot.account(game_name, tag_line)
        ranks = await bot.riot.ranks(account["puuid"])
    except RiotError as error:
        if error.status != 404:
            raise
        await interaction.followup.send(f"Compte `{game_name}#{tag_line}` introuvable.")
        return

    try:
        bot.db.add_player(
            interaction.guild_id, interaction.channel_id, membre.id, account, int(time.time()), ranks
        )
    except sqlite3.IntegrityError:
        bot.db.link_member(interaction.guild_id, account["puuid"], membre.id)
        await interaction.followup.send(
            f"**{account['gameName']}#{account['tagLine']}** était déjà supervisé, il est maintenant lié à {membre.mention}."
        )
        return

    solo = ranks.get(SOLO)
    rank = f"{solo.label}, {solo.lp} LP" if solo else "non classé"
    await interaction.followup.send(
        f"**{account['gameName']}#{account['tagLine']}** ({rank} en SoloQ) est supervisé et lié à {membre.mention}. "
        "Ses fins de partie seront annoncées dans ce salon."
    )
