import os
import pandas as pd
import psycopg2

# ============================================================
# STEP 1: CONNECT TO POSTGRESQL
# ============================================================

DB_USER = os.getenv("DB_USER", "postgres")
DB_PASS = os.getenv("DB_PASS", "")
DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "5432"))
DB_NAME = os.getenv("DB_NAME", "northwind")

try:
    conn = psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASS,
        dbname=DB_NAME,
        connect_timeout=10,
    )
except psycopg2.Error as e:
    print("Connection Failed:", e)
    raise


def run_query(connection, sql):
    with connection.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall()
        columns = [col[0] for col in cur.description]
    return pd.DataFrame.from_records(rows, columns=columns, coerce_float=True)


# ============================================================
# STEP 2: FETCHING ANALYTICAL DATA
# ============================================================

analytical_query = """
SELECT
    o.order_id,
    o.order_date,
    c.company_name AS customer,
    c.country,
    CONCAT(e.first_name, ' ', e.last_name) AS employee_name,
    cat.category_name,
    p.product_name,
    od.unit_price,
    od.quantity,
    od.discount,
    ROUND((od.unit_price * od.quantity)::numeric, 2) AS gross_revenue,
    ROUND((od.unit_price * od.quantity * od.discount)::numeric, 2) AS discount_amount,
    ROUND((od.unit_price * od.quantity * (1 - od.discount))::numeric, 2) AS net_revenue
FROM orders o
INNER JOIN order_details od ON o.order_id = od.order_id
INNER JOIN products p ON od.product_id = p.product_id
INNER JOIN categories cat ON p.category_id = cat.category_id
INNER JOIN customers c ON o.customer_id = c.customer_id
INNER JOIN employees e ON o.employee_id = e.employee_id
ORDER BY o.order_date;
"""

df = run_query(conn, analytical_query)
conn.close()

# ============================================================
# STEP 3: DATA PREPARATION
# ============================================================

df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
df = df.drop_duplicates()
df = df.dropna(subset=["order_id", "order_date", "product_name", "net_revenue"])
df["order_year"] = df["order_date"].dt.year.astype(str)
df["order_month"] = df["order_date"].dt.to_period("M").astype(str)

records_df = df[[
    "order_id", "order_year", "order_month", "customer", "country",
    "employee_name", "category_name", "product_name", "quantity",
    "discount", "discount_amount", "net_revenue"
]].copy()

records_df["net_revenue"] = records_df["net_revenue"].astype(float)
records_df["discount_amount"] = records_df["discount_amount"].astype(float)
records_df["discount"] = records_df["discount"].astype(float)
records_df["quantity"] = records_df["quantity"].astype(int)

raw_json = records_df.to_json(orient="records")

years_list = sorted(df["order_year"].unique().tolist())
categories_list = sorted(df["category_name"].unique().tolist())
countries_list = sorted(df["country"].unique().tolist())

years_options = "\n".join([f'<option value="{y}">{y}</option>' for y in years_list])
categories_options = "\n".join([f'<option value="{c}">{c}</option>' for c in categories_list])
countries_options = "\n".join([f'<option value="{c}">{c}</option>' for c in countries_list])

# ============================================================
# STEP 4: GENERATING INTERACTIVE DASHBOARD HTML
# ============================================================

