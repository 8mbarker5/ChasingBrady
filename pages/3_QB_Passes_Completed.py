from __future__ import annotations

from chasing_brady.data import qb_completion_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

COMPLETION_DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "completions": "Passes Completed",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "completions_per_game": "Completions Per Game",
    "completions_required_to_lead_list": "Completions Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Passes Completed Leaderboard",
    caption="QB completions, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_completion_totals,
    metric_value_column="completions",
    metric_rate_column="completions_per_game",
    metric_required_column="completions_required_to_lead_list",
    metric_value_label="Passes Completed",
    metric_rate_label="Completions Per Game",
    metric_required_label="Completions Required",
    display_renames=COMPLETION_DISPLAY_RENAMES,
    top_metric_message="completions",
)
