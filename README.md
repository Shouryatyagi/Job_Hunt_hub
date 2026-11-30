# Job Hunt Hub – Your Personal Job Search Aggregator

Job Hunt Hub is a Python-based job discovery and application tracking platform designed to simplify the job search process.

Instead of manually visiting dozens of company career pages every day, Job Hunt Hub brings job openings from multiple companies into one centralized dashboard.

### Key Features

- **Multi-Company Job Search:** Collect job listings from 80+ company career pages.
- **Automated Job Extraction:** Fetch publicly accessible job listings using different ATS integrations and browser-based extraction.
- **Smart Job Filtering:** Search jobs by company, job title, skills and location.
- **Role Matching:** Prioritize opportunities based on keywords such as Java, Spring Boot, Backend Developer, SDE, Software Engineer and Full Stack Developer.
- **Duplicate Detection:** Avoid storing the same job multiple times.
- **Application Tracker:** Track applications using statuses such as New, Saved, Applied, OA, Interview, Rejected and Closed.
- **Source Health Monitoring:** Check which company career pages are successfully accessible.
- **CSV Export:** Export collected job openings for further analysis.
- **Daily Refresh:** Run scheduled scans to discover newly available opportunities.

### Technology Stack

- Python
- Streamlit
- Pandas
- SQLite
- Playwright
- BeautifulSoup
- REST APIs

### Objective

The objective is to reduce manual job searching, save time and make it easier to discover relevant opportunities across multiple companies from a single dashboard.
# How to Install and Run Job Hunt Hub

Follow these steps to install Job Hunt Hub on your Windows computer.

### Step 1: Download the project

Download the Job Hunt Hub ZIP package and extract it into a folder.

### Step 2: Install Python

1. Visit https://www.python.org/downloads/
2. Download Python 3.10 or newer.
3. Run the installer.
4. Make sure to select **Add Python to PATH**.
5. Complete the installation.

Verify the installation by opening Command Prompt and running:

```bash
python --version
```

### Step 3: Open the project folder

1. Navigate to the extracted Job Hunt Hub folder.
2. Click the address bar in File Explorer.
3. Type `cmd` and press Enter.

This opens Command Prompt directly inside the project directory.

### Step 4: Create a virtual environment

Run:

```bash
python -m venv .venv
```

Activate it:

```bash
.venv\Scripts\activate
```

### Step 5: Install dependencies

Run:

```bash
pip install -r requirements.txt
```

Install the Playwright browser:

```bash
python -m playwright install chromium
```

### Step 6: Launch Job Hunt Hub

Run:

```bash
streamlit run app.py
```

### Step 7: Open the dashboard

Your browser should automatically open the application.

If it doesn't, manually visit:

http://localhost:8501

### Step 8: Start searching

1. Click **Scan all enabled companies**.
2. Wait for the company career pages to be checked.
3. Explore the collected job openings.
4. Filter jobs by company, role, location or match score.
5. Update your application status.
6. Export the results as CSV when required.

### Daily Refresh (Optional)

To automate daily job collection, configure Windows Task Scheduler to run:

```bash
python daily_refresh.py
```

Use the project's directory as the working directory and the virtual environment's Python executable as the program.

### Important Notes

- An active internet connection is required.
- Some career websites may restrict automated access.
- Not every company portal is guaranteed to return job listings.
- Always verify the job description and eligibility on the official application page.
- Do not delete the SQLite database if you want to retain your job history and application tracking information.

Quick commands
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m playwright install chromium
streamlit run app.py