html_template = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Northwind Executive Analytics Dashboard</title>
<script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #0f172a;
    --card: #1e293b;
    --card-hover: #26354d;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent-2: #818cf8;
    --accent-3: #34d399;
  }

  * { box-sizing: border-box; margin: 0; padding: 0; }

  body {
    font-family: 'Inter', sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 24px;
    line-height: 1.5;
  }

  .dashboard {
    max-width: 1400px;
    margin: 0 auto;
  }

  .header {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 20px;
    background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 24px 28px;
    margin-bottom: 24px;
    box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.4);
  }

  .header-title h1 {
    font-size: 26px;
    font-weight: 800;
    background: linear-gradient(90deg, #38bdf8, #818cf8, #34d399);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }

  .header-title p {
    color: var(--muted);
    font-size: 14px;
    margin-top: 4px;
  }

  .filters {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
  }

  .filter-group {
    display: flex;
    flex-direction: column;
    gap: 4px;
  }

  .filter-group label {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    color: var(--muted);
    font-weight: 600;
  }

  select, .reset-btn {
    background: #0f172a;
    color: var(--text);
    border: 1px solid var(--border);
    padding: 10px 14px;
    border-radius: 10px;
    font-family: inherit;
    font-size: 13px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s ease;
    outline: none;
  }

  select:hover, select:focus {
    border-color: var(--accent);
    box-shadow: 0 0 0 3px rgba(56, 189, 248, 0.15);
  }

  .reset-btn {
    background: linear-gradient(135deg, #38bdf8, #818cf8);
    color: #0f172a;
    font-weight: 700;
    border: none;
    margin-top: 18px;
  }

  .reset-btn:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 18px rgba(56, 189, 248, 0.35);
  }

  .kpi-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 18px;
    margin-bottom: 24px;
  }

  .kpi-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px 22px;
    position: relative;
    overflow: hidden;
    transition: transform 0.25s ease, border-color 0.25s ease, box-shadow 0.25s ease;
  }

  .kpi-card:hover {
    transform: translateY(-4px);
    border-color: var(--accent);
    box-shadow: 0 12px 24px -8px rgba(0, 0, 0, 0.5);
  }

  .kpi-card::before {
    content: "";
    position: absolute;
    top: 0; left: 0; right: 0;
    height: 4px;
    background: var(--kpi-color, var(--accent));
  }

  .kpi-label {
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.7px;
    color: var(--muted);
    font-weight: 600;
  }

  .kpi-value {
    font-size: 28px;
    font-weight: 800;
    margin-top: 8px;
  }

  .kpi-sub {
    font-size: 12px;
    color: var(--kpi-color, var(--accent));
    margin-top: 6px;
    font-weight: 500;
  }

  .insights-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 14px;
    margin-bottom: 24px;
  }

  .insight-pill {
    background: rgba(30, 41, 59, 0.8);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 14px 16px;
    transition: all 0.2s ease;
  }

  .insight-pill:hover {
    border-color: var(--accent-2);
    background: var(--card-hover);
  }

  .insight-tag {
    font-size: 11px;
    color: var(--accent);
    font-weight: 700;
    text-transform: uppercase;
  }

  .insight-main {
    font-size: 15px;
    font-weight: 700;
    margin-top: 4px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .insight-detail {
    font-size: 12px;
    color: var(--muted);
    margin-top: 2px;
  }

  .charts-row-2 {
    display: grid;
    grid-template-columns: 1.4fr 1fr;
    gap: 20px;
    margin-bottom: 20px;
  }

  .charts-row-equal {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 20px;
    margin-bottom: 24px;
  }

  .chart-card, .table-card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px;
    box-shadow: 0 8px 20px -6px rgba(0, 0, 0, 0.35);
  }

  .chart-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;
  }

  .chart-title {
    font-size: 16px;
    font-weight: 700;
  }

  .chart-badge {
    font-size: 11px;
    padding: 4px 10px;
    border-radius: 999px;
    background: rgba(56, 189, 248, 0.12);
    color: var(--accent);
    font-weight: 600;
  }

  .chart-container {
    width: 100%;
    height: 360px;
  }

  .table-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    margin-bottom: 16px;
  }

  .search-input {
    background: #0f172a;
    border: 1px solid var(--border);
    color: var(--text);
    padding: 10px 14px;
    border-radius: 10px;
    font-size: 13px;
    width: 240px;
    outline: none;
  }

  .search-input:focus {
    border-color: var(--accent);
  }

  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13px;
  }

  th {
    text-align: left;
    padding: 12px 14px;
    background: #0f172a;
    color: var(--muted);
    font-weight: 600;
    text-transform: uppercase;
    font-size: 11px;
    border-bottom: 1px solid var(--border);
  }

  td {
    padding: 12px 14px;
    border-bottom: 1px solid rgba(51, 65, 85, 0.5);
  }

  tr:hover td {
    background: rgba(56, 189, 248, 0.06);
  }

  .badge-cat {
    padding: 3px 9px;
    border-radius: 6px;
    font-size: 11px;
    font-weight: 600;
    background: rgba(129, 140, 248, 0.15);
    color: #a5b4fc;
  }

  @media (max-width: 1100px) {
    .kpi-grid { grid-template-columns: repeat(2, 1fr); }
    .insights-grid { grid-template-columns: repeat(2, 1fr); }
    .charts-row-2, .charts-row-equal { grid-template-columns: 1fr; }
  }
