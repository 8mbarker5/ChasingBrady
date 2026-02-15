from __future__ import annotations

from chasing_brady.data import qb_attempt_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

ATTEMPT_DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "attempts": "Passes Attempted",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "attempts_per_game": "Attempts Per Game",
    "attempts_required_to_lead_list": "Attempts Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Passes Attempted Leaderboard",
    caption="QB attempts, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_attempt_totals,
    metric_value_column="attempts",
    metric_rate_column="attempts_per_game",
    metric_required_column="attempts_required_to_lead_list",
    metric_value_label="Passes Attempted",
    metric_rate_label="Attempts Per Game",
    metric_required_label="Attempts Required",
    display_renames=ATTEMPT_DISPLAY_RENAMES,
    top_metric_message="attempts",
)
