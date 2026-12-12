# Part 2: Sales Analytics App

A small Flask app that reads the Northwind database (see [`01_database`](../01_database/README.md)), calculates sales KPIs with pandas, and generates a standalone interactive dashboard with Plotly.

<p align="center">
  <img src="screenshots/dashboard.png" alt="Dashboard: KPIs, monthly trend and category share" width="800" />
</p>

<p align="center">
  <img src="screenshots/dashboard_2.png" alt="Dashboard: top products, employees, countries and products table" width="800" />
</p>

## Files

| File | Description |
|------|-------------|
| `app.py` | Flask server: serves the launcher page, runs the generator, serves the report |
| `index.html` | Launcher page with the button that starts the process |
| `northwind_pymysql.py` | Queries PostgreSQL, prepares the data, and writes `northwind_report.html` |
| `northwind_report.html` | The generated interactive dashboard |
| `screenshots/` | Dashboard images used in the READMEs |

## How it works

```
index.html ──click──▶ app.py ──POST /generate──▶ northwind_pymysql.py
                                                        │
                          PostgreSQL ◀── SQL join of 6 tables
                                                        │
                                                        ▼
                                             northwind_report.html
                                                        │
                    browser ◀────── GET /report ────────┘
```

1. `index.html` is the launcher page served at `/`.
2. Clicking the button sends `POST /generate` to `app.py`.
3. `app.py` runs `northwind_pymysql.py`, which joins `orders`, `order_details`, `products`, `categories`, `customers` and `employees`, and calculates gross revenue, discount amount and net revenue.
4. The result is embedded as JSON in `northwind_report.html`, and the browser is redirected to `/report`.
5. Filters, KPIs and charts then update in the browser with JavaScript.

## Setup

1. Start the database first, following [`01_database/README.md`](../01_database/README.md).
2. Install dependencies from the repository root:

   ```bash
   pip install -r requirements.txt
   ```

3. Set the connection through environment variables:

   | Variable | Default | Docker setup |
   |----------|---------|--------------|
   | `DB_PASS` | *(empty)* | `postgres` |
   | `DB_PORT` | `5432` | `55432` |
   | `DB_HOST` | `localhost` | `localhost` |
   | `DB_USER` | `postgres` | `postgres` |
   | `DB_NAME` | `northwind` | `northwind` |

   ```bash
   # macOS / Linux
   export DB_PASS=postgres DB_PORT=55432

   # Windows PowerShell
   $env:DB_PASS="postgres"; $env:DB_PORT="55432"
   ```

## Run

```bash
python app.py
```

Open http://localhost:5000 and click the button.

To generate the report without the web app:

```bash
python northwind_pymysql.py
```

then open `northwind_report.html` in your browser.

## Notes

- The dashboard loads Plotly and Google Fonts from a CDN, so an internet connection is required to view it.
- Do not commit real passwords. Keep credentials in environment variables.
