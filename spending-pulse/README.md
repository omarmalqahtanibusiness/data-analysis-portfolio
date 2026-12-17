# Saudi Spending Pulse: weekly card spending by sector and city

**Question:** How do Saudi consumers spend week to week, which sectors are growing, and how much do payday and National Day move the market? The answers give an online merchant a benchmark to compare its own sales against.

**Data:** Saudi Central Bank (SAMA) [Weekly Points of Sale Transactions](https://www.sama.gov.sa/en-US/Statistics/Indices/pages/pos.aspx) reports, 15 weeks from 23 Aug to 5 Dec 2026 (reports dated 19 Sep, 17 Oct, 14 Nov and 5 Dec 2026). Values and counts are in thousands; values are taken as Saudi riyals (SAR), since the reports give the unit as "thousand" without naming a currency.

**Tools:** Python (pandas, matplotlib), SQL (SQLite).

## Key findings

| Metric | Value |
|---|---|
| Total POS spending, 15 weeks | **215.7 billion SAR** |
| Transactions, 15 weeks | **3.82 billion** |
| Average weekly spending | **14.4 billion SAR** |
| Payday week uplift vs ordinary weeks | **+14.0%** |

1. **Payday drives the weekly cycle.** Payday weeks average 15.8 billion SAR against 13.9 billion in ordinary weeks (+14.0%). The week salaries land is 16% to 31% above the week before it (Sep +23.4%, Oct +30.8%, Nov +15.9%), and spending then falls for three weeks.
2. **Growth is in apparel, dining and jewelry.** Comparing the last 4 weeks (8 Nov to 5 Dec) with the first 4 (23 Aug to 19 Sep): jewelry +126%, telecom +33%, apparel +19%, restaurants and cafés +10%. Professional services fell 28%, and education fell 82% once late-August school fees ended (left out of the growth chart).
3. **National Day shifts spending, it doesn't add to it.** In the week of 23 Sep total spending was flat (+0.1%) against the two weeks before, but hotels rose 21%, furniture 21%, recreation 15% and apparel 9%, while airlines fell 19%.
4. **Riyadh is a third of the market.** Riyadh took 35.1% of national POS spending and Jeddah 13.3%. Madinah (+11.7%) and Buraidah (+9.6%) grew fastest; Abha fell 13.6% after the summer season.

## What it means for an online merchant

- Time promotions and ad spend to the payday week and the week after it, when the market is 14% larger.
- Plan National Day around gifts, home and leisure categories, not a general sale.
- Compare your own weekly sales to this index: if you fall when the market rises, the cause is yours, not the season.

## Charts

![Weekly spending](charts/1_weekly_total.png)
![Sector growth](charts/2_sector_growth.png)
![Average ticket](charts/3_avg_ticket.png)
![National Day](charts/4_national_day.png)
![City share](charts/5_city_share.png)

## Method

1. `build_dataset.py` turns the sector and city tables of the four reports into one long table (`data/pos_weekly.csv`): week, level (total, sector, sub-activity, city), transactions and value.
2. Checks: sector rows add up to each week's published total (within 3 thousand SAR of rounding), sub-activities add up to their sector, and the week of 8 Nov, which appears in two reports, matches exactly in both.
3. `sql/queries.sql` holds five queries (sector growth, average ticket, payday effect, National Day effect, city share). `analysis.py` runs them in SQLite, saves results to `output/` and draws the charts.

**Assumptions:** payday weeks are the weeks holding the 5th day of each Hijri solar month, the Ministry of Finance's salary date (27 Aug, 27 Sep, 27 Oct, 26 Nov 2026). City figures cover the 9 largest cities listed; their shares are of the national total.

## Run it

```
pip install pandas matplotlib
python analysis.py .
```

Data: Saudi Central Bank, Weekly Points of Sale Transactions.
