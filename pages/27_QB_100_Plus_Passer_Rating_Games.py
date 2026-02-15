from __future__ import annotations

from chasing_brady.data import qb_100_plus_passer_rating_game_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "games_100_plus_passer_rating": "Games 100+ Passer Rating",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "games_100_plus_passer_rating_per_game": "Games 100+ Passer Rating Per Game",
    "games_100_plus_passer_rating_required_to_lead_list": "Games 100+ Passer Rating Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Games with 100+ Passer Rating Leaderboard",
    caption="QB games with a 100+ passer rating, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_100_plus_passer_rating_game_totals,
    metric_value_column="games_100_plus_passer_rating",
    metric_rate_column="games_100_plus_passer_rating_per_game",
    metric_required_column="games_100_plus_passer_rating_required_to_lead_list",
    metric_value_label="Games 100+ Passer Rating",
    metric_rate_label="Games 100+ Passer Rating Per Game",
    metric_required_label="Games 100+ Passer Rating Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="games with a 100+ passer rating",
)
