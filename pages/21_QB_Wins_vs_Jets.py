from __future__ import annotations

from chasing_brady.data import qb_wins_vs_jets_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "wins_vs_nyj": "Wins vs Jets",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "wins_vs_nyj_per_game": "Wins vs Jets Per Game",
    "wins_vs_nyj_required_to_lead_list": "Wins vs Jets Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Wins vs Jets",
    caption="Wins as starter against NYJ, with pace metrics.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_wins_vs_jets_totals,
    metric_value_column="wins_vs_nyj",
    metric_rate_column="wins_vs_nyj_per_game",
    metric_required_column="wins_vs_nyj_required_to_lead_list",
    metric_value_label="Wins vs Jets",
    metric_rate_label="Wins vs Jets Per Game",
    metric_required_label="Wins vs Jets Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="wins vs jets",
)
