"""Online store analysis (UCI Online Retail II).

Usage: python analysis.py <project_dir> <xlsx_path>
"""
import os
import sqlite3
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

GBP_TO_SAR = 4.82
PROFIT_MARGIN = 0.40
BLUE = "#257de0"
LIGHT = "#9cc5f2"
QUERY_NAMES = ["kpi", "q1_pareto", "q4_returns_total", "q4_returns_top5",
               "q5_by_month", "q5_by_weekday", "q5_by_hour"]


def style():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "font.size": 10,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#888888", "axes.grid": True, "grid.color": "#e6e6e6",
        "grid.linewidth": 0.8, "axes.axisbelow": True, "axes.titleweight": "bold",
        "axes.titlesize": 12, "axes.titlelocation": "left",
    })


def load_and_clean(xlsx):
    log = []
    sheets = pd.read_excel(xlsx, sheet_name=None, dtype={"Invoice": str, "StockCode": str})
    raw = pd.concat(sheets.values(), ignore_index=True)
    log.append(("raw_rows_both_sheets", len(raw), f"sheets: {', '.join(sheets)}"))

    df = raw.drop_duplicates()
    log.append(("after_dedup", len(df), f"{len(raw) - len(df)} exact duplicate rows removed"))

    df = df.copy()
    df["Invoice"] = df["Invoice"].astype(str).str.strip().str.upper()
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    is_product = df["StockCode"].str.match(r"^\d{5}")
    log.append(("non_product_rows_removed", int((~is_product).sum()),
                "stock code does not start with 5 digits (postage, fees, adjustments...)"))
    df = df[is_product].copy()
    log.append(("product_rows", len(df), ""))

    df["price_sar"] = df["Price"] * GBP_TO_SAR
    df["revenue_sar"] = df["Quantity"] * df["price_sar"]

    is_c = df["Invoice"].str.startswith("C")
    returns_mask = is_c & (df["Quantity"] < 0)
    sales_mask = (~is_c) & (df["Quantity"] > 0) & (df["Price"] > 0)
    other = len(df) - int(returns_mask.sum()) - int(sales_mask.sum())
    log.append(("sales_rows", int(sales_mask.sum()), "invoice not C, quantity > 0, price > 0"))
    log.append(("returns_rows", int(returns_mask.sum()), "invoice starts with C, quantity < 0"))
    log.append(("other_rows_dropped", other, "zero/negative price or non-C negative quantity"))

    def shape(d):
        out = pd.DataFrame({
            "invoice": d["Invoice"],
            "stock_code": d["StockCode"],
            "description": d["Description"].astype("string").str.strip(),
            "quantity": d["Quantity"].astype(int),
            "invoice_date": pd.to_datetime(d["InvoiceDate"]).dt.strftime("%Y-%m-%d %H:%M:%S"),
            "price_sar": d["price_sar"].round(4),
            "customer_id": d["Customer ID"],
            "country": d["Country"],
            "revenue_sar": d["revenue_sar"].round(4),
        })
        return out

    sales = shape(df[sales_mask])
    returns = shape(df[returns_mask])
    log.append(("sales_rows_with_customer_id", int(sales["customer_id"].notna().sum()),
                "used for RFM and cohorts"))
    return sales, returns, pd.DataFrame(log, columns=["step", "rows", "note"])


def run_queries(sales, returns, sql_path):
    con = sqlite3.connect(":memory:")
    sales.to_sql("sales", con, index=False)
    returns.to_sql("returns", con, index=False)
    with open(sql_path, encoding="utf-8") as f:
        text = f.read()
    stmts = []
    for chunk in text.split(";"):
        body = "\n".join(l for l in chunk.splitlines() if not l.strip().startswith("--")).strip()
        if body:
            stmts.append(body)
    if len(stmts) != len(QUERY_NAMES):
        raise ValueError(f"expected {len(QUERY_NAMES)} queries, found {len(stmts)}")
    results = {name: pd.read_sql_query(q, con) for name, q in zip(QUERY_NAMES, stmts)}
    con.close()
    return results


