# Demo Video Prompt for Antigravity — Sales Performance Dashboard

Use this prompt directly inside **Antigravity** (or a video/screencast generator workflow) to produce a crisp, executive 90-second product walkthrough video of the **Sales Performance Dashboard**.

---

## Master Antigravity Video / Walkthrough Prompt

> **Title:** Sales Performance Dashboard — End-to-End Retail & E-Commerce Analytics Pipeline  
> **Duration:** 90 seconds | **Aspect Ratio:** 16:9 (1920×1080) | **Tone:** Modern enterprise data engineering & executive BI showcase  
> **Color Palette:** Deep Navy (`#0F4C81`), Teal (`#1B998B`), Warm Coral (`#E86A33`), Crisp Off-White (`#F4F6F9`)
>
> **Scene 1 (0:00–0:15) — The Business Challenge & Architecture:**  
> Open on a clean animated architecture diagram transitioning from raw Kaggle retail CSV files into Python (`pandas`), Oracle SQL Star Schema, and Power BI. Display bold kinetic typography: *"5,062 Raw Retail Transactions → 100% Reconciled Executive Insights"*. Briefly call out real-world dirty data defects: duplicate exports, negative amounts, null regions/customers, and inconsistent currency/date strings.
>
> **Scene 2 (0:15–0:32) — Python `pandas` Cleaning & Quarantine Audit:**  
> Show terminal/notebook split-screen running `src/clean_sales_data.py` and `pytest -v` (7/7 tests passing). Highlight animated counters showing: `18` exact duplicates quarantined, `44` unrecoverable error rows isolated, `15` currency strings & `12` non-ISO dates recovered, and `5,000` clean rows emitted into 6 Star Schema tables (`FACT_SALES` + 5 dimensions).
>
> **Scene 3 (0:32–0:50) — Oracle SQL Star Schema & Window Functions:**  
> Smooth zoom into `sql/ddl/01_create_star_schema.sql` and `sql/views/03_analytical_views.sql`, highlighting the ER Star Schema (`FACT_SALES` joined to `DIM_DATE`, `DIM_PRODUCT`, `DIM_GEOGRAPHY`, `DIM_CHANNEL`, `DIM_CUSTOMER`) and Oracle window functions (`RANK() OVER`, `LAG() OVER`, `ROLLUP`). Flash the reconciliation badge: `CSV vs. SQL vs. Power BI Variance = 0.0000% (Within ±0.1%)`.
>
> **Scene 4 (0:50–1:15) — Interactive Power BI Dashboard & Slicers:**  
> Showcase `powerbi/dashboard_preview.html` / Power BI Dashboard in full-screen dark-navy header layout. Pan smoothly across the 6 KPI cards: **Total Sales ($4,069,385.90)**, **Total Profit ($883,971.04)**, **Profit Margin (21.72%)**, **Total Orders (5,000)**, **AOV ($813.88)**, and **Units Sold (10,839)**. Click the **Region Slicer (`East`)**, **Category Slicer (`Electronics`)**, and **Sales Channel Slicer (`E-Commerce`)** in real time, showing the Monthly Revenue Trend line chart, Top 10 Products bar chart (led by `LG C4 42" OLED Display`), and Regional Performance table dynamically filtering.
>
> **Scene 5 (1:15–1:30) — Executive Takeaways & Call to Action:**  
> Display key insights overlay: *"East leads at 31.4% share • E-Commerce drives 52.8% of revenue • Peak holiday month 2025-12 ($225.2K)"*. Close on the GitHub repository structure and project title card: **"Sales Performance Dashboard — Python · Oracle SQL · Power BI"**.

---

## Optional Antigravity Browser Subagent Demo Script

If you want Antigravity's browser/screen agent to record or walk through the live local dashboard preview (`powerbi/dashboard_preview.html`), use:

```text
Open powerbi/dashboard_preview.html in the browser.
1. Capture the initial unfiltered state showing all 6 KPI cards ($4,069,385.90 Total Sales) and the Top 10 Products chart.
2. Select "East" in the Region Slicer and pause 2 seconds so the updated KPIs and Monthly Trend render.
3. Reset Region to "All Regions", select "Electronics" in Category Slicer and "E-Commerce" in Sales Channel Slicer, and capture the filtered view.
```
