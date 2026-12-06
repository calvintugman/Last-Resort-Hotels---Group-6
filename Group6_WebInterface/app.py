"""
Last Resort Hotels - Group 6 web interface (Flask + SQLite, read-only)

Routes
  /                 Rooms & Guests    (queries 1, 5, 6, 8)
  /revenue-access   Revenue & Access  (queries 2, 3, 4, 7)

The SQL is read from sql/hotel_queries.sql, so the pages always run the
same queries that the group submits. Every number, and every headline,
is worked out from the query results when the page loads.
"""

import os
import re
import sqlite3
from datetime import date
from pathlib import Path

from flask import Flask, render_template, request

app = Flask(__name__)
BASE = Path(__file__).resolve().parent
DATABASE = BASE / "Group6.db"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
STATUSES = ["Overdue", "Issued", "Partially Paid"]
FACILITY_LIMIT = 6


def load_queries(filename, label):
    """Split a .sql file into {key: sql} at each '-- <label> <key>:' comment."""
    text = (BASE / "sql" / filename).read_text(encoding="utf-8")
    parts = re.split(rf"(?m)^-- {label} (\w+):", text)
    return {key: (f"-- {label} {key}:" + body).strip()
            for key, body in zip(parts[1::2], parts[2::2])}


SQL = {**load_queries("hotel_queries.sql", "Query"),
       **load_queries("extra_queries.sql", "Extra")}
# Query 3 shows only the 15 largest balances. The totals on the page need them all.
SQL_ALL_BALANCES = re.sub(r"LIMIT\s+\d+\s*;\s*$", "", SQL["3"])


def get_db_connection():
    conn = sqlite3.connect(DATABASE.as_uri() + "?mode=ro", uri=True)  # read-only
    conn.row_factory = sqlite3.Row
    return conn


@app.template_filter("money")
def money(value, places=0):
    return f"${value:,.{places}f}"


@app.template_filter("month")
def month(value):
    return MONTHS[int(value[5:7]) - 1]


@app.template_filter("monthname")
def monthname(value):
    return date.fromisoformat(value + "-01").strftime("%B")


@app.context_processor
def shared():
    return {"sql": SQL}


@app.route("/")
def rooms_guests():
    conn = get_db_connection()
    beds, guests, wings, occupancy = [
        conn.execute(SQL[q]).fetchall() for q in ("1", "5", "6", "8")]
    weekdays = [dict(r, name=WEEKDAYS[int(r["weekday"])]) for r in conn.execute(SQL["A"])]
    overlaps = {r["partyName"]: r["overlappingStays"] for r in conn.execute(SQL["B"])}
    conn.close()

    weekdays = weekdays[1:] + weekdays[:1]          # start the week on Monday
    return render_template(
        "rooms_guests.html", page="rooms", beds=beds, guests=guests, wings=wings,
        occupancy=occupancy, weekdays=weekdays,
        peak=max(occupancy, key=lambda r: r["occupancyPct"]),
        best_day=max(weekdays, key=lambda r: r["occupancyPct"]),
        worst_day=min(weekdays, key=lambda r: r["occupancyPct"]),
        top_overlaps=overlaps.get(guests[0]["partyName"], 0),
        min_met=min(b["percentMet"] for b in beds))


@app.route("/revenue-access")
def revenue_access():
    status = request.args.get("status", "All")
    if status not in STATUSES:
        status = "All"

    conn = get_db_connection()
    services, facilities, events = [
        conn.execute(SQL[q]).fetchall() for q in ("2", "4", "7")]
    balances = conn.execute(SQL_ALL_BALANCES).fetchall()
    doors = {r["doorType"]: r for r in conn.execute(SQL["C"])}
    conn.close()

    # Query 2: total per category, then the top two categories plus "All other"
    totals = {}
    for r in services:
        totals[r["serviceCategory"]] = totals.get(r["serviceCategory"], 0) + r["revenue"]
    ranked = sorted(totals.items(), key=lambda item: -item[1])
    top_two = [name for name, _ in ranked[:2]]
    months = {}
    for r in services:
        name = r["serviceCategory"] if r["serviceCategory"] in top_two else "All other"
        bars = months.setdefault(r["month"], dict.fromkeys(top_two + ["All other"], 0))
        bars[name] += r["revenue"]
    month_max = max(v for bars in months.values() for v in bars.values())
    peak = max(months, key=lambda m: months[m][top_two[0]])

    # Query 3: totals by status, and the filtered table
    by_status = [{"status": s,
                  "count": sum(b["status"] == s for b in balances),
                  "total": sum(b["balance"] for b in balances if b["status"] == s)}
                 for s in STATUSES]
    matching = [b for b in balances if status in ("All", b["status"])]

    return render_template(
        "revenue_access.html", page="revenue", ranked=ranked, months=months,
        series=top_two + ["All other"], month_max=month_max, peak=peak,
        service_total=sum(totals.values()),
        by_status=by_status, status=status, matching=matching, shown=matching[:15],
        total_balance=sum(b["balance"] for b in balances), balance_count=len(balances),
        matching_total=sum(b["balance"] for b in matching),
        facilities=facilities, doors=doors, main_facilities=facilities[:FACILITY_LIMIT],
        events=events, room_total=sum(e["roomRevenue"] or 0 for e in events),
        meeting_total=sum(e["meetingRoomCharges"] or 0 for e in events))


if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT", 5050)))
