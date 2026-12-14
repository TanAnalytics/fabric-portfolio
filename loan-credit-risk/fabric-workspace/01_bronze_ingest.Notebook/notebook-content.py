# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "0085bc15-9758-4bae-ad78-891482853b45",
# META       "default_lakehouse_name": "loan_book",
# META       "default_lakehouse_workspace_id": "a41dfa18-f154-457e-bce6-2e88141a1a97"
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 01 Bronze: generate and ingest the loan servicing extracts
# **Harbourline Lending** is a fictional UK lender of unsecured personal loans (£1k–£25k, 12–60 months, Jan 2021 – Dec 2025).
# Real loan-level data for UK consumer lending is not openly licensed, so this notebook generates a **seeded synthetic** set of
# extracts shaped like a lender's systems: applications (approved and declined), loans, a monthly performance snapshot per loan
# (balance, payment, arrears bucket) and post-default recoveries.
# Behaviour is calibrated to typical UK unsecured lending: ~59% approval, risk grades A–E with lifetime default ~2% (A) to ~19% (E),
# arrears that rise through the 2022–23 cost-of-living squeeze, a credit-policy tightening in that period, and ~28% recoveries.
# 
# Steps: (1) generate with a fixed seed, (2) write raw CSV files to `Files/raw/loan_system/`, (3) ingest each into a `bronze_` table as strings.


# CELL ********************