def rfm(sales):
    s = sales[sales["customer_id"].notna()].copy()
    s["customer_id"] = s["customer_id"].astype(int)
    s["dt"] = pd.to_datetime(s["invoice_date"])
    snapshot = s["dt"].max().normalize() + pd.Timedelta(days=1)
    c = s.groupby("customer_id").agg(
        last=("dt", "max"), frequency=("invoice", "nunique"), monetary_sar=("revenue_sar", "sum"))
    c["recency_days"] = (snapshot - c["last"]).dt.days
    c = c.drop(columns="last")
    # quintiles on ranks so ties do not break bin edges
    c["R"] = pd.qcut(c["recency_days"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
    c["F"] = pd.qcut(c["frequency"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    c["M"] = pd.qcut(c["monetary_sar"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
    c["FM"] = (c["F"] + c["M"]) / 2

    def seg(r):
        if r.R >= 4 and r.FM >= 4:
            return "Champions"
        if r.R >= 3 and r.FM >= 3:
            return "Loyal"
        if r.R >= 4:
            return "New/promising"
        if r.R <= 2 and r.FM >= 3:
            return "At risk"
        return "Hibernating"

    c["segment"] = c.apply(seg, axis=1)
    c["monetary_sar"] = c["monetary_sar"].round(2)
    order = ["Champions", "Loyal", "New/promising", "At risk", "Hibernating"]
    g = c.groupby("segment").agg(customers=("R", "size"), revenue_sar=("monetary_sar", "sum"))
    g = g.reindex(order).fillna(0)
    g["customers_pct"] = (100 * g["customers"] / g["customers"].sum()).round(2)
    g["revenue_pct"] = (100 * g["revenue_sar"] / g["revenue_sar"].sum()).round(2)
    g["revenue_sar"] = g["revenue_sar"].round(2)
    g["customers"] = g["customers"].astype(int)
    return c.reset_index(), g.reset_index()


def cohorts(sales):
    s = sales[sales["customer_id"].notna()].copy()
    s["month"] = pd.to_datetime(s["invoice_date"]).dt.to_period("M")
    first = s.groupby("customer_id")["month"].min().rename("cohort")
    s = s.join(first, on="customer_id")
    s["idx"] = (s["month"] - s["cohort"]).apply(lambda x: x.n)
    act = s.groupby(["cohort", "idx"])["customer_id"].nunique().unstack(fill_value=0)
    size = act[0]
    ret = (act.div(size, axis=0) * 100).round(2)
    # blank out months not yet observable for each cohort
    last = s["month"].max()
    for coh in ret.index:
        ret.loc[coh, [c for c in ret.columns if c > (last - coh).n]] = np.nan
    ret.insert(0, "cohort_size", size)
    ret.index = ret.index.astype(str)
    ret.index.name = "cohort"
    ret.columns = ["cohort_size"] + [f"m{c}" for c in ret.columns[1:]]

    # new customers: skip the first month (mixes in pre-existing customers),
    # and keep only cohorts with 3 full following months observed
    first_month, last_month = s["month"].min(), s["month"].max()
    per_cust = s.groupby("customer_id").agg(cohort=("cohort", "first"),
                                            back=("idx", lambda x: bool(((x >= 1) & (x <= 3)).any())))
    eligible = per_cust[(per_cust["cohort"] > first_month) &
                        (per_cust["cohort"] + 3 <= last_month)]
    return3m = round(100 * eligible["back"].mean(), 2)
    return ret, return3m, len(eligible)


def charts(cdir, res, rfm_seg, retention, sales):
    style()
    fmt_k = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1e6:.1f}M")

    # 1 monthly revenue
    m = res["q5_by_month"]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(m["month"], m["revenue_sar"], color=BLUE, lw=2.2, marker="o", ms=3.5)
    ax.set_title("Monthly revenue (SAR)")
    ax.yaxis.set_major_formatter(fmt_k)
    ax.set_xticks(range(0, len(m), 2))
    ax.set_xticklabels(m["month"][::2], rotation=45, ha="right")
    ax.text(len(m) - 1, m["revenue_sar"].iloc[-1], "  Dec 2011\n  (partial)", fontsize=8,
            color="#666666", va="center")
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "01_monthly_revenue.png")); plt.close(fig)

    # 2 top 10 products
    p = res["q1_pareto"].head(10).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 5))
    labels = [str(d)[:38] for d in p["description"]]
    ax.barh(labels, p["revenue_sar"], color=BLUE)
    ax.set_title("Top 10 products by revenue (SAR)")
    ax.xaxis.set_major_formatter(fmt_k)
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "02_top10_products.png")); plt.close(fig)

    # 3 pareto curve
    p = res["q1_pareto"]
    x = 100 * p["rank"] / len(p)
    n80 = int((p["cum_share_pct"] < 80).sum()) + 1
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.plot(x, p["cum_share_pct"], color=BLUE, lw=2.2)
    ax.axhline(80, color="#999999", ls="--", lw=1)
    ax.axvline(100 * n80 / len(p), color="#999999", ls="--", lw=1)
    ax.annotate(f"{n80:,} products ({100 * n80 / len(p):.1f}%)\nmake 80% of revenue",
                xy=(100 * n80 / len(p), 80), xytext=(100 * n80 / len(p) + 8, 55),
                arrowprops=dict(arrowstyle="->", color="#555555"), fontsize=9)
    ax.set_xlabel("% of products (ranked by revenue)")
    ax.set_ylabel("Cumulative % of revenue")
    ax.set_title("Pareto curve: product revenue concentration")
    ax.set_xlim(0, 100); ax.set_ylim(0, 101)
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "03_pareto_curve.png")); plt.close(fig)

    # 4 RFM segments
    fig, ax = plt.subplots(figsize=(9, 4.8))
    xi = np.arange(len(rfm_seg)); w = 0.38
    b1 = ax.bar(xi - w / 2, rfm_seg["customers_pct"], w, color=LIGHT, label="% of customers")
    b2 = ax.bar(xi + w / 2, rfm_seg["revenue_pct"], w, color=BLUE, label="% of revenue")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.8, f"{b.get_height():.0f}%",
                ha="center", fontsize=8)
    ax.set_xticks(xi); ax.set_xticklabels(rfm_seg["segment"])
    ax.set_title("RFM segments: share of customers vs share of revenue")
    ax.legend(frameon=False); ax.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "04_rfm_segments.png")); plt.close(fig)

    # 5 cohort heatmap (months 1-12)
    cols = [c for c in retention.columns if c.startswith("m") and c != "m0"][:12]
    h = retention[cols]
    fig, ax = plt.subplots(figsize=(11, 8))
    im = ax.imshow(h.values.astype(float), cmap="Blues", aspect="auto", vmin=0,
                   vmax=np.nanpercentile(h.values.astype(float), 98))
    ax.set_xticks(range(len(cols))); ax.set_xticklabels([c[1:] for c in cols])
    ax.set_yticks(range(len(h))); ax.set_yticklabels(h.index, fontsize=8)
    ax.set_xlabel("Months since first purchase"); ax.grid(False)
    ax.set_title("Monthly cohort retention (% of cohort buying again)")
    fig.colorbar(im, ax=ax, fraction=0.03, label="%")
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "05_cohort_heatmap.png")); plt.close(fig)

    # 6 weekday + hour
    wd, hr = res["q5_by_weekday"], res["q5_by_hour"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.5))
    a1.bar(wd["weekday"], wd["revenue_sar"], color=BLUE); a1.set_title("Revenue by weekday (SAR)")
    a1.yaxis.set_major_formatter(fmt_k); a1.grid(axis="x", visible=False)
    a2.bar(hr["hour"], hr["revenue_sar"], color=BLUE); a2.set_title("Revenue by hour of day (SAR)")
    a2.yaxis.set_major_formatter(fmt_k); a2.set_xticks(hr["hour"]); a2.grid(axis="x", visible=False)
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "06_weekday_hour.png")); plt.close(fig)

    # 7 top 5 returns
    t = res["q4_returns_top5"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.barh([str(d)[:38] for d in t["description"]], t["returned_sar"], color=BLUE)
    ax.set_title("Top 5 returned products by value (SAR)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v / 1e3:.0f}K"))
    ax.grid(axis="y", visible=False)
    fig.tight_layout(); fig.savefig(os.path.join(cdir, "07_top5_returns.png")); plt.close(fig)


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: python analysis.py <project_dir> <xlsx_path>")
    proj, xlsx = sys.argv[1], sys.argv[2]
    odir, cdir = os.path.join(proj, "output"), os.path.join(proj, "charts")
    os.makedirs(odir, exist_ok=True); os.makedirs(cdir, exist_ok=True)

    print("reading", xlsx, flush=True)
    sales, returns, log = load_and_clean(xlsx)
    log.to_csv(os.path.join(odir, "cleaning_log.csv"), index=False)

    print("running SQL", flush=True)
    res = run_queries(sales, returns, os.path.join(proj, "sql", "queries.sql"))
    for name, d in res.items():
        d.to_csv(os.path.join(odir, f"{name}.csv"), index=False)

    p = res["q1_pareto"]
    n_products = len(p)
    n80 = int((p["cum_share_pct"] < 80).sum()) + 1

    print("RFM and cohorts", flush=True)
    rfm_cust, rfm_seg = rfm(sales)
    rfm_cust.to_csv(os.path.join(odir, "rfm_customers.csv"), index=False)
    rfm_seg.to_csv(os.path.join(odir, "rfm_segments.csv"), index=False)
    retention, return3m, n_new = cohorts(sales)
    retention.to_csv(os.path.join(odir, "cohort_retention_pct.csv"))

    k = res["kpi"].iloc[0]
    r = res["q4_returns_total"].iloc[0]
    uk = 100 * sales.loc[sales["country"] == "United Kingdom", "revenue_sar"].sum() / sales["revenue_sar"].sum()
    summary = pd.DataFrame([
        ("revenue_sar", k["revenue_sar"]),
        ("orders", int(k["orders"])),
        ("aov_sar", k["aov_sar"]),
        ("customers", int(k["customers"])),
        ("profit_sar_40pct", k["profit_sar"]),
        ("products", n_products),
        ("pareto_products_80pct_revenue", n80),
        ("pareto_products_80pct_share_pct", round(100 * n80 / n_products, 2)),
        ("returns_sar", r["returns_sar"]),
        ("returns_pct_of_sales", r["returns_pct_of_sales"]),
        ("new_customers_evaluated_3m", n_new),
        ("return3m_pct", return3m),
        ("uk_revenue_share_pct", round(uk, 2)),
    ], columns=["metric", "value"])
    summary["value"] = [str(int(v)) if float(v).is_integer() else str(v) for v in summary["value"]]
    summary.to_csv(os.path.join(odir, "summary.csv"), index=False)

    print("charts", flush=True)
    charts(cdir, res, rfm_seg, retention, sales)
    print("done", flush=True)


if __name__ == "__main__":
    main()
