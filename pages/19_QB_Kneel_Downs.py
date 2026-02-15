from __future__ import annotations

from chasing_brady.data import qb_kneel_down_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "kneel_downs": "Kneel Downs",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "kneel_downs_per_game": "Kneel Downs Per Game",
    "kneel_downs_required_to_lead_list": "Kneel Downs Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Kneel Downs Leaderboard",
    caption="QB kneel-down plays, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_kneel_down_totals,
    metric_value_column="kneel_downs",
    metric_rate_column="kneel_downs_per_game",
    metric_required_column="kneel_downs_required_to_lead_list",
    metric_value_label="Kneel Downs",
    metric_rate_label="Kneel Downs Per Game",
    metric_required_label="Kneel Downs Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="kneel downs",
)
