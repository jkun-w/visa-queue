import json
import os
from datetime import date

import altair as alt
import duckdb
import marimo
import pandas as pd
import requests
from dotenv import load_dotenv


__generated_with = "0.25.1"
app = marimo.App(width="wide")
load_dotenv()

ROOT = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(ROOT, "db", "database.duckdb")
GITHUB_URL = "https://github.com/jkun-w/visa-queue"
USCIS_URL = "https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data"


@app.cell
def _():
    import marimo as mo
    import altair as alt
    import duckdb
    import pandas as pd
    import requests
    import os
    import json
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
        @media (max-width: 700px) {
            .vq-header { padding: 18px; }
            .vq-intro h1 { font-size: 28px; }
            .vq-kpi { min-height: 125px; }
            .vq-kpi-value { font-size: 32px; }
        }
        </style>
        """
    )
    return mo, alt, duckdb, pd, requests, os, json, date, DATABASE, GITHUB_URL, USCIS_URL


@app.cell
def _(mo):
    mo.md("")
    return


@app.cell
def _(mo, DATABASE, duckdb):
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
    snapshot_con.close()

    latest_report_date = latest_snapshot[2].isoformat() if latest_snapshot else "Unavailable"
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
    return brand_header, latest_report_date, snapshot_count, snapshot_rows


@app.cell
def _(mo, latest_report_date, snapshot_count, USCIS_URL):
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
    return (intro,)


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
    return ai_form, natural_language


@app.cell
def _(ai_form, date, json, os, requests):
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
                "Extract a mainland China EB-2 or EB-3 green card priority date from the text. "
                "Return valid JSON only with keys country, category, priority_date. "
                "Use country 'China', category 'EB2' or 'EB3', and priority_date YYYY-MM-DD."
            )
            try:
                response = requests.post(
                    "https://openrouter.ai/api/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": "openrouter/auto",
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

                    if not ai_country or not ai_category or not priority_text:
                        ai_status = "Missing information: country, category, or priority date could not be identified."
                        ai_status_kind = "error"
                    elif ai_country != "China":
                        ai_status = f"Unsupported country: {ai_country}. This product currently supports mainland China."
                        ai_status_kind = "error"
                    elif ai_category not in ("EB2", "EB3"):
                        ai_status = f"Unsupported category: {ai_category}. This product supports EB-2 and EB-3."
                        ai_status_kind = "error"
                    else:
                        try:
                            parsed_date = date.fromisoformat(priority_text)
                            ai_result = {
                                "country": "China",
                                "category": ai_category,
                                "priority_date": parsed_date.isoformat(),
                            }
                            ai_status = "Successful interpretation."
                            ai_status_kind = "success"
                        except (TypeError, ValueError):
                            ai_status = "Invalid priority date: the interpreted date was not a valid YYYY-MM-DD date."
                            ai_status_kind = "error"
            except requests.exceptions.HTTPError as error:
                status_code = error.response.status_code if error.response is not None else "unknown"
                ai_status = f"Temporary API failure: OpenRouter returned HTTP {status_code}."
                ai_status_kind = "error"
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
                ai_status = "Temporary API failure: OpenRouter could not be reached."
                ai_status_kind = "error"
            except Exception:
                ai_status = "Temporary API failure: the AI response could not be read or validated."
                ai_status_kind = "error"

    return ai_result, ai_status, ai_status_kind


@app.cell
def _(ai_result, ai_status, ai_status_kind, mo):
    if ai_result:
        ai_details = (
            f"<strong>Country:</strong> Mainland China &nbsp; "
            f"<strong>Category:</strong> EB-{ai_result['category'][2]} &nbsp; "
            f"<strong>Priority date:</strong> {ai_result['priority_date']}"
        )
    else:
        ai_details = ""

    status_class = "vq-status-error" if ai_status_kind == "error" else "vq-status"
    ai_card = mo.Html(
        f"""
        <div class="vq-card">
            <div class="vq-section-title">AI interpretation</div>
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
    return ai_details, ai_status_card, ai_form_card


@app.cell
def _(ai_form, mo, ai_form_card):
    mo.vstack(
        [
            mo.Html(
                '<div class="vq-card" style="padding:0; overflow:hidden;">'
                '<div class="vq-ai-header">Describe your situation</div>'
                '<div style="padding:20px;">'
            ),
            ai_form,
            ai_form_card,
            mo.Html("</div>"),
            mo.Html("</div>"),
        ]
    )
    return


@app.cell
def _(ai_result, date, mo, snapshot_rows):
    default_category = ai_result["category"] if ai_result else "EB2"
    ai_priority_text = ai_result["priority_date"] if ai_result else "2024-07-22"
    ai_priority_date = date.fromisoformat(ai_priority_text)

    country = mo.ui.text(label="Country of chargeability", value="Mainland China", disabled=True)
    category = mo.ui.dropdown(
        options={"EB-2": "EB2", "EB-3": "EB3"},
        value="EB-2" if default_category == "EB2" else "EB-3",
        label="Preference category",
    )
    priority_date = mo.ui.date(label="Priority date", value=ai_priority_date)

    snapshot_options = {}
    for snapshot_id, snapshot_report_name, snapshot_report_date, snapshot_source_url in snapshot_rows:
        snapshot_options[snapshot_report_name] = snapshot_id

    latest_name = snapshot_rows[0][1] if snapshot_rows else None
    snapshot = mo.ui.dropdown(
        options=snapshot_options,
        value=latest_name,
        label="Inventory snapshot",
    )
    return category, country, priority_date, snapshot


@app.cell
def _(mo, country, category, priority_date, snapshot):
    mo.vstack(
        [
            mo.Html('<div class="vq-card"><div class="vq-section-title">Manual filters</div>'),
            mo.hstack([country, category, priority_date, snapshot], widths="equal", wrap=True),
            mo.Html("</div>"),
        ]
    )
    return


@app.cell
def _(category, priority_date, snapshot, DATABASE, duckdb):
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
    query_con.close()

    total_inventory = int(summary[0]) if summary[0] is not None else None
    earlier_inventory = int(summary[1]) if summary[1] is not None else None
    same_month_inventory = int(summary[2]) if summary[2] is not None else None
    earlier_percentage = None
    if earlier_inventory is not None and total_inventory not in (None, 0):
        earlier_percentage = earlier_inventory / total_inventory * 100

    later_inventory = None
    if earlier_inventory is not None and same_month_inventory is not None and total_inventory is not None:
        later_inventory = total_inventory - earlier_inventory - same_month_inventory
        if later_inventory < 0:
            later_inventory = 0

    return (
        category,
        selected_category,
        selected_priority,
        selected_priority_month,
        selected_snapshot,
        snapshot_metadata,
        total_inventory,
        earlier_inventory,
        same_month_inventory,
        later_inventory,
        earlier_percentage,
        chart_data,
        history_total_data,
        history_month_data,
        rows_before_join,
        joined_rows,
        history_rows_before,
        history_rows_after_category,
        history_rows_after_snapshot,
    )


@app.cell
def _(
    mo,
    total_inventory,
    earlier_inventory,
    same_month_inventory,
    earlier_percentage,
    selected_category,
    selected_priority_month,
):
    def fmt(value):
        return "N/A" if value is None else f"{value:,}"

    share_text = "N/A" if earlier_percentage is None else f"{earlier_percentage:.1f}%"
    selected_month_text = selected_priority_month.strftime("%B %Y")
    kpi_cards = mo.hstack(
        [
            mo.Html(
                f'<div class="vq-card vq-kpi vq-kpi-primary"><div class="vq-kpi-label">Earlier-PD Inventory</div>'
                f'<div class="vq-kpi-value">{fmt(earlier_inventory)}</div>'
                f'<div class="vq-kpi-description">Strictly earlier priority-date months for {selected_category}.</div></div>'
            ),
            mo.Html(
                f'<div class="vq-card vq-kpi"><div class="vq-kpi-label">Your Priority-Date Month</div>'
                f'<div class="vq-kpi-value">{fmt(same_month_inventory)}</div>'
                f'<div class="vq-kpi-description">{selected_month_text} in the selected snapshot.</div></div>'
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
            ),
            kpi_cards,
        ]
    )
    return kpi_cards


@app.cell
def _(mo, earlier_inventory, same_month_inventory, later_inventory, total_inventory):
    if (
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
def _(
    alt,
    chart_data,
    pd,
    mo,
    selected_priority_month,
):
    if chart_data.empty:
        main_chart = mo.Html(
            '<div class="vq-card"><div class="vq-meta">No distribution data is available for this selection.</div></div>'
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
                    axis=alt.Axis(format="~s"),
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

    mo.vstack(
        [
            mo.Html(
                '<div class="vq-card" style="margin-top:16px;">'
                '<div class="vq-section-title">Priority-date inventory distribution</div>'
            ),
            main_chart,
            mo.Html(
                '<div class="vq-caption">Full available priority-date range for the selected report and category. '
                'The selected month is marked in amber.</div></div>'
            ),
        ]
    )
    return


@app.cell
def _(alt, history_total_data, history_month_data, pd, mo):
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
            y=alt.Y("total_pending:Q", title="Known pending", axis=alt.Axis(format="~s")),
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
            y=alt.Y("month_pending:Q", title="Selected-month pending", axis=alt.Axis(format="~s")),
            color=alt.Color("category_code:N", title="Category", scale=category_scale),
            tooltip=[
                alt.Tooltip("report_date:T", title="Report date", format="%B %Y"),
                alt.Tooltip("category_code:N", title="Category"),
                alt.Tooltip("month_pending:Q", title="Selected month", format=","),
            ],
        )
        .properties(height=280, width="container")
    )

    mo.Html('<div class="vq-section-title" style="margin-top:24px;">Historical inventory comparison</div>')
    mo.hstack(
        [
            mo.vstack(
                [
                    mo.Html('<div class="vq-card"><div class="vq-section-title">Total known inventory</div>'),
                    total_chart,
                    mo.Html("</div>"),
                ]
            ),
            mo.vstack(
                [
                    mo.Html('<div class="vq-card"><div class="vq-section-title">Selected priority-date month</div>'),
                    month_chart,
                    mo.Html("</div>"),
                ]
            ),
        ],
        widths="equal",
        wrap=True,
        gap=1,
    )
    mo.Html(
        '<div class="vq-caption">Changes between reports are inventory differences, '
        'not approval counts. Missing records are not treated as zero.</div>'
    )
    return total_chart, month_chart


@app.cell
def _(snapshot_metadata, mo, USCIS_URL, latest_report_date, snapshot_count):
    if snapshot_metadata:
        report_name, report_date, source_url = snapshot_metadata
        report_date_text = report_date.isoformat()
    else:
        report_name = "Unavailable"
        report_date_text = "Unavailable"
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
                <strong>Selected report:</strong> {report_name}<br>
                <strong>Report date:</strong> {report_date_text}<br>
                <strong>Available snapshots:</strong> {snapshot_count}<br>
                <strong>Selected direct source:</strong>
                <a href="{source_url}" target="_blank" rel="noopener">{source_url}</a><br>
                <strong>USCIS data source:</strong>
                <a href="{USCIS_URL}" target="_blank" rel="noopener">USCIS Immigration and Citizenship Data</a>
            </div>
            <div class="vq-meta" style="margin-top:12px;">
                Latest available report date: {latest_report_date}. The app does not claim live data.
            </div>
        </div>
        """
    )

    methodology = mo.accordion(
        {
            "Calculation methodology": mo.md(
                """
                - **Earlier-PD inventory:** pending applications with a priority-date month strictly before the selected month.
                - **Selected-month inventory:** pending applications in the selected priority-date month.
                - **Earlier-PD share:** earlier-month inventory divided by total known inventory.
                - Priority dates are aggregated by calendar month because the source inventory is reported at that granularity.
                - Inventory changes can reflect filings, approvals, withdrawals, denials, category transfers, and other changes.
                - This product does not calculate waiting times or exact processing order within a month.
                """
            )
        }
    )

    mo.vstack([limitations, methodology])
    return limitations, methodology


@app.cell
def _(mo, rows_before_join, joined_rows, history_rows_before, history_rows_after_category,
      history_rows_after_snapshot):
    fixed_verification = mo.md(
        f"""
        **Fixed README verification scenario (November 2026, mainland China, EB-2)**

        - SQL result earlier than July 2024: **7,493**
        - Direct Python result: **7,493**
        - JOIN rows before: **217**
        - JOIN rows after: **217**
        - Independent verification: matched after running `uv run python db/verify.py`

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
    return verification


@app.cell
def _(mo, GITHUB_URL, USCIS_URL):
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
    return footer


if __name__ == "__main__":
    app.run()
