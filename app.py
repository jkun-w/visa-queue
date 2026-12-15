import marimo

__generated_with = "0.25.1"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo
    import altair as alt
    import duckdb
    import pandas as pd
    import requests
    import os
    import json
    import re
    import html
    from datetime import date
    from dotenv import load_dotenv

    load_dotenv()

    ROOT = os.path.dirname(os.path.abspath(__file__))
    DATABASE = os.path.join(ROOT, "db", "database.duckdb")
    GITHUB_URL = "https://github.com/jkun-w/visa-queue"
    USCIS_URL = "https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data"

    mo.Html(
        """
        <style>
        :root {
            --navy: #0F172A;
            --blue: #2563EB;
            --teal: #0D9488;
            --amber: #D97706;
            --page: #F8FAFC;
            --card: #FFFFFF;
            --border: #E2E8F0;
            --text: #0F172A;
            --muted: #64748B;
        }
        body {
            background: var(--page);
            color: var(--text);
            font-family: Inter, ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
        }
        .vq-shell { max-width: 1440px; margin: 0 auto; }
        .vq-header { background: var(--navy); color: white; border-radius: 16px; padding: 22px 28px; }
        .vq-header a { color: white; }
        .vq-brand { font-size: 26px; font-weight: 750; letter-spacing: -0.02em; }
        .vq-subtitle { color: #CBD5E1; margin-top: 3px; }
        .vq-intro { padding: 22px 2px 8px 2px; }
        .vq-intro h1 { margin: 0 0 8px 0; font-size: 34px; letter-spacing: -0.03em; }
        .vq-card { background: var(--card); border: 1px solid var(--border); border-radius: 16px; padding: 20px; box-sizing: border-box; }
        .vq-section-title { font-size: 20px; font-weight: 700; margin: 0 0 14px 0; }
        .vq-kpi { min-height: 150px; }
        .vq-kpi-label { color: var(--muted); font-size: 14px; font-weight: 700; }
        .vq-kpi-value { color: var(--navy); font-size: 38px; line-height: 1.05; font-weight: 780; margin: 10px 0 8px 0; }
        .vq-kpi-primary .vq-kpi-value { color: var(--blue); }
        .vq-kpi-description { color: var(--muted); line-height: 1.45; }
        .vq-meta { color: var(--muted); font-size: 14px; }
        .vq-caption { color: var(--muted); font-size: 13px; margin-top: 8px; }
        .vq-status { background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 12px; padding: 12px 14px; }
        .vq-status-error { background: #FFF7ED; border-color: #FED7AA; }
        .vq-ai-header { background: var(--blue); color: white; border-radius: 16px 16px 0 0; padding: 16px 20px; font-size: 20px; font-weight: 750; }
        .vq-limitations { background: #F1F5F9; border-left: 4px solid var(--blue); border-radius: 10px; padding: 14px 16px; }
        .vq-footer { color: var(--muted); border-top: 1px solid var(--border); padding: 20px 2px 8px 2px; margin-top: 8px; }
        .vq-segment { height: 18px; width: 100%; display: flex; overflow: hidden; border-radius: 999px; background: #E2E8F0; }
        .vq-segment span { height: 100%; display: block; }
        /* Long raw USCIS source-file URLs must break instead of forcing the
           card (and the whole page) to scroll horizontally on narrow screens. */
        .vq-card a, .vq-limitations a { overflow-wrap: anywhere; word-break: break-word; }
        @media (max-width: 700px) {
            .vq-header { padding: 18px; }
            .vq-intro h1 { font-size: 28px; }
            .vq-kpi { min-height: 125px; }
            .vq-kpi-value { font-size: 32px; }
        }
        </style>
        """
    )
    return (
        DATABASE,
        GITHUB_URL,
        USCIS_URL,
        alt,
        date,
        duckdb,
        html,
        json,
        mo,
        os,
        pd,
        re,
        requests,
    )


@app.cell
def _(mo):
    mo.md("""
 
    """)
    return


@app.cell
def _(DATABASE, GITHUB_URL, duckdb, mo):
    snapshot_con = duckdb.connect(DATABASE, read_only=True)
    snapshot_rows = snapshot_con.execute(
        """
        SELECT snapshot_id, report_name, report_date, source_url
        FROM inventory_snapshots
        ORDER BY report_date DESC
        """
    ).fetchall()
    snapshot_count = len(snapshot_rows)
    latest_snapshot = snapshot_rows[0] if snapshot_rows else None
    earliest_snapshot = snapshot_rows[-1] if snapshot_rows else None
    snapshot_con.close()

    latest_report_date = latest_snapshot[2].isoformat() if latest_snapshot else "Unavailable"
    earliest_report_date = earliest_snapshot[2].isoformat() if earliest_snapshot else "Unavailable"
    brand_header = mo.Html(
        f"""
        <div class="vq-header">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:16px;">
                <div>
                    <div class="vq-brand">VisaQueue</div>
                    <div class="vq-subtitle">Employment-based immigration analytics</div>
                </div>
                <div style="text-align:right;">
                    <a href="{GITHUB_URL}" target="_blank" rel="noopener">GitHub repository</a>
                </div>
            </div>
        </div>
        """
    )
    brand_header
    return earliest_report_date, latest_report_date, snapshot_count, snapshot_rows


@app.cell
def _(latest_report_date, mo, snapshot_count):
    intro = mo.Html(
        f"""
        <div class="vq-intro">
            <h1>Understand your priority date.</h1>
            <div>
                Explore official USCIS pending I-485 inventory for mainland China EB-2 and EB-3.
            </div>
            <div class="vq-meta" style="margin-top:8px;">
                Latest available report: {latest_report_date} &nbsp;|&nbsp; {snapshot_count} available snapshots
            </div>
        </div>
        """
    )
    intro
    return


@app.cell
def _(mo):
    natural_language = mo.ui.text_area(
        label="Describe your situation",
        placeholder="My EB-2 priority date is July 22, 2024, and I was born in China.",
        rows=3,
    )
    ai_form = mo.ui.form(
        natural_language,
        submit_button_label="Interpret with AI",
    )
    return (ai_form,)


