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

# # 03 Gold: credit risk star schema, roll rates and IFRS 9 expected credit loss
# - Dimensions: `gold_dim_month` (Jan 2021 – Dec 2025 month-ends), `gold_dim_loan` (one row per loan, with vintage, credit-score band and
#   default outcome), `gold_dim_grade`, `gold_dim_channel`, `gold_dim_bucket`, `gold_dim_stage`, `gold_dim_roll_from`, `gold_dim_roll_to`, `gold_dim_mob`
# - Facts: `gold_fact_loan_month` (balance, arrears, stage, PD, LGD and ECL per loan per month-end), `gold_fact_roll` (bucket now → bucket next month),
#   `gold_fact_originations`, `gold_fact_applications`, `gold_fact_recoveries`
# - `gold_pd_lgd`: the risk parameters by grade
# 
# **IFRS 9 method (simplified, documented):** Stage 1 = up to date, Stage 2 = 1–90 days past due (significant increase in credit risk),
# Stage 3 = 91–120 days past due (credit-impaired). 12-month PD per grade = share of loans up to date at Dec 2023 that defaulted within 12 months;
# lifetime PD for Stage 2 = share of loans 1–90 dpd at Dec 2023 that defaulted within 24 months; Stage 3 PD = 100%.
# LGD = 1 − recoveries / balance at default, for defaults up to Dec 2023 (so each has up to 24 months of recoveries). ECL = balance × PD × LGD.


# CELL ********************

from pyspark.sql import functions as F, Window
START, END, COHORT = "2021-01-01", "2025-12-31", "2023-12-31"
loans = spark.table("silver_loans").filter("in_reporting_window").drop("_silver_loaded_at", "in_reporting_window")
perf = spark.table("silver_performance").drop("_silver_loaded_at")
app = spark.table("silver_applications").drop("_silver_loaded_at")
rec = spark.table("silver_recoveries").drop("_silver_loaded_at")
mkey = lambda c: (F.year(c) * 100 + F.month(c)).cast("int")


# CELL ********************

# Risk parameters
first_def = perf.filter("is_default").groupBy("loan_id").agg(F.min("snapshot_month").alias("default_month"))
coh = (perf.filter(F.col("snapshot_month") == F.lit(COHORT).cast("date")).join(loans.select("loan_id", "risk_grade"), "loan_id").join(first_def, "loan_id", "left"))
pd12 = (coh.filter("arrears_bucket = 'Current'").groupBy("risk_grade")
        .agg(F.avg(F.when(F.col("default_month") <= F.add_months(F.lit(COHORT).cast("date"), 12), 1).otherwise(0)).alias("pd_12m")))
pdlt = (coh.filter(F.col("arrears_bucket").isin("1-30", "31-60", "61-90")).groupBy("risk_grade")
        .agg(F.avg(F.when(F.col("default_month") <= F.add_months(F.lit(COHORT).cast("date"), 24), 1).otherwise(0)).alias("pd_lifetime")))
dft_bal = perf.filter("is_default").select("loan_id", "snapshot_month", F.col("balance").alias("default_balance"), F.col("months_on_book").alias("mob_at_default"))
old = dft_bal.filter(F.col("snapshot_month") <= F.lit(COHORT).cast("date"))
recl = rec.groupBy("loan_id").agg(F.sum("amount_recovered").alias("rec"))
lgd = float(old.join(recl, "loan_id", "left").fillna({"rec": 0}).agg(1 - F.sum("rec") / F.sum("default_balance")).first()[0])
params = pd12.join(pdlt, "risk_grade").withColumn("lgd", F.lit(lgd)).orderBy("risk_grade")
display(params)


# CELL ********************

# Dimensions
dim_month = (spark.sql(f"SELECT explode(sequence(date'{START}', date'{END}', interval 1 month)) AS month_start")
             .withColumn("month_end", F.last_day("month_start")).withColumn("month_key", mkey("month_start")).withColumn("year", F.year("month_start"))
             .withColumn("month_label", F.date_format("month_start", "MMM yyyy")).withColumn("month_short", F.date_format("month_start", "MMM yy")))
grade = spark.createDataFrame([(i + 1, g, f"Grade {g}") for i, g in enumerate("ABCDE")], "grade_order int, risk_grade string, grade_label string")
channel = spark.createDataFrame([(1, "Direct"), (2, "Broker"), (3, "Price comparison")], "channel_order int, channel string")
bucket = spark.createDataFrame([(0, "Current", True, "Stage 1"), (1, "1-30", True, "Stage 2"), (2, "31-60", True, "Stage 2"), (3, "61-90", True, "Stage 2"),
                                (4, "91-120", True, "Stage 3"), (5, "Default", False, None), (6, "Matured", False, None), (7, "Repaid early", False, None)],
                               "bucket_order int, arrears_bucket string, is_live boolean, ifrs9_stage string")
stage = spark.createDataFrame([(1, "Stage 1", "Stage 1 · performing"), (2, "Stage 2", "Stage 2 · significant increase"), (3, "Stage 3", "Stage 3 · credit-impaired")],
                              "stage_order int, ifrs9_stage string, stage_label string")
