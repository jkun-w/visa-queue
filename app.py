import os
from datetime import date
import json

import altair as alt
import duckdb
import marimo
import pandas as pd
import requests


__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell
def __(mo):
    mo.md(
        """
        # VisaQueue

        **Employment-Based Green Card Queue Explorer**

        This product estimates position only within USCIS's published pending I-485 inventory.
        It does not calculate a wait time or an exact place in the processing queue.
        """
    )
    return


@app.cell
def __():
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
    return mo, alt, duckdb, pd, requests, os, json, date, ROOT, DATABASE


@app.cell
def __(mo):
    natural_language = mo.ui.text_area(
        label="Describe your situation",
        placeholder="My EB-2 priority date is July 22, 2024, and I was born in China.",
        rows=3,
    )
    ai_form = mo.ui.form(
        natural_language,
        submit_button_label="Interpret with AI",
    )
    ai_form
    return ai_form


@app.cell
def __(ai_form, os, requests, json, date, mo):
    ai_result = None
    ai_error = None
    natural_language_text = ai_form.value

    if natural_language_text:
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            ai_error = "AI input is unavailable because OPENROUTER_API_KEY is not configured."
        else:
            prompt = (
                "Extract a China EB-2 or EB-3 green card priority date from the text. "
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
                                {"role": "user", "content": natural_language_text},
                        ],
                        "temperature": 0,
                    },
                    timeout=20,
                )
                response.raise_for_status()
                content = response.json()["choices"][0]["message"]["content"]
                ai_result = json.loads(content)

                if ai_result.get("country") != "China":
                    ai_result = None
                    ai_error = "The AI result did not specify mainland China."
                if ai_result and ai_result.get("category") not in ("EB2", "EB3"):
                    ai_result = None
                    ai_error = "The AI result did not specify EB-2 or EB-3."
                if ai_result:
                    date.fromisoformat(ai_result["priority_date"])
            except requests.exceptions.HTTPError as error:
                ai_result = None
                status_code = error.response.status_code if error.response is not None else "unknown"
                ai_error = f"OpenRouter request failed (HTTP {status_code})"
            except Exception as error:
                ai_result = None
                ai_error = f"AI input could not be validated: {type(error).__name__}"

    ai_status = ai_error or ("No AI interpretation requested." if ai_result is None else ai_result)
    mo.md(f"**AI status:** {ai_status}")
    return ai_result


@app.cell
def __(mo, duckdb, DATABASE, ai_result, date):
    _snapshot_con = duckdb.connect(DATABASE, read_only=True)
    snapshot_options = dict(
        _snapshot_con.execute(
            """
            SELECT report_name, snapshot_id
            FROM inventory_snapshots
            ORDER BY report_date DESC
            """
        ).fetchall()
    )
    snapshot_options = {name: snapshot_id for name, snapshot_id in snapshot_options.items()}

    category_default = ai_result["category"] if ai_result else "EB2"
    category = mo.ui.dropdown(
        options={"EB-2": "EB2", "EB-3": "EB3"},
        value="EB-2" if category_default == "EB2" else "EB-3",
        label="Preference category",
    )
    default_snapshot_id = max(snapshot_options.values())
    default_snapshot_name = next(
        name for name, snapshot_id in snapshot_options.items()
        if snapshot_id == default_snapshot_id
    )
    snapshot = mo.ui.dropdown(
        options={name: snapshot_id for name, snapshot_id in snapshot_options.items()},
        value=default_snapshot_name,
        label="Inventory snapshot",
    )

    ai_priority = ai_result["priority_date"] if ai_result else "2024-07-22"
    ai_priority_date = date.fromisoformat(ai_priority)
    priority_date = mo.ui.date(
        label="Priority date",
        value=ai_priority_date,
    )

    mo.vstack([category, priority_date, snapshot])
    _snapshot_con.close()
    return ai_priority_date, category, priority_date, snapshot


