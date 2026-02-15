from __future__ import annotations

from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

render_qb_leaderboard(
    title="QB Wins Leaderboard",
    caption="QB wins, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
)