@app.cell
def _(ai_form, date, html, json, os, re, requests):
    ai_result = None
    ai_status = "No input submitted."
    ai_status_kind = "neutral"
    text = ai_form.value

    if text:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            ai_status = "Temporary API configuration issue: OPENROUTER_API_KEY is not configured."
            ai_status_kind = "error"
        else:
            prompt = (
                "Extract a green card priority-date situation from the text. "
                "Return valid JSON only with keys country, category, priority_date, priority_month. "
                "Report the country and category exactly as stated by the user; never assume or "
                "default a value that was not stated. If the user is from mainland China (including "
                "phrasing like 'China', 'PRC', or 'mainland China'), use exactly 'China' for country; "
                "otherwise return the country name as stated. If the category is the employment-based "
                "second or third preference (e.g. 'EB-2', 'eb2', 'second preference'), use 'EB2'; for "
                "the third preference use 'EB3'; otherwise return the category as stated. If the text "
                "states a full date, put it in priority_date as YYYY-MM-DD and leave priority_month "
                "null. If the text states only a month and year (no day), put it in priority_month as "
                "YYYY-MM and leave priority_date null. If a field is not stated anywhere in the text, "
                "set it to null. Do not invent or guess any value that is not stated."
            )
            try:
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        # Configurable via OPENROUTER_MODEL so the model can be swapped
                        # without a code change; defaults to the only model allowed by
                        # the course's shared OpenRouter class key.
                        "model": os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash-1017"),
                        "messages": [
                            {"role": "system", "content": prompt},
                            {"role": "user", "content": text},
                        ],
                        "temperature": 0,
                    },
                    timeout=20,
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)

                if not isinstance(parsed, dict):
                    ai_status = "Missing information: the AI response was not a structured result."
                    ai_status_kind = "error"
                else:
                    ai_country = parsed.get("country")
                    ai_category = parsed.get("category")
                    priority_text = parsed.get("priority_date")
                    priority_month_text = parsed.get("priority_month")

                    # Only a month and year were stated: fall back to day 1 for the
                    # calculation (the app only ever compares by calendar month anyway),
                    # but remember that the exact day is not actually known.
                    day_known = True
                    if not priority_text and priority_month_text and re.fullmatch(r"\d{4}-\d{2}", priority_month_text):
                        priority_text = f"{priority_month_text}-01"
                        day_known = False

                    if not ai_country or not ai_category or not priority_text:
                        ai_status = "Missing information: country, category, or priority date could not be identified."
                        ai_status_kind = "error"
                    elif ai_country != "China":
                        # ai_country/ai_category come from the AI model's JSON, which is
                        # ultimately derived from untrusted user text, so they are HTML-escaped
                        # before being echoed back (this status string is rendered as raw HTML).
                        ai_status = f"Unsupported country: {html.escape(str(ai_country))}. This product currently supports mainland China."
                        ai_status_kind = "error"
                    elif ai_category not in ("EB2", "EB3"):
                        ai_status = f"Unsupported category: {html.escape(str(ai_category))}. This product supports EB-2 and EB-3."
                        ai_status_kind = "error"
                    else:
                        try:
                            parsed_date = date.fromisoformat(priority_text)
                            ai_result = {
                                "country": "China",
                                "category": ai_category,
                                "priority_date": parsed_date.isoformat(),
                                "day_known": day_known,
                            }
                            ai_status = "Successful interpretation."
                            ai_status_kind = "success"
                        except (TypeError, ValueError):
                            ai_status = "Invalid priority date: the interpreted date was not a valid YYYY-MM-DD date."
                            ai_status_kind = "error"
            except requests.exceptions.HTTPError as error:
                status_code = error.response.status_code if error.response is not None else "unknown"
                # Include OpenRouter's own error message (escaped, truncated) so a 4xx/5xx
                # can be diagnosed from the UI without needing server log access.
                detail = ""
                if error.response is not None:
                    try:
                        detail = str(error.response.json().get("error", {}).get("message", ""))
                    except Exception:
                        detail = error.response.text
                    detail = html.escape(detail[:600])
                ai_status = f"Temporary API failure: OpenRouter returned HTTP {status_code}.{' Detail: ' + detail if detail else ''}"
                ai_status_kind = "error"
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                ai_status = "Temporary API failure: OpenRouter could not be reached."
                ai_status_kind = "error"
            except Exception:
                ai_status = "Temporary API failure: the AI response could not be read or validated."
                ai_status_kind = "error"
    return ai_result, ai_status, ai_status_kind


@app.cell
def _(ai_result, ai_status, ai_status_kind, date, mo):
    if ai_result:
        shown_date = date.fromisoformat(ai_result["priority_date"])
        if ai_result.get("day_known", True):
            date_display = shown_date.strftime("%B %d, %Y")
        else:
            # Only a month and year were stated, so day 1 is a calculation
            # placeholder, not a reported fact. Say so instead of implying precision.
            date_display = shown_date.strftime("%B %Y") + " (day not stated; month-level precision only)"
        ai_details = (
            f"<strong>Country:</strong> Mainland China &nbsp; "
            f"<strong>Category:</strong> EB-{ai_result['category'][2]} &nbsp; "
            f"<strong>Priority date:</strong> {date_display}"
        )
    else:
        ai_details = ""

    status_class = "vq-status-error" if ai_status_kind == "error" else "vq-status"
    ai_card = mo.Html(
        f"""
        <div class="vq-card">
            <div class="vq-section-title">AI interpretation</div>
            <div class="vq-caption">
                Your text above is sent to an external AI service (OpenRouter) to extract your
                country, category, and priority date. Please do not enter passport numbers,
                A-numbers, receipt numbers, or other identifiers you do not need to share.
            </div>
            {ai_details}
        </div>
        """
    )
    ai_status_card = mo.Html(
        f"""
        <div class="{status_class}" style="margin-top:12px;">
            <strong>Interpretation status:</strong> {ai_status}
        </div>
        """
    )
    ai_form_card = mo.vstack([ai_card, ai_status_card])
    return (ai_form_card,)


