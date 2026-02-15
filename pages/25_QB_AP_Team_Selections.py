from __future__ import annotations

from chasing_brady.data import qb_ap_team_selection_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "ap_team_selections": "AP Team Selections",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "ap_team_selections_per_game": "AP Team Selections Per Game",
    "ap_team_selections_required_to_lead_list": "AP Team Selections Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB AP Team Selections Leaderboard",
    caption="QB AP team selections, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_ap_team_selection_totals,
    metric_value_column="ap_team_selections",
    metric_rate_column="ap_team_selections_per_game",
    metric_required_column="ap_team_selections_required_to_lead_list",
    metric_value_label="AP Team Selections",
    metric_rate_label="AP Team Selections Per Game",
    metric_required_label="AP Team Selections Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="AP team selections",
)
