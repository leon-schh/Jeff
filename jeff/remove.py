import discord
from discord import app_commands


def riot_id_of(player):
    return f"{player['game_name']}#{player['tag_line']}"


def matching_ids(players, text):
    ids = [riot_id_of(player) for player in players]
    return [riot_id for riot_id in ids if text.casefold() in riot_id.casefold()][:25]


@app_commands.command(name="remove", description="Retire un compte Riot des joueurs supervisés")
@app_commands.describe(riot_id="Compte à retirer, ex : Pseudo#EUW")
@app_commands.guild_only()
async def remove(interaction: discord.Interaction, riot_id: str):
    db = interaction.client.db
    wanted = riot_id.strip().casefold()
    player = next((p for p in db.players(interaction.guild_id) if riot_id_of(p).casefold() == wanted), None)
    if player is None:
        await interaction.response.send_message("Ce compte n'est pas supervisé.", ephemeral=True)
        return
    db.remove_player(player["id"])
    await interaction.response.send_message(
        f"**{discord.utils.escape_markdown(riot_id_of(player))}** n'est plus supervisé, son historique est supprimé."
    )


@remove.autocomplete("riot_id")
async def remove_autocomplete(interaction: discord.Interaction, current: str):
    ids = matching_ids(interaction.client.db.players(interaction.guild_id), current)
    return [app_commands.Choice(name=riot_id, value=riot_id) for riot_id in ids]