</style>
</head>
<body>

<div class="dashboard">

  <div class="header">
    <div class="header-title">
      <h1>Northwind Executive Sales Dashboard</h1>
      <p>Interactive PostgreSQL Analytics • Filter dynamically by Year, Category, or Country</p>
    </div>

    <div class="filters">
      <div class="filter-group">
        <label>Year</label>
        <select id="yearFilter">
          <option value="ALL">All Years</option>
          __YEARS_OPTIONS__
        </select>
      </div>

      <div class="filter-group">
        <label>Category</label>
        <select id="categoryFilter">
          <option value="ALL">All Categories</option>
          __CATEGORIES_OPTIONS__
        </select>
      </div>

      <div class="filter-group">
        <label>Country</label>
        <select id="countryFilter">
          <option value="ALL">All Countries</option>
          __COUNTRIES_OPTIONS__
        </select>
      </div>

      <button class="reset-btn" onclick="resetFilters()">Reset Filters</button>
    </div>
  </div>

  <div class="kpi-grid">
    <div class="kpi-card" style="--kpi-color: #38bdf8;">
      <div class="kpi-label">Total Net Revenue</div>
      <div class="kpi-value" id="kpiRevenue">$0</div>
      <div class="kpi-sub">After applied discounts</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #818cf8;">
      <div class="kpi-label">Total Orders</div>
      <div class="kpi-value" id="kpiOrders">0</div>
      <div class="kpi-sub">Unique completed orders</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #34d399;">
      <div class="kpi-label">Avg Order Value</div>
      <div class="kpi-value" id="kpiAOV">$0</div>
      <div class="kpi-sub">Revenue per order</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #fbbf24;">
      <div class="kpi-label">Total Units Sold</div>
      <div class="kpi-value" id="kpiUnits">0</div>
      <div class="kpi-sub">Total item quantities</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #a78bfa;">
      <div class="kpi-label">Active Customers</div>
      <div class="kpi-value" id="kpiCustomers">0</div>
      <div class="kpi-sub">Distinct companies</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #2dd4bf;">
      <div class="kpi-label">Products Sold</div>
      <div class="kpi-value" id="kpiProducts">0</div>
      <div class="kpi-sub">Active SKU catalog</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #fb7185;">
      <div class="kpi-label">Total Discounts</div>
      <div class="kpi-value" id="kpiDiscounts">$0</div>
      <div class="kpi-sub">Promotional deductions</div>
    </div>
    <div class="kpi-card" style="--kpi-color: #f472b6;">
      <div class="kpi-label">Avg Discount Rate</div>
      <div class="kpi-value" id="kpiAvgDiscount">0%</div>
      <div class="kpi-sub">Mean line discount</div>
    </div>
  </div>

  <div class="insights-grid">
    <div class="insight-pill">
      <div class="insight-tag">Top Category</div>
      <div class="insight-main" id="insCategory">-</div>
      <div class="insight-detail" id="insCategoryVal">$0</div>
    </div>
    <div class="insight-pill">
      <div class="insight-tag">Leading Country</div>
      <div class="insight-main" id="insCountry">-</div>
      <div class="insight-detail" id="insCountryVal">$0</div>
    </div>
    <div class="insight-pill">
      <div class="insight-tag">Top Sales Rep</div>
      <div class="insight-main" id="insEmployee">-</div>
      <div class="insight-detail" id="insEmployeeVal">$0</div>
    </div>
    <div class="insight-pill">
      <div class="insight-tag">Best Product</div>
      <div class="insight-main" id="insProduct">-</div>
      <div class="insight-detail" id="insProductVal">$0</div>
    </div>
    <div class="insight-pill">
      <div class="insight-tag">Peak Month</div>
      <div class="insight-main" id="insMonth">-</div>
      <div class="insight-detail" id="insMonthVal">$0</div>
    </div>
  </div>

  <div class="charts-row-2">
    <div class="chart-card">
      <div class="chart-header">
        <div class="chart-title">Monthly Revenue Trend</div>
        <span class="chart-badge">Interactive Area</span>
      </div>
      <div id="monthlyChart" class="chart-container"></div>
    </div>

    <div class="chart-card">
      <div class="chart-header">
        <div class="chart-title">Revenue Share by Category</div>
        <span class="chart-badge">Donut Breakdown</span>
      </div>
      <div id="categoryChart" class="chart-container"></div>
    </div>
  </div>

  <div class="charts-row-equal">
    <div class="chart-card">
      <div class="chart-header">
        <div class="chart-title">Top 10 Products by Net Revenue</div>
        <span class="chart-badge">Horizontal Bar</span>
      </div>
      <div id="productChart" class="chart-container"></div>
    </div>

    <div class="chart-card">
      <div class="chart-header">
        <div class="chart-title">Employee Sales Performance</div>
        <span class="chart-badge">Revenue by Rep</span>
      </div>
      <div id="employeeChart" class="chart-container"></div>
    </div>
  </div>

  <div class="charts-row-equal">
    <div class="chart-card">
      <div class="chart-header">
        <div class="chart-title">Top 10 Countries by Revenue</div>
        <span class="chart-badge">Geographic Breakdown</span>
      </div>
      <div id="countryChart" class="chart-container"></div>
    </div>

    <div class="table-card">
      <div class="table-top">
        <div class="chart-title">Top Performing Products Table</div>
        <input type="text" id="tableSearch" class="search-input" placeholder="Search product or category..." onkeyup="renderTable()">
      </div>
      <table>
        <thead>
          <tr>
            <th>Product Name</th>
            <th>Category</th>
            <th>Units Sold</th>
            <th>Net Revenue</th>
          </tr>
        </thead>
        <tbody id="productsTableBody"></tbody>
      </table>
    </div>
  </div>

