"""Saudi Spending Pulse: weekly POS spending by sector and city (SAMA), 23 Aug to 5 Dec 2026."""
import sqlite3, sys, pathlib
import pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
df = pd.read_csv(ROOT / "data/pos_weekly.csv", parse_dates=["week_start"])
con = sqlite3.connect(":memory:")
df.assign(week_start=df.week_start.dt.strftime("%Y-%m-%d")).to_sql("pos_weekly", con, index=False)

queries = [q.strip() for q in (ROOT / "sql/queries.sql").read_text().split(";") if "SELECT" in q]
names = ["q1_sector_growth", "q2_avg_ticket", "q3_payday", "q4_national_day", "q5_city_share"]
res = {}
for n, q in zip(names, queries):
    res[n] = pd.read_sql(q, con)
    res[n].to_csv(ROOT / f"output/{n}.csv", index=False)
    print(f"\n== {n}\n", res[n].to_string(index=False))

BLUE, ORANGE, GRAY, INK, INK2 = "#257de0", "#f47230", "#b5b5b5", "#191919", "#666666"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#cccccc", "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.grid": True, "grid.color": "#eeeeee", "grid.linewidth": 0.8, "axes.axisbelow": True})
import matplotlib.dates as mdates

# 1. Weekly total with payday and National Day marked
tot = df[df.level == "total"].sort_values("week_start")
pay = pd.to_datetime(["2026-08-23", "2026-09-27", "2026-10-25", "2026-11-22"])
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(tot.week_start, tot.value_k_sar / 1e6, color=BLUE, lw=2, marker="o", ms=5)
for d in pay:
    v = tot.loc[tot.week_start == d, "value_k_sar"].iloc[0] / 1e6
    ax.scatter([d], [v], s=70, color=ORANGE, zorder=3, edgecolor="white", linewidth=1.5)
nd_v = tot.loc[tot.week_start == "2026-09-20", "value_k_sar"].iloc[0] / 1e6
ax.annotate("National Day week\n(20-26 Sep)", xy=(pd.Timestamp("2026-09-20"), nd_v), xytext=(-10, 38),
            textcoords="offset points", ha="center", color=INK2, fontsize=9,
            arrowprops=dict(arrowstyle="-", color="#999999", lw=1))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.scatter([], [], color=ORANGE, label="Payday week (salaries paid)")
ax.legend(frameon=False, loc="upper right")
ax.set_ylabel("Weekly POS spending (billion SAR)")
ax.set_title("Weekly card spending in Saudi Arabia, 23 Aug to 5 Dec 2026", loc="left", color=INK)
fig.tight_layout(); fig.savefig(ROOT / "charts/1_weekly_total.png", dpi=160); plt.close(fig)

# 2. Sector growth (exclude Education: school-fee spike in late Aug distorts it)
g = res["q1_sector_growth"][~res["q1_sector_growth"].name.isin(["Education"])].sort_values("growth_pct")
fig, ax = plt.subplots(figsize=(8, 6))
colors = [ORANGE if v > 0 else GRAY for v in g.growth_pct]
ax.barh(g.name, g.growth_pct, color=colors, height=0.6)
for y, v in enumerate(g.growth_pct):
    ax.text(v + (0.6 if v >= 0 else -0.6), y, f"{v:+.1f}%", va="center", ha="left" if v >= 0 else "right", fontsize=8, color=INK2)
ax.axvline(0, color="#999999", lw=1); ax.grid(axis="y", visible=False)
ax.set_xlim(-45, 140)
ax.set_xlabel("Change in average weekly spending, 8 Nov-5 Dec vs 23 Aug-19 Sep (%)")
ax.set_title("Which sectors grew from late summer to late autumn", loc="left", color=INK)
fig.tight_layout(); fig.savefig(ROOT / "charts/2_sector_growth.png", dpi=160); plt.close(fig)

# 3. Average ticket by sector (last 4 weeks)
t = res["q2_avg_ticket"].sort_values("ticket_last4")
fig, ax = plt.subplots(figsize=(8, 6))
ax.barh(t.name, t.ticket_last4, color=BLUE, height=0.6)
for y, v in enumerate(t.ticket_last4):
    ax.text(v * 1.02, y, f"{v:,.0f}", va="center", fontsize=8, color=INK2)
ax.set_xscale("log"); ax.grid(axis="y", visible=False)
ax.set_xlabel("Average SAR per transaction, 8 Nov to 5 Dec (log scale)")
ax.set_title("Average ticket size by sector", loc="left", color=INK)
fig.tight_layout(); fig.savefig(ROOT / "charts/3_avg_ticket.png", dpi=160); plt.close(fig)

# 4. National Day effect
nd = res["q4_national_day"]
keep = ["Hotels", "Furniture & Home Supplies", "Restaurants & Cafés", "Recreation", "Apparel, Clothing & Accessories", "Food & Beverages", "Airlines", "Total"]
nd = nd[nd.name.isin(keep)].sort_values("change_pct")
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.barh(nd.name, nd.change_pct, color=[INK2 if n == "Total" else BLUE for n in nd.name], height=0.55)
for y, v in enumerate(nd.change_pct):
    ax.text(v + (0.5 if v >= 0 else -0.5), y, f"{v:+.1f}%", va="center", ha="left" if v >= 0 else "right", fontsize=8, color=INK2)
ax.axvline(0, color="#999999", lw=1); ax.grid(axis="y", visible=False)
ax.set_xlim(nd.change_pct.min() - 8, nd.change_pct.max() + 8)
ax.set_xlabel("National Day week (20-26 Sep) vs average of the 2 weeks before (%)")
ax.set_title("National Day week: where spending moved", loc="left", color=INK)
fig.tight_layout(); fig.savefig(ROOT / "charts/4_national_day.png", dpi=160); plt.close(fig)

# 5. City shares
c = res["q5_city_share"].sort_values("share_pct")
fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(c.name, c.share_pct, color=BLUE, height=0.6)
for y, (v, gr) in enumerate(zip(c.share_pct, c.growth_pct)):
    ax.text(v + 0.4, y, f"{v:.1f}%  (growth {gr:+.1f}%)", va="center", fontsize=8, color=INK2)
ax.grid(axis="y", visible=False); ax.set_xlim(0, c.share_pct.max() * 1.35)
ax.set_xlabel("Share of national POS spending, 23 Aug to 5 Dec 2026 (%)")
ax.set_title("Riyadh leads card spending", loc="left", color=INK)
fig.tight_layout(); fig.savefig(ROOT / "charts/5_city_share.png", dpi=160); plt.close(fig)

# Extra numbers for the write-up
print("\nTotal period value (bn SAR):", round(tot.value_k_sar.sum() / 1e6, 1),
      "transactions (m):", round(tot.transactions_k.sum() / 1e3, 1))
pw = tot.set_index("week_start").value_k_sar
for d in pay[1:]:
    prev = d - pd.Timedelta(days=7)
    print("payday", d.date(), "vs week before:", round(100 * (pw[d] / pw[prev] - 1), 1), "%")
