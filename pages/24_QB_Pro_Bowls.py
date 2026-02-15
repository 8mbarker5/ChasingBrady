from __future__ import annotations

from chasing_brady.data import qb_pro_bowl_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "pro_bowls": "Pro Bowls",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "pro_bowls_per_game": "Pro Bowls Per Game",
    "pro_bowls_required_to_lead_list": "Pro Bowls Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Pro Bowls Leaderboard",
    caption="QB Pro Bowl selections, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_pro_bowl_totals,
    metric_value_column="pro_bowls",
    metric_rate_column="pro_bowls_per_game",
    metric_required_column="pro_bowls_required_to_lead_list",
    metric_value_label="Pro Bowls",
    metric_rate_label="Pro Bowls Per Game",
    metric_required_label="Pro Bowls Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="Pro Bowl selections",
)
