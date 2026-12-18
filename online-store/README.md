# Online Store Analysis: who buys, what sells, and what comes back

**Question:** Where does an online gift retailer's revenue really come from, and which customers and products should it focus on?

**Data:** [UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (CC BY 4.0). 1,067,371 transaction lines from a UK online gift store, Dec 2009 to 9 Dec 2011. Prices are converted from GBP to SAR at 4.82.

## Key numbers

| KPI | Value |
|---|---|
| Revenue | 94.7m SAR |
| Orders | 39,516 |
| Average order value | 2,396 SAR |
| Customers (with ID) | 5,852 |
| Estimated profit (40% margin) | 37.9m SAR |
| Returns | 3.45m SAR (3.65% of sales) |

## Findings

1. **A fifth of the catalogue carries the business.** 1,030 of 4,707 products (21.9%) make 80% of revenue.
2. **Champions are a fifth of customers and two thirds of revenue.** 1,305 customers (22.3%) bring 68.6% of revenue. Together with Loyal customers (16.0%), they bring 84.6%.
3. **At-risk customers are worth saving.** 684 customers (11.7%) who used to buy often have gone quiet, and they brought 9.6% of revenue.
4. **Repeat buying is solid.** 42.4% of new customers buy again within 3 months (4,461 customers, first cohort excluded).
5. **Returns are small but lumpy.** Returns are 3.65% of sales, and the top two are huge orders cancelled almost in full, not a product quality problem.
6. **Timing.** Revenue peaks every November at about 7m SAR, roughly double a summer month, ahead of Christmas. Within the day, sales peak around midday, and there are almost no sales on Saturday. 85.5% of revenue comes from the UK.

## What this means for the store

- Protect stock and visibility for the top 1,030 products before adding new ones.
- Give Champions early access and a loyalty perk, since a small loss there costs more than any other group.
- Run a win-back offer for the 684 at-risk customers.
- Check large orders before shipping, since two cancelled orders drive most of the returns value.
- Build stock and campaigns from September for the November peak, and send emails late morning on weekdays.

## Charts

| | |
|---|---|
| ![Monthly revenue](charts/01_monthly_revenue.png) | ![Top 10 products](charts/02_top10_products.png) |
| ![Pareto](charts/03_pareto_curve.png) | ![RFM segments](charts/04_rfm_segments.png) |
| ![Cohort retention](charts/05_cohort_heatmap.png) | ![Weekday and hour](charts/06_weekday_hour.png) |
| ![Top returns](charts/07_top5_returns.png) | |

## Method

1. **Cleaning (Python, pandas):** removed 34,335 duplicate lines, kept real product codes only, split sales (positive quantity and price) from returns (cancelled invoices). Result: 1,003,214 sales lines and 17,914 return lines. 776,577 sales lines have a customer ID and are used for customer analysis.
2. **SQL (SQLite):** KPIs, Pareto with window functions, returns, and sales by month, weekday and hour. See `sql/queries.sql`.
3. **RFM:** recency, frequency and monetary scores in quintiles, grouped into Champions, Loyal, New / promising, At risk and Hibernating.
4. **Cohorts:** monthly retention by first-purchase month.

## Assumptions and limits

- GBP to SAR at 4.82 (mid-market rate, Dec 2026). The data is from 2009 to 2011, so amounts are for comparison, not today's value.
- Profit uses an assumed 40% margin; the data has no cost figures.
- December 2011 is a partial month (data ends 9 Dec), so its drop in the monthly chart is not a real decline.
- Lines without a customer ID count in revenue but not in customer analysis.
- Revenue is gross sales. The two largest returns (Paper Craft Little Birdie and a ceramic storage jar) were huge orders cancelled almost in full, so those two products rank higher in the product list than their real sales.
- The store barely trades on Saturdays (30 orders in two years), so Saturday is left out of the timing advice.

## How to run

```
pip install pandas matplotlib openpyxl
python analysis.py . data/online_retail_II.xlsx
```

Charts go to `charts/` and result tables to `output/`.