</div>

<script>
  const RAW_DATA = __RAW_JSON__;
  let currentProductRows = [];

  const fmtCurrency = (num) => "$" + num.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const fmtInt = (num) => Math.round(num).toLocaleString("en-US");

  const palette = ["#38bdf8", "#818cf8", "#34d399", "#fbbf24", "#fb7185", "#a78bfa", "#2dd4bf", "#f97316", "#60a5fa", "#e879f9"];

  const baseLayout = {
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "rgba(0,0,0,0)",
    font: { family: "Inter, sans-serif", color: "#cbd5e1", size: 12 },
    margin: { t: 20, r: 20, b: 45, l: 55 },
    hoverlabel: { bgcolor: "#0f172a", bordercolor: "#38bdf8", font: { color: "#f8fafc", size: 13 } }
  };

  const plotConfig = { responsive: true, displaylogo: false, modeBarButtonsToRemove: ["lasso2d", "select2d"] };

  function getFilteredData() {
    const y = document.getElementById("yearFilter").value;
    const c = document.getElementById("categoryFilter").value;
    const co = document.getElementById("countryFilter").value;

    return RAW_DATA.filter(d =>
      (y === "ALL" || d.order_year === y) &&
      (c === "ALL" || d.category_name === c) &&
      (co === "ALL" || d.country === co)
    );
  }

  function groupBySum(data, key, valKey) {
    const map = {};
    data.forEach(d => {
      const k = d[key];
      map[k] = (map[k] || 0) + d[valKey];
    });
    return Object.entries(map).map(([k, v]) => ({ key: k, val: v }));
  }

  function updateDashboard() {
    const data = getFilteredData();

    const totalRev = data.reduce((s, d) => s + d.net_revenue, 0);
    const uniqueOrders = new Set(data.map(d => d.order_id)).size;
    const uniqueCustomers = new Set(data.map(d => d.customer)).size;
    const uniqueProducts = new Set(data.map(d => d.product_name)).size;
    const totalUnits = data.reduce((s, d) => s + d.quantity, 0);
    const totalDisc = data.reduce((s, d) => s + d.discount_amount, 0);
    const aov = uniqueOrders > 0 ? totalRev / uniqueOrders : 0;
    const avgDisc = data.length > 0 ? (data.reduce((s, d) => s + d.discount, 0) / data.length) * 100 : 0;

    document.getElementById("kpiRevenue").textContent = fmtCurrency(totalRev);
    document.getElementById("kpiOrders").textContent = fmtInt(uniqueOrders);
    document.getElementById("kpiAOV").textContent = fmtCurrency(aov);
    document.getElementById("kpiUnits").textContent = fmtInt(totalUnits);
    document.getElementById("kpiCustomers").textContent = fmtInt(uniqueCustomers);
    document.getElementById("kpiProducts").textContent = fmtInt(uniqueProducts);
    document.getElementById("kpiDiscounts").textContent = fmtCurrency(totalDisc);
    document.getElementById("kpiAvgDiscount").textContent = avgDisc.toFixed(2) + "%";

    const byMonth = groupBySum(data, "order_month", "net_revenue").sort((a, b) => a.key.localeCompare(b.key));
    const byCategory = groupBySum(data, "category_name", "net_revenue").sort((a, b) => b.val - a.val);
    const byCountry = groupBySum(data, "country", "net_revenue").sort((a, b) => b.val - a.val);
    const byEmployee = groupBySum(data, "employee_name", "net_revenue").sort((a, b) => b.val - a.val);
    const byProduct = groupBySum(data, "product_name", "net_revenue").sort((a, b) => b.val - a.val);

    const setInsight = (idMain, idVal, arr) => {
      if (arr.length > 0) {
        document.getElementById(idMain).textContent = arr[0].key;
        document.getElementById(idVal).textContent = fmtCurrency(arr[0].val);
      } else {
        document.getElementById(idMain).textContent = "N/A";
        document.getElementById(idVal).textContent = "$0.00";
      }
    };

    setInsight("insCategory", "insCategoryVal", byCategory);
    setInsight("insCountry", "insCountryVal", byCountry);
    setInsight("insEmployee", "insEmployeeVal", byEmployee);
    setInsight("insProduct", "insProductVal", byProduct);

    const bestMonth = [...byMonth].sort((a, b) => b.val - a.val);
    setInsight("insMonth", "insMonthVal", bestMonth);

    Plotly.newPlot("monthlyChart", [{
      x: byMonth.map(d => d.key),
      y: byMonth.map(d => d.val),
      type: "scatter",
      mode: "lines+markers",
      fill: "tozeroy",
      fillcolor: "rgba(56, 189, 248, 0.14)",
      line: { color: "#38bdf8", width: 3, shape: "spline" },
      marker: { size: 7, color: "#818cf8", line: { color: "#0f172a", width: 1.5 } },
      hovertemplate: "<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>"
    }], {
      ...baseLayout,
      xaxis: { gridcolor: "#1e293b", tickangle: -35 },
      yaxis: { gridcolor: "#334155", tickprefix: "$" }
    }, plotConfig);

    Plotly.newPlot("categoryChart", [{
      labels: byCategory.map(d => d.key),
      values: byCategory.map(d => d.val),
      type: "pie",
      hole: 0.55,
      marker: { colors: palette, line: { color: "#1e293b", width: 2 } },
      textinfo: "percent",
      textposition: "inside",
      hovertemplate: "<b>%{label}</b><br>Revenue: $%{value:,.2f}<br>Share: %{percent}<extra></extra>"
    }], {
      ...baseLayout,
      margin: { t: 15, r: 15, b: 15, l: 15 },
      showlegend: true,
      legend: { orientation: "v", x: 1, y: 0.5, font: { size: 11 } }
    }, plotConfig);

    const top10Prod = byProduct.slice(0, 10).reverse();
    Plotly.newPlot("productChart", [{
      x: top10Prod.map(d => d.val),
      y: top10Prod.map(d => d.key),
      type: "bar",
      orientation: "h",
      marker: {
        color: top10Prod.map((_, i) => palette[i % palette.length]),
        line: { width: 0 }
      },
      hovertemplate: "<b>%{y}</b><br>Net Revenue: $%{x:,.2f}<extra></extra>"
    }], {
      ...baseLayout,
      margin: { t: 15, r: 25, b: 40, l: 165 },
      xaxis: { gridcolor: "#334155", tickprefix: "$" },
      yaxis: { gridcolor: "transparent" }
    }, plotConfig);

    Plotly.newPlot("employeeChart", [{
      x: byEmployee.map(d => d.key),
      y: byEmployee.map(d => d.val),
      type: "bar",
      marker: {
        color: "#818cf8",
        line: { color: "#a5b4fc", width: 1 }
      },
      hovertemplate: "<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>"
    }], {
      ...baseLayout,
      xaxis: { gridcolor: "transparent", tickangle: -25 },
      yaxis: { gridcolor: "#334155", tickprefix: "$" }
    }, plotConfig);

    const top10Countries = byCountry.slice(0, 10);
    Plotly.newPlot("countryChart", [{
      x: top10Countries.map(d => d.key),
      y: top10Countries.map(d => d.val),
      type: "bar",
      marker: { color: "#34d399" },
      hovertemplate: "<b>%{x}</b><br>Revenue: $%{y:,.2f}<extra></extra>"
    }], {
      ...baseLayout,
      xaxis: { gridcolor: "transparent", tickangle: -25 },
      yaxis: { gridcolor: "#334155", tickprefix: "$" }
    }, plotConfig);

    const prodStats = {};
    data.forEach(d => {
      if (!prodStats[d.product_name]) {
        prodStats[d.product_name] = { name: d.product_name, cat: d.category_name, units: 0, rev: 0 };
      }
      prodStats[d.product_name].units += d.quantity;
      prodStats[d.product_name].rev += d.net_revenue;
    });
    currentProductRows = Object.values(prodStats).sort((a, b) => b.rev - a.rev);
    renderTable();
  }

  function renderTable() {
    const q = document.getElementById("tableSearch").value.toLowerCase();
    const tbody = document.getElementById("productsTableBody");
    const filtered = currentProductRows
      .filter(r => r.name.toLowerCase().includes(q) || r.cat.toLowerCase().includes(q))
      .slice(0, 10);

    tbody.innerHTML = filtered.map(r => `
      <tr>
        <td><strong>${r.name}</strong></td>
        <td><span class="badge-cat">${r.cat}</span></td>
        <td>${fmtInt(r.units)}</td>
        <td><strong>${fmtCurrency(r.rev)}</strong></td>
      </tr>
    `).join("");
  }

  function resetFilters() {
    document.getElementById("yearFilter").value = "ALL";
    document.getElementById("categoryFilter").value = "ALL";
    document.getElementById("countryFilter").value = "ALL";
    document.getElementById("tableSearch").value = "";
    updateDashboard();
  }

  document.getElementById("yearFilter").addEventListener("change", updateDashboard);
  document.getElementById("categoryFilter").addEventListener("change", updateDashboard);
  document.getElementById("countryFilter").addEventListener("change", updateDashboard);

  updateDashboard();
</script>

</body>
</html>
"""

html_content = (
    html_template
    .replace("__YEARS_OPTIONS__", years_options)
    .replace("__CATEGORIES_OPTIONS__", categories_options)
    .replace("__COUNTRIES_OPTIONS__", countries_options)
    .replace("__RAW_JSON__", raw_json)
)

report_filename = "northwind_report.html"
with open(report_filename, "w", encoding="utf-8") as f:
    f.write(html_content)

print("DASHBOARD GENERATED SUCCESSFULLY:", report_filename)