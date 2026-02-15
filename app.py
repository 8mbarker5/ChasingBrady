from __future__ import annotations

import streamlit as st

st.set_page_config(page_title="Chasing Brady", layout="wide")

navigation = st.navigation(
    [
        st.Page("pages/1_QB_Wins.py", title="QB Wins"),
        st.Page("pages/2_QB_Games_Started.py", title="QB Games Started"),
        st.Page("pages/3_QB_Passes_Completed.py", title="QB Passes Completed"),
        st.Page("pages/4_QB_Passes_Attempted.py", title="QB Passes Attempted"),
        st.Page("pages/5_QB_Touchdowns.py", title="QB Touchdowns"),
        st.Page("pages/6_QB_Touchdowns_MINUS_INTs.py", title="QB Touchdowns-INTs"),
        st.Page("pages/7_QB_4th_Quarter_Comebacks.py", title="QB 4th Quarter Comebacks"),
        st.Page("pages/8_QB_Game_Winning_Drives.py", title="QB Game Winning Drives"),
        st.Page("pages/9_QB_300_Yard_Games.py", title="QB 300 Yard Games"),
        st.Page("pages/10_QB_400_Yard_Games.py", title="QB 400 Yard Games"),
        st.Page("pages/11_QB_500_Yard_Games.py", title="QB 500 Yard Games"),
        st.Page("pages/12_QB_200_Yard_Games.py", title="QB 200 Yard Games"),
        st.Page("pages/13_QB_Wins_vs_Over_500.py", title="QB Wins vs >.500"),
        st.Page("pages/14_QB_Wins_vs_Bills.py", title="QB Wins vs Bills"),
        st.Page("pages/15_QB_1_TD_Games.py", title="QB 1 TD Games"),
        st.Page("pages/16_QB_2_TD_Games.py", title="QB 2 TD Games"),
        st.Page("pages/17_QB_3_TD_Games.py", title="QB 3 TD Games"),
        st.Page("pages/18_QB_4_TD_Games.py", title="QB 4 TD Games"),
        st.Page("pages/19_QB_Kneel_Downs.py", title="QB Kneel Downs"),
        st.Page("pages/20_QB_Wins_vs_Dolphins.py", title="QB Wins vs Dolphins"),
        st.Page("pages/21_QB_Wins_vs_Jets.py", title="QB Wins vs Jets"),
        st.Page("pages/22_QB_Wins_vs_Colts.py", title="QB Wins vs Colts"),
        st.Page("pages/23_QB_Wins_vs_Falcons.py", title="QB Wins vs Falcons"),
        st.Page("pages/24_QB_Pro_Bowls.py", title="QB Pro Bowls"),
        st.Page("pages/25_QB_AP_Team_Selections.py", title="QB AP Team Selections"),
        st.Page("pages/26_QB_MVP_First_Place_Votes.py", title="QB MVP First-Place Votes"),
        st.Page("pages/27_QB_100_Plus_Passer_Rating_Games.py", title="QB 100+ Passer Rating Games"),
        st.Page("pages/28_QB_140_Plus_Passer_Rating_Games.py", title="QB 140+ Passer Rating Games"),
    ]
)

navigation.run()