# Seeded synthetic UK unsecured personal-loan book ("Harbourline Lending", fictional). Pure numpy/pandas.
import numpy as np, pandas as pd
GRADES = ["A", "B", "C", "D", "E"]
APR = {"A": 0.069, "B": 0.099, "C": 0.139, "D": 0.199, "E": 0.279}
PD0 = {"A": 0.0045, "B": 0.009, "C": 0.017, "D": 0.028, "E": 0.045}   # monthly roll current -> 1-30 dpd
def generate(seed=2026, start="2021-01-01", months=60):
    rng = np.random.default_rng(seed)
    M = pd.date_range(start, periods=months, freq="MS"); SNAP = M[-1] + pd.offsets.MonthEnd(0)
    regions = (["London", "South East", "North West", "West Midlands", "South West", "Yorkshire and The Humber", "East of England", "Scotland", "East Midlands", "Wales", "North East", "Northern Ireland"],
               [.15, .14, .11, .09, .08, .08, .09, .08, .07, .05, .04, .02])
    purposes = (["Debt consolidation", "Car purchase", "Home improvement", "Wedding or event", "Other"], [.42, .22, .2, .06, .1])
    channels = (["Direct", "Price comparison", "Broker"], [.35, .5, .15])
    apps, loans, perf = [], [], []
    aid, lid = 100000, 500000
    # macro stress multiplier on arrears: cost-of-living squeeze peaks early 2023
    macro = {m: 1 + 0.55 * np.exp(-((i - 26) / 7.0) ** 2) for i, m in enumerate(M)}
    act = {k: np.array([], dtype=v) for k, v in [("lid", "U12"), ("bal", float), ("inst", float), ("rate", float), ("term", int), ("age", int), ("state", int), ("grade", "U1"), ("orig", "datetime64[ns]")]}
    for mi, m in enumerate(M):
        season = {1: 1.2, 2: 1.05, 8: .85, 12: .7}.get(m.month, 1.0)
        n_app = int(rng.poisson(700 * (1.018 ** mi) * season))
        score = np.clip(rng.normal(720, 95, n_app), 300, 999).round()
        chan = rng.choice(channels[0], n_app, p=channels[1])
        purp = rng.choice(purposes[0], n_app, p=purposes[1])
        income = np.clip(rng.lognormal(np.log(31000), .45, n_app), 12000, 250000).round(-2)
        req = np.clip(rng.lognormal(np.log(7500), .6, n_app), 1000, 25000).round(-2)
        tightening = 25 if (mi >= 20 and mi <= 32) else 0   # credit policy tightened during the stress
        approve = (score >= 610 + tightening) & (req <= income * 0.4) & (rng.random(n_app) > .1)
        grade = np.select([score >= 850, score >= 780, score >= 710, score >= 640], ["A", "B", "C", "D"], "E")
        adate = m + pd.to_timedelta(rng.integers(0, m.days_in_month, n_app), "D")
        new_lids = []
        for i in range(n_app):
            aid += 1
            rec = dict(application_id=f"APP-{aid}", application_date=adate[i], channel=chan[i], purpose=purp[i], amount_requested=req[i],
                       annual_income=income[i], credit_score=int(score[i]), age=int(np.clip(rng.normal(41, 12), 18, 80)),
                       region=rng.choice(regions[0], p=regions[1]), employment=rng.choice(["Employed", "Self-employed", "Retired", "Part-time"], p=[.72, .14, .06, .08]),
                       housing=rng.choice(["Owner", "Mortgage", "Renting", "Living with family"], p=[.12, .38, .38, .12]),
                       decision="Approved" if approve[i] else "Declined", loan_id=None)
            if approve[i]:
                lid += 1; rec["loan_id"] = f"LN-{lid}"; new_lids.append(i)
                term = int(rng.choice([12, 24, 36, 48, 60], p=[.08, .22, .32, .18, .2]))
                r = APR[grade[i]] + rng.uniform(-.01, .01) + (0.015 if 22 <= mi <= 40 else 0)  # rate rises with Bank Rate
                inst = req[i] * (r / 12) / (1 - (1 + r / 12) ** -term)
                loans.append(dict(loan_id=rec["loan_id"], application_id=rec["application_id"], origination_date=adate[i] + pd.Timedelta(days=int(rng.integers(2, 10))),
                                  principal=req[i], term_months=term, apr=round(r, 4), monthly_instalment=round(inst, 2), risk_grade=grade[i]))
                for k, v in [("lid", rec["loan_id"]), ("bal", req[i]), ("inst", inst), ("rate", r), ("term", term), ("age", 0), ("state", 0), ("grade", grade[i]), ("orig", np.datetime64(adate[i]))]:
                    act[k] = np.append(act[k], v)
            apps.append(rec)
        # performance for loans originated before this month end (age >= 1 from the following month)
        me = m + pd.offsets.MonthEnd(0)
        live = act["age"] >= 0
        n = len(act["lid"])
        if n == 0: continue
        st, age = act["state"].copy(), act["age"]
        seas = np.interp(age, [0, 3, 9, 18, 36, 60], [.3, .9, 1.3, 1.1, .8, .7])
        p01 = np.vectorize(PD0.get)(act["grade"]) * seas * macro[m]
        u = rng.random(n); new = st.copy()
        cur = st == 0
        new[cur & (u < p01)] = 1
        prepay = cur & (u > 1 - 0.011) & (age > 2)
        cure_p = np.array([0, .42, .22, .10, .04]); roll_p = np.array([0, .38, .55, .68, .80])
        for k in range(1, 5):
            sk = st == k
            cure = sk & (u < cure_p[k]); roll = sk & (u >= cure_p[k]) & (u < cure_p[k] + roll_p[k] * macro[m] ** .5)
            new[cure] = 0; new[roll] = k + 1
        new[prepay] = 7  # repaid early
        paying = (new == 0) & (age >= 1)
        interest = act["bal"] * act["rate"] / 12
        bal = np.where(paying, np.maximum(act["bal"] + interest - act["inst"], 0), np.where(new.__ge__(1) & (new <= 4), act["bal"] + interest, act["bal"]))
        matured = (bal <= 1) & (new == 0) & (age >= 1)
        new[matured] = 6
        payment = np.where(paying, act["inst"], np.where(new == 7, act["bal"] + interest, 0.0))
        bal = np.where((new == 7) | (new == 6), 0.0, bal)
        dpd_lbl = np.array(["Current", "1-30", "31-60", "61-90", "91-120", "Default", "Matured", "Repaid early"])
        perf.append(pd.DataFrame(dict(loan_id=act["lid"], snapshot_month=me, months_on_book=age, balance=bal.round(2), payment_received=payment.round(2),
                                      arrears_bucket=dpd_lbl[new], arrears_amount=np.where((new >= 1) & (new <= 5), act["inst"] * np.minimum(new, 4), 0).round(2))))
        act["state"], act["bal"], act["age"] = new, bal, age + 1
        keep = new <= 4
        for k in act: act[k] = act[k][keep]
    ap = pd.DataFrame(apps); ln = pd.DataFrame(loans); pf = pd.concat(perf, ignore_index=True)
    # recoveries on defaulted loans: collected over the 24 months after default (or up to the snapshot)
    dft = pf[pf.arrears_bucket == "Default"][["loan_id", "snapshot_month", "balance"]]
    rec_rows = []
    for r in dft.itertuples():
        total = r.balance * np.clip(rng.normal(.34, .12), .05, .7)
        mths = pd.date_range(r.snapshot_month + pd.offsets.MonthEnd(1), periods=24, freq="ME"); w = np.exp(-np.arange(24) / 6); w /= w.sum()
        for mm, ww in zip(mths, w):
            if mm <= SNAP: rec_rows.append((r.loan_id, mm, round(total * ww, 2)))
    rc = pd.DataFrame(rec_rows, columns=["loan_id", "recovery_month", "amount_recovered"])
    return dict(applications=ap, loans=ln, performance=pf, recoveries=rc, snapshot=SNAP)


# CELL ********************

import os
from pyspark.sql import functions as F
data = generate(seed=2026)
RAW = "Files/raw/loan_system"
os.makedirs(f"/lakehouse/default/{RAW}", exist_ok=True)
for name in ["applications", "loans", "performance", "recoveries"]:
    pdf = data[name].copy()
    for c in pdf.columns:
        if pd.api.types.is_datetime64_any_dtype(pdf[c]): pdf[c] = pdf[c].dt.strftime("%Y-%m-%d")
    pdf.to_csv(f"/lakehouse/default/{RAW}/{name}.csv", index=False)
    print(f"{name}: {len(pdf):,} rows")


# CELL ********************

counts = {}
for name in ["applications", "loans", "performance", "recoveries"]:
    df = (spark.read.option("header", True).option("inferSchema", False).csv(f"{RAW}/{name}.csv")
          .withColumn("_source_file", F.lit(f"{RAW}/{name}.csv")).withColumn("_ingested_at", F.current_timestamp()))
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(f"bronze_{name}")
    counts[name] = spark.table(f"bronze_{name}").count()
print(counts)
assert counts["loans"] > 40000

