from jeff.leaderboard import by_rank, leaderboard_table
from jeff.riot import Rank


def test_sorted_by_rank_with_unranked_last():
    table = leaderboard_table(by_rank([
        ("Nouveau", None),
        ("Argenté", Rank("SILVER", "I", 99, 10, 10)),
        ("Doré", Rank("GOLD", "IV", 0, 6, 4)),
    ]))
    rows = table.splitlines()[2:5]
    assert [row.split()[1] for row in rows] == ["Doré", "Argenté", "Nouveau"]
    assert rows[0].split()[2:] == ["Or", "IV", "0", "6/4", "60%"]
