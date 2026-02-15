from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Final

import nflreadpy as nfl
import polars as pl
from nflreadpy.downloader import get_downloader

_MIN_SEASON = 1999
_GAME_SCOPE_TO_TYPES: Final[dict[str, list[str]]] = {
    "Regular season + postseason": ["REG", "WC", "DIV", "CON", "SB"],
    "Regular Season Only": ["REG"],
    "PostSeason Only": ["WC", "DIV", "CON", "SB"],
    "Super Bowl Only": ["SB"],
    "Conference Championship Only": ["CON"],
    "Divisional Round Only": ["DIV"],
}


def _validate_season(season: int) -> None:
    if season < _MIN_SEASON:
        raise ValueError(f"Season must be >= {_MIN_SEASON}")


@lru_cache(maxsize=8)
def load_schedules(season: int) -> pl.DataFrame:
    _validate_season(season)
    return nfl.load_schedules(season)


@lru_cache(maxsize=8)
def load_schedules_range(start_season: int, end_season: int) -> pl.DataFrame:
    _validate_season(start_season)
    _validate_season(end_season)
    if end_season < start_season:
        raise ValueError("End season must be >= start season")
    seasons = list(range(start_season, end_season + 1))
    return nfl.load_schedules(seasons)


@lru_cache(maxsize=8)
def load_player_stats_range(start_season: int, end_season: int) -> pl.DataFrame:
    _validate_season(start_season)
    _validate_season(end_season)
    if end_season < start_season:
        raise ValueError("End season must be >= start season")
    seasons = list(range(start_season, end_season + 1))
    return nfl.load_player_stats(seasons, summary_level="week")


@lru_cache(maxsize=4)
def load_pbp_range(start_season: int, end_season: int) -> pl.DataFrame:
    _validate_season(start_season)
    _validate_season(end_season)
    if end_season < start_season:
        raise ValueError("End season must be >= start season")
    seasons = list(range(start_season, end_season + 1))
    return nfl.load_pbp(seasons)


@lru_cache(maxsize=1)
def load_players_full() -> pl.DataFrame:
    return nfl.load_players()


@lru_cache(maxsize=1)
def load_pfr_rosters_reference() -> pl.DataFrame:
    downloader = get_downloader()
    candidate_paths = [
        "misc/pfr_rosters.parquet",
        "misc/pfr_rosters.csv",
        "pfr_rosters/pfr_rosters.parquet",
        "pfr_rosters/pfr_rosters.csv",
    ]
    last_error: Exception | None = None
    for path in candidate_paths:
        try:
            return downloader.download("nflverse-data", path)
        except Exception as exc:
            last_error = exc
            continue

    raise ValueError(f"Unable to load pfr_rosters reference data: {last_error}")


@lru_cache(maxsize=1)
def load_pfr_advstats_season_pass() -> pl.DataFrame:
    return nfl.load_pfr_advstats(True, stat_type="pass", summary_level="season")


@lru_cache(maxsize=1)
def load_player_stats_reg_all() -> pl.DataFrame:
    return nfl.load_player_stats(True, summary_level="reg")


@lru_cache(maxsize=1)
def load_players() -> pl.DataFrame:
    return load_players_full().select(
        [
            pl.col("gsis_id").cast(pl.Utf8).alias("qb_id"),
            pl.col("display_name").cast(pl.Utf8).alias("player_name"),
            pl.col("birth_date").cast(pl.Utf8).alias("birth_date"),
            pl.col("rookie_season").cast(pl.Int64).alias("rookie_season"),
            pl.col("last_season").cast(pl.Int64).alias("player_last_season"),
        ]
    )


def list_weeks(schedule_df: pl.DataFrame) -> list[int]:
    return sorted(schedule_df["week"].drop_nulls().cast(pl.Int64).unique().to_list())


def filter_by_week(schedule_df: pl.DataFrame, week: int | None) -> pl.DataFrame:
    if week is None:
        return schedule_df
    return schedule_df.filter(pl.col("week") == week)


