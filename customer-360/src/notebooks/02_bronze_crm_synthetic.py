# %% [markdown]
# # 02 Bronze: synthetic CRM layers
# The UCI data holds transactions only. A real Customer 360 joins CRM, service and marketing systems too,
# so this notebook generates those three sources, **clearly labelled synthetic**, keyed to the real customer IDs:
# - `bronze_crm_customers`: CRM profile (signup date, acquisition channel, customer type, UK region, marketing consent)
# - `bronze_crm_support_tickets`: service desk tickets with category, priority, resolution time and CSAT
# - `bronze_crm_email_campaigns` and `bronze_crm_email_events`: campaign sends, opens, clicks, unsubscribes
#
# Generation is seeded (reproducible) and anchored to each customer's real behaviour, so the stories stay coherent:
# customers with more cancellations raise more tickets and score lower CSAT, and email engagement fades after a
# customer's last real purchase. No real personal data is created: no names, emails or addresses.

# %%
import numpy as np, pandas as pd
from pyspark.sql import functions as F
SEED = 360
rng = np.random.default_rng(SEED)
REF = pd.Timestamp("2011-12-10")  # day after the last transaction in the source

b = (spark.table("bronze_online_retail")
     .filter((F.col("Customer_ID") != "") & (F.col("Customer_ID").isNotNull()))
     .select(F.regexp_replace("Customer_ID", r"\.0$", "").alias("customer_id"), "Invoice", "Country",
             F.col("Quantity").cast("double").alias("qty"), F.col("Price").cast("double").alias("price"),
             F.to_timestamp("InvoiceDate").alias("ts")))
stats = (b.groupBy("customer_id")
         .agg(F.min("ts").alias("first_ts"), F.max("ts").alias("last_ts"), F.first("Country").alias("country"),
              F.countDistinct(F.when(~F.col("Invoice").startswith("C"), F.col("Invoice"))).alias("orders"),
              F.countDistinct(F.when(F.col("Invoice").startswith("C"), F.col("Invoice"))).alias("cancellations"),
              F.sum(F.when(~F.col("Invoice").startswith("C"), F.col("qty") * F.col("price"))).alias("revenue"),
              F.avg(F.when(F.col("qty") > 0, F.col("qty"))).alias("avg_line_qty"))
         .toPandas().sort_values("customer_id").reset_index(drop=True))
stats["revenue"] = stats["revenue"].fillna(0); stats["avg_line_qty"] = stats["avg_line_qty"].fillna(1)
n = len(stats); print(f"{n:,} real customers")

# %%
# CRM profiles
uk_regions = ["London", "South East", "North West", "West Midlands", "South West", "Yorkshire", "East of England", "Scotland", "North East", "Wales", "East Midlands", "Northern Ireland"]
uk_w = np.array([18, 14, 11, 9, 9, 8, 9, 8, 4, 5, 4, 1], float); uk_w /= uk_w.sum()
wholesale = (stats.avg_line_qty >= 20) | (stats.revenue >= 5000)
chan = np.where(wholesale,
                rng.choice(["Trade show", "Referral", "Organic search", "Paid search", "Email"], n, p=[.30, .25, .20, .15, .10]),
                rng.choice(["Organic search", "Paid search", "Social", "Referral", "Email"], n, p=[.32, .26, .18, .14, .10]))
profiles = pd.DataFrame({
    "customer_id": stats.customer_id,
    "crm_account_id": ["CRM-" + str(100000 + i) for i in rng.permutation(n)],
    "signup_date": (stats.first_ts.dt.normalize() - pd.to_timedelta(rng.integers(0, 61, n), "D")).dt.date,
    "acquisition_channel": chan,
    "customer_type": np.where(wholesale, "Wholesale", "Retail"),
    "uk_region": np.where(stats.country == "United Kingdom", rng.choice(uk_regions, n, p=uk_w), "International"),
    "marketing_consent": rng.random(n) < np.where(wholesale, 0.85, 0.74),
    "preferred_contact": rng.choice(["Email", "Phone", "Chat"], n, p=[.62, .23, .15]),
    "account_manager": np.where(wholesale, rng.choice([f"AM-{i:02d}" for i in range(1, 7)], n), None),
    "is_synthetic": True,
})

