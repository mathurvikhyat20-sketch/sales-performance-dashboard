# Demo Video Prompt for Antigravity — Sales Performance Dashboard

Use this prompt inside **Antigravity** to produce an executive 90-second walkthrough video of the **Sales Performance Dashboard** (`retail_customer_sales_dataset.csv`).

---

## Master Antigravity Video / Walkthrough Prompt

> **Title:** Sales Performance Dashboard — End-to-End Retail & E-Commerce Analytics Pipeline  
> **Duration:** 90 seconds | **Aspect Ratio:** 16:9 (1920×1080) | **Tone:** Modern enterprise data engineering & executive BI showcase  
> **Color Palette:** Deep Navy (`#0F4C81`), Teal (`#1B998B`), Warm Coral (`#E86A33`), Crisp Off-White (`#F4F6F9`)
>
> **Scene 1 (0:00–0:15) — Challenge & Architecture:**  
> Animate data flowing from `retail_customer_sales_dataset.csv` (`7,084` raw rows across 24 columns) through Python (`pandas`), Oracle SQL Star Schema, and Power BI. Call out real dirty-data anomalies: `84` duplicate transactions, `Sth`/`Nort` region typos, `483` mixed-format order dates, `77` invalid/blank discounts, and `146` outlier/missing customer ages.
>
> **Scene 2 (0:15–0:32) — Python `pandas` Cleaning & QA:**  
> Show terminal running `src/clean_sales_data.py` and `pytest -v` (`5/5` passing). Highlight `7,000` clean rows conserved (`7,000 + 84 = 7,084`) and emitted into `FACT_SALES` + 5 dimensions (`1,576` customers, `25` products, `48` cities across 16 Indian states).
>
> **Scene 3 (0:32–0:50) — Oracle SQL Star Schema & Reconciliation:**  
> Highlight `sql/ddl/01_create_star_schema.sql` and `sql/views/03_analytical_views.sql` (`RANK() OVER`, `LAG() OVER`, `GROUP BY ROLLUP`). Flash the reconciliation badge: `CSV vs. SQL vs. Power BI Variance = 0.0000% (<= 0.1%)`.
>
> **Scene 4 (0:50–1:15) — Power BI Dashboard & Interactive Slicers:**  
> Pan across the 6 KPI cards: **Total Sales (`₹76,731,189.27`)**, **Total Profit (`₹25,127,882.66`)**, **Profit Margin (`32.75%`)**, **Transactions (`7,000`)**, **AOV (`₹10,961.60`)**, and **Units Sold (`21,068`)**. Click **Region Slicer (`East`)**, **Category Slicer (`Electronics`)**, and **Delivery Mode Slicer (`Standard`)**, showing Monthly Trend (`2024-10` peak) and Top 10 Products led by **LED Monitor (`₹7.86M`)**.
>
> **Scene 5 (1:15–1:30) — Strategic Insights:**  
> Close on key findings: *"East leads at 26.09% share • Electronics + Furniture drive 83.0% of revenue • Standard delivery accounts for 61.25% • 12.57% return rate opportunity"*.
