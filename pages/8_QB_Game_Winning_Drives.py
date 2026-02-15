from __future__ import annotations

from chasing_brady.data import qb_game_winning_drive_totals
from chasing_brady.qb_leaderboard_page import render_qb_leaderboard

DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "game_winning_drives": "Game Winning Drives",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "game_winning_drives_per_game": "Game Winning Drives Per Game",
    "game_winning_drives_required_to_lead_list": "Game Winning Drives Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}

render_qb_leaderboard(
    title="QB Game Winning Drives Leaderboard",
    caption="QB wins when tied or trailing entering the 4th quarter, with pace metrics.",
    table_sort_column="projected_age_at_lead",
    table_sort_desc=False,
    totals_loader=qb_game_winning_drive_totals,
    metric_value_column="game_winning_drives",
    metric_rate_column="game_winning_drives_per_game",
    metric_required_column="game_winning_drives_required_to_lead_list",
    metric_value_label="Game Winning Drives",
    metric_rate_label="Game Winning Drives Per Game",
    metric_required_label="Game Winning Drives Required",
    display_renames=DISPLAY_RENAMES,
    top_metric_message="game winning drives",
)
