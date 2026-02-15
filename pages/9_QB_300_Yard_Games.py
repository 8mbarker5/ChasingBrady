from __future__ import annotations

from chasing_brady.data import qb_300_yard_game_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "games_300_passing_yards": "300 Yard Games",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "games_300_passing_yards_per_game": "300 Yard Games Per Game",
    "games_300_passing_yards_required_to_lead_list": "300 Yard Games Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB 300 Yard Games Leaderboard",
    caption="Games with 300+ passing yards, with pace metrics.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_300_yard_game_totals,
    metric_value_column="games_300_passing_yards",
    metric_rate_column="games_300_passing_yards_per_game",
    metric_required_column="games_300_passing_yards_required_to_lead_list",
    metric_value_label="300 Yard Games",
    metric_rate_label="300 Yard Games Per Game",
    metric_required_label="300 Yard Games Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="300-yard passing games",
)
