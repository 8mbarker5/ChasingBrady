from __future__ import annotations

from chasing_brady.data import qb_mvp_first_place_vote_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "mvp_first_place_votes": "MVP First-Place Votes",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "mvp_first_place_votes_per_game": "MVP First-Place Votes Per Game",
    "mvp_first_place_votes_required_to_lead_list": "MVP First-Place Votes Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB MVP First-Place Votes Leaderboard",
    caption="QB cumulative MVP first-place votes, pacing metrics, and projected leader age.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_mvp_first_place_vote_totals,
    metric_value_column="mvp_first_place_votes",
    metric_rate_column="mvp_first_place_votes_per_game",
    metric_required_column="mvp_first_place_votes_required_to_lead_list",
    metric_value_label="MVP First-Place Votes",
    metric_rate_label="MVP First-Place Votes Per Game",
    metric_required_label="MVP First-Place Votes Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="MVP first-place votes",
)
