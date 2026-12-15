# VisaQueue

## The Plan

**Product: VisaQueue — Employment-Based Green Card Queue Explorer**

### 1. Who will use it?

VisaQueue is designed for employment-based green card applicants who want to better understand their position within the pending I-485 inventory and historical visa bulletin movements. The initial version will focus on applicants chargeable to mainland China under the EB-2 and EB-3 categories. As someone going through the employment-based immigration process myself, I want to build a product that addresses a real problem I personally experience.

I plan to invite a friend or colleague outside this course who is also navigating the employment-based immigration process to test the product.

### 2. What will users choose or type, and what will they see?

Users will enter their priority date, country of chargeability, and employment-based preference category, either through manual selection or natural-language input.

The product will display:

- The total known pending I-485 inventory for the selected category.
- The number of pending applications with priority-date months earlier than the user's.
- The number of pending applications within the user's own priority-date month.
- The percentage of known pending inventory associated with earlier priority-date months.
- An interactive Altair chart showing the distribution of pending applications by priority-date month, with the user's priority-date month highlighted.

The interface will be built using Marimo and deployed on Render so that users can access the product through a public web link without installing any software.

### 3. Which table holds real data, and where does it come from?

The `pending_inventory` table will contain real data from the employment-based I-485 pending inventory reports published by U.S. Citizenship and Immigration Services (USCIS).

I will use Python to extract, clean, and normalize the publicly available Excel files and load the data into DuckDB. The data will include reporting dates, countries of chargeability, employment-based preference categories, priority-date months, and pending application counts.

Primary data source:

[USCIS Immigration and Citizenship Data](https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data)

The product started with the three source files downloaded on December 6, 2026 (the November, October, and September 2026 snapshots). It now includes **32 verified historical snapshots**, spanning report dates from **February 22, 2024** through **November 9, 2026**, recorded one row per snapshot in [`db/sources.json`](./db/sources.json) with each workbook's exact source URL, published title, download date, and SHA-256 checksum. An automated GitHub Actions workflow ([`.github/workflows/data-refresh.yml`](./.github/workflows/data-refresh.yml)) now checks the USCIS listing page daily (and can also be run manually) for new or revised reports; every candidate snapshot must pass the same data-quality checks described below before it is added, and new data only reaches the live site through a Data Update pull request that I review and merge myself.

The application will display the original source links, reporting dates, calculation methodology, and relevant data limitations.

An important limitation is that the published pending I-485 inventory does not represent the entire employment-based green card waiting population. It excludes applicants who have not filed I-485 and does not establish an applicant's exact position in the processing queue. Because the inventory is reported by priority-date month, the product cannot determine the exact order of applicants within the same month.

### 4. Which tables provide the answer, and how are they connected?

The database will contain three main tables:

- `pending_inventory`: Stores pending I-485 application counts by priority-date month, immigration category, and reporting snapshot.
- `visa_categories`: Stores countries of chargeability and employment-based preference categories.
- `inventory_snapshots`: Stores reporting dates, source URLs, and report information.

The `pending_inventory` table will connect to `visa_categories` through `category_id` and to `inventory_snapshots` through `snapshot_id`.

SQL joins will allow the product to retrieve, filter, aggregate, and compare inventory data by country, immigration category, priority date, and reporting period. User-provided values will be passed into parameterized SQL queries.

### 5. What does the AI step do for the user?

The AI step will use OpenRouter to convert a user's natural-language description into structured query parameters.

For example, a user could type:

"My EB-2 priority date is July 22, 2024, and I was born in China."

The AI will extract the country of chargeability, preference category, and priority date. Python will validate these values before passing them into a parameterized SQL query.

This allows users to explore complex immigration data without needing to understand the database structure or write SQL themselves. The AI will interpret user input rather than generate immigration statistics. All numerical results will be calculated from the underlying database.

### 6. How will I verify the results?

I will independently verify at least one numerical result displayed by the product by calculating it in both SQL and Python.

For example, I will calculate the total number of pending mainland China EB-2 applications with priority-date months earlier than July 2024 using a SQL query with a JOIN. I will then independently calculate the same total directly from the normalized source data using Python or Polars.

I will compare the two results, investigate any discrepancies, and document the actual verification process and results in the README.

I will also check for duplicate records, missing values, and incorrect aggregation to ensure that the SQL joins do not inflate application counts.

### 7. Going Further (P1)

