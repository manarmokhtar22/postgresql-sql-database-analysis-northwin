# Northwind Sales Analytics

An end-to-end analytics project on the classic **Northwind** trading-company database, running on **PostgreSQL**. The project pulls live data with Python, calculates sales KPIs, and generates an interactive sales dashboard in the browser.

<p align="center">
  <img src="02_sales_analytics_app/screenshots/dashboard.png" alt="Dashboard: KPIs, monthly trend and category share" width="900" />
</p>

<p align="center">
  <img src="02_sales_analytics_app/screenshots/dashboard_2.png" alt="Dashboard: top products, employees, countries and products table" width="900" />
</p>

> 🔗 **[Open the live interactive dashboard](https://manarmokhtar22.github.io/postgresql-sql-database-analysis-northwin/02_sales_analytics_app/northwind_report.html)**

## Repository structure

This repository has two clearly separated parts:

```
postgresql-sql-database-analysis-northwin/
├── 01_database/               # Part 1: the data
│   ├── README.md
│   ├── northwind.sql
│   ├── docker-compose.yml
│   └── ER.png
├── 02_sales_analytics_app/    # Part 2: the project
│   ├── README.md
│   ├── app.py
│   ├── index.html
│   ├── northwind_pymysql.py
│   ├── northwind_report.html
│   └── screenshots/
├── requirements.txt
├── LICENSE
└── README.md
```

| Part | What it is | Details |
|------|-----------|---------|
| [`01_database`](01_database) | The Northwind database for PostgreSQL: SQL script, ER diagram, and a Docker setup to run it | [Read more](01_database/README.md) |
| [`02_sales_analytics_app`](02_sales_analytics_app) | The Python + Flask app that reads the database and builds the interactive dashboard | [Read more](02_sales_analytics_app/README.md) |

## What the dashboard shows

- **KPIs:** net revenue, orders, average order value, units sold, customers, products, total discounts, average discount
- **Insights:** top category, country, employee, product and best month
- **Charts:** monthly revenue trend, revenue share by category, top 10 products, revenue by employee, top 10 countries
- **Filters:** year, category and country
- **Table:** searchable top-performing products

## Tech stack

Python · Flask · pandas · psycopg2 · PostgreSQL · Docker · Plotly.js · HTML/CSS/JavaScript

## Quick start

```bash
# 1. Start the database (PostgreSQL + pgAdmin)
cd 01_database
docker-compose up -d
cd ..

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the app (the Docker database listens on port 55432)
cd 02_sales_analytics_app
export DB_PASS=postgres DB_PORT=55432      # Windows PowerShell: $env:DB_PASS="postgres"; $env:DB_PORT="55432"
python app.py
```

Then open http://localhost:5000 and click the button to generate the dashboard.

## Credits

The database (SQL script, ER diagram and Docker setup) is adapted from the open-source *northwind_psql* project. The analytics app and dashboard are the work of this repository.

## License

See the [LICENSE](LICENSE) file.