roll_from = bucket.filter("is_live").select(F.col("bucket_order").alias("from_order"), F.col("arrears_bucket").alias("from_bucket"))
roll_to = spark.createDataFrame([(i, b) for i, b in enumerate(["Current", "1-30", "31-60", "61-90", "91-120", "Default", "Closed"])], "to_order int, to_bucket string")
mob = spark.range(0, 61).select(F.col("id").cast("int").alias("months_on_book"))
bands = [(1, "610–660", 0, 660), (2, "661–720", 661, 720), (3, "721–780", 721, 780), (4, "781–850", 781, 850), (5, "851+", 851, 9999)]
band_col = F.coalesce(*[F.when(F.col("credit_score").between(lo, hi), F.lit(l)) for _, l, lo, hi in bands])
band_ord = F.coalesce(*[F.when(F.col("credit_score").between(lo, hi), F.lit(o)) for o, _, lo, hi in bands])
dim_loan = (loans.join(first_def, "loan_id", "left").join(dft_bal.drop("snapshot_month"), "loan_id", "left")
            .withColumn("vintage_year", F.year("origination_date")).withColumn("is_defaulted", F.col("default_month").isNotNull())
            .withColumn("score_band", band_col).withColumn("score_band_order", band_ord)
            .select("loan_id", "application_id", "origination_date", "vintage_year", "principal", "term_months", "apr", "monthly_instalment", "risk_grade",
                    "channel", "purpose", "region", "credit_score", "score_band", "score_band_order", "is_defaulted", "default_month", "mob_at_default", "default_balance"))


# CELL ********************

# Facts
pmap = params.select("risk_grade", "pd_12m", "pd_lifetime")
flm = (perf.join(loans.select("loan_id", "risk_grade"), "loan_id").join(pmap, "risk_grade")
       .withColumn("month_key", mkey("snapshot_month"))
       .withColumn("pd", F.when(F.col("ifrs9_stage") == "Stage 1", F.col("pd_12m")).when(F.col("ifrs9_stage") == "Stage 2", F.col("pd_lifetime"))
                   .when(F.col("ifrs9_stage") == "Stage 3", F.lit(1.0)))
       .withColumn("lgd", F.when(F.col("is_live"), F.lit(lgd)))
       .withColumn("ecl", (F.col("balance") * F.col("pd") * F.col("lgd")).cast("decimal(14,2)"))
       .select("loan_id", "month_key", "snapshot_month", "months_on_book", "balance", "payment_received", "arrears_bucket", "arrears_amount",
               "is_live", "is_default", "ifrs9_stage", "pd", "lgd", "ecl"))
w = Window.partitionBy("loan_id").orderBy("snapshot_month")
roll = (perf.withColumn("to_bucket", F.lead("arrears_bucket").over(w)).filter("is_live AND to_bucket IS NOT NULL")
        .withColumn("to_bucket", F.when(F.col("to_bucket").isin("Matured", "Repaid early"), "Closed").otherwise(F.col("to_bucket")))
        .select("loan_id", mkey("snapshot_month").alias("month_key"), F.col("arrears_bucket").alias("from_bucket"), "to_bucket", "balance"))
orig = loans.select("loan_id", mkey("origination_date").alias("month_key"), "origination_date", "principal", "apr", "risk_grade")
apps = (app.filter(F.col("application_date") <= F.lit(END).cast("date"))
        .join(loans.select("loan_id", "principal"), "loan_id", "left")
        .select("application_id", mkey("application_date").alias("month_key"), "application_date", "channel", "decision", "is_approved",
                "amount_requested", "credit_score", "loan_id", "principal"))
recs = rec.join(loans.select("loan_id"), "loan_id").select("loan_id", mkey("recovery_month").alias("month_key"), "recovery_month", "amount_recovered")


# CELL ********************

out = {"gold_dim_month": dim_month, "gold_dim_loan": dim_loan, "gold_dim_grade": grade, "gold_dim_channel": channel, "gold_dim_bucket": bucket,
       "gold_dim_stage": stage, "gold_dim_roll_from": roll_from, "gold_dim_roll_to": roll_to, "gold_dim_mob": mob, "gold_pd_lgd": params,
       "gold_fact_loan_month": flm, "gold_fact_roll": roll, "gold_fact_originations": orig, "gold_fact_applications": apps, "gold_fact_recoveries": recs}
for name, df in out.items():
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")


# CELL ********************

# Reconciliation: gold book and ECL at Dec 2025
f = spark.table("gold_fact_loan_month").filter("month_key = 202512 AND is_live")
bk = f.agg(F.sum("balance").cast("double").alias("book"), F.sum("ecl").cast("double").alias("ecl"), F.count("*").alias("loans")).first()
print(f"Book £{bk.book/1e6:,.1f}m · {bk.loans:,} live loans · ECL £{bk.ecl/1e6:,.2f}m ({bk.ecl/bk.book:.1%}) · LGD {lgd:.1%}")
src = perf.filter("snapshot_month = date'2025-12-31' AND is_live").agg(F.sum("balance")).first()[0]
assert abs(float(bk.book) - float(src)) < 1, "book does not reconcile to silver"

