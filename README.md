# Chasing Brady

Simple starter project that pulls NFL data with `nflreadpy` and displays it in a Streamlit web app.

## 1. Activate virtual environment

PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

## 2. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

## 3. Run the web app

```powershell
streamlit run app.py
```

## Deploy To Streamlit Community Cloud

1. Push this project to a GitHub repo.
2. Go to <https://share.streamlit.io> and sign in with GitHub.
3. Click `New app`.
4. Select your repo, branch, and set `Main file path` to `app.py`.
5. Click `Deploy`.

This repo is already configured for deployment:
- `requirements.txt` installs the app package (`-e .`)
- `runtime.txt` pins Python to `3.11`
- `.streamlit/config.toml` includes Streamlit server defaults

## What the app does

- Loads season schedule data from `nflreadpy`
- Filters by week in the sidebar
- Displays the results in a table
- Includes a `QB Wins Leaderboard` page with rank, starts, wins, active status, age, pace projections, inactive filtering rules, and game-scope dropdown filters

## Network note

`nflreadpy` downloads data from nflverse files hosted on GitHub releases.  
If your environment uses a broken proxy, clear it before running:

```powershell
$env:HTTP_PROXY=''
$env:HTTPS_PROXY=''
$env:ALL_PROXY=''
```
