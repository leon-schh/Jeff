from jeff.leaderboard import by_rank, leaderboard_text
from jeff.riot import Rank


def test_sorted_by_rank_with_unranked_last():
    text = leaderboard_text(by_rank([
        ("Nouveau", None),
        ("Argenté", Rank("SILVER", "I", 99, 10, 10)),
        ("Doré", Rank("GOLD", "IV", 0, 6, 4)),
    ]))
    assert text == (
        "🥇 **Doré**\n🟡 Or IV · **0 LP**\n-# 6 V / 4 D · 60 % de winrate\n"
        "🥈 **Argenté**\n⚪ Argent I · **99 LP**\n-# 10 V / 10 D · 50 % de winrate\n"
        "🥉 **Nouveau**\n-# Non classé"
    )