See the standalone [Going Further (P1)](#going-further-p1) section near the end of this README.

## How to use it

Live product: [https://visaqueue.onrender.com](https://visaqueue.onrender.com)

### Run locally

1. Install `uv` and Python 3.14, then open the repository root in a terminal.
2. Run `uv sync` to install the locked project dependencies.
3. Run `uv run python db/build.py` to rebuild `db/database.duckdb` from the Excel files in `db/data/`.
4. To enable AI locally, copy `.env.example` to `.env` and set `OPENROUTER_API_KEY` in `.env`. Never commit `.env` or share its value.
5. Run `uv run marimo run app.py` to launch the product, or `uv run marimo edit` to work in the Marimo editor.
6. Run `uv run python db/verify.py` to compare the independent Python calculation with the SQL result.
7. Run `uv run python db/reconcile.py` to check that earlier/same-month/later inventory always adds back up to the total and that no counts are negative.

The generated DuckDB file is ignored by Git and can be rebuilt with the command above.

### Render deployment

The repository's `render.yaml` defines the free Render web service. Its build command installs dependencies and rebuilds the database; its start command runs `app.py`. Configure `OPENROUTER_API_KEY` as a secret environment variable in Render. The free instance can spin down while idle, so the first request after inactivity may take longer.

## The person who tried it

The first external test was completed on December 6, 2026.

- Role: Employment-based green card applicant.
- Task: Enter the situation “EB-2 priority date is July 22, 2024 and I was born in China” and use the AI interpretation.
- User request: “EB-2 priority date is July 22, 2020 and I was born in China.”
- Feedback: The original live test showed “AI status: No AI interpretation requested. Nothing changes.”
- Issue: The first deployed version used an interaction pattern that did not update in the tester's browser.
- Change made: The AI control was changed to a Marimo form submit pattern and the latest version was manually deployed.
- Second verification: After changing the model route to `openrouter/auto`, the live AI form successfully returned `{'country': 'China', 'category': 'EB2', 'priority_date': '2024-07-22'}` for the test situation.
- Follow-up check after the tester's report: Submitting their July 22, 2020 example returned `{'country': 'China', 'category': 'EB2', 'priority_date': '2020-07-22'}` and the earlier-month count changed to 636 (15.8% of 4,038).
- **Correction (added during a later audit):** that 636 figure came from an earlier version of the code and database. Re-running the exact same July 22, 2020, mainland China EB-2 scenario with the current code and database (`uv run python db/build.py` then `uv run marimo run app.py`) gives **604** earlier-month applications (8.1% of 7,493 known pending), not 636. Two things changed: (1) the earlier code compared exact calendar days instead of truncating to the priority-date month, so it incorrectly counted the tester's own July 2020 applications (44) as "earlier"; and (2) the known-pending total itself grew from 4,038 to 7,493 once more USCIS snapshots were added for the historical-comparison feature. The date-truncation bug is fixed, so the app's earlier/same-month/later counts are now always computed from the same month-level comparison used in [`db/verify.py`](./db/verify.py). (The database held three snapshots when this correction was first written; it now holds 32, but that later growth does not change the 604 figure, because it depends only on the unchanged November 2026 snapshot, not on how many other reporting dates are also loaded.)

## How I know these numbers are right

For the November 2026 snapshot, China EB-2, and priority dates earlier than July 2024, the joined SQL result and a separate Python calculation both returned **7,493** pending applications. The JOIN retained **217 rows before** and **217 rows after**. The independent Python check examined 196 rows in the China worksheet; its diagnostic counted 219 rows or cell values outside the selected category, date, and numeric scope.

## Data quality and consistency checks

Two issues could otherwise cause the app to show a misleading number, so both are checked explicitly rather than silently papered over:

- **A missing month is not a reported zero.** USCIS sometimes does not publish any row for a given category, snapshot, and priority-date month (for example, a month outside the years that particular report lists). The "Your Priority-Date Month" card checks whether a row actually exists for the exact selected month; if not, it shows **N/A** with an explanation, instead of showing **0** and implying USCIS confirmed zero pending applicants that month.
- **The earlier / same-month / later split always adds back up to the total**, because the three groups are mutually exclusive and exhaustive partitions of the same rows. `uv run python db/reconcile.py` checks this directly against the built database — across every category/snapshot combination (64, now that 32 historical snapshots are loaded) and every real priority-date month present in the data within them (6,849 checked as of the current data) — along with checking that no `pending_count`, prior-years, or suppressed-cell value is ever negative. If this invariant were ever violated by a future data or schema change, the app surfaces a "data consistency issue" message instead of silently clamping the mismatched value to zero.

## SQL join and AI step

The interactive summary and historical comparisons use parameterized SQL JOINs in [app.py](./app.py). The JOIN connects `pending_inventory` to `visa_categories` and `inventory_snapshots`, and user-selected values are passed as query parameters.

The AI step in [app.py](./app.py) sends the user's natural-language text to OpenRouter and validates the returned country, preference category, and priority date before updating the manual filters. It does not calculate or generate immigration statistics; all displayed totals come from DuckDB. The AI interpretation card tells users not to enter passport numbers, A-numbers, or receipt numbers, and any country/category text the AI returns but the app rejects (an unsupported country or category) is HTML-escaped before being displayed, since it ultimately originates from user-controlled text.

## The verification question

The real question this product answers is: **"If my mainland China EB-2 priority date is July 22, 2024, how many pending applicants have an earlier priority-date month than me?"**

For the latest USCIS snapshot (November 2026), the app's answer is **7,493** — this happens to be the entire known pending inventory for that category and snapshot, meaning every pending mainland China EB-2 application currently reported has a priority-date month earlier than July 2024. This number is cross-checked two independent ways — a SQL JOIN and a separate Python calculation on the normalized source data — and matches (see "How I know these numbers are right" above). Anyone can reproduce it with `uv run python db/verify.py`.

Asking the same question with an earlier priority date, July 22, 2020, currently returns **604** (8.1% of 7,493 known pending). See the correction note under "The person who tried it" for why an earlier live test of this exact question returned a different, incorrect number (636), and why that difference does not mean the current number is unverified.

### A verification case for the AI step itself: the OpenRouter guardrail diagnosis

The AI step's own correctness also needed independent verification, not just trust in the first explanation it produced. While debugging why the "Interpret with AI" button returned a generic HTTP 404 in production:

1. The coding agent's first explanation was that the configured model (`openrouter/auto`) was deprecated.
2. That explanation was not accepted at face value. Instead, the code was changed to surface OpenRouter's actual JSON error message (not just the HTTP status code), and two different replacement models (`openai/gpt-4o-mini`, then `anthropic/claude-sonnet-5`) were tested live against production — both still returned HTTP 404.
3. The detailed error text revealed the real cause: an account-level "guardrail" policy on the shared class API key, blocking both the requested model and its provider, independent of which model name was tried.
4. This was cross-checked against an authoritative source — the professor's course documentation — which confirmed the shared class key accepts exactly one model, `deepseek/deepseek-v4.1-flash-1017`, and refuses any other.
5. After setting that exact model, a live production test confirmed the full chain worked end to end: AI parsing, automatic filter population, and KPI recalculation.

This is kept as a record of AI-generated explanation → independent verification → authoritative-source confirmation → correction → live re-testing, the same verification discipline applied to the product's numerical results above.

## Historical inventory comparison

The app compares China EB-2 and EB-3 known pending inventory totals across all **32 verified USCIS snapshots**, from February 22, 2024 through November 9, 2026. A second chart compares counts for the selected priority-date month across those same reports. Both charts plot the real USCIS report date on the x-axis (not a file name), and a caption on the charts notes that historical inventory totals may be affected by changes in reporting windows and data suppression, and that snapshot-to-snapshot changes are inventory differences, not approval counts, because new filings, withdrawals, denials, category transfers, and other changes can affect the totals.

## Going Further (P1)

Beyond the minimum product requirements, I completed a historical inventory comparison feature using multiple USCIS reporting snapshots, plus the data-engineering work needed to keep it current:

- **32 historical snapshots loaded and verified**, spanning February 22, 2024 through November 9, 2026, each individually passing the same reconciliation and negative-value checks described in "Data quality and consistency checks" before being added (see [`db/sources.json`](./db/sources.json) for the full provenance list).
- **Two Altair charts** comparing China EB-2 and EB-3 known pending inventory across all 32 snapshots: total known inventory, and inventory for the user's selected priority-date month.
- **An automated daily refresh workflow** ([`.github/workflows/data-refresh.yml`](./.github/workflows/data-refresh.yml)) that checks the USCIS listing page for new or revised reports, downloads and validates any it finds, and opens a Data Update pull request for me to review — it never merges automatically, and if USCIS is unreachable or a downloaded file fails validation, the live database and `db/sources.json` are left untouched. The workflow can also be triggered manually from the GitHub Actions tab. A manual `workflow_dispatch` run was executed on GitHub's own servers (not just locally) and completed successfully: [run #49505482227](https://github.com/jkun-w/visa-queue/actions/runs/49505482227). At that time there were no new or revised reports, so this run verified the clean no-op path — it exited without creating a commit or a pull request. The new-report path (actually detecting, downloading, validating, and opening a Data Update pull request for a real new report) has not yet occurred in production and remains to be verified the first time USCIS publishes a new report.
- **Expanded data-quality verification**, including source-to-database reconciliation across every loaded snapshot, duplicate-row detection, and preservation of each source row's Visa Status (`Available` / `Awaiting Availability`) and suppressed ("D") cell indicators so they can be investigated later without being silently treated as zero.

A **candidate expanded methodology** (`known_inventory_including_prior_years_v2`), which additionally folds in each workbook's own "Prior Years" aggregate inventory, is implemented and independently verified, but is not the default calculation shown on the dashboard; see the "Candidate methodology v2" section inside the app for details and its own verification scenario.

I did not pursue incorporating historical Visa Bulletin data published by the U.S. Department of State, or scenario-based visa bulletin projections, in this release; predicting future cutoff dates or individual green card approval dates remains out of scope.