@app.cell
def _(ai_form, ai_form_card, mo):
    # Computed here (not displayed directly) so a later cell can place this
    # card side by side with Manual filters on desktop and stacked on mobile.
    ai_section = mo.Html(
        f"""
        <div class="vq-card vq-ai-card" style="padding:0; overflow:hidden;">
            <div class="vq-ai-header">Describe your situation</div>
            <div style="padding:20px;">
                {ai_form}
                {ai_form_card}
            </div>
        </div>
        """
    )
    return (ai_section,)


@app.cell
def _(mo):
    # Holds the "last known good" manual-filter defaults, separate from ai_result
    # itself. The widgets below only react to this state, which is only updated
    # on a successful AI interpretation (see the next cell) -- so a failed AI
    # submission can no longer silently reset filters the person already chose.
    get_ai_defaults, set_ai_defaults = mo.state(
        {"category": "EB2", "priority_date": "2024-07-22"}
    )
    return get_ai_defaults, set_ai_defaults


@app.cell
def _(ai_result, set_ai_defaults):
    if ai_result:
        set_ai_defaults(
            {"category": ai_result["category"], "priority_date": ai_result["priority_date"]}
        )
    return


@app.cell
def _(date, get_ai_defaults, mo, snapshot_rows):
    ai_defaults = get_ai_defaults()
    default_category = ai_defaults["category"]
    ai_priority_text = ai_defaults["priority_date"]
    ai_priority_date = date.fromisoformat(ai_priority_text)

    country = mo.ui.text(label="Country of chargeability", value="Mainland China", disabled=True)
    category = mo.ui.dropdown(
        options={"EB-2": "EB2", "EB-3": "EB3"},
        value="EB-2" if default_category == "EB2" else "EB-3",
        label="Preference category",
    )
    priority_date = mo.ui.date(label="Priority date", value=ai_priority_date)

    # The dropdown must show the actual reported date (e.g. "November 9, 2026"),
    # not the source Excel filename, so a person can recognize a report without
    # knowing USCIS's internal file-naming conventions.
    snapshot_options = {}
    for snapshot_id, snapshot_report_name, snapshot_report_date, snapshot_source_url in snapshot_rows:
        snapshot_options[snapshot_report_date.strftime("%B %d, %Y")] = snapshot_id

    latest_label = snapshot_rows[0][2].strftime("%B %d, %Y") if snapshot_rows else None
    snapshot = mo.ui.dropdown(
        options=snapshot_options,
        value=latest_label,
        label="Inventory snapshot",
    )
    return category, country, priority_date, snapshot


@app.cell
def _(category, country, mo, priority_date, snapshot):
    filters_row = mo.hstack([country, category, priority_date, snapshot], widths="equal", wrap=True)
    # Computed here (not displayed directly) so a later cell can place this
    # card side by side with the AI card on desktop and stacked on mobile.
    filters_section = mo.Html(
        f"""
        <div class="vq-card">
            <div class="vq-section-title">Manual filters</div>
            {filters_row}
        </div>
        """
    )
    return (filters_section,)


@app.cell
def _(ai_section, filters_section, mo):
    # Side by side on desktop, stacked on mobile -- same equal-width, wrapping
    # hstack pattern already used (and already verified on mobile) for the
    # four KPI cards and the four manual-filter fields above.
    mo.hstack([ai_section, filters_section], widths="equal", wrap=True, gap=1, align="start")
    return


