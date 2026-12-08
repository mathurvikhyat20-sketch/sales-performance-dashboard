"""
Generate a self-contained interactive HTML dashboard preview (powerbi/dashboard_preview.html)
directly from the reconciled Star Schema CSVs in data/cleaned/.

Includes:
- 4 interactive slicers (Region, Category, Sales Channel, Year)
- 6 executive KPI cards (Total Sales, Total Profit, Profit Margin %, Total Orders, AOV, Total Units)
- Monthly Sales Trend SVG chart
- Top 10 Products bar chart
- Regional Sales & Margin breakdown
- Category -> Sub-Category drill-down table
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


def build_html_preview(cleaned_dir: Path, out_html: Path) -> None:
    fact = pd.read_csv(cleaned_dir / "fact_sales.csv")
    dim_date = pd.read_csv(cleaned_dir / "dim_date.csv")
    dim_prod = pd.read_csv(cleaned_dir / "dim_product.csv")
    dim_geo = pd.read_csv(cleaned_dir / "dim_geography.csv")
    dim_chan = pd.read_csv(cleaned_dir / "dim_channel.csv")

    merged = (
        fact.merge(dim_date[["date_key", "year_num", "year_month"]], on="date_key")
        .merge(dim_prod[["product_key", "product_id", "product_name", "category", "sub_category"]], on="product_key")
        .merge(dim_geo[["geography_key", "region", "state"]], on="geography_key")
        .merge(dim_chan[["channel_key", "channel_name"]], on="channel_key")
    )

    # Pre-aggregate to compact granularity (year, year_month, region, category, sub_category, channel_name, product_name)
    agg = (
        merged.groupby(
            ["year_num", "year_month", "region", "category", "sub_category", "channel_name", "product_name"],
            as_index=False,
        )
        .agg(
            sales=("sales_amount", "sum"),
            profit=("profit_amount", "sum"),
            qty=("quantity", "sum"),
            orders=("order_id", "nunique"),
        )
    )
    agg["sales"] = agg["sales"].round(2)
    agg["profit"] = agg["profit"].round(2)

    records_json = agg.to_json(orient="records")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Sales Performance Dashboard — Retail &amp; E-Commerce</title>
<style>
  :root {{
    --bg: #f4f6f9;
    --card: #ffffff;
    --border: #e2e8f0;
    --navy: #0f4c81;
    --teal: #1b998b;
    --amber: #e86a33;
    --text: #1e293b;
    --muted: #64748b;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    padding: 20px;
  }}
  .header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    background: linear-gradient(135deg, #0f4c81 0%, #163a5f 100%);
    color: #fff;
    padding: 18px 24px;
    border-radius: 12px;
    margin-bottom: 16px;
  }}
  .header h1 {{ margin: 0; font-size: 22px; }}
  .header p {{ margin: 4px 0 0; font-size: 13px; opacity: 0.88; }}
  .badge {{
    background: rgba(255,255,255,0.16);
    padding: 6px 12px;
    border-radius: 999px;
    font-size: 12px;
    font-weight: 600;
  }}
  .slicers {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }}
  .slicer-box {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 10px 14px;
  }}
  .slicer-box label {{
    display: block;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 6px;
  }}
  .slicer-box select {{
    width: 100%;
    padding: 7px 10px;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    font-size: 13px;
    background: #fff;
  }}
  .kpis {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 12px;
    margin-bottom: 16px;
  }}
  .kpi {{
    background: var(--card);
    border: 1px solid var(--border);
    border-top: 4px solid var(--navy);
    border-radius: 10px;
    padding: 14px 16px;
  }}
  .kpi:nth-child(2) {{ border-top-color: var(--teal); }}
  .kpi:nth-child(3) {{ border-top-color: #2e8b57; }}
  .kpi:nth-child(4) {{ border-top-color: var(--amber); }}
  .kpi:nth-child(5) {{ border-top-color: #6b5b95; }}
  .kpi:nth-child(6) {{ border-top-color: #f4b942; }}
  .kpi-title {{ font-size: 12px; color: var(--muted); font-weight: 600; }}
  .kpi-val {{ font-size: 24px; font-weight: 700; margin-top: 6px; }}
  .grid-2 {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
    gap: 16px;
    margin-bottom: 16px;
  }}
  .panel {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 16px 18px;
  }}
  .panel h2 {{
    margin: 0 0 12px;
    font-size: 15px;
    color: var(--navy);
  }}
  .bar-row {{
    display: grid;
    grid-template-columns: 200px 1fr 90px;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
    font-size: 12.5px;
  }}
  .bar-track {{
    background: #eef2f7;
    border-radius: 6px;
    height: 16px;
    overflow: hidden;
  }}
  .bar-fill {{
    height: 100%;
    background: linear-gradient(90deg, #0f4c81, #1b998b);
    border-radius: 6px;
  }}
  .bar-val {{ text-align: right; font-weight: 600; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--border); text-align: left; }}
  th {{ background: #f8fafc; color: var(--muted); font-size: 11px; text-transform: uppercase; }}
  td.num, th.num {{ text-align: right; }}
  svg {{ width: 100%; height: 220px; display: block; }}
</style>
</head>
<body>
  <div class="header">
    <div>
      <h1>Sales Performance Dashboard</h1>
      <p>Retail &amp; E-Commerce Star Schema &bull; Reconciled CSV / Oracle SQL / Power BI Model</p>
    </div>
    <div class="badge" id="reconBadge">Reconciled Model</div>
  </div>

  <div class="slicers">
    <div class="slicer-box">
      <label for="sRegion">Region Slicer</label>
      <select id="sRegion"><option value="ALL">All Regions</option></select>
    </div>
    <div class="slicer-box">
      <label for="sCategory">Category Slicer</label>
      <select id="sCategory"><option value="ALL">All Categories</option></select>
    </div>
    <div class="slicer-box">
      <label for="sChannel">Sales Channel Slicer</label>
      <select id="sChannel"><option value="ALL">All Channels</option></select>
    </div>
    <div class="slicer-box">
      <label for="sYear">Year Slicer</label>
      <select id="sYear"><option value="ALL">All Years</option></select>
    </div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="kpi-title">Total Sales</div><div class="kpi-val" id="kSales">$0</div></div>
    <div class="kpi"><div class="kpi-title">Total Profit</div><div class="kpi-val" id="kProfit">$0</div></div>
    <div class="kpi"><div class="kpi-title">Profit Margin %</div><div class="kpi-val" id="kMargin">0%</div></div>
    <div class="kpi"><div class="kpi-title">Total Orders</div><div class="kpi-val" id="kOrders">0</div></div>
    <div class="kpi"><div class="kpi-title">Average Order Value</div><div class="kpi-val" id="kAOV">$0</div></div>
    <div class="kpi"><div class="kpi-title">Total Units Sold</div><div class="kpi-val" id="kUnits">0</div></div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Monthly Sales Trend (YYYY-MM)</h2>
      <svg id="trendSvg" viewBox="0 0 640 220"></svg>
    </div>
    <div class="panel">
      <h2>Top 10 Products by Total Sales</h2>
      <div id="top10Container"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="panel">
      <h2>Regional Performance Breakdown</h2>
      <table>
        <thead><tr><th>Region</th><th class="num">Total Sales</th><th class="num">Total Profit</th><th class="num">Margin %</th><th class="num">Units</th></tr></thead>
        <tbody id="regionTable"></tbody>
      </table>
    </div>
    <div class="panel">
      <h2>Category &amp; Sub-Category Breakdown</h2>
      <table>
        <thead><tr><th>Category &rarr; Sub-Category</th><th class="num">Total Sales</th><th class="num">Total Profit</th><th class="num">Margin %</th></tr></thead>
        <tbody id="catTable"></tbody>
      </table>
    </div>
  </div>

<script>
const DATA = {records_json};

function fmtCurrency(n) {{
  return '$' + n.toLocaleString('en-US', {{ minimumFractionDigits: 2, maximumFractionDigits: 2 }});
}}

function populateSelect(id, values) {{
  const sel = document.getElementById(id);
  values.sort().forEach(v => {{
    const opt = document.createElement('option');
    opt.value = v;
    opt.textContent = v;
    sel.appendChild(opt);
  }});
}}

populateSelect('sRegion', [...new Set(DATA.map(d => d.region))]);
populateSelect('sCategory', [...new Set(DATA.map(d => d.category))]);
populateSelect('sChannel', [...new Set(DATA.map(d => d.channel_name))]);
populateSelect('sYear', [...new Set(DATA.map(d => String(d.year_num)))]);

function render() {{
  const r = document.getElementById('sRegion').value;
  const c = document.getElementById('sCategory').value;
  const ch = document.getElementById('sChannel').value;
  const y = document.getElementById('sYear').value;

  const filtered = DATA.filter(d =>
    (r === 'ALL' || d.region === r) &&
    (c === 'ALL' || d.category === c) &&
    (ch === 'ALL' || d.channel_name === ch) &&
    (y === 'ALL' || String(d.year_num) === y)
  );

  const totalSales = filtered.reduce((s, d) => s + d.sales, 0);
  const totalProfit = filtered.reduce((s, d) => s + d.profit, 0);
  const totalUnits = filtered.reduce((s, d) => s + d.qty, 0);
  const totalOrders = filtered.reduce((s, d) => s + d.orders, 0);
  const margin = totalSales ? (totalProfit / totalSales * 100) : 0;
  const aov = totalOrders ? (totalSales / totalOrders) : 0;

  document.getElementById('kSales').textContent = fmtCurrency(totalSales);
  document.getElementById('kProfit').textContent = fmtCurrency(totalProfit);
  document.getElementById('kMargin').textContent = margin.toFixed(2) + '%';
  document.getElementById('kOrders').textContent = totalOrders.toLocaleString();
  document.getElementById('kAOV').textContent = fmtCurrency(aov);
  document.getElementById('kUnits').textContent = totalUnits.toLocaleString();

  // Monthly Trend
  const monthMap = new Map();
  filtered.forEach(d => monthMap.set(d.year_month, (monthMap.get(d.year_month) || 0) + d.sales));
  const months = [...monthMap.entries()].sort((a, b) => a[0].localeCompare(b[0]));
  const svg = document.getElementById('trendSvg');
  if (months.length > 0) {{
    const maxVal = Math.max(...months.map(m => m[1]), 1);
    const padL = 55, padR = 16, padT = 18, padB = 34;
    const w = 640 - padL - padR, h = 220 - padT - padB;
    const pts = months.map((m, i) => {{
      const x = padL + (months.length === 1 ? w / 2 : (i / (months.length - 1)) * w);
      const yPos = padT + h - (m[1] / maxVal) * h;
      return [x, yPos, m[0], m[1]];
    }});
    const poly = pts.map(p => `${{p[0]}},${{p[1]}}`).join(' ');
    const labels = pts.filter((_, i) => i % Math.max(1, Math.floor(pts.length / 6)) === 0 || i === pts.length - 1);
    svg.innerHTML = `
      <line x1="${{padL}}" y1="${{padT+h}}" x2="${{padL+w}}" y2="${{padT+h}}" stroke="#cbd5e1" />
      <line x1="${{padL}}" y1="${{padT}}" x2="${{padL}}" y2="${{padT+h}}" stroke="#cbd5e1" />
      <text x="${{padL-6}}" y="${{padT+8}}" font-size="10" text-anchor="end" fill="#64748b">$${{Math.round(maxVal/1000)}}k</text>
      <text x="${{padL-6}}" y="${{padT+h}}" font-size="10" text-anchor="end" fill="#64748b">$0</text>
      <polyline fill="none" stroke="#0f4c81" stroke-width="2.5" points="${{poly}}" />
      ${{pts.map(p => `<circle cx="${{p[0]}}" cy="${{p[1]}}" r="3.2" fill="#1b998b"><title>${{p[2]}}: ${{fmtCurrency(p[3])}}</title></circle>`).join('')}}
      ${{labels.map(p => `<text x="${{p[0]}}" y="${{padT+h+16}}" font-size="10" text-anchor="middle" fill="#64748b">${{p[2]}}</text>`).join('')}}
    `;
  }} else {{
    svg.innerHTML = '';
  }}

  // Top 10 Products
  const prodMap = new Map();
  filtered.forEach(d => prodMap.set(d.product_name, (prodMap.get(d.product_name) || 0) + d.sales));
  const top10 = [...prodMap.entries()].sort((a, b) => b[1] - a[1]).slice(0, 10);
  const maxP = top10.length ? top10[0][1] : 1;
  document.getElementById('top10Container').innerHTML = top10.map(([name, val]) => `
    <div class="bar-row">
      <div title="${{name}}" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${{name}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{(val / maxP * 100).toFixed(1)}}%"></div></div>
      <div class="bar-val">${{fmtCurrency(val)}}</div>
    </div>
  `).join('');

  // Region Table
  const regMap = new Map();
  filtered.forEach(d => {{
    const cur = regMap.get(d.region) || {{ sales: 0, profit: 0, qty: 0 }};
    cur.sales += d.sales; cur.profit += d.profit; cur.qty += d.qty;
    regMap.set(d.region, cur);
  }});
  document.getElementById('regionTable').innerHTML = [...regMap.entries()]
    .sort((a, b) => b[1].sales - a[1].sales)
    .map(([reg, v]) => `<tr><td><b>${{reg}}</b></td><td class="num">${{fmtCurrency(v.sales)}}</td><td class="num">${{fmtCurrency(v.profit)}}</td><td class="num">${{(v.sales ? v.profit/v.sales*100 : 0).toFixed(2)}}%</td><td class="num">${{v.qty.toLocaleString()}}</td></tr>`)
    .join('');

  // Category -> Sub-Category Table
  const catMap = new Map();
  filtered.forEach(d => {{
    const key = `${{d.category}} &rarr; ${{d.sub_category}}`;
    const cur = catMap.get(key) || {{ sales: 0, profit: 0 }};
    cur.sales += d.sales; cur.profit += d.profit;
    catMap.set(key, cur);
  }});
  document.getElementById('catTable').innerHTML = [...catMap.entries()]
    .sort((a, b) => b[1].sales - a[1].sales)
    .slice(0, 10)
    .map(([k, v]) => `<tr><td>${{k}}</td><td class="num">${{fmtCurrency(v.sales)}}</td><td class="num">${{fmtCurrency(v.profit)}}</td><td class="num">${{(v.sales ? v.profit/v.sales*100 : 0).toFixed(2)}}%</td></tr>`)
    .join('');
}}

['sRegion', 'sCategory', 'sChannel', 'sYear'].forEach(id =>
  document.getElementById(id).addEventListener('change', render)
);
render();
</script>
</body>
</html>
"""
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(html, encoding="utf-8")


if __name__ == "__main__":
    base = Path(__file__).resolve().parents[1]
    build_html_preview(base / "data" / "cleaned", base / "powerbi" / "dashboard_preview.html")
    print("Generated powerbi/dashboard_preview.html")