@app.cell
def __(mo, duckdb, DATABASE, category, priority_date, snapshot):
    _query_con = duckdb.connect(DATABASE, read_only=True)

    selected_category = category.value
    selected_snapshot = snapshot.value
    selected_priority = priority_date.value

    if hasattr(selected_priority, "isoformat"):
        selected_priority = selected_priority.isoformat()

    rows_before_join = _query_con.execute(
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

    joined_rows = _query_con.execute(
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

    summary = _query_con.execute(
        """
        SELECT
            SUM(pi.pending_count) AS total_inventory,
            SUM(CASE WHEN pi.priority_date < date_trunc('month', date(?)) THEN pi.pending_count ELSE 0 END) AS earlier_inventory,
            SUM(CASE WHEN pi.priority_date = date_trunc('month', date(?)) THEN pi.pending_count ELSE 0 END) AS same_month_inventory
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ?
          AND vc.category_code = ?
          AND ins.snapshot_id = ?
        """,
        [selected_priority, selected_priority, "China", selected_category, selected_snapshot],
    ).fetchone()

    chart_data = _query_con.execute(
        """
        SELECT pi.priority_date, SUM(pi.pending_count) AS pending_count
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ?
          AND vc.category_code = ?
          AND ins.snapshot_id = ?
          AND pi.priority_date >= DATE '2017-01-01'
        GROUP BY pi.priority_date
        ORDER BY pi.priority_date
        """,
        ["China", selected_category, selected_snapshot],
    ).fetchdf()

    history_rows_before_joins = _query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        WHERE pi.category_id IN (
            SELECT category_id
            FROM visa_categories
            WHERE country = ? AND category_code IN (?, ?)
        )
        """,
        ["China", "EB2", "EB3"],
    ).fetchone()[0]

    history_rows_after_category_join = _query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        WHERE vc.country = ? AND vc.category_code IN (?, ?)
        """,
        ["China", "EB2", "EB3"],
    ).fetchone()[0]

    history_rows_after_snapshot_join = _query_con.execute(
        """
        SELECT COUNT(*)
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ? AND vc.category_code IN (?, ?)
        """,
        ["China", "EB2", "EB3"],
    ).fetchone()[0]

    history_total_data = _query_con.execute(
        """
        SELECT ins.report_date, vc.category_code, SUM(pi.pending_count) AS total_pending
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ? AND vc.category_code IN (?, ?)
        GROUP BY ins.report_date, vc.category_code
        ORDER BY ins.report_date, vc.category_code
        """,
        ["China", "EB2", "EB3"],
    ).fetchdf()

    history_month_data = _query_con.execute(
        """
        SELECT ins.report_date, vc.category_code, SUM(pi.pending_count) AS month_pending
        FROM pending_inventory pi
        JOIN visa_categories vc ON pi.category_id = vc.category_id
        JOIN inventory_snapshots ins ON pi.snapshot_id = ins.snapshot_id
        WHERE vc.country = ?
          AND vc.category_code IN (?, ?)
          AND pi.priority_date = date_trunc('month', date(?))
        GROUP BY ins.report_date, vc.category_code
        ORDER BY ins.report_date, vc.category_code
        """,
        ["China", "EB2", "EB3", selected_priority],
    ).fetchdf()

    _query_con.close()

    total_inventory = int(summary[0] or 0)
    earlier_inventory = int(summary[1] or 0)
    same_month_inventory = int(summary[2] or 0)
    earlier_percentage = (
        (earlier_inventory / total_inventory * 100) if total_inventory else 0
    )

    mo.vstack(
        [
            mo.md(
                f"""
                ## Results

                - Known pending inventory: **{total_inventory:,}**
                - Earlier priority-date months: **{earlier_inventory:,}**
                - Your priority-date month: **{same_month_inventory:,}**
                - Earlier-month share: **{earlier_percentage:.1f}%**

                Join check: **{rows_before_join} rows before joins**, **{joined_rows} rows after joins**.

                Historical join check: **{history_rows_before_joins} rows before the category join**,
                **{history_rows_after_category_join} after the category join**, and
                **{history_rows_after_snapshot_join} after the snapshot join**.
                """
            )
        ]
    )
    return (
        earlier_inventory,
        earlier_percentage,
        chart_data,
        history_month_data,
        history_rows_after_category_join,
        history_rows_after_snapshot_join,
        history_rows_before_joins,
        history_total_data,
        joined_rows,
        rows_before_join,
        same_month_inventory,
        total_inventory,
    )


@app.cell
def __(alt, chart_data, history_month_data, history_total_data, priority_date, pd, mo, date):
    _chart_data = chart_data.copy()
    _chart_data["priority_date"] = pd.to_datetime(_chart_data["priority_date"])
    _priority_month_value = priority_date.value
    if hasattr(_priority_month_value, "isoformat"):
        _priority_month_value = _priority_month_value.isoformat()
    priority_month = pd.Timestamp(date.fromisoformat(_priority_month_value)).replace(day=1)

    chart = (
        alt.Chart(_chart_data)
        .mark_bar()
        .encode(
            x=alt.X("priority_date:T", title="Priority-date month"),
            y=alt.Y("pending_count:Q", title="Known pending I-485 applications"),
            tooltip=[
                alt.Tooltip("priority_date:T", title="Priority month"),
                alt.Tooltip("pending_count:Q", title="Pending"),
            ],
        )
        .properties(height=320)
    )

    highlight = (
        alt.Chart(pd.DataFrame({"priority_date": [priority_month]}))
        .mark_rule(color="red", strokeWidth=3)
        .encode(x="priority_date:T")
    )

    _history_total_data = history_total_data.copy()
    _history_total_data["report_date"] = pd.to_datetime(_history_total_data["report_date"])
    history_total_chart = (
        alt.Chart(_history_total_data)
        .mark_line(point=True)
        .encode(
            x=alt.X("report_date:T", title="USCIS report date"),
            y=alt.Y("total_pending:Q", title="Known pending applications"),
            color=alt.Color("category_code:N", title="Preference category"),
            tooltip=[
                alt.Tooltip("report_date:T", title="Report date"),
                alt.Tooltip("category_code:N", title="Category"),
                alt.Tooltip("total_pending:Q", title="Total pending"),
            ],
        )
        .properties(height=260)
    )

    _history_month_data = history_month_data.copy()
    _history_month_data["report_date"] = pd.to_datetime(_history_month_data["report_date"])
    history_month_chart = (
        alt.Chart(_history_month_data)
        .mark_line(point=True)
        .encode(
            x=alt.X("report_date:T", title="USCIS report date"),
            y=alt.Y("month_pending:Q", title="Known pending applications in selected month"),
            color=alt.Color("category_code:N", title="Preference category"),
            tooltip=[
                alt.Tooltip("report_date:T", title="Report date"),
                alt.Tooltip("category_code:N", title="Category"),
                alt.Tooltip("month_pending:Q", title="Pending in selected month"),
            ],
        )
        .properties(height=260)
    )

    mo.vstack(
        [
            mo.md("## Pending inventory distribution"),
            chart + highlight,
            mo.md(
                "## Historical comparison: EB-2 and EB-3\n"
                "Changes between reports are inventory differences, not approval counts."
            ),
            mo.md("### Total known inventory by category"),
            history_total_chart,
            mo.md("### Selected priority-date month across reports"),
            history_month_chart,
        ]
    )
    return chart, history_total_chart, history_month_chart


@app.cell
def __(mo):
    mo.md(
        """
        ## Method and limitations

        - Counts come from USCIS's published pending Form I-485 inventory.
        - “Earlier” means a priority-date month before the user's selected month.
        - The report does not contain DOS inventory, people who have not filed I-485,
          exact positions within a month, or waiting-time predictions.
        - The numbers can change as applications are approved, filed, withdrawn,
          denied, or transferred between categories.
        - Source: [USCIS Immigration and Citizenship Data](https://www.uscis.gov/tools/reports-and-studies/immigration-and-citizenship-data)
        """
    )
    return


if __name__ == "__main__":
    app.run()
