# Group 6: Last Resort Hotels web interface

Two read-only pages that show the results of our 8 queries.

| Page | Address | Queries |
|---|---|---|
| Rooms & Guests | `/` | Q1, Q5, Q6, Q8 |
| Revenue & Access | `/revenue-access` | Q2, Q3, Q4, Q7 |

## Run it

    pip install flask
    python3 app.py

Then open http://127.0.0.1:5050

## Rebuild the database (only if the SQL changes)

    rm Group6.db
    sqlite3 Group6.db < sql/hotel_schema.sql
    sqlite3 Group6.db < sql/hotel_data.sql
    sqlite3 Group6.db < sql/data_checks.sql

## How it works

`app.py` reads `sql/hotel_queries.sql`, runs each query on `Group6.db`, and sends the
results to the templates. Charts are plain HTML and CSS. `sql/extra_queries.sql` has
three extra queries for context, marked "Extra" or noted beside Q5.
Q3's table uses the same query; the page removes its 15-row limit to add up totals and filter.