def qb_win_totals(
    schedule_df: pl.DataFrame,
    game_scope: str = "Regular season + postseason",
) -> pl.DataFrame:
    required_cols = {"home_score", "away_score"}
    if not required_cols.issubset(set(schedule_df.columns)):
        raise ValueError("Schedule data does not include score columns needed for win totals.")

    if "home_qb_name" not in schedule_df.columns and "away_qb_name" not in schedule_df.columns:
        raise ValueError("Schedule data does not include QB name columns needed for win totals.")

    games_df = schedule_df.filter(pl.col("home_score").is_not_null() & pl.col("away_score").is_not_null())

    if "game_type" not in games_df.columns:
        raise ValueError("Schedule data does not include game_type needed for round filtering.")

    game_types = _GAME_SCOPE_TO_TYPES.get(game_scope)
    if game_types is None:
        valid = ", ".join(_GAME_SCOPE_TO_TYPES.keys())
        raise ValueError(f"Invalid game scope '{game_scope}'. Valid options: {valid}")
    games_df = games_df.filter(pl.col("game_type").is_in(game_types))

    home_qb_id = (
        pl.col("home_qb_id").cast(pl.Utf8)
        if "home_qb_id" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    away_qb_id = (
        pl.col("away_qb_id").cast(pl.Utf8)
        if "away_qb_id" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    home_qb_name = (
        pl.col("home_qb_name").cast(pl.Utf8)
        if "home_qb_name" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    away_qb_name = (
        pl.col("away_qb_name").cast(pl.Utf8)
        if "away_qb_name" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )

    home_starts = games_df.select(
        home_qb_id.alias("qb_id"),
        home_qb_name.alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
        (pl.col("home_score") > pl.col("away_score")).cast(pl.Int64).alias("is_win"),
    )
    away_starts = games_df.select(
        away_qb_id.alias("qb_id"),
        away_qb_name.alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
        (pl.col("away_score") > pl.col("home_score")).cast(pl.Int64).alias("is_win"),
    )

    players_df = load_players().with_columns(
        pl.col("birth_date").str.strptime(pl.Date, strict=False).alias("birth_date"),
    )

    unique_name_id_map = (
        players_df.filter(pl.col("player_name").is_not_null() & pl.col("qb_id").is_not_null())
        .group_by("player_name")
        .agg(
            pl.col("qb_id").n_unique().alias("id_count"),
            pl.col("qb_id").first().alias("mapped_qb_id"),
        )
        .filter(pl.col("id_count") == 1)
        .select(["player_name", "mapped_qb_id"])
    )

    qb_games = (
        pl.concat([home_starts, away_starts])
        .filter(pl.col("qb_name").is_not_null())
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
    )

    win_totals = (
        qb_games.group_by("qb_group_key")
        .agg(
            pl.col("canonical_qb_id").drop_nulls().first().alias("qb_id"),
            pl.col("qb_name").drop_nulls().mode().first().alias("qb_name"),
            pl.len().alias("games_started"),
            pl.col("is_win").sum().alias("wins"),
            pl.col("season").n_unique().alias("filtered_seasons_started"),
            pl.col("season").max().alias("last_season_started"),
            pl.col("game_date").max().alias("last_game_date"),
        )
        .with_columns((pl.col("wins") / pl.col("games_started")).round(3).alias("win_pct"))
        .sort(["wins", "win_pct", "qb_name"], descending=[True, True, False])
        .with_row_index(name="rank", offset=1)
    )

    today = date.today()
    current_season = nfl.get_current_season()

    results = (
        win_totals.join(players_df, on="qb_id", how="left")
        .with_columns(
            pl.coalesce([pl.col("player_name"), pl.col("qb_name")]).alias("qb_name"),
            pl.when(
                pl.col("rookie_season").is_not_null()
                & pl.col("player_last_season").is_not_null()
                & (pl.col("player_last_season") >= pl.col("rookie_season"))
            )
            .then(pl.col("player_last_season") - pl.col("rookie_season") + 1)
            .otherwise(pl.col("filtered_seasons_started"))
            .cast(pl.Int64)
            .alias("seasons_played"),
            pl.when(pl.col("birth_date").is_not_null())
            .then(((pl.lit(today, dtype=pl.Date) - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
            .otherwise(None)
            .alias("current_age"),
            pl.when(pl.col("birth_date").is_not_null() & pl.col("last_game_date").is_not_null())
            .then(((pl.col("last_game_date") - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
            .otherwise(None)
            .alias("last_age_played"),
        )
        .with_columns(
            pl.coalesce(
                [
                    pl.col("player_last_season").ge(current_season),
                    pl.col("last_season_started").ge(current_season),
                ]
            )
            .fill_null(False)
            .alias("is_active"),
            (pl.col("games_started") / pl.col("seasons_played")).round(2).alias("games_started_per_season"),
        )
    )

    leader_wins = results.select(pl.max("wins")).item()

    results = results.with_columns(
        pl.max_horizontal(pl.lit(0), pl.lit(leader_wins) - pl.col("wins")).alias("wins_required_to_lead_list"),
    ).with_columns(
        pl.when(pl.col("wins_required_to_lead_list") == 0)
        .then(pl.lit(0))
        .when(pl.col("win_pct") > 0)
        .then(
            (
                pl.col("wins_required_to_lead_list")
                / pl.col("win_pct").replace(0, None)
            )
            .ceil()
            .cast(pl.Int64)
        )
        .otherwise(None)
        .alias("games_required_at_current_pace"),
    ).with_columns(
        pl.when(pl.col("games_required_at_current_pace").is_not_null() & (pl.col("games_started_per_season") > 0))
        .then((pl.col("games_required_at_current_pace") / pl.col("games_started_per_season")).round(2))
        .otherwise(None)
        .alias("seasons_required_at_career_rate"),
        pl.when(pl.col("is_active"))
        .then(pl.col("current_age"))
        .otherwise(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]))
        .alias("age"),
    ).with_columns(
        pl.when(pl.col("is_active")).then(pl.lit("Yes")).otherwise(pl.lit("No")).alias("active"),
        pl.when(pl.col("is_active") & pl.col("seasons_required_at_career_rate").is_not_null() & pl.col("current_age").is_not_null())
        .then((pl.col("current_age") + pl.col("seasons_required_at_career_rate")).round(1))
        .when(~pl.col("is_active"))
        .then(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]).cast(pl.Float64))
        .otherwise(None)
        .alias("projected_age_at_lead"),
    )

    results = results.filter(
        (pl.col("is_active") | (pl.col("wins") == leader_wins))
        & pl.col("age").is_not_null()
        & pl.col("projected_age_at_lead").is_not_null()
    )

    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            "wins",
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            "win_pct",
            "wins_required_to_lead_list",
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", "wins"], descending=[False, True], nulls_last=True)


def qb_completion_totals(
    schedule_df: pl.DataFrame,
    game_scope: str = "Regular season + postseason",
) -> pl.DataFrame:
    required_cols = {"home_score", "away_score", "game_id"}
    if not required_cols.issubset(set(schedule_df.columns)):
        raise ValueError("Schedule data does not include required columns for completion totals.")

    if "home_qb_name" not in schedule_df.columns and "away_qb_name" not in schedule_df.columns:
        raise ValueError("Schedule data does not include QB name columns needed for completion totals.")

    games_df = schedule_df.filter(pl.col("home_score").is_not_null() & pl.col("away_score").is_not_null())

    if "game_type" not in games_df.columns:
        raise ValueError("Schedule data does not include game_type needed for round filtering.")

    game_types = _GAME_SCOPE_TO_TYPES.get(game_scope)
    if game_types is None:
        valid = ", ".join(_GAME_SCOPE_TO_TYPES.keys())
        raise ValueError(f"Invalid game scope '{game_scope}'. Valid options: {valid}")
    games_df = games_df.filter(pl.col("game_type").is_in(game_types))

    home_qb_id = (
        pl.col("home_qb_id").cast(pl.Utf8)
        if "home_qb_id" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    away_qb_id = (
        pl.col("away_qb_id").cast(pl.Utf8)
        if "away_qb_id" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    home_qb_name = (
        pl.col("home_qb_name").cast(pl.Utf8)
        if "home_qb_name" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    away_qb_name = (
        pl.col("away_qb_name").cast(pl.Utf8)
        if "away_qb_name" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )

    home_starts = games_df.select(
        home_qb_id.alias("qb_id"),
        home_qb_name.alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("week").cast(pl.Int64).alias("week"),
        pl.when(pl.col("game_type") == "REG")
        .then(pl.lit("REG"))
        .otherwise(pl.lit("POST"))
        .alias("season_type"),
        pl.col("home_team").cast(pl.Utf8).alias("team"),
        pl.col("away_team").cast(pl.Utf8).alias("opponent_team"),
        pl.col("game_id").cast(pl.Utf8).alias("game_id"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
    )
    away_starts = games_df.select(
        away_qb_id.alias("qb_id"),
        away_qb_name.alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("week").cast(pl.Int64).alias("week"),
        pl.when(pl.col("game_type") == "REG")
        .then(pl.lit("REG"))
        .otherwise(pl.lit("POST"))
        .alias("season_type"),
        pl.col("away_team").cast(pl.Utf8).alias("team"),
        pl.col("home_team").cast(pl.Utf8).alias("opponent_team"),
        pl.col("game_id").cast(pl.Utf8).alias("game_id"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
    )

    players_df = load_players().with_columns(
        pl.col("birth_date").str.strptime(pl.Date, strict=False).alias("birth_date"),
    )

    unique_name_id_map = (
        players_df.filter(pl.col("player_name").is_not_null() & pl.col("qb_id").is_not_null())
        .group_by("player_name")
        .agg(
            pl.col("qb_id").n_unique().alias("id_count"),
            pl.col("qb_id").first().alias("mapped_qb_id"),
        )
        .filter(pl.col("id_count") == 1)
        .select(["player_name", "mapped_qb_id"])
    )

    qb_games = (
        pl.concat([home_starts, away_starts])
        .filter(pl.col("qb_name").is_not_null())
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
    )

    start_totals = (
        qb_games.group_by("qb_group_key")
        .agg(
            pl.col("canonical_qb_id").drop_nulls().first().alias("qb_id"),
            pl.col("qb_name").drop_nulls().mode().first().alias("qb_name"),
            pl.len().alias("games_started"),
            pl.col("season").n_unique().alias("filtered_seasons_started"),
            pl.col("season").max().alias("last_season_started"),
            pl.col("game_date").max().alias("last_game_date"),
        )
    )

    min_season = int(games_df.select(pl.col("season").min()).item())
    max_season = int(games_df.select(pl.col("season").max()).item())
    passing_stats = (
        load_player_stats_range(min_season, max_season)
        .select(
            [
                pl.col("player_id").cast(pl.Utf8).alias("qb_id"),
                pl.coalesce(
                    [
                        pl.col("player_display_name").cast(pl.Utf8),
                        pl.col("player_name").cast(pl.Utf8),
                    ]
                ).alias("qb_name"),
                pl.col("game_id").cast(pl.Utf8).alias("game_id"),
                pl.col("season").cast(pl.Int64).alias("season"),
                pl.col("week").cast(pl.Int64).alias("week"),
                pl.col("season_type").cast(pl.Utf8).alias("season_type"),
                pl.col("team").cast(pl.Utf8).alias("team"),
                pl.col("opponent_team").cast(pl.Utf8).alias("opponent_team"),
                pl.col("completions").cast(pl.Float64).fill_null(0.0).alias("completions"),
                pl.col("position_group").cast(pl.Utf8).alias("position_group"),
            ]
        )
        .filter(pl.col("position_group") == "QB")
        .drop("position_group")
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
    )

    starter_game_keys = qb_games.select(["qb_group_key", "game_id"]).filter(pl.col("game_id").is_not_null()).unique()
    starter_fallback_keys = qb_games.select(
        ["qb_group_key", "season", "week", "season_type", "team", "opponent_team"]
    ).unique()

    passing_with_game_id = passing_stats.filter(pl.col("game_id").is_not_null())
    matched_by_game_id = passing_with_game_id.join(starter_game_keys, on=["qb_group_key", "game_id"], how="inner")
    unmatched_by_game_id = passing_with_game_id.join(starter_game_keys, on=["qb_group_key", "game_id"], how="anti")
    passing_without_game_id = passing_stats.filter(pl.col("game_id").is_null())
    fallback_candidates = pl.concat([passing_without_game_id, unmatched_by_game_id], how="vertical")

    matched_by_fallback = fallback_candidates.join(
        starter_fallback_keys,
        on=["qb_group_key", "season", "week", "season_type", "team", "opponent_team"],
        how="inner",
    )
    completion_rows = pl.concat([matched_by_game_id, matched_by_fallback], how="vertical")

    completion_totals = (
        completion_rows
        .group_by("qb_group_key")
        .agg(pl.col("completions").sum().alias("completions"))
    )

    totals = (
        start_totals.join(completion_totals, on="qb_group_key", how="left")
        .with_columns(pl.col("completions").fill_null(0.0))
        .with_columns((pl.col("completions") / pl.col("games_started")).round(3).alias("completions_per_game"))
        .sort(["completions", "completions_per_game", "qb_name"], descending=[True, True, False])
        .with_row_index(name="rank", offset=1)
    )

    today = date.today()
    current_season = nfl.get_current_season()
    results = (
        totals.join(players_df, on="qb_id", how="left")
        .with_columns(
            pl.coalesce([pl.col("player_name"), pl.col("qb_name")]).alias("qb_name"),
            pl.when(
                pl.col("rookie_season").is_not_null()
                & pl.col("player_last_season").is_not_null()
                & (pl.col("player_last_season") >= pl.col("rookie_season"))
            )
            .then(pl.col("player_last_season") - pl.col("rookie_season") + 1)
            .otherwise(pl.col("filtered_seasons_started"))
            .cast(pl.Int64)
            .alias("seasons_played"),
            pl.when(pl.col("birth_date").is_not_null())
            .then(((pl.lit(today, dtype=pl.Date) - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
            .otherwise(None)
            .alias("current_age"),
            pl.when(pl.col("birth_date").is_not_null() & pl.col("last_game_date").is_not_null())
            .then(((pl.col("last_game_date") - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
            .otherwise(None)
            .alias("last_age_played"),
        )
        .with_columns(
            pl.coalesce(
                [
                    pl.col("player_last_season").ge(current_season),
                    pl.col("last_season_started").ge(current_season),
                ]
            )
            .fill_null(False)
            .alias("is_active"),
            (pl.col("games_started") / pl.col("seasons_played")).round(2).alias("games_started_per_season"),
        )
    )

    leader_completions = float(results.select(pl.max("completions")).item())
    results = results.with_columns(
        pl.max_horizontal(pl.lit(0.0), pl.lit(leader_completions) - pl.col("completions")).alias("completions_required_to_lead_list"),
    ).with_columns(
        pl.when(pl.col("completions_required_to_lead_list") == 0)
        .then(pl.lit(0))
        .when(pl.col("completions_per_game") > 0)
        .then(
            (
                pl.col("completions_required_to_lead_list")
                / pl.col("completions_per_game").replace(0, None)
            )
            .ceil()
            .cast(pl.Int64)
        )
        .otherwise(None)
        .alias("games_required_at_current_pace"),
    ).with_columns(
        pl.when(pl.col("games_required_at_current_pace").is_not_null() & (pl.col("games_started_per_season") > 0))
        .then((pl.col("games_required_at_current_pace") / pl.col("games_started_per_season")).round(2))
        .otherwise(None)
        .alias("seasons_required_at_career_rate"),
        pl.when(pl.col("is_active"))
        .then(pl.col("current_age"))
        .otherwise(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]))
        .alias("age"),
    ).with_columns(
        pl.when(pl.col("is_active")).then(pl.lit("Yes")).otherwise(pl.lit("No")).alias("active"),
        pl.when(
            pl.col("is_active")
            & pl.col("seasons_required_at_career_rate").is_not_null()
            & pl.col("current_age").is_not_null()
        )
        .then((pl.col("current_age") + pl.col("seasons_required_at_career_rate")).round(1))
        .when(~pl.col("is_active"))
        .then(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]).cast(pl.Float64))
        .otherwise(None)
        .alias("projected_age_at_lead"),
    )

    results = results.filter(
        (pl.col("is_active") | (pl.col("completions") == leader_completions))
        & pl.col("age").is_not_null()
        & pl.col("projected_age_at_lead").is_not_null()
    )

    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            "completions",
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            "completions_per_game",
            "completions_required_to_lead_list",
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", "completions"], descending=[False, True], nulls_last=True)


def qb_attempt_totals(
    schedule_df: pl.DataFrame,
    game_scope: str = "Regular season + postseason",
) -> pl.DataFrame:
    required_cols = {"home_score", "away_score", "game_id"}
    if not required_cols.issubset(set(schedule_df.columns)):
        raise ValueError("Schedule data does not include required columns for attempt totals.")

    if "home_qb_name" not in schedule_df.columns and "away_qb_name" not in schedule_df.columns:
        raise ValueError("Schedule data does not include QB name columns needed for attempt totals.")

    games_df = schedule_df.filter(pl.col("home_score").is_not_null() & pl.col("away_score").is_not_null())

    if "game_type" not in games_df.columns:
        raise ValueError("Schedule data does not include game_type needed for round filtering.")

    game_types = _GAME_SCOPE_TO_TYPES.get(game_scope)
    if game_types is None:
        valid = ", ".join(_GAME_SCOPE_TO_TYPES.keys())
        raise ValueError(f"Invalid game scope '{game_scope}'. Valid options: {valid}")
    games_df = games_df.filter(pl.col("game_type").is_in(game_types))

    home_qb_id = (
        pl.col("home_qb_id").cast(pl.Utf8)
        if "home_qb_id" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    away_qb_id = (
        pl.col("away_qb_id").cast(pl.Utf8)
        if "away_qb_id" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    home_qb_name = (
        pl.col("home_qb_name").cast(pl.Utf8)
        if "home_qb_name" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )
    away_qb_name = (
        pl.col("away_qb_name").cast(pl.Utf8)
        if "away_qb_name" in games_df.columns
        else pl.lit(None, dtype=pl.Utf8)
    )

    home_starts = games_df.select(
        home_qb_id.alias("qb_id"),
        home_qb_name.alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("week").cast(pl.Int64).alias("week"),
        pl.when(pl.col("game_type") == "REG")
        .then(pl.lit("REG"))
        .otherwise(pl.lit("POST"))
        .alias("season_type"),
        pl.col("home_team").cast(pl.Utf8).alias("team"),
        pl.col("away_team").cast(pl.Utf8).alias("opponent_team"),
        pl.col("game_id").cast(pl.Utf8).alias("game_id"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
    )
    away_starts = games_df.select(
        away_qb_id.alias("qb_id"),
        away_qb_name.alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("week").cast(pl.Int64).alias("week"),
        pl.when(pl.col("game_type") == "REG")
        .then(pl.lit("REG"))
        .otherwise(pl.lit("POST"))
        .alias("season_type"),
        pl.col("away_team").cast(pl.Utf8).alias("team"),
        pl.col("home_team").cast(pl.Utf8).alias("opponent_team"),
        pl.col("game_id").cast(pl.Utf8).alias("game_id"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
    )

    players_df = load_players().with_columns(
        pl.col("birth_date").str.strptime(pl.Date, strict=False).alias("birth_date"),
    )

    unique_name_id_map = (
        players_df.filter(pl.col("player_name").is_not_null() & pl.col("qb_id").is_not_null())
        .group_by("player_name")
        .agg(
            pl.col("qb_id").n_unique().alias("id_count"),
            pl.col("qb_id").first().alias("mapped_qb_id"),
        )
        .filter(pl.col("id_count") == 1)
        .select(["player_name", "mapped_qb_id"])
    )

    qb_games = (
        pl.concat([home_starts, away_starts])
        .filter(pl.col("qb_name").is_not_null())
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
    )

    start_totals = (
        qb_games.group_by("qb_group_key")
        .agg(
            pl.col("canonical_qb_id").drop_nulls().first().alias("qb_id"),
            pl.col("qb_name").drop_nulls().mode().first().alias("qb_name"),
            pl.len().alias("games_started"),
            pl.col("season").n_unique().alias("filtered_seasons_started"),
            pl.col("season").max().alias("last_season_started"),
            pl.col("game_date").max().alias("last_game_date"),
        )
    )

    min_season = int(games_df.select(pl.col("season").min()).item())
    max_season = int(games_df.select(pl.col("season").max()).item())
    passing_stats = (
        load_player_stats_range(min_season, max_season)
        .select(
            [
                pl.col("player_id").cast(pl.Utf8).alias("qb_id"),
                pl.coalesce(
                    [
                        pl.col("player_display_name").cast(pl.Utf8),
                        pl.col("player_name").cast(pl.Utf8),
                    ]
                ).alias("qb_name"),
                pl.col("game_id").cast(pl.Utf8).alias("game_id"),
                pl.col("season").cast(pl.Int64).alias("season"),
                pl.col("week").cast(pl.Int64).alias("week"),
                pl.col("season_type").cast(pl.Utf8).alias("season_type"),
                pl.col("team").cast(pl.Utf8).alias("team"),
                pl.col("opponent_team").cast(pl.Utf8).alias("opponent_team"),
                pl.col("attempts").cast(pl.Float64).fill_null(0.0).alias("attempts"),
                pl.col("position_group").cast(pl.Utf8).alias("position_group"),
            ]
        )
        .filter(pl.col("position_group") == "QB")
        .drop("position_group")
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
    )

    starter_game_keys = qb_games.select(["qb_group_key", "game_id"]).filter(pl.col("game_id").is_not_null()).unique()
    starter_fallback_keys = qb_games.select(
        ["qb_group_key", "season", "week", "season_type", "team", "opponent_team"]
    ).unique()

    passing_with_game_id = passing_stats.filter(pl.col("game_id").is_not_null())
    matched_by_game_id = passing_with_game_id.join(starter_game_keys, on=["qb_group_key", "game_id"], how="inner")
    unmatched_by_game_id = passing_with_game_id.join(starter_game_keys, on=["qb_group_key", "game_id"], how="anti")
    passing_without_game_id = passing_stats.filter(pl.col("game_id").is_null())
    fallback_candidates = pl.concat([passing_without_game_id, unmatched_by_game_id], how="vertical")

    matched_by_fallback = fallback_candidates.join(
        starter_fallback_keys,
        on=["qb_group_key", "season", "week", "season_type", "team", "opponent_team"],
        how="inner",
    )
    attempt_rows = pl.concat([matched_by_game_id, matched_by_fallback], how="vertical")

    attempt_totals = (
        attempt_rows
        .group_by("qb_group_key")
        .agg(pl.col("attempts").sum().alias("attempts"))
    )

    totals = (
        start_totals.join(attempt_totals, on="qb_group_key", how="left")
        .with_columns(pl.col("attempts").fill_null(0.0))
        .with_columns((pl.col("attempts") / pl.col("games_started")).round(3).alias("attempts_per_game"))
        .sort(["attempts", "attempts_per_game", "qb_name"], descending=[True, True, False])
        .with_row_index(name="rank", offset=1)
    )

    today = date.today()
    current_season = nfl.get_current_season()
    results = (
        totals.join(players_df, on="qb_id", how="left")
        .with_columns(
            pl.coalesce([pl.col("player_name"), pl.col("qb_name")]).alias("qb_name"),
            pl.when(
                pl.col("rookie_season").is_not_null()
                & pl.col("player_last_season").is_not_null()
                & (pl.col("player_last_season") >= pl.col("rookie_season"))
            )
            .then(pl.col("player_last_season") - pl.col("rookie_season") + 1)
            .otherwise(pl.col("filtered_seasons_started"))
            .cast(pl.Int64)
            .alias("seasons_played"),
            pl.when(pl.col("birth_date").is_not_null())
            .then(((pl.lit(today, dtype=pl.Date) - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
            .otherwise(None)
            .alias("current_age"),
            pl.when(pl.col("birth_date").is_not_null() & pl.col("last_game_date").is_not_null())
            .then(((pl.col("last_game_date") - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
            .otherwise(None)
            .alias("last_age_played"),
        )
        .with_columns(
            pl.coalesce(
                [
                    pl.col("player_last_season").ge(current_season),
                    pl.col("last_season_started").ge(current_season),
                ]
            )
            .fill_null(False)
            .alias("is_active"),
            (pl.col("games_started") / pl.col("seasons_played")).round(2).alias("games_started_per_season"),
        )
    )

    leader_attempts = float(results.select(pl.max("attempts")).item())
    results = results.with_columns(
        pl.max_horizontal(pl.lit(0.0), pl.lit(leader_attempts) - pl.col("attempts")).alias("attempts_required_to_lead_list"),
    ).with_columns(
        pl.when(pl.col("attempts_required_to_lead_list") == 0)
        .then(pl.lit(0))
        .when(pl.col("attempts_per_game") > 0)
        .then(
            (
                pl.col("attempts_required_to_lead_list")
                / pl.col("attempts_per_game").replace(0, None)
            )
            .ceil()
            .cast(pl.Int64)
        )
        .otherwise(None)
        .alias("games_required_at_current_pace"),
    ).with_columns(
        pl.when(pl.col("games_required_at_current_pace").is_not_null() & (pl.col("games_started_per_season") > 0))
        .then((pl.col("games_required_at_current_pace") / pl.col("games_started_per_season")).round(2))
        .otherwise(None)
        .alias("seasons_required_at_career_rate"),
        pl.when(pl.col("is_active"))
        .then(pl.col("current_age"))
        .otherwise(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]))
        .alias("age"),
    ).with_columns(
        pl.when(pl.col("is_active")).then(pl.lit("Yes")).otherwise(pl.lit("No")).alias("active"),
        pl.when(
            pl.col("is_active")
            & pl.col("seasons_required_at_career_rate").is_not_null()
            & pl.col("current_age").is_not_null()
        )
        .then((pl.col("current_age") + pl.col("seasons_required_at_career_rate")).round(1))
        .when(~pl.col("is_active"))
        .then(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]).cast(pl.Float64))
        .otherwise(None)
        .alias("projected_age_at_lead"),
    )

    results = results.filter(
        (pl.col("is_active") | (pl.col("attempts") == leader_attempts))
        & pl.col("age").is_not_null()
        & pl.col("projected_age_at_lead").is_not_null()
    )

    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            "attempts",
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            "attempts_per_game",
            "attempts_required_to_lead_list",
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", "attempts"], descending=[False, True], nulls_last=True)


def _prepare_qb_metric_context(
    schedule_df: pl.DataFrame,
    game_scope: str,
) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame, int, int]:
    game_types = _GAME_SCOPE_TO_TYPES.get(game_scope)
    if game_types is None:
        valid = ", ".join(_GAME_SCOPE_TO_TYPES.keys())
        raise ValueError(f"Invalid game scope '{game_scope}'. Valid options: {valid}")

    games_df = (
        schedule_df.filter(pl.col("home_score").is_not_null() & pl.col("away_score").is_not_null())
        .filter(pl.col("game_type").is_in(game_types))
    )
    if games_df.is_empty():
        raise ValueError("No completed games found for the selected filters.")

    home_starts = games_df.select(
        pl.col("home_qb_id").cast(pl.Utf8).alias("qb_id"),
        pl.col("home_qb_name").cast(pl.Utf8).alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("week").cast(pl.Int64).alias("week"),
        pl.when(pl.col("game_type") == "REG").then(pl.lit("REG")).otherwise(pl.lit("POST")).alias("season_type"),
        pl.col("home_team").cast(pl.Utf8).alias("team"),
        pl.col("away_team").cast(pl.Utf8).alias("opponent_team"),
        pl.lit(True).alias("is_home"),
        pl.col("game_id").cast(pl.Utf8).alias("game_id"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
        (pl.col("home_score") > pl.col("away_score")).cast(pl.Boolean).alias("is_win"),
    )
    away_starts = games_df.select(
        pl.col("away_qb_id").cast(pl.Utf8).alias("qb_id"),
        pl.col("away_qb_name").cast(pl.Utf8).alias("qb_name"),
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("week").cast(pl.Int64).alias("week"),
        pl.when(pl.col("game_type") == "REG").then(pl.lit("REG")).otherwise(pl.lit("POST")).alias("season_type"),
        pl.col("away_team").cast(pl.Utf8).alias("team"),
        pl.col("home_team").cast(pl.Utf8).alias("opponent_team"),
        pl.lit(False).alias("is_home"),
        pl.col("game_id").cast(pl.Utf8).alias("game_id"),
        pl.col("gameday").cast(pl.Utf8).str.strptime(pl.Date, strict=False).alias("game_date"),
        (pl.col("away_score") > pl.col("home_score")).cast(pl.Boolean).alias("is_win"),
    )

    players_df = load_players().with_columns(
        pl.col("birth_date").str.strptime(pl.Date, strict=False).alias("birth_date"),
    )
    unique_name_id_map = (
        players_df.filter(pl.col("player_name").is_not_null() & pl.col("qb_id").is_not_null())
        .group_by("player_name")
        .agg(
            pl.col("qb_id").n_unique().alias("id_count"),
            pl.col("qb_id").first().alias("mapped_qb_id"),
        )
        .filter(pl.col("id_count") == 1)
        .select(["player_name", "mapped_qb_id"])
    )

    qb_games = (
        pl.concat([home_starts, away_starts])
        .filter(pl.col("qb_name").is_not_null())
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
        .drop(["mapped_qb_id"])
    )

    reg_games = schedule_df.filter(
        (pl.col("game_type") == "REG")
        & pl.col("home_score").is_not_null()
        & pl.col("away_score").is_not_null()
    )
    home_results = reg_games.select(
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("home_team").cast(pl.Utf8).alias("team"),
        (pl.col("home_score") > pl.col("away_score")).cast(pl.Float64).alias("wins"),
        (pl.col("home_score") == pl.col("away_score")).cast(pl.Float64).alias("ties"),
        pl.lit(1.0).alias("games"),
    )
    away_results = reg_games.select(
        pl.col("season").cast(pl.Int64).alias("season"),
        pl.col("away_team").cast(pl.Utf8).alias("team"),
        (pl.col("away_score") > pl.col("home_score")).cast(pl.Float64).alias("wins"),
        (pl.col("away_score") == pl.col("home_score")).cast(pl.Float64).alias("ties"),
        pl.lit(1.0).alias("games"),
    )
    opponent_records = (
        pl.concat([home_results, away_results])
        .group_by(["season", "team"])
        .agg(
            pl.col("wins").sum().alias("wins"),
            pl.col("ties").sum().alias("ties"),
            pl.col("games").sum().alias("games"),
        )
        .with_columns(((pl.col("wins") + 0.5 * pl.col("ties")) / pl.col("games")).alias("opponent_win_pct"))
        .with_columns((pl.col("opponent_win_pct") > 0.5).alias("opponent_over_500"))
        .select(["season", "team", "opponent_over_500"])
    )

    qb_games = (
        qb_games.join(opponent_records, left_on=["season", "opponent_team"], right_on=["season", "team"], how="left")
        .with_columns(pl.col("opponent_over_500").fill_null(False))
    )

    min_season = int(games_df.select(pl.col("season").min()).item())
    max_season = int(games_df.select(pl.col("season").max()).item())
    return qb_games, players_df, unique_name_id_map, min_season, max_season


def _load_starter_passing_rows(
    qb_games: pl.DataFrame,
    unique_name_id_map: pl.DataFrame,
    min_season: int,
    max_season: int,
) -> pl.DataFrame:
    passing_stats = (
        load_player_stats_range(min_season, max_season)
        .select(
            [
                pl.col("player_id").cast(pl.Utf8).alias("qb_id"),
                pl.coalesce(
                    [
                        pl.col("player_display_name").cast(pl.Utf8),
                        pl.col("player_name").cast(pl.Utf8),
                    ]
                ).alias("qb_name"),
                pl.col("game_id").cast(pl.Utf8).alias("game_id"),
                pl.col("season").cast(pl.Int64).alias("season"),
                pl.col("week").cast(pl.Int64).alias("week"),
                pl.col("season_type").cast(pl.Utf8).alias("season_type"),
                pl.col("team").cast(pl.Utf8).alias("team"),
                pl.col("opponent_team").cast(pl.Utf8).alias("opponent_team"),
                pl.col("attempts").cast(pl.Float64).fill_null(0.0).alias("attempts"),
                pl.col("completions").cast(pl.Float64).fill_null(0.0).alias("completions"),
                pl.col("passing_tds").cast(pl.Float64).fill_null(0.0).alias("passing_tds"),
                pl.col("passing_interceptions").cast(pl.Float64).fill_null(0.0).alias("passing_interceptions"),
                pl.col("passing_yards").cast(pl.Float64).fill_null(0.0).alias("passing_yards"),
                pl.col("position_group").cast(pl.Utf8).alias("position_group"),
            ]
        )
        .filter(pl.col("position_group") == "QB")
        .drop("position_group")
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
    )

    starter_game_keys = qb_games.select(["qb_group_key", "game_id"]).filter(pl.col("game_id").is_not_null()).unique()
    starter_fallback_keys = qb_games.select(
        ["qb_group_key", "season", "week", "season_type", "team", "opponent_team"]
    ).unique()

    passing_with_game_id = passing_stats.filter(pl.col("game_id").is_not_null())
    matched_by_game_id = passing_with_game_id.join(starter_game_keys, on=["qb_group_key", "game_id"], how="inner")
    unmatched_by_game_id = passing_with_game_id.join(starter_game_keys, on=["qb_group_key", "game_id"], how="anti")
    passing_without_game_id = passing_stats.filter(pl.col("game_id").is_null())
    fallback_candidates = pl.concat([passing_without_game_id, unmatched_by_game_id], how="vertical")
    matched_by_fallback = fallback_candidates.join(
        starter_fallback_keys,
        on=["qb_group_key", "season", "week", "season_type", "team", "opponent_team"],
        how="inner",
    )

    return pl.concat([matched_by_game_id, matched_by_fallback], how="vertical").unique(
        subset=["qb_group_key", "season", "week", "team", "opponent_team"],
        keep="first",
    )


def _build_base_results(qb_games: pl.DataFrame, players_df: pl.DataFrame) -> pl.DataFrame:
    start_totals = (
        qb_games.group_by("qb_group_key")
        .agg(
            pl.col("canonical_qb_id").drop_nulls().first().alias("qb_id"),
            pl.col("qb_name").drop_nulls().mode().first().alias("qb_name"),
            pl.len().alias("games_started"),
            pl.col("season").n_unique().alias("filtered_seasons_started"),
            pl.col("season").max().alias("last_season_started"),
            pl.col("game_date").max().alias("last_game_date"),
        )
    )

    today = date.today()
    current_season = nfl.get_current_season()
    base = start_totals.join(players_df, on="qb_id", how="left").with_columns(
        pl.coalesce([pl.col("player_name"), pl.col("qb_name")]).alias("qb_name"),
        pl.when(
            pl.col("rookie_season").is_not_null()
            & pl.col("player_last_season").is_not_null()
            & (pl.col("player_last_season") >= pl.col("rookie_season"))
        )
        .then(pl.col("player_last_season") - pl.col("rookie_season") + 1)
        .otherwise(pl.col("filtered_seasons_started"))
        .cast(pl.Int64)
        .alias("seasons_played"),
        pl.when(pl.col("birth_date").is_not_null())
        .then(((pl.lit(today, dtype=pl.Date) - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
        .otherwise(None)
        .alias("current_age"),
        pl.when(pl.col("birth_date").is_not_null() & pl.col("last_game_date").is_not_null())
        .then(((pl.col("last_game_date") - pl.col("birth_date")).dt.total_days() / 365.2425).round(1))
        .otherwise(None)
        .alias("last_age_played"),
        pl.coalesce(
            [
                pl.col("player_last_season").ge(current_season),
                pl.col("last_season_started").ge(current_season),
            ]
        )
        .fill_null(False)
        .alias("is_active"),
    )
    return base.with_columns((pl.col("games_started") / pl.col("seasons_played")).round(2).alias("games_started_per_season"))


def _finalize_metric_results(
    base_results: pl.DataFrame,
    metric_totals: pl.DataFrame,
    metric_col: str,
    rate_col: str,
    required_col: str,
) -> pl.DataFrame:
    results = (
        base_results.join(metric_totals, on="qb_group_key", how="left")
        .with_columns(pl.col(metric_col).fill_null(0.0))
        .with_columns((pl.col(metric_col) / pl.col("games_started")).round(3).alias(rate_col))
        .sort([metric_col, rate_col, "qb_name"], descending=[True, True, False])
        .with_row_index(name="rank", offset=1)
    )

    leader_metric = float(results.select(pl.max(metric_col)).item())
    results = results.with_columns(
        pl.max_horizontal(pl.lit(0.0), pl.lit(leader_metric) - pl.col(metric_col)).alias(required_col),
    ).with_columns(
        pl.when(pl.col(required_col) == 0)
        .then(pl.lit(0))
        .when(pl.col(rate_col) > 0)
        .then((pl.col(required_col) / pl.col(rate_col).replace(0, None)).ceil().cast(pl.Int64))
        .otherwise(None)
        .alias("games_required_at_current_pace"),
    ).with_columns(
        pl.when(pl.col("games_required_at_current_pace").is_not_null() & (pl.col("games_started_per_season") > 0))
        .then((pl.col("games_required_at_current_pace") / pl.col("games_started_per_season")).round(2))
        .otherwise(None)
        .alias("seasons_required_at_career_rate"),
        pl.when(pl.col("is_active"))
        .then(pl.col("current_age"))
        .otherwise(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]))
        .alias("age"),
    ).with_columns(
        pl.when(pl.col("is_active")).then(pl.lit("Yes")).otherwise(pl.lit("No")).alias("active"),
        pl.when(
            pl.col("is_active")
            & pl.col("seasons_required_at_career_rate").is_not_null()
            & pl.col("current_age").is_not_null()
        )
        .then((pl.col("current_age") + pl.col("seasons_required_at_career_rate")).round(1))
        .when(~pl.col("is_active"))
        .then(pl.coalesce([pl.col("last_age_played"), pl.col("current_age")]).cast(pl.Float64))
        .otherwise(None)
        .alias("projected_age_at_lead"),
    )

    return results.filter(
        (pl.col("is_active") | (pl.col(metric_col) == leader_metric))
        & pl.col("age").is_not_null()
        & pl.col("projected_age_at_lead").is_not_null()
    )


def _build_passing_metric_leaderboard(
    schedule_df: pl.DataFrame,
    game_scope: str,
    metric_col: str,
    rate_col: str,
    required_col: str,
    metric_expr: pl.Expr,
) -> pl.DataFrame:
    qb_games, players_df, unique_name_id_map, min_season, max_season = _prepare_qb_metric_context(
        schedule_df,
        game_scope,
    )
    passing_rows = _load_starter_passing_rows(qb_games, unique_name_id_map, min_season, max_season)
    metric_totals = passing_rows.group_by("qb_group_key").agg(metric_expr.alias(metric_col))
    results = _finalize_metric_results(_build_base_results(qb_games, players_df), metric_totals, metric_col, rate_col, required_col)
    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            metric_col,
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            rate_col,
            required_col,
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", metric_col], descending=[False, True], nulls_last=True)


def _build_qb_games_metric_leaderboard(
    schedule_df: pl.DataFrame,
    game_scope: str,
    metric_col: str,
    rate_col: str,
    required_col: str,
    metric_expr: pl.Expr,
) -> pl.DataFrame:
    qb_games, players_df, _, _, _ = _prepare_qb_metric_context(schedule_df, game_scope)
    metric_totals = qb_games.group_by("qb_group_key").agg(metric_expr.alias(metric_col))
    results = _finalize_metric_results(_build_base_results(qb_games, players_df), metric_totals, metric_col, rate_col, required_col)
    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            metric_col,
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            rate_col,
            required_col,
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", metric_col], descending=[False, True], nulls_last=True)


def _add_start_of_fourth_flags(qb_games: pl.DataFrame, min_season: int, max_season: int) -> pl.DataFrame:
    game_ids = qb_games.select(pl.col("game_id").cast(pl.Utf8).alias("game_id")).unique()
    pbp = (
        load_pbp_range(min_season, max_season)
        .select(
            [
                pl.col("game_id").cast(pl.Utf8).alias("game_id"),
                pl.col("qtr").cast(pl.Float64).alias("qtr"),
                pl.col("game_seconds_remaining").cast(pl.Float64).alias("game_seconds_remaining"),
                pl.col("total_home_score").cast(pl.Float64).alias("total_home_score"),
                pl.col("total_away_score").cast(pl.Float64).alias("total_away_score"),
            ]
        )
        .join(game_ids, on="game_id", how="inner")
        .filter(pl.col("qtr") >= 4)
    )
    if pbp.is_empty():
        return qb_games.with_columns(
            pl.lit(False).alias("trailing_start_4q"),
            pl.lit(False).alias("tied_or_trailing_start_4q"),
        )

    start4 = pbp.group_by("game_id").agg(
        pl.col("total_home_score")
        .sort_by("game_seconds_remaining", descending=True)
        .first()
        .alias("home_score_start_4q"),
        pl.col("total_away_score")
        .sort_by("game_seconds_remaining", descending=True)
        .first()
        .alias("away_score_start_4q"),
    )

    return (
        qb_games.join(start4, on="game_id", how="left")
        .with_columns(
            pl.when(pl.col("is_home"))
            .then(pl.col("home_score_start_4q"))
            .otherwise(pl.col("away_score_start_4q"))
            .alias("team_score_start_4q"),
            pl.when(pl.col("is_home"))
            .then(pl.col("away_score_start_4q"))
            .otherwise(pl.col("home_score_start_4q"))
            .alias("opp_score_start_4q"),
        )
        .with_columns(
            (pl.col("team_score_start_4q") < pl.col("opp_score_start_4q")).fill_null(False).alias("trailing_start_4q"),
            (pl.col("team_score_start_4q") <= pl.col("opp_score_start_4q"))
            .fill_null(False)
            .alias("tied_or_trailing_start_4q"),
        )
    )


def qb_touchdown_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df, game_scope, "touchdowns", "touchdowns_per_game", "touchdowns_required_to_lead_list", pl.col("passing_tds").sum()
    )


def qb_td_minus_int_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "touchdowns_minus_ints",
        "touchdowns_minus_ints_per_game",
        "touchdowns_minus_ints_required_to_lead_list",
        (pl.col("passing_tds") - pl.col("passing_interceptions")).sum(),
    )


def qb_200_yard_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_200_passing_yards",
        "games_200_passing_yards_per_game",
        "games_200_passing_yards_required_to_lead_list",
        (pl.col("passing_yards") >= 200).cast(pl.Float64).sum(),
    )


def qb_300_yard_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_300_passing_yards",
        "games_300_passing_yards_per_game",
        "games_300_passing_yards_required_to_lead_list",
        (pl.col("passing_yards") >= 300).cast(pl.Float64).sum(),
    )


def qb_400_yard_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_400_passing_yards",
        "games_400_passing_yards_per_game",
        "games_400_passing_yards_required_to_lead_list",
        (pl.col("passing_yards") >= 400).cast(pl.Float64).sum(),
    )


def qb_500_yard_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_500_passing_yards",
        "games_500_passing_yards_per_game",
        "games_500_passing_yards_required_to_lead_list",
        (pl.col("passing_yards") >= 500).cast(pl.Float64).sum(),
    )


def qb_1_td_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_with_1_passing_td",
        "games_with_1_passing_td_per_game",
        "games_with_1_passing_td_required_to_lead_list",
        (pl.col("passing_tds") == 1).cast(pl.Float64).sum(),
    )


def qb_2_td_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_with_2_passing_td",
        "games_with_2_passing_td_per_game",
        "games_with_2_passing_td_required_to_lead_list",
        (pl.col("passing_tds") == 2).cast(pl.Float64).sum(),
    )


def qb_3_td_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_with_3_passing_td",
        "games_with_3_passing_td_per_game",
        "games_with_3_passing_td_required_to_lead_list",
        (pl.col("passing_tds") == 3).cast(pl.Float64).sum(),
    )


def qb_4_td_game_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_with_4_passing_td",
        "games_with_4_passing_td_per_game",
        "games_with_4_passing_td_required_to_lead_list",
        (pl.col("passing_tds") == 4).cast(pl.Float64).sum(),
    )


def qb_wins_vs_over_500_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_qb_games_metric_leaderboard(
        schedule_df,
        game_scope,
        "wins_vs_over_500",
        "wins_vs_over_500_per_game",
        "wins_vs_over_500_required_to_lead_list",
        (pl.col("is_win") & pl.col("opponent_over_500")).cast(pl.Float64).sum(),
    )


def qb_wins_vs_bills_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_qb_games_metric_leaderboard(
        schedule_df,
        game_scope,
        "wins_vs_bills",
        "wins_vs_bills_per_game",
        "wins_vs_bills_required_to_lead_list",
        (pl.col("is_win") & (pl.col("opponent_team") == "BUF")).cast(pl.Float64).sum(),
    )


def qb_fourth_quarter_comeback_totals(
    schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason"
) -> pl.DataFrame:
    qb_games, players_df, _, min_season, max_season = _prepare_qb_metric_context(schedule_df, game_scope)
    qb_games = _add_start_of_fourth_flags(qb_games, min_season, max_season)
    metric_totals = qb_games.group_by("qb_group_key").agg(
        (pl.col("is_win") & pl.col("trailing_start_4q")).cast(pl.Float64).sum().alias("fourth_quarter_comebacks")
    )
    results = _finalize_metric_results(
        _build_base_results(qb_games, players_df),
        metric_totals,
        "fourth_quarter_comebacks",
        "fourth_quarter_comebacks_per_game",
        "fourth_quarter_comebacks_required_to_lead_list",
    )
    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            "fourth_quarter_comebacks",
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            "fourth_quarter_comebacks_per_game",
            "fourth_quarter_comebacks_required_to_lead_list",
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", "fourth_quarter_comebacks"], descending=[False, True], nulls_last=True)


def qb_game_winning_drive_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    qb_games, players_df, _, min_season, max_season = _prepare_qb_metric_context(schedule_df, game_scope)
    qb_games = _add_start_of_fourth_flags(qb_games, min_season, max_season)
    metric_totals = qb_games.group_by("qb_group_key").agg(
        (pl.col("is_win") & pl.col("tied_or_trailing_start_4q")).cast(pl.Float64).sum().alias("game_winning_drives")
    )
    results = _finalize_metric_results(
        _build_base_results(qb_games, players_df),
        metric_totals,
        "game_winning_drives",
        "game_winning_drives_per_game",
        "game_winning_drives_required_to_lead_list",
    )
    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            "game_winning_drives",
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            "game_winning_drives_per_game",
            "game_winning_drives_required_to_lead_list",
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", "game_winning_drives"], descending=[False, True], nulls_last=True)


def qb_wins_vs_team_totals(
    schedule_df: pl.DataFrame,
    opponent_team: str,
    game_scope: str = "Regular season + postseason",
) -> pl.DataFrame:
    opponent_team = opponent_team.upper()
    return _build_qb_games_metric_leaderboard(
        schedule_df,
        game_scope,
        f"wins_vs_{opponent_team.lower()}",
        f"wins_vs_{opponent_team.lower()}_per_game",
        f"wins_vs_{opponent_team.lower()}_required_to_lead_list",
        (pl.col("is_win") & (pl.col("opponent_team") == opponent_team)).cast(pl.Float64).sum(),
    )


def qb_wins_vs_dolphins_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return qb_wins_vs_team_totals(schedule_df, "MIA", game_scope=game_scope)


def qb_wins_vs_jets_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return qb_wins_vs_team_totals(schedule_df, "NYJ", game_scope=game_scope)


def qb_wins_vs_colts_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return qb_wins_vs_team_totals(schedule_df, "IND", game_scope=game_scope)


def qb_wins_vs_falcons_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return qb_wins_vs_team_totals(schedule_df, "ATL", game_scope=game_scope)


def qb_kneel_down_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    qb_games, players_df, unique_name_id_map, min_season, max_season = _prepare_qb_metric_context(schedule_df, game_scope)
    starter_keys = qb_games.select(["qb_group_key", "game_id", "team"]).unique()

    kneels = (
        load_pbp_range(min_season, max_season)
        .select(
            [
                pl.col("game_id").cast(pl.Utf8).alias("game_id"),
                pl.col("posteam").cast(pl.Utf8).alias("team"),
                pl.col("qb_kneel").cast(pl.Float64).fill_null(0.0).alias("qb_kneel"),
                pl.col("rusher_player_id").cast(pl.Utf8).alias("qb_id"),
                pl.col("rusher_player_name").cast(pl.Utf8).alias("qb_name"),
            ]
        )
        .filter(pl.col("qb_kneel") == 1)
        .join(unique_name_id_map, left_on="qb_name", right_on="player_name", how="left")
        .with_columns(
            pl.coalesce([pl.col("mapped_qb_id"), pl.col("qb_id")]).alias("canonical_qb_id"),
        )
        .with_columns(
            pl.when(pl.col("canonical_qb_id").is_not_null())
            .then(pl.col("canonical_qb_id"))
            .otherwise(pl.concat_str([pl.lit("name::"), pl.col("qb_name")]))
            .alias("qb_group_key"),
        )
        .join(starter_keys, on=["qb_group_key", "game_id", "team"], how="inner")
    )

    metric_totals = kneels.group_by("qb_group_key").agg(pl.len().cast(pl.Float64).alias("kneel_downs"))
    results = _finalize_metric_results(
        _build_base_results(qb_games, players_df),
        metric_totals,
        "kneel_downs",
        "kneel_downs_per_game",
        "kneel_downs_required_to_lead_list",
    )
    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            "kneel_downs",
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            "kneel_downs_per_game",
            "kneel_downs_required_to_lead_list",
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", "kneel_downs"], descending=[False, True], nulls_last=True)


def _normalize_col_name(value: str) -> str:
    return "".join(ch for ch in value.lower() if ch.isalnum())


def _normalized_name_expr(expr: pl.Expr) -> pl.Expr:
    return (
        expr.cast(pl.Utf8)
        .fill_null("")
        .str.to_uppercase()
        .str.replace_all(r"[^A-Z ]", " ")
        .str.replace_all(r"\b(JR|SR|II|III|IV|V)\b", " ")
        .str.replace_all(r"\s+", " ")
        .str.strip_chars()
    )


@lru_cache(maxsize=1)
def _player_identifier_bridge() -> pl.DataFrame:
    players = load_players_full()
    if "gsis_id" not in players.columns:
        return pl.DataFrame({"source_id": [], "qb_id": []}, schema={"source_id": pl.Utf8, "qb_id": pl.Utf8})

    id_columns = [
        "gsis_id",
        "player_id",
        "nfl_id",
        "pfr_id",
        "sportradar_id",
        "esb_id",
        "espn_id",
        "smart_id",
        "pff_id",
    ]
    frames: list[pl.DataFrame] = []
    for col_name in id_columns:
        if col_name in players.columns:
            frames.append(
                players.select(
                    [
                        pl.col(col_name).cast(pl.Utf8).alias("source_id"),
                        pl.col("gsis_id").cast(pl.Utf8).alias("qb_id"),
                    ]
                ).drop_nulls(["source_id", "qb_id"])
            )

    if not frames:
        return pl.DataFrame({"source_id": [], "qb_id": []}, schema={"source_id": pl.Utf8, "qb_id": pl.Utf8})

    return pl.concat(frames, how="vertical").unique()


@lru_cache(maxsize=1)
def _unique_player_name_to_qb_id() -> pl.DataFrame:
    players = load_players_full()
    possible_name_cols = ["display_name", "player_name", "full_name", "name"]
    name_col = next((c for c in possible_name_cols if c in players.columns), None)
    if name_col is None or "gsis_id" not in players.columns:
        return pl.DataFrame({"player_name": [], "qb_id": []}, schema={"player_name": pl.Utf8, "qb_id": pl.Utf8})

    return (
        players.select(
            [
                pl.col(name_col).cast(pl.Utf8).alias("player_name"),
                pl.col("gsis_id").cast(pl.Utf8).alias("qb_id"),
            ]
        )
        .drop_nulls(["player_name", "qb_id"])
        .group_by("player_name")
        .agg(pl.col("qb_id").n_unique().alias("id_count"), pl.col("qb_id").first().alias("qb_id"))
        .filter(pl.col("id_count") == 1)
        .select(["player_name", "qb_id"])
    )


@lru_cache(maxsize=1)
def _unique_normalized_player_name_to_qb_id() -> pl.DataFrame:
    players = load_players_full()
    possible_name_cols = ["display_name", "player_name", "full_name", "name"]
    name_col = next((c for c in possible_name_cols if c in players.columns), None)
    if name_col is None or "gsis_id" not in players.columns:
        return pl.DataFrame({"player_name_norm": [], "qb_id": []}, schema={"player_name_norm": pl.Utf8, "qb_id": pl.Utf8})

    return (
        players.select(
            [
                _normalized_name_expr(pl.col(name_col)).alias("player_name_norm"),
                pl.col("gsis_id").cast(pl.Utf8).alias("qb_id"),
            ]
        )
        .drop_nulls(["player_name_norm", "qb_id"])
        .filter(pl.col("player_name_norm") != "")
        .group_by("player_name_norm")
        .agg(pl.col("qb_id").n_unique().alias("id_count"), pl.col("qb_id").first().alias("qb_id"))
        .filter(pl.col("id_count") == 1)
        .select(["player_name_norm", "qb_id"])
    )


def _find_metric_column(
    source_df: pl.DataFrame,
    candidate_columns: list[str],
    keyword_groups: list[list[str]] | None,
) -> str | None:
    for candidate in candidate_columns:
        if candidate in source_df.columns:
            return candidate

    normalized_to_actual = {_normalize_col_name(col): col for col in source_df.columns}
    for candidate in candidate_columns:
        normalized = _normalize_col_name(candidate)
        if normalized in normalized_to_actual:
            return normalized_to_actual[normalized]

    if keyword_groups:
        for column in source_df.columns:
            normalized_col = _normalize_col_name(column)
            for keywords in keyword_groups:
                if all(_normalize_col_name(keyword) in normalized_col for keyword in keywords):
                    return column

    return None


def _aggregate_player_metric(
    source_metric_df: pl.DataFrame,
    metric_col: str,
    prefer_sum_if_season: bool = False,
) -> pl.DataFrame:
    if source_metric_df.is_empty():
        return pl.DataFrame({"qb_id": [], metric_col: []}, schema={"qb_id": pl.Utf8, metric_col: pl.Float64})

    use_sum = prefer_sum_if_season and "season" in source_metric_df.columns
    if not use_sum and "season" in source_metric_df.columns:
        max_metric = source_metric_df.select(pl.col(metric_col).max()).item()
        if max_metric is not None and float(max_metric) <= 1.0:
            use_sum = True

    agg_expr = pl.col(metric_col).sum() if use_sum else pl.col(metric_col).max()
    return source_metric_df.group_by("qb_id").agg(agg_expr.alias(metric_col))


def _is_text_dtype(dtype: pl.DataType) -> bool:
    return dtype in (pl.Utf8, pl.String, pl.Categorical, pl.Enum)


def _metric_expr_from_column(source_df: pl.DataFrame, column_name: str, awards_mode: str | None) -> pl.Expr:
    column_expr = pl.col(column_name)
    dtype = source_df.schema.get(column_name)
    if awards_mode is None or dtype is None or not _is_text_dtype(dtype):
        return column_expr

    text = column_expr.cast(pl.Utf8).fill_null("").str.to_uppercase()
    numeric = text.str.extract(r"([0-9]+(?:\.[0-9]+)?)", 1).cast(pl.Float64, strict=False)

    if awards_mode == "pro_bowls":
        return (
            pl.when(numeric.is_not_null())
            .then(numeric)
            .when(text.str.contains(r"PRO[\s_-]*BOWL|\bPB\b|\*"))
            .then(pl.lit(1.0))
            .otherwise(pl.lit(0.0))
        )

    if awards_mode == "ap_first_team":
        return (
            pl.when(numeric.is_not_null())
            .then(numeric)
            .when(text.str.contains(r"\bAP1\b|ALL[\s_-]*PRO[\s_-]*1|\+"))
            .then(pl.lit(1.0))
            .otherwise(pl.lit(0.0))
        )

    if awards_mode == "mvp_votes":
        return (
            pl.when(numeric.is_not_null())
            .then(numeric)
            .when(text.str.contains(r"\bMVP\b"))
            .then(pl.lit(1.0))
            .otherwise(pl.lit(0.0))
        )

    return column_expr


def _load_player_metric_totals(
    metric_col: str,
    candidate_columns: list[str],
    keyword_groups: list[list[str]] | None = None,
    awards_mode: str | None = None,
    derive_from_mvp_share: bool = False,
    allow_zero_fallback: bool = False,
    prefer_sum_if_season: bool = False,
) -> pl.DataFrame:
    data_sources: list[tuple[pl.DataFrame, list[str]]] = [(load_players_full(), ["gsis_id"])]
    try:
        data_sources.append(
            (
                load_pfr_rosters_reference(),
                ["gsis_id", "player_id", "nfl_id", "player_gsis_id", "pfr_id", "pfr_player_id", "id"],
            )
        )
    except Exception:
        pass
    try:
        data_sources.append(
            (
                load_pfr_advstats_season_pass(),
                ["gsis_id", "player_id", "nfl_id", "player_gsis_id", "pfr_id", "pfr_player_id", "id"],
            )
        )
    except Exception:
        pass
    try:
        data_sources.append(
            (
                load_player_stats_reg_all(),
                ["gsis_id", "player_id", "nfl_id", "player_gsis_id", "pfr_id", "pfr_player_id", "id"],
            )
        )
    except Exception:
        pass

    for source_df, id_candidates in data_sources:
        id_col = next((name for name in id_candidates if name in source_df.columns), None)
        possible_name_cols = [
            "player_display_name",
            "player_name",
            "display_name",
            "full_name",
            "name",
            "player",
            "pfr_player_name",
        ]
        name_col = next((c for c in possible_name_cols if c in source_df.columns), None)
        if id_col is None and name_col is None:
            continue

        def map_to_qb_id(metric_expr: pl.Expr) -> pl.DataFrame:
            source_id_expr = (
                pl.col(id_col).cast(pl.Utf8) if id_col is not None else pl.lit(None, dtype=pl.Utf8)
            )
            metric_rows = source_df.select(
                [
                    source_id_expr.alias("source_id"),
                    metric_expr.cast(pl.Float64, strict=False).fill_null(0.0).alias(metric_col),
                    pl.col("season").cast(pl.Int64).alias("season") if "season" in source_df.columns else pl.lit(None).alias("season"),
                    pl.col(name_col).cast(pl.Utf8).alias("source_name") if name_col else pl.lit(None, dtype=pl.Utf8).alias("source_name"),
                ]
            )

            if id_col == "gsis_id":
                mapped = metric_rows.with_columns(pl.col("source_id").alias("qb_id"))
            elif id_col is not None:
                mapped = metric_rows.join(_player_identifier_bridge(), on="source_id", how="left")
            else:
                mapped = metric_rows.with_columns(pl.lit(None, dtype=pl.Utf8).alias("qb_id"))

            if "qb_id" not in mapped.columns:
                mapped = mapped.with_columns(pl.lit(None, dtype=pl.Utf8).alias("qb_id"))

            unresolved = mapped.filter(pl.col("qb_id").is_null() & pl.col("source_name").is_not_null())
            if unresolved.is_empty():
                return mapped.filter(pl.col("qb_id").is_not_null()).select(["qb_id", metric_col, "season"])

            by_name = (
                unresolved.with_columns(_normalized_name_expr(pl.col("source_name")).alias("source_name_norm"))
                .join(
                    _unique_player_name_to_qb_id().rename({"qb_id": "qb_id_exact"}),
                    left_on="source_name",
                    right_on="player_name",
                    how="left",
                )
                .join(
                    _unique_normalized_player_name_to_qb_id().rename({"qb_id": "qb_id_norm"}),
                    left_on="source_name_norm",
                    right_on="player_name_norm",
                    how="left",
                )
                .with_columns(pl.coalesce([pl.col("qb_id"), pl.col("qb_id_exact"), pl.col("qb_id_norm")]).alias("qb_id_final"))
            )

            resolved = pl.concat(
                [
                    mapped.filter(pl.col("qb_id").is_not_null()).with_columns(pl.col("qb_id").alias("qb_id_final")),
                    by_name,
                ],
                how="vertical_relaxed",
            )
            return resolved.filter(pl.col("qb_id_final").is_not_null()).select(
                [pl.col("qb_id_final").alias("qb_id"), pl.col(metric_col), pl.col("season")]
            )

        metric_source_col = _find_metric_column(source_df, candidate_columns, keyword_groups)
        if metric_source_col is not None:
            source_metric_df = map_to_qb_id(_metric_expr_from_column(source_df, metric_source_col, awards_mode))
            return _aggregate_player_metric(source_metric_df, metric_col, prefer_sum_if_season=prefer_sum_if_season)

        if awards_mode is not None:
            awards_col = _find_metric_column(
                source_df,
                ["awards", "award", "award_summary", "awards_summary", "player_awards"],
                [["award"]],
            )
            if awards_col is not None:
                awards_text = pl.col(awards_col).cast(pl.Utf8).fill_null("")
                if awards_mode == "pro_bowls":
                    metric_expr = awards_text.str.contains(r"(^|[^A-Z])PB([^A-Z]|$)").cast(pl.Float64)
                elif awards_mode == "ap_first_team":
                    metric_expr = awards_text.str.contains(r"AP[\s_-]*1|ALL[\s_-]*PRO[\s_-]*1").cast(pl.Float64)
                elif awards_mode == "mvp_votes":
                    metric_expr = pl.coalesce(
                        [
                            awards_text.str.extract(r"MVP[\s_-]*(\d+)", 1),
                            awards_text.str.extract(r"AP[\s_-]*MVP[\s_-]*(\d+)", 1),
                        ]
                    ).cast(pl.Float64, strict=False)
                else:
                    metric_expr = pl.lit(0.0)

                source_metric_df = map_to_qb_id(metric_expr.fill_null(0.0))
                return _aggregate_player_metric(source_metric_df, metric_col, prefer_sum_if_season=prefer_sum_if_season)

        if derive_from_mvp_share:
            mvp_share_col = _find_metric_column(
                source_df,
                ["mvp_share", "award_share", "mvp_award_share", "mvp_vote_share"],
                [["mvp", "share"], ["award", "share"]],
            )
            if mvp_share_col is not None:
                source_metric_df = map_to_qb_id((pl.col(mvp_share_col).fill_null(0.0) * 50.0).round(0))
                return _aggregate_player_metric(source_metric_df, metric_col, prefer_sum_if_season=prefer_sum_if_season)

    if allow_zero_fallback:
        return pl.DataFrame({"qb_id": [], metric_col: []}, schema={"qb_id": pl.Utf8, metric_col: pl.Float64})

    checked_cols = ", ".join(candidate_columns)
    raise ValueError(
        f"Could not find a source column for '{metric_col}' in nflreadpy data. "
        f"Checked: {checked_cols}"
    )


def _build_player_career_metric_leaderboard(
    schedule_df: pl.DataFrame,
    game_scope: str,
    metric_col: str,
    rate_col: str,
    required_col: str,
    candidate_columns: list[str],
    keyword_groups: list[list[str]] | None = None,
    awards_mode: str | None = None,
    derive_from_mvp_share: bool = False,
    allow_zero_fallback: bool = False,
    prefer_sum_if_season: bool = False,
    require_positive_metric: bool = False,
) -> pl.DataFrame:
    qb_games, players_df, _, _, _ = _prepare_qb_metric_context(schedule_df, game_scope)
    base_results = _build_base_results(qb_games, players_df)
    metric_lookup = _load_player_metric_totals(
        metric_col,
        candidate_columns,
        keyword_groups=keyword_groups,
        awards_mode=awards_mode,
        derive_from_mvp_share=derive_from_mvp_share,
        allow_zero_fallback=allow_zero_fallback,
        prefer_sum_if_season=prefer_sum_if_season,
    )
    metric_totals = (
        base_results.select(["qb_group_key", "qb_id"])
        .join(metric_lookup, on="qb_id", how="left")
        .group_by("qb_group_key")
        .agg(pl.col(metric_col).max().alias(metric_col))
    )
    results = _finalize_metric_results(base_results, metric_totals, metric_col, rate_col, required_col)
    if require_positive_metric:
        results = results.filter(pl.col(metric_col) > 0)
    return results.select(
        [
            "rank",
            "qb_name",
            "games_started",
            metric_col,
            "active",
            "age",
            "seasons_played",
            "games_started_per_season",
            rate_col,
            required_col,
            "games_required_at_current_pace",
            "seasons_required_at_career_rate",
            "projected_age_at_lead",
        ]
    ).sort(["projected_age_at_lead", metric_col], descending=[False, True], nulls_last=True)


def _passer_rating_expr() -> pl.Expr:
    attempts = pl.col("attempts")
    completions = pl.col("completions")
    passing_yards = pl.col("passing_yards")
    passing_tds = pl.col("passing_tds")
    passing_ints = pl.col("passing_interceptions")
    return (
        pl.when(attempts > 0)
        .then(
            (
                ((completions / attempts - 0.3) * 5).clip(0.0, 2.375)
                + ((passing_yards / attempts - 3) * 0.25).clip(0.0, 2.375)
                + ((passing_tds / attempts) * 20).clip(0.0, 2.375)
                + (2.375 - (passing_ints / attempts) * 25).clip(0.0, 2.375)
            )
            / 6
            * 100
        )
        .otherwise(None)
    )


def qb_pro_bowl_totals(schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason") -> pl.DataFrame:
    return _build_player_career_metric_leaderboard(
        schedule_df,
        game_scope,
        "pro_bowls",
        "pro_bowls_per_game",
        "pro_bowls_required_to_lead_list",
        ["pro_bowls", "career_pro_bowls", "pro_bowl", "pb"],
        keyword_groups=[["pro", "bowl"], ["probowl"], ["pb"]],
        awards_mode="pro_bowls",
        allow_zero_fallback=True,
        prefer_sum_if_season=True,
        require_positive_metric=True,
    )


def qb_ap_team_selection_totals(
    schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason"
) -> pl.DataFrame:
    return _build_player_career_metric_leaderboard(
        schedule_df,
        game_scope,
        "ap_team_selections",
        "ap_team_selections_per_game",
        "ap_team_selections_required_to_lead_list",
        [
            "all_pros",
            "all_pro",
            "all_pro_teams",
            "all_pros_first_team",
            "all_pro_first_team",
            "first_team_all_pro",
            "ap_first_team_all_pro",
            "ap1",
        ],
        keyword_groups=[["all", "pro", "first"], ["ap", "first", "team"], ["ap1"]],
        awards_mode="ap_first_team",
        allow_zero_fallback=True,
        prefer_sum_if_season=True,
        require_positive_metric=True,
    )


def qb_mvp_first_place_vote_totals(
    schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason"
) -> pl.DataFrame:
    return _build_player_career_metric_leaderboard(
        schedule_df,
        game_scope,
        "mvp_first_place_votes",
        "mvp_first_place_votes_per_game",
        "mvp_first_place_votes_required_to_lead_list",
        [
            "mvp_first_place_votes",
            "mvp_votes_first_place",
            "mvp_1st_place_votes",
            "mvp_first_place_vote_total",
            "mvp_votes",
            "mvp_vote_total",
            "mvp_vote_points_first_place",
        ],
        keyword_groups=[["mvp", "first", "vote"], ["mvp", "vote"], ["mvp", "votes"]],
        awards_mode="mvp_votes",
        derive_from_mvp_share=True,
        allow_zero_fallback=True,
        prefer_sum_if_season=True,
        require_positive_metric=False,
    )


def qb_100_plus_passer_rating_game_totals(
    schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason"
) -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_100_plus_passer_rating",
        "games_100_plus_passer_rating_per_game",
        "games_100_plus_passer_rating_required_to_lead_list",
        (_passer_rating_expr() >= 100).cast(pl.Float64).sum(),
    )


def qb_140_plus_passer_rating_game_totals(
    schedule_df: pl.DataFrame, game_scope: str = "Regular season + postseason"
) -> pl.DataFrame:
    return _build_passing_metric_leaderboard(
        schedule_df,
        game_scope,
        "games_140_plus_passer_rating",
        "games_140_plus_passer_rating_per_game",
        "games_140_plus_passer_rating_required_to_lead_list",
        (_passer_rating_expr() >= 140).cast(pl.Float64).sum(),
    )
