import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

from jeff.add import add
from jeff.db import Database


def test_add_links_member_and_readding_changes_the_link():
    db = Database(":memory:")
    riot = SimpleNamespace(
        account=AsyncMock(return_value={"puuid": "p", "gameName": "Faker", "tagLine": "KR1"}),
        ranks=AsyncMock(return_value={}),
    )
    interaction = SimpleNamespace(
        client=SimpleNamespace(db=db, riot=riot), guild_id=1, channel_id=2,
        user=SimpleNamespace(id=99), response=AsyncMock(), followup=AsyncMock(),
    )
    for member_id in (10, 20):
        member = SimpleNamespace(id=member_id, mention=f"<@{member_id}>")
        asyncio.run(add.callback(interaction, "Faker#KR1", member))
        [player] = db.players(1)
        assert player["discord_id"] == member_id
        assert f"<@{member_id}>" in interaction.followup.send.await_args.args[0]
