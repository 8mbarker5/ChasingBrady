from __future__ import annotations

from datetime import date
from typing import Callable

import altair as alt
import pandas as pd
import polars as pl
import streamlit as st

from chasing_brady.data import load_schedules_range, qb_win_totals

GAME_SCOPE_OPTIONS = [
    "Regular season + postseason",
    "Regular Season Only",
    "PostSeason Only",
    "Super Bowl Only",
    "Conference Championship Only",
    "Divisional Round Only",
]

WINS_DISPLAY_RENAMES = {
    "rank": "Rank",
    "qb_name": "QB Name",
    "games_started": "Games Started",
    "wins": "Wins",
    "active": "Active",
    "age": "Current/Last Age",
    "seasons_played": "Seasons Played",
    "games_started_per_season": "Games Started Per Season",
    "win_pct": "Win Percentage",
    "wins_required_to_lead_list": "Wins Required To Lead List",
    "games_required_at_current_pace": "Games Required At Current Pace",
    "seasons_required_at_career_rate": "Seasons Required At Career Rate",
    "projected_age_at_lead": "Projected Age At Lead",
}


def render_qb_leaderboard(
    title: str,
    caption: str,
    table_sort_column: str,
    table_sort_desc: bool,
    totals_loader: Callable[..., object] = qb_win_totals,
    metric_value_column: str = "wins",
    metric_rate_column: str = "win_pct",
    metric_required_column: str = "wins_required_to_lead_list",
    metric_value_label: str = "Wins",
    metric_rate_label: str = "Win Percentage",
    metric_required_label: str = "Wins Required",
    display_renames: dict[str, str] = WINS_DISPLAY_RENAMES,
    top_metric_message: str = "wins",
) -> None:
    st.title(title)
    st.caption(caption)

    current_year = date.today().year
    default_start = 1999
    default_end = current_year

    start_season = st.sidebar.number_input(
        "Start season",
        min_value=1999,
        max_value=current_year,
        value=default_start,
        step=1,
    )
    end_season = st.sidebar.number_input(
        "End season",
        min_value=int(start_season),
        max_value=current_year,
        value=max(int(start_season), default_end),
        step=1,
    )
    game_scope = st.sidebar.selectbox("Game Scope", options=GAME_SCOPE_OPTIONS, index=0)
    show_all_chart_rows = st.sidebar.checkbox("Show all chart rows", value=False)

    with st.spinner("Loading schedules and calculating QB stats..."):
        try:
            schedules_df = load_schedules_range(int(start_season), int(end_season))
            qb_stats_df = totals_loader(schedules_df, game_scope=game_scope)
        except Exception as exc:
            st.error("Could not build the QB leaderboard.")
            st.exception(exc)
            st.stop()

    st.subheader(f"{int(start_season)} to {int(end_season)}")
    st.caption(game_scope)
    st.write(f"Unique QBs: {qb_stats_df.height:,}")
    st.write(
        f"Inactive QBs are removed unless they currently hold the most {top_metric_message} "
        "in the selected range."
    )

    if qb_stats_df.is_empty():
        st.warning("No QB data found for the selected range.")
        return

    leader_metric_value = float(qb_stats_df.select(pl.col(metric_value_column).max()).item())
    chart_source_df = qb_stats_df.with_columns(
        pl.when(pl.lit(leader_metric_value) > 0)
        .then((pl.col(metric_value_column) / pl.lit(leader_metric_value) * 100).round(1))
        .otherwise(pl.lit(0.0))
        .alias("percent_to_lead")
    )
    if not show_all_chart_rows:
        chart_source_df = chart_source_df.filter(pl.col("seasons_required_at_career_rate") < 100)

    if chart_source_df.is_empty():
        st.warning("No rows under 100 seasons required. Enable 'Show all chart rows' to view all.")
        return

    seasons_chart_df = (
        chart_source_df.sort(
            ["seasons_required_at_career_rate", "qb_name"],
            descending=[False, False],
            nulls_last=True,
        )
        .select(["qb_name", metric_required_column, "seasons_required_at_career_rate", "percent_to_lead"])
        .to_pandas()
    )
    projected_age_chart_df = (
        chart_source_df.sort(["projected_age_at_lead", "qb_name"], descending=[False, False], nulls_last=True)
        .select(["qb_name", metric_required_column, "projected_age_at_lead", "percent_to_lead"])
        .to_pandas()
    )

    seasons_chart_df["is_leader"] = seasons_chart_df[metric_required_column] == 0
    projected_age_chart_df["is_leader"] = projected_age_chart_df[metric_required_column] == 0

    seasons_order = seasons_chart_df["qb_name"].tolist()
    projected_age_order = projected_age_chart_df["qb_name"].tolist()
    chart_height = max(350, min(2200, len(seasons_chart_df) * 34))

    seasons_chart_long = seasons_chart_df.copy()
    seasons_axis_max = max(float(seasons_chart_long["seasons_required_at_career_rate"].max()), 1.0)
    seasons_chart_long["metric_primary"] = seasons_chart_long["seasons_required_at_career_rate"]
    seasons_primary = seasons_chart_long[
        ["qb_name", metric_required_column, "is_leader", "metric_primary", "percent_to_lead"]
    ].rename(
        columns={"metric_primary": "bar_value"}
    )
    seasons_primary["bar_type"] = "Seasons Required"
    seasons_secondary = seasons_chart_long[
        ["qb_name", metric_required_column, "is_leader", "percent_to_lead"]
    ].copy()
    seasons_secondary["bar_value"] = (seasons_secondary["percent_to_lead"] / 100.0) * seasons_axis_max
    seasons_secondary["bar_type"] = "% To Lead"
    seasons_long = pd.concat([seasons_primary, seasons_secondary], ignore_index=True)
    seasons_long["bar_color"] = seasons_long.apply(
        lambda row: (
            "#b30000"
            if row["is_leader"] and row["bar_type"] == "Seasons Required"
            else "#f4a3a3"
            if row["is_leader"] and row["bar_type"] == "% To Lead"
            else "#7aaad6"
            if row["bar_type"] == "Seasons Required"
            else "#d9d9d9"
        ),
        axis=1,
    )

    seasons_base = alt.Chart(seasons_long).encode(
        y=alt.Y(
            "qb_name:N",
            sort=seasons_order,
            title=None,
            axis=alt.Axis(labelLimit=1000, labelOverlap=False, labelFontSize=11, labelPadding=4),
        ),
        yOffset=alt.YOffset("bar_type:N", sort=["Seasons Required", "% To Lead"]),
    )
    seasons_bars = seasons_base.mark_bar().encode(
        x=alt.X("bar_value:Q", title="Seasons Required / % To Lead"),
        color=alt.Color("bar_color:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("qb_name:N", title="QB"),
            alt.Tooltip("bar_type:N", title="Metric"),
            alt.Tooltip("bar_value:Q", title="Value", format=".2f"),
            alt.Tooltip("percent_to_lead:Q", title="% To Lead", format=".1f"),
            alt.Tooltip(f"{metric_required_column}:Q", title=metric_required_label, format=".0f"),
        ],
    )
    seasons_labels = alt.Chart(seasons_chart_df).mark_text(align="left", dx=4, color="#222", fontSize=11).encode(
        y=alt.Y("qb_name:N", sort=seasons_order, title=None),
        x=alt.X("seasons_required_at_career_rate:Q"),
        text=alt.Text("seasons_required_at_career_rate:Q", format=".2f"),
    )
    seasons_chart = (
        (seasons_bars + seasons_labels)
        .properties(title="Seasons Required To Lead Stat", height=chart_height)
        .configure_view(strokeOpacity=0)
        .configure_axis(grid=False)
    )

    projected_age_chart_long = projected_age_chart_df.copy()
    projected_age_axis_max = max(float(projected_age_chart_long["projected_age_at_lead"].max()), 1.0)
    projected_age_chart_long["metric_primary"] = projected_age_chart_long["projected_age_at_lead"]
    age_primary = projected_age_chart_long[
        ["qb_name", metric_required_column, "is_leader", "metric_primary", "percent_to_lead"]
    ].rename(
        columns={"metric_primary": "bar_value"}
    )
    age_primary["bar_type"] = "Projected Age"
    age_secondary = projected_age_chart_long[
        ["qb_name", metric_required_column, "is_leader", "percent_to_lead"]
    ].copy()
    age_secondary["bar_value"] = (age_secondary["percent_to_lead"] / 100.0) * projected_age_axis_max
    age_secondary["bar_type"] = "% To Lead"
    projected_age_long = pd.concat([age_primary, age_secondary], ignore_index=True)
    projected_age_long["bar_color"] = projected_age_long.apply(
        lambda row: (
            "#b30000"
            if row["is_leader"] and row["bar_type"] == "Projected Age"
            else "#f4a3a3"
            if row["is_leader"] and row["bar_type"] == "% To Lead"
            else "#7aaad6"
            if row["bar_type"] == "Projected Age"
            else "#d9d9d9"
        ),
        axis=1,
    )

    projected_age_base = alt.Chart(projected_age_long).encode(
        y=alt.Y(
            "qb_name:N",
            sort=projected_age_order,
            title=None,
            axis=alt.Axis(labelLimit=1000, labelOverlap=False, labelFontSize=11, labelPadding=4),
        ),
        yOffset=alt.YOffset("bar_type:N", sort=["Projected Age", "% To Lead"]),
    )
    projected_age_bars = projected_age_base.mark_bar().encode(
        x=alt.X("bar_value:Q", title="Projected Age / % To Lead"),
        color=alt.Color("bar_color:N", scale=None, legend=None),
        tooltip=[
            alt.Tooltip("qb_name:N", title="QB"),
            alt.Tooltip("bar_type:N", title="Metric"),
            alt.Tooltip("bar_value:Q", title="Value", format=".1f"),
            alt.Tooltip("percent_to_lead:Q", title="% To Lead", format=".1f"),
            alt.Tooltip(f"{metric_required_column}:Q", title=metric_required_label, format=".0f"),
        ],
    )
    projected_age_labels = alt.Chart(projected_age_chart_df).mark_text(
        align="left", dx=4, color="#222", fontSize=11
    ).encode(
        y=alt.Y("qb_name:N", sort=projected_age_order, title=None),
        x=alt.X("projected_age_at_lead:Q"),
        text=alt.Text("projected_age_at_lead:Q", format=".1f"),
    )
    projected_age_chart = (
        (projected_age_bars + projected_age_labels)
        .properties(title="Projected Age at Which QB Will Lead League", height=chart_height)
        .configure_view(strokeOpacity=0)
        .configure_axis(grid=False)
    )

    col1, col2 = st.columns(2)
    with col1:
        st.altair_chart(seasons_chart, use_container_width=True)
    with col2:
        st.altair_chart(projected_age_chart, use_container_width=True)

    table_df = qb_stats_df.sort(
        [table_sort_column, "qb_name"],
        descending=[table_sort_desc, False],
        nulls_last=True,
    )
    if metric_value_column != "wins":
        # Ensure metric columns appear in the table even when names differ from wins-based defaults.
        display_renames = {
            **display_renames,
            metric_value_column: metric_value_label,
            metric_rate_column: metric_rate_label,
            metric_required_column: f"{metric_required_label} To Lead List",
        }
    display_df = table_df.rename(display_renames)
    st.dataframe(display_df.to_pandas(), use_container_width=True, hide_index=True)