# %%
# Support tickets: volume grows with orders and (strongly) with cancellations
lam = np.clip(0.12 * stats.orders + 1.2 * stats.cancellations, 0.05, 20)
counts = rng.poisson(lam)
cats = ["Delivery delay", "Damaged item", "Wrong item", "Refund request", "Account & billing", "Product question"]
rows = []
tid = 1
for i, k in enumerate(counts):
    if k == 0: continue
    c = stats.iloc[i]; start, end = c.first_ts, min(c.last_ts + pd.Timedelta(days=60), REF)
    span = max((end - start).total_seconds(), 3600)
    cancel_heavy = c.cancellations / max(c.orders, 1) > 0.15
    p = [.22, .20, .12, .22, .10, .14] if cancel_heavy else [.28, .12, .10, .10, .14, .26]
    for _ in range(k):
        opened = start + pd.Timedelta(seconds=float(rng.random() * span))
        cat = rng.choice(cats, p=p)
        prio = rng.choice(["Low", "Medium", "High"], p=[.45, .40, .15] if cat not in ("Damaged item", "Refund request") else [.20, .45, .35])
        hours = float(np.clip(rng.lognormal(2.6 if prio == "High" else 3.2, 0.8), 0.5, 720))
        resolved = rng.random() < 0.97
        csat = 4.4 - (0.6 if cat in ("Damaged item", "Refund request", "Wrong item") else 0) - min(hours / 120, 1.2) + rng.normal(0, 0.6)
        rows.append({"ticket_id": f"T{tid:07d}", "customer_id": c.customer_id, "opened_at": opened, "category": cat, "priority": prio,
                     "channel": rng.choice(["Email", "Phone", "Chat"], p=[.5, .3, .2]),
                     "resolved_at": opened + pd.Timedelta(hours=hours) if resolved else pd.NaT,
                     "csat_score": int(np.clip(round(csat), 1, 5)) if resolved and rng.random() < 0.45 else None,
                     "is_synthetic": True})
        tid += 1
tickets = pd.DataFrame(rows)

# %%
# Email: two campaigns a month; engagement fades after the customer's last real purchase
months = pd.date_range("2009-12-01", "2011-12-01", freq="MS")
themes = ["New arrivals", "Seasonal", "Wholesale offers", "Restock alert"]
camps = pd.DataFrame([{"campaign_id": f"EM{j:04d}", "send_date": (m + pd.Timedelta(days=d)).date(), "theme": themes[(j) % 4]}
                      for j, (m, d) in enumerate((m, d) for m in months for d in (6, 20))])
camps["is_synthetic"] = True
ev = []
cons = profiles[profiles.marketing_consent].merge(stats[["customer_id", "last_ts"]], on="customer_id")
send_dates = pd.to_datetime(camps.send_date)
for _, c in cons.iterrows():
    sd = pd.Timestamp(c.signup_date); unsub = False
    for cid, d in zip(camps.campaign_id, send_dates):
        if d < sd or unsub: continue
        months_idle = max((d - c.last_ts).days / 30.4, 0)
        p_open = 0.38 * np.exp(-months_idle / 4)
        opened = rng.random() < p_open; clicked = opened and rng.random() < 0.28
        unsub = rng.random() < (0.004 + 0.01 * min(months_idle / 6, 1))
        ev.append((c.customer_id, cid, d, opened, clicked, unsub))
events = pd.DataFrame(ev, columns=["customer_id", "campaign_id", "sent_at", "opened", "clicked", "unsubscribed"]); events["is_synthetic"] = True

# %%
import os
os.makedirs("/lakehouse/default/Files/raw/crm_synthetic", exist_ok=True)
tickets["csat_score"] = tickets["csat_score"].astype("Int64")
for name, pdf in {"bronze_crm_customers": profiles, "bronze_crm_support_tickets": tickets,
                  "bronze_crm_email_campaigns": camps, "bronze_crm_email_events": events}.items():
    path = f"Files/raw/crm_synthetic/{name}.parquet"
    pdf.to_parquet(f"/lakehouse/default/{path}", index=False, coerce_timestamps="us", allow_truncated_timestamps=True)
    spark.read.parquet(path).write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")
