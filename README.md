# Job Hunt Hub — Personal Job Aggregator

This is a more complete local dashboard, populated with 80 company sources from your uploaded list.

## Main features
- Central dashboard for company career pages.
- ATS-aware collection for Greenhouse, Lever, Ashby, SmartRecruiters and Workable public job feeds.
- Browser-rendered extraction (Playwright) for dynamic pages and generic custom portals.
- JSON-LD JobPosting extraction where sites publish structured job data.
- Best-effort fallback extraction for Workday, Eightfold, Oracle Recruiting, Darwinbox, TurboHire and custom portals.
- SQLite database: preserves jobs between scans and deduplicates by canonical job URL.
- Configurable role keywords and India preference with a transparent match score.
- Filters by company, keyword, location and score.
- Application tracker with statuses and notes.
- Source health / run history.
- CSV exports and a daily refresh script.

## Install on Windows
1. Install Python 3.10+.
2. Extract this ZIP to a normal folder (e.g. `C:\JobHuntHub`).
3. Open Command Prompt in that folder and run:

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
streamlit run app.py
```

4. Dashboard opens at `http://localhost:8501`.
5. Click **Scan all enabled companies**.

## Daily automatic refresh (Windows Task Scheduler)
Create a Basic Task:
- Trigger: Daily, e.g. 8:00 AM.
- Program: `C:\JobHuntHub\.venv\Scripts\python.exe`
- Arguments: `daily_refresh.py`
- Start in: `C:\JobHuntHub`

The database updates without needing the dashboard open.

## Configure job matching
In the sidebar, edit comma-separated role/skill keywords. Defaults are Java, Spring Boot, Backend, Software Engineer, SDE, Full Stack and Developer. The score is a heuristic prioritization signal, not a guarantee that the role fits your experience. It looks for early-career phrases and India location signals; read the actual description before applying.

## Company sources
Edit `data/companies.csv` in Excel or a text editor:
- `company`: display name
- `url`: career page URL
- `enabled`: true/false
- `notes`: your notes

Blank URLs from the original list are retained as blank and can be filled later.

## Important coverage limitation
No general-purpose scraper can reliably extract every opening from every career portal. ATS platforms may use private APIs, client-side rendering, geo-specific content, bot protection, pagination or login gates. The app tries known public feeds first and then browser-rendered/structured-data extraction. It reports per-company success/failure so unsupported sources can be given dedicated adapters. It will not bypass CAPTCHA, login, access controls, robots restrictions or site terms. Some sites may return zero even when openings exist; verify directly on the company career page.

## Data files
- `data/companies.csv`: source list
- `data/job_hunt_hub.sqlite3`: jobs, status, notes and scan history (created on first run)
- `data/settings.json`: your preferences