@app.cell
def _(DATABASE, category, date, duckdb, priority_date, snapshot):
    query_con = duckdb.connect(DATABASE, read_only=True)

    selected_category = category.value
    selected_snapshot = snapshot.value
    selected_priority = priority_date.value
    if hasattr(selected_priority, "isoformat"):
        selected_priority = selected_priority.isoformat()

    selected_priority_date = date.fromisoformat(selected_priority)
    selected_priority_month = date(
        selected_priority_date.year,
        selected_priority_date.month,
        1,
    )

    rows_before_join = query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        WHERE pi.snapshot_id = ?
          AND pi.category_id = (
              SELECT category_id
              FROM visa_categories
              WHERE country = 'China' AND category_code = ?
          )
        """,
        [selected_snapshot, selected_category],
    ).fetchone()[0]

    joined_rows = query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ?
          AND vc.category_code = ?
          AND ins.snapshot_id = ?
        """,
        ["China", selected_category, selected_snapshot],
    ).fetchone()[0]

    # A missing row for the exact selected month is not the same thing as a reported
    # zero: USCIS may simply not have published that month (before its earliest listed
    # year, after its latest listed year, or a "D"-suppressed cell). This flag lets the
    # KPI card show "N/A" instead of silently displaying 0 for a month nobody reported on.
    same_month_reported = query_con.execute(
        """
        SELECT EXISTS(
            SELECT 1
            FROM pending_inventory pi
            JOIN visa_categories vc ON pi.category_id = vc.category_id
            JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
            WHERE vc.country = ?
              AND vc.category_code = ?
              AND ins.snapshot_id = ?
              AND pi.priority_date = date_trunc('month', date(?))
        )
        """,
        ["China", selected_category, selected_snapshot, selected_priority],
    ).fetchone()[0]

    summary = query_con.execute(
        """
        SELECT
            SUM(pi.pending_count) AS total_inventory,
            SUM(CASE WHEN pi.priority_date < date_trunc('month', date(?))
                     THEN pi.pending_count ELSE 0 END) AS earlier_inventory,
            SUM(CASE WHEN pi.priority_date = date_trunc('month', date(?))
                     THEN pi.pending_count ELSE 0 END) AS same_month_inventory
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ?
          AND vc.category_code = ?
          AND ins.snapshot_id = ?
        """,
        [selected_priority, selected_priority, "China", selected_category, selected_snapshot],
    ).fetchone()

    chart_data = query_con.execute(
        """
        SELECT pi.priority_date, SUM(pi.pending_count) AS pending_count
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ?
          AND vc.category_code = ?
          AND ins.snapshot_id = ?
        GROUP BY pi.priority_date
        ORDER BY pi.priority_date
        """,
        ["China", selected_category, selected_snapshot],
    ).fetchdf()

    history_rows_before = query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        WHERE pi.category_id IN (
            SELECT category_id
            FROM visa_categories
            WHERE country = 'China' AND category_code IN ('EB2', 'EB3')
        )
        """,
    ).fetchone()[0]

    history_rows_after_category = query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        WHERE vc.country = 'China' AND vc.category_code IN ('EB2', 'EB3')
        """,
    ).fetchone()[0]

    history_rows_after_snapshot = query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = 'China' AND vc.category_code IN ('EB2', 'EB3')
        """,
    ).fetchone()[0]

    history_total_data = query_con.execute(
        """
        SELECT ins.report_date, vc.category_code, SUM(pi.pending_count) AS total_pending
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = 'China' AND vc.category_code IN ('EB2', 'EB3')
        GROUP BY ins.report_date, vc.category_code
        ORDER BY ins.report_date, vc.category_code
        """,
    ).fetchdf()

    history_month_data = query_con.execute(
        """
        SELECT ins.report_date, vc.category_code, SUM(pi.pending_count) AS month_pending
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = 'China'
          AND vc.category_code IN ('EB2', 'EB3')
          AND pi.priority_date = date_trunc('month', date(?))
        GROUP BY ins.report_date, vc.category_code
        ORDER BY ins.report_date, vc.category_code
        """,
        [selected_priority],
    ).fetchdf()

    snapshot_metadata = query_con.execute(
        """
        SELECT report_name, report_date, source_url
        FROM inventory_snapshots
        WHERE snapshot_id = ?
        """,
        [selected_snapshot],
    ).fetchone()

    # "Prior Years" applicants (a real number, but USCIS does not report their month)
    # and disclosure-suppressed ("D") cells are excluded from the legacy KPIs above
    # because including them would require inventing a month or a number. Their real
    # totals are looked up here (summed across both Visa Status values and all months,
    # since the source reports Prior Years and suppressed cells at that finer grain)
    # so the app can disclose them instead of hiding them, and so the candidate
    # expanded methodology below can use them.
    prior_years_total_row = query_con.execute(
        """
        SELECT SUM(pyi.pending_count)
        FROM prior_years_inventory pyi
        JOIN visa_categories vc ON pyi.category_id = vc.category_id
        WHERE vc.country = 'China' AND vc.category_code = ? AND pyi.snapshot_id = ?
        """,
        [selected_category, selected_snapshot],
    ).fetchone()
    prior_years_count = (
        int(prior_years_total_row[0])
        if prior_years_total_row and prior_years_total_row[0] is not None
        else 0
    )

    suppressed_total_row = query_con.execute(
        """
        SELECT COUNT(*)
        FROM suppressed_inventory si
        JOIN visa_categories vc ON si.category_id = vc.category_id
        WHERE vc.country = 'China' AND vc.category_code = ? AND si.snapshot_id = ?
        """,
        [selected_category, selected_snapshot],
    ).fetchone()
    suppressed_count = int(suppressed_total_row[0]) if suppressed_total_row else 0

    # Prior Years cutoff date for this snapshot (derived per-workbook from its own
    # reported year range in db/build.py -- never hardcoded here).
    cutoff_row = query_con.execute(
        """
        SELECT prior_years_cutoff_date
        FROM inventory_snapshots
        WHERE snapshot_id = ?
        """,
        [selected_snapshot],
    ).fetchone()
    prior_years_cutoff_date = cutoff_row[0] if cutoff_row else None

    query_con.close()

    total_inventory = int(summary[0]) if summary[0] is not None else None
    earlier_inventory = int(summary[1]) if summary[1] is not None else None
    same_month_inventory = int(summary[2]) if summary[2] is not None else None
    earlier_percentage = None
    if earlier_inventory is not None and total_inventory not in (None, 0):
        earlier_percentage = earlier_inventory / total_inventory * 100

    # earlier_inventory, same_month_inventory, and later_inventory are three
    # mutually-exclusive partitions of the same total_inventory rows, so this can
    # only go negative if the data itself is inconsistent (e.g. a duplicated row).
    # That must not be hidden by silently clamping to 0, so it is surfaced instead.
    later_inventory = None
    data_consistency_issue = False
    if earlier_inventory is not None and same_month_inventory is not None and total_inventory is not None:
        later_inventory = total_inventory - earlier_inventory - same_month_inventory
        if later_inventory < 0:
            data_consistency_issue = True
            later_inventory = None

    # Candidate methodology v2 (known_inventory_including_prior_years_v2): add the
    # known Prior Years aggregate to the earlier-PD bucket and the total, but only
    # when the selected priority-date month is on/after this snapshot's reported
    # cutoff. Before the cutoff, the historical aggregate cannot be split between
    # "earlier than this month" and "not" without inventing data, so the expanded
    # result is reported as unavailable instead of guessed. Prior Years has no
    # month of its own, so it never affects the same-month or later-PD buckets.
    cutoff_applies = (
        prior_years_cutoff_date is not None
        and selected_priority_month >= prior_years_cutoff_date
    )
    if cutoff_applies and total_inventory is not None and earlier_inventory is not None and not data_consistency_issue:
        total_known_incl_prior_years = total_inventory + prior_years_count
        earlier_incl_prior_years = earlier_inventory + prior_years_count
        earlier_share_incl_prior_years = (
            earlier_incl_prior_years / total_known_incl_prior_years * 100
            if total_known_incl_prior_years
            else None
        )
    else:
        total_known_incl_prior_years = None
        earlier_incl_prior_years = None
        earlier_share_incl_prior_years = None

    return (
        chart_data,
        cutoff_applies,
        data_consistency_issue,
        earlier_incl_prior_years,
        earlier_inventory,
        earlier_percentage,
        earlier_share_incl_prior_years,
        history_month_data,
        history_rows_after_category,
        history_rows_after_snapshot,
        history_rows_before,
        history_total_data,
        joined_rows,
        later_inventory,
        prior_years_count,
        prior_years_cutoff_date,
        rows_before_join,
        same_month_inventory,
        same_month_reported,
        selected_category,
        selected_priority_month,
        snapshot_metadata,
        suppressed_count,
        total_inventory,
        total_known_incl_prior_years,
    )


@app.cell
def _(
    earlier_inventory,
    earlier_percentage,
    mo,
    same_month_inventory,
    same_month_reported,
    selected_category,
    selected_priority_month,
    total_inventory,
):
    def fmt(value):
        return "N/A" if value is None else f"{value:,}"

    share_text = "N/A" if earlier_percentage is None else f"{earlier_percentage:.1f}%"
    selected_month_text = selected_priority_month.strftime("%B %Y")

    # A missing row for this exact month is not the same as a reported zero, so it
    # must not display as "0" -- see same_month_reported above.
    if same_month_reported:
        same_month_value_text = fmt(same_month_inventory)
        same_month_description = f"{selected_month_text} in the selected snapshot."
    else:
        same_month_value_text = "N/A"
        same_month_description = (
            f"USCIS did not report a value for {selected_month_text} in this snapshot "
            "(not a confirmed zero)."
        )

    kpi_cards = mo.hstack(
        [
            mo.Html(
                f'<div class="vq-card vq-kpi vq-kpi-primary"><div class="vq-kpi-label">Earlier-PD Inventory</div>'
                f'<div class="vq-kpi-value">{fmt(earlier_inventory)}</div>'
                f'<div class="vq-kpi-description">Strictly earlier priority-date months for {selected_category}.</div></div>'
            ),
            mo.Html(
                f'<div class="vq-card vq-kpi"><div class="vq-kpi-label">Your Priority-Date Month</div>'
                f'<div class="vq-kpi-value">{same_month_value_text}</div>'
                f'<div class="vq-kpi-description">{same_month_description}</div></div>'
            ),
            mo.Html(
                f'<div class="vq-card vq-kpi"><div class="vq-kpi-label">Total Known Inventory</div>'
                f'<div class="vq-kpi-value">{fmt(total_inventory)}</div>'
                f'<div class="vq-kpi-description">Known pending I-485 applications for the selected category.</div></div>'
            ),
            mo.Html(
                f'<div class="vq-card vq-kpi"><div class="vq-kpi-label">Earlier-PD Share</div>'
                f'<div class="vq-kpi-value">{share_text}</div>'
                f'<div class="vq-kpi-description">Earlier-month inventory divided by total known inventory.</div></div>'
            ),
        ],
        widths="equal",
        wrap=True,
        gap=1,
    )
    mo.vstack(
        [
            mo.Html(
                '<div class="vq-section-title" style="margin-top:24px;">Inventory overview</div>'
                '<div class="vq-caption">Methodology: <code>monthly_known_inventory_v1</code> '
                "(explicit reported months only; excludes Prior Years and suppressed cells -- "
                'see "Candidate methodology v2" below for an expanded option).</div>'
            ),
            kpi_cards,
        ]
    )
    return


@app.cell
def _(
    data_consistency_issue,
    earlier_inventory,
    later_inventory,
    mo,
    same_month_inventory,
    total_inventory,
):
    if data_consistency_issue:
        segment_html = (
            '<div class="vq-segment"><span style="width:100%; background:#E2E8F0;"></span></div>'
            '<div class="vq-status-error" style="margin-top:8px;">'
            "Data consistency issue: earlier-PD + same-month inventory exceeds total known "
            "inventory for this category and snapshot. The segment bar is hidden until this "
            "is reconciled in the underlying data."
            "</div>"
        )
    elif (
        earlier_inventory is None
        or same_month_inventory is None
        or later_inventory is None
        or total_inventory in (None, 0)
    ):
        segment_html = (
            '<div class="vq-segment"><span style="width:100%; background:#E2E8F0;"></span></div>'
            '<div class="vq-meta" style="margin-top:8px;">Segment unavailable: denominator or inventory values are missing.</div>'
        )
    else:
        earlier_share = earlier_inventory / total_inventory * 100
        same_share = same_month_inventory / total_inventory * 100
        later_share = later_inventory / total_inventory * 100
        segment_html = (
            '<div class="vq-segment">'
            f'<span style="width:{earlier_share:.3f}%; background:#2563EB;"></span>'
            f'<span style="width:{same_share:.3f}%; background:#D97706;"></span>'
            f'<span style="width:{later_share:.3f}%; background:#94A3B8;"></span>'
            '</div>'
            '<div class="vq-meta" style="margin-top:8px;">'
            f'<span style="color:#2563EB;">■ Earlier {earlier_share:.1f}%</span>&nbsp;&nbsp;'
            f'<span style="color:#D97706;">■ Selected month {same_share:.1f}%</span>&nbsp;&nbsp;'
            f'<span style="color:#64748B;">■ Later {later_share:.1f}%</span>'
            '</div>'
        )

    mo.Html(
        f"""
        <div class="vq-card" style="margin-top:16px;">
            <div class="vq-section-title">Inventory position</div>
            {segment_html}
            <div class="vq-caption">Share of known pending inventory, not an exact processing queue position.</div>
        </div>
        """
    )
    return


@app.cell
def _(alt, chart_data, mo, pd, selected_priority_month):
    if chart_data.empty:
        rendered_chart_card = mo.Html(
            """
            <div class="vq-card" style="margin-top:16px;">
                <div class="vq-section-title">Priority-date inventory distribution</div>
                <div class="vq-meta">No distribution data is available for this selection.</div>
            </div>
            """
        )
    else:
        chart_frame = chart_data.copy()
        chart_frame["priority_date"] = pd.to_datetime(chart_frame["priority_date"])
        chart_frame["relationship"] = "Later"
        for index in range(len(chart_frame)):
            priority_month = chart_frame.loc[index, "priority_date"].to_period("M")
            selected_month = pd.Timestamp(selected_priority_month).to_period("M")
            if priority_month < selected_month:
                chart_frame.loc[index, "relationship"] = "Earlier"
            elif priority_month == selected_month:
                chart_frame.loc[index, "relationship"] = "Same month"

        chart = (
            alt.Chart(chart_frame)
            .mark_bar()
            .encode(
                x=alt.X(
                    "priority_date:T",
                    title="Priority-date month",
                    axis=alt.Axis(format="%b %Y", labelOverlap=True),
                ),
                y=alt.Y(
                    "pending_count:Q",
                    title="Known pending applications",
                    # Plain comma-separated integers, not "~s" SI-prefix
                    # formatting: when every value on this axis is 0 (a real,
                    # valid "known pending = 0" month), Vega's "~s" formatter
                    # renders the tick label as the text "NaN" instead of "0".
                    axis=alt.Axis(format=",d"),
                ),
                color=alt.Color(
                    "relationship:N",
                    title="Month relationship",
                    scale=alt.Scale(
                        domain=["Earlier", "Same month", "Later"],
                        range=["#2563EB", "#D97706", "#94A3B8"],
                    ),
                    legend=alt.Legend(orient="top"),
                ),
                tooltip=[
                    alt.Tooltip("priority_date:T", title="Priority month", format="%B %Y"),
                    alt.Tooltip("pending_count:Q", title="Known pending", format=","),
                    alt.Tooltip("relationship:N", title="Relationship"),
                ],
            )
            .properties(height=360, width="container")
        )
        selected_annotation = (
            alt.Chart(
                pd.DataFrame(
                    {"priority_date": [pd.Timestamp(selected_priority_month)]}
                )
            )
            .mark_rule(color="#D97706", strokeWidth=2)
            .encode(x="priority_date:T")
        )
        selected_label = (
            alt.Chart(
                pd.DataFrame(
                    {
                        "priority_date": [pd.Timestamp(selected_priority_month)],
                        "label": ["Selected month"],
                    }
                )
            )
            .mark_text(dy=-8, align="center", color="#D97706", fontWeight="bold")
            .encode(x="priority_date:T", text="label:N")
        )
        main_chart = chart + selected_annotation + selected_label
        rendered_chart_card = mo.Html(
            f"""
            <div class="vq-card" style="margin-top:16px;">
                <div class="vq-section-title">Priority-date inventory distribution</div>
                {mo.vstack([main_chart])}
                <div class="vq-caption">Full available priority-date range for the selected report and category.
                The selected month is marked in amber. Each bar is an exact reported month; the "Prior Years"
                aggregate (no month given by USCIS) is not shown here -- see the Sources and limitations
                section below for the Prior Years and suppressed-cell totals.</div>
            </div>
            """
        )

    rendered_chart_card
    return


@app.cell
def _(alt, history_month_data, history_total_data, mo, pd):
    history_total_frame = history_total_data.copy()
    history_month_frame = history_month_data.copy()
    history_total_frame["report_date"] = pd.to_datetime(history_total_frame["report_date"])
    history_month_frame["report_date"] = pd.to_datetime(history_month_frame["report_date"])

    category_scale = alt.Scale(
        domain=["EB2", "EB3"],
        range=["#2563EB", "#0D9488"],
    )

    total_chart = (
        alt.Chart(history_total_frame)
        .mark_line(point=True)
        .encode(
            x=alt.X("report_date:T", title="USCIS report date", axis=alt.Axis(format="%b %Y")),
            y=alt.Y("total_pending:Q", title="Known pending", axis=alt.Axis(format=",d")),
            color=alt.Color("category_code:N", title="Category", scale=category_scale),
            tooltip=[
                alt.Tooltip("report_date:T", title="Report date", format="%B %Y"),
                alt.Tooltip("category_code:N", title="Category"),
                alt.Tooltip("total_pending:Q", title="Known pending", format=","),
            ],
        )
        .properties(height=280, width="container")
    )

    month_chart = (
        alt.Chart(history_month_frame)
        .mark_line(point=True)
        .encode(
            x=alt.X("report_date:T", title="USCIS report date", axis=alt.Axis(format="%b %Y")),
            y=alt.Y(
                "month_pending:Q",
                title="Selected-month pending",
                # Plain comma-separated integers, not "~s": with the current
                # selection (e.g. July 2024 for EB-2/China) every historical
                # snapshot reports 0 for this exact month, and Vega's "~s"
                # SI-prefix formatter renders that all-zero axis as "NaN"
                # instead of "0".
                axis=alt.Axis(format=",d"),
            ),
            color=alt.Color("category_code:N", title="Category", scale=category_scale),
            tooltip=[
                alt.Tooltip("report_date:T", title="Report date", format="%B %Y"),
                alt.Tooltip("category_code:N", title="Category"),
                alt.Tooltip("month_pending:Q", title="Selected month", format=","),
            ],
        )
        .properties(height=280, width="container")
    )

    # A marimo cell only displays its LAST expression. The title, the two
    # charts, and the caption below are combined into one mo.vstack so that
    # all four pieces actually render (previously only the caption showed).
    mo.vstack(
        [
            mo.Html('<div class="vq-section-title" style="margin-top:24px;">Historical inventory comparison</div>'),
            mo.Html(
                '<div class="vq-caption">Methodology: <code>monthly_known_inventory_v1</code> '
                "for both charts below (explicit reported months only, summed across every "
                "available report date; excludes Prior Years and suppressed cells).</div>"
            ),
            # Stacked one-per-row rather than side-by-side: a two-column
            # mo.hstack never reliably reflows to a narrow phone width (its
            # flex children have no minimum width), which was squeezing each
            # Vega chart's "container" measurement down to an unusably small
            # size on mobile -- clipped axis titles, and in one case a
            # degenerate axis showing "NaN" instead of real tick values.
            # Full-width, one-per-row charts render correctly at every width.
            mo.vstack(
                [
                    mo.Html(
                        f"""
                        <div class="vq-card">
                            <div class="vq-section-title">Total known inventory</div>
                            {mo.vstack([total_chart])}
                        </div>
                        """
                    ),
                    mo.Html(
                        f"""
                        <div class="vq-card" style="margin-top:16px;">
                            <div class="vq-section-title">Selected priority-date month</div>
                            {mo.vstack([month_chart])}
                        </div>
                        """
                    ),
                ],
                gap=0,
            ),
            mo.Html(
                '<div class="vq-caption">Changes between reports are inventory differences, '
                "not approval counts. Missing records are not treated as zero. "
                "Historical inventory totals may be affected by changes in reporting windows "
                "and data suppression. Net inventory changes do not represent approval "
                "counts.</div>"
            ),
        ]
    )
    return


@app.cell
def _(
    USCIS_URL,
    cutoff_applies,
    data_consistency_issue,
    earlier_incl_prior_years,
    earlier_share_incl_prior_years,
    earliest_report_date,
    later_inventory,
    latest_report_date,
    mo,
    prior_years_count,
    prior_years_cutoff_date,
    same_month_inventory,
    selected_category,
    snapshot_count,
    snapshot_metadata,
    suppressed_count,
    total_known_incl_prior_years,
):
    if snapshot_metadata:
        report_name, report_date, source_url = snapshot_metadata
        # Readable date first (what a person recognizes), filename second
        # (kept for technical traceability/reproducibility).
        report_date_text = report_date.strftime("%B %d, %Y")
        report_label = f"{report_date_text} ({report_name})"
    else:
        report_label = "Unavailable"
        source_url = USCIS_URL

    limitations = mo.Html(
        f"""
        <div class="vq-card" style="margin-top:16px;">
            <div class="vq-section-title">Sources and limitations</div>
            <div class="vq-limitations">
                VisaQueue is an independent educational research tool. It is not affiliated with USCIS.
                Known pending I-485 inventory is not the complete immigration queue and does not
                establish an exact position or predict an individual waiting time.
            </div>
            <div style="margin-top:12px;">
                <strong>Selected report:</strong> {report_label}<br>
                <strong>Latest loaded report:</strong> {latest_report_date}<br>
                <strong>Earliest loaded report:</strong> {earliest_report_date}<br>
                <strong>Verified snapshots:</strong> {snapshot_count}<br>
                <strong>Selected direct source:</strong>
                <a href="{source_url}" target="_blank" rel="noopener">{source_url}</a><br>
                <strong>USCIS data source:</strong>
                <a href="{USCIS_URL}" target="_blank" rel="noopener">USCIS Immigration and Citizenship Data</a>
            </div>
            <div class="vq-limitations" style="margin-top:12px;">
                For this report and {selected_category}, USCIS also lists
                <strong>{prior_years_count:,}</strong> pending applicants under "Prior Years"
                (priority date before this report's earliest listed year, but no month given) and
                <strong>{suppressed_count:,}</strong> cells marked "D" (withheld to prevent disclosing
                personal information about a small number of applicants). Neither group is included in
                the KPIs above, because doing so would require inventing a month or a number that
                USCIS did not report.
            </div>
            <div class="vq-meta" style="margin-top:12px;">
                Reports span {earliest_report_date} to {latest_report_date}. Different reports may cover
                different statistical ranges. The app does not claim live data.
            </div>
        </div>
        """
    )

    def fmt_v2(value):
        return "N/A" if value is None else f"{value:,}"

    cutoff_text = (
        prior_years_cutoff_date.strftime("%B %Y") if prior_years_cutoff_date else "Unavailable"
    )

    if cutoff_applies and not data_consistency_issue:
        share_v2_text = (
            "N/A" if earlier_share_incl_prior_years is None else f"{earlier_share_incl_prior_years:.1f}%"
        )
        candidate_kpis = mo.hstack(
            [
                mo.Html(
                    '<div class="vq-card vq-kpi"><div class="vq-kpi-label">Earlier-PD Inventory (incl. Prior Years)</div>'
                    f'<div class="vq-kpi-value">{fmt_v2(earlier_incl_prior_years)}</div>'
                    f'<div class="vq-kpi-description">Earlier months plus the {fmt_v2(prior_years_count)} known Prior Years applicants.</div></div>'
                ),
                mo.Html(
                    '<div class="vq-card vq-kpi"><div class="vq-kpi-label">Total Known Inventory (incl. Prior Years)</div>'
                    f'<div class="vq-kpi-value">{fmt_v2(total_known_incl_prior_years)}</div>'
                    '<div class="vq-kpi-description">Explicit reported months plus the known Prior Years aggregate.</div></div>'
                ),
                mo.Html(
                    '<div class="vq-card vq-kpi"><div class="vq-kpi-label">Earlier-PD Share (incl. Prior Years)</div>'
                    f'<div class="vq-kpi-value">{share_v2_text}</div>'
                    '<div class="vq-kpi-description">Expanded earlier-PD inventory divided by expanded total known inventory.</div></div>'
                ),
            ],
            widths="equal",
            wrap=True,
            gap=1,
        )

        if (
            earlier_incl_prior_years is not None
            and same_month_inventory is not None
            and later_inventory is not None
            and total_known_incl_prior_years
        ):
            prior_years_share = prior_years_count / total_known_incl_prior_years * 100
            earlier_months_share = (earlier_incl_prior_years - prior_years_count) / total_known_incl_prior_years * 100
            same_share_v2 = same_month_inventory / total_known_incl_prior_years * 100
            later_share_v2 = later_inventory / total_known_incl_prior_years * 100
            composition_html = (
                '<div class="vq-segment">'
                f'<span style="width:{prior_years_share:.3f}%; background:#7C3AED;"></span>'
                f'<span style="width:{earlier_months_share:.3f}%; background:#2563EB;"></span>'
                f'<span style="width:{same_share_v2:.3f}%; background:#D97706;"></span>'
                f'<span style="width:{later_share_v2:.3f}%; background:#94A3B8;"></span>'
                '</div>'
                '<div class="vq-meta" style="margin-top:8px;">'
                f'<span style="color:#7C3AED;">■ Prior Years {prior_years_share:.1f}%</span>&nbsp;&nbsp;'
                f'<span style="color:#2563EB;">■ Earlier months {earlier_months_share:.1f}%</span>&nbsp;&nbsp;'
                f'<span style="color:#D97706;">■ Selected month {same_share_v2:.1f}%</span>&nbsp;&nbsp;'
                f'<span style="color:#94A3B8;">■ Later {later_share_v2:.1f}%</span>'
                '</div>'
            )
        else:
            composition_html = '<div class="vq-meta">Composition unavailable for this selection.</div>'

        availability_note = (
            f"The selected priority-date month is on or after this snapshot's Prior Years cutoff "
            f"({cutoff_text}), so the known Prior Years aggregate is included below."
        )
    else:
        candidate_kpis = mo.Html(
            '<div class="vq-meta">Expanded metrics unavailable for this selection.</div>'
        )
        composition_html = '<div class="vq-meta">Composition unavailable for this selection.</div>'
        if data_consistency_issue:
            availability_note = (
                "Expanded metrics are unavailable because of the data consistency issue reported above."
            )
        else:
            availability_note = (
                f"The selected priority-date month is before this snapshot's Prior Years cutoff "
                f"({cutoff_text}). USCIS's Prior Years aggregate cannot be safely split between "
                "\"earlier than this selected month\" and \"not\" for dates that early without "
                "inventing data, so the expanded result is unavailable for this selection rather "
                "than guessed."
            )

    candidate_v2 = mo.vstack(
        [
            mo.md(
                f"""
                **Candidate methodology for a future release -- not used in the KPI cards above.**

                Adds USCIS's known "Prior Years" aggregate (priority dates before this snapshot's
                earliest explicitly reported year, applications with earlier priority dates whose
                exact date is not reported) into the earlier-PD inventory and total known inventory,
                shown as its own labeled share rather than assigned to an invented month or year.
                The source establishes priority-date chronology, not an exact adjudication order.

                - **Methodology version:** `known_inventory_including_prior_years_v2`
                - **Prior Years known inventory ({selected_category}, this snapshot):** {fmt_v2(prior_years_count)}
                - **Prior Years cutoff date:** {cutoff_text}

                {availability_note}
                """
            ),
            candidate_kpis,
            mo.Html(f'<div class="vq-card" style="margin-top:8px;">{composition_html}</div>'),
        ]
    )

    methodology = mo.accordion(
        {
            "Calculation methodology": mo.md(
                """
                - **Methodology version:** `monthly_known_inventory_v1`
                - **Earlier-PD inventory:** pending applications with a priority-date month strictly before the selected month.
                - **Selected-month inventory:** pending applications in the selected priority-date month.
                - **Earlier-PD share:** earlier-month inventory divided by total known inventory.
                - Priority dates are aggregated by calendar month because the source inventory is reported at that granularity.
                - Inventory changes can reflect filings, approvals, withdrawals, denials, category transfers, and other changes.
                - This product does not calculate waiting times or exact processing order within a month.
                """
            ),
            "Candidate methodology v2: known inventory including Prior Years": candidate_v2,
        }
    )

    mo.vstack([limitations, methodology])
    return


@app.cell
def _(
    history_rows_after_category,
    history_rows_after_snapshot,
    history_rows_before,
    joined_rows,
    mo,
    rows_before_join,
    snapshot_count,
):
    fixed_verification = mo.md(
        f"""
        **Fixed README verification scenario (November 2026, mainland China, EB-2)**

        - SQL result earlier than July 2024: **7,493**
        - Direct Python result: **7,493**
        - JOIN rows before: **217**
        - JOIN rows after: **217**
        - Independent verification: matched after running `uv run python db/verify.py`

        **Fixed expanded-methodology verification scenario (same selection, `known_inventory_including_prior_years_v2`)**

        - Legacy known inventory (`monthly_known_inventory_v1`): **7,493**
        - Prior Years known inventory: **158**
        - Expanded known inventory (legacy + Prior Years): **7,651**
        - Independently verified two ways (raw source workbook and candidate database) after
          running `uv run python db/verify_expanded.py`; both ways agree.
        - Source-to-database reconciliation across all {snapshot_count} snapshots and both categories
          (pending, Prior Years, and suppressed-cell counts, by Visa Status): **0 mismatches**,
          via `uv run python db/reconcile_source.py`.

        **Current live filter JOIN diagnostics**

        - Selected-filter rows before JOIN: `{rows_before_join}`
        - Selected-filter rows after JOIN: `{joined_rows}`
        - Historical rows before category JOIN: `{history_rows_before}`
        - Historical rows after category JOIN: `{history_rows_after_category}`
        - Historical rows after snapshot JOIN: `{history_rows_after_snapshot}`
        """
    )

    verification = mo.accordion(
        {
            "Data Quality & SQL Verification": fixed_verification
        }
    )
    verification
    return


@app.cell
def _(GITHUB_URL, USCIS_URL, mo):
    footer = mo.Html(
        f"""
        <div class="vq-footer">
            <strong>VisaQueue</strong> &nbsp;|&nbsp; Independent educational research tool &nbsp;|&nbsp;
            Babson MBA Final Project<br>
            <a href="{GITHUB_URL}" target="_blank" rel="noopener">GitHub repository</a> &nbsp;|&nbsp;
            <a href="{USCIS_URL}" target="_blank" rel="noopener">USCIS source</a>
        </div>
        """
    )
    footer
    return


if __name__ == "__main__":
    app.run()
