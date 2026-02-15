from __future__ import annotations

from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

render_qb_leaderboard(
    title="QB Games Started Leaderboard",
    caption="Same model as QB Wins, sorted by games started.",
    table_sort_column="games_started",
    table_sort_desc=True,
)
