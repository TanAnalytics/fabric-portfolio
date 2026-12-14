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

# # 02 Silver: type, clean and validate the loan servicing extracts
# - `silver_applications`: typed applications with decision, channel, credit score and affordability fields
# - `silver_loans`: typed loans joined to their application (channel, purpose, region, credit score);
#   `in_reporting_window` flags loans originated by 31 Dec 2025 (the extract also holds 140 loans applied for in late December and funded
#   in early January 2026; the servicing system already lists them on the December snapshot, so silver removes those pre-funding rows)
# - `silver_performance`: one row per loan per month-end; `bucket_order`, `is_live`, `is_closed`, `is_default`, `ifrs9_stage`
# - `silver_recoveries`: post-default cash recovered per loan per month
# - `silver_dq_log`: every check for this run is appended; the notebook fails if a blocking check fails


# CELL ********************

from pyspark.sql import functions as F, Window
from datetime import datetime, timezone
RUN_TS = datetime.now(timezone.utc).isoformat()
WIN_END = "2025-12-31"
BUCKETS = ["Current", "1-30", "31-60", "61-90", "91-120", "Default", "Matured", "Repaid early"]
STAGE = {"Current": "Stage 1", "1-30": "Stage 2", "31-60": "Stage 2", "61-90": "Stage 2", "91-120": "Stage 3"}
T = lambda c: F.trim(F.col(c)); D = lambda c, t="double": F.col(c).cast(t)
ba, bl, bp, br = (spark.table(f"bronze_{n}") for n in ["applications", "loans", "performance", "recoveries"])
raw = {"applications": ba.count(), "loans": bl.count(), "performance": bp.count(), "recoveries": br.count()}
ba = ba.dropDuplicates(["application_id"]); bl = bl.dropDuplicates(["loan_id"]); bp = bp.dropDuplicates(["loan_id", "snapshot_month"])

app = ba.select(T("application_id").alias("application_id"), F.to_date("application_date").alias("application_date"), T("channel").alias("channel"),
                T("purpose").alias("purpose"), D("amount_requested").cast("decimal(12,2)").alias("amount_requested"), D("annual_income").cast("decimal(12,2)").alias("annual_income"),
                D("credit_score", "int").alias("credit_score"), D("age", "int").alias("age"), T("region").alias("region"), T("employment").alias("employment"),
                T("housing").alias("housing"), T("decision").alias("decision"), F.nullif(T("loan_id"), F.lit("")).alias("loan_id"))
app = app.withColumn("is_approved", F.col("decision") == "Approved")

loans = (bl.select(T("loan_id").alias("loan_id"), T("application_id").alias("application_id"), F.to_date("origination_date").alias("origination_date"),
                   D("principal").cast("decimal(12,2)").alias("principal"), D("term_months", "int").alias("term_months"), D("apr").alias("apr"),
                   D("monthly_instalment").cast("decimal(12,2)").alias("monthly_instalment"), T("risk_grade").alias("risk_grade"))
         .join(app.select("application_id", "channel", "purpose", "region", "credit_score", "annual_income"), "application_id", "left")
         .withColumn("in_reporting_window", F.col("origination_date") <= F.lit(WIN_END).cast("date")))

smap = F.create_map(*[x for k, v in STAGE.items() for x in (F.lit(k), F.lit(v))])
omap = F.create_map(*[x for i, k in enumerate(BUCKETS) for x in (F.lit(k), F.lit(i))])
perf = (bp.select(T("loan_id").alias("loan_id"), F.to_date("snapshot_month").alias("snapshot_month"), D("months_on_book", "int").alias("months_on_book"),
                  D("balance").cast("decimal(14,2)").alias("balance"), D("payment_received").cast("decimal(12,2)").alias("payment_received"),
                  T("arrears_bucket").alias("arrears_bucket"), D("arrears_amount").cast("decimal(12,2)").alias("arrears_amount"))
        .withColumn("bucket_order", omap[F.col("arrears_bucket")])
        .withColumn("is_live", F.col("bucket_order") <= 4).withColumn("is_default", F.col("arrears_bucket") == "Default")
        .withColumn("is_closed", F.col("arrears_bucket").isin("Matured", "Repaid early"))
        .withColumn("ifrs9_stage", smap[F.col("arrears_bucket")]))
pre = perf.join(loans.select("loan_id", "origination_date"), "loan_id").filter("snapshot_month < origination_date")
perf = perf.join(pre.select("loan_id", "snapshot_month"), ["loan_id", "snapshot_month"], "left_anti")  # applied in late Dec, funded in Jan: not yet on the book
rec = br.select(T("loan_id").alias("loan_id"), F.to_date("recovery_month").alias("recovery_month"), D("amount_recovered").cast("decimal(12,2)").alias("amount_recovered"))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

first_default = perf.filter("is_default").groupBy("loan_id").agg(F.min("snapshot_month").alias("d"))
checks = [
    ("duplicate_rows_removed", sum(raw.values()) - ba.count() - bl.count() - bp.count() - br.count(), False),
    ("unparsed_dates", app.filter("application_date IS NULL").count() + loans.filter("origination_date IS NULL").count() + perf.filter("snapshot_month IS NULL").count(), True),
    ("unknown_arrears_bucket", perf.filter("bucket_order IS NULL").count(), True),
    ("negative_balance", perf.filter("balance < 0").count(), True),
    ("loans_without_application", loans.filter("channel IS NULL").count(), True),
    ("approved_apps_without_loan", app.filter("is_approved AND loan_id IS NULL").count(), True),
    ("performance_unknown_loan", perf.join(loans, "loan_id", "left_anti").count(), True),
    ("recoveries_without_default", rec.join(first_default, "loan_id", "left_anti").count(), True),
    ("recovery_before_default", rec.join(first_default, "loan_id").filter("recovery_month < d").count(), True),
    ("loans_defaulting_twice", perf.filter("is_default").groupBy("loan_id").count().filter("count > 1").count(), False),
    ("principal_outside_1k_25k", loans.filter("principal < 1000 OR principal > 25000").count(), False),
    ("snapshots_before_funding_removed", pre.count(), False),
    ("loans_after_reporting_window", loans.filter("NOT in_reporting_window").count(), False),
]
dq = spark.createDataFrame([(RUN_TS, n, int(v), bl_, "FAIL" if (v > 0 and bl_) else ("WARN" if v > 0 else "PASS")) for n, v, bl_ in checks],
                           "run_ts string, check_name string, failing_rows long, blocking boolean, status string")
dq.write.mode("append").format("delta").saveAsTable("silver_dq_log")
display(dq)
failed = [n for n, v, bl_ in checks if bl_ and v > 0]
if failed:
    raise Exception(f"Blocking data-quality checks failed: {failed}")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

for name, df in {"silver_applications": app, "silver_loans": loans, "silver_performance": perf, "silver_recoveries": rec}.items():
    df.withColumn("_silver_loaded_at", F.lit(RUN_TS).cast("timestamp")).write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
