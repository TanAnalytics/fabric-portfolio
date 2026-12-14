# %% [markdown]
# # 03 Silver: clean and conform
# - `silver_sales_lines`: typed invoice lines; exact duplicates removed; returns flagged (invoices starting "C");
#   non-product codes (postage, bank charges, manual adjustments, tests) and zero/negative prices removed;
#   lines with no customer ID kept but flagged (`has_customer`), as they still count towards total revenue
# - `silver_customers`, `silver_support_tickets`, `silver_email_campaigns`, `silver_email_events`: typed CRM data
# - `silver_dq_log`: every check for this run; the notebook fails if a blocking check fails

# %%
from pyspark.sql import functions as F
from datetime import datetime, timezone
RUN_TS = datetime.now(timezone.utc).isoformat()
NON_PRODUCT = ["POST", "DOT", "M", "C2", "D", "BANK CHARGES", "ADJUST", "ADJUST2", "PADS", "CRUK", "S", "B", "AMAZONFEE", "SP1002"]

b = spark.table("bronze_online_retail")
raw_rows = b.count()
b = b.dropDuplicates([c for c in b.columns if not c.startswith("_")])
dupes = raw_rows - b.count()
s = (b.select(
        F.trim("Invoice").alias("invoice"),
        F.upper(F.trim("StockCode")).alias("stock_code"),
        F.trim("Description").alias("description"),
        F.col("Quantity").cast("int").alias("quantity"),
        F.to_timestamp("InvoiceDate").alias("invoice_ts"),
        F.col("Price").cast("decimal(12,2)").alias("unit_price"),
        F.when(F.trim("Customer_ID") == "", None).otherwise(F.regexp_replace(F.trim("Customer_ID"), r"\.0$", "")).alias("customer_id"),
        F.trim("Country").alias("country"))
     .withColumn("is_return", F.col("invoice").startswith("C"))
     .withColumn("has_customer", F.col("customer_id").isNotNull())
     .withColumn("is_product", ~F.col("stock_code").isin(NON_PRODUCT) & ~F.col("stock_code").startswith("TEST"))
     .withColumn("line_value", (F.col("quantity") * F.col("unit_price")).cast("decimal(14,2)"))
     .withColumn("invoice_date", F.to_date("invoice_ts")))
non_product = s.filter(~F.col("is_product")).count()
bad_price = s.filter(F.col("unit_price") <= 0).count()
s = s.filter(F.col("is_product") & (F.col("unit_price") > 0)).drop("is_product")
s = s.withColumn("_silver_loaded_at", F.lit(RUN_TS).cast("timestamp"))

# %%
crm = (spark.table("bronze_crm_customers")
       .select("customer_id", "crm_account_id", F.to_date("signup_date").alias("signup_date"), "acquisition_channel", "customer_type",
               "uk_region", F.col("marketing_consent").cast("boolean").alias("marketing_consent"), "preferred_contact", "account_manager",
               F.col("is_synthetic").cast("boolean").alias("is_synthetic")))
tk = (spark.table("bronze_crm_support_tickets")
      .select("ticket_id", "customer_id", F.col("opened_at").cast("timestamp").alias("opened_at"), "category", "priority", "channel",
              F.col("resolved_at").cast("timestamp").alias("resolved_at"), F.col("csat_score").cast("int").alias("csat_score"), "is_synthetic")
      .withColumn("resolution_hours", F.round((F.unix_timestamp("resolved_at") - F.unix_timestamp("opened_at")) / 3600, 1)))
camp = spark.table("bronze_crm_email_campaigns").select("campaign_id", F.to_date("send_date").alias("send_date"), "theme", "is_synthetic")
ev = spark.table("bronze_crm_email_events").select("customer_id", "campaign_id", F.to_date("sent_at").alias("sent_date"),
                                                    F.col("opened").cast("boolean").alias("opened"), F.col("clicked").cast("boolean").alias("clicked"),
                                                    F.col("unsubscribed").cast("boolean").alias("unsubscribed"), "is_synthetic")

# %%
known = s.filter("has_customer").select("customer_id").distinct()
checks = [
    ("exact_duplicate_lines_removed", dupes, False),
    ("non_product_lines_removed", non_product, False),
    ("zero_or_negative_price_removed", bad_price, False),
    ("lines_without_customer_id", s.filter("NOT has_customer").count(), False),
    ("null_invoice_or_timestamp", s.filter(F.col("invoice").isNull() | F.col("invoice_ts").isNull()).count(), True),
    ("return_lines_with_positive_qty", s.filter("is_return AND quantity > 0").count(), False),
    ("duplicate_crm_customer_ids", crm.count() - crm.select("customer_id").distinct().count(), True),
    ("crm_customers_without_sales", crm.join(known, "customer_id", "left_anti").count(), False),
    ("tickets_for_unknown_customers", tk.join(crm, "customer_id", "left_anti").count(), True),
    ("tickets_resolved_before_opened", tk.filter("resolved_at < opened_at").count(), True),
    ("csat_out_of_range", tk.filter("csat_score < 1 OR csat_score > 5").count(), True),
]
dq = spark.createDataFrame([(RUN_TS, n, int(v), bl, "FAIL" if (v > 0 and bl) else ("WARN" if v > 0 else "PASS")) for n, v, bl in checks],
                           "run_ts string, check_name string, failing_rows long, blocking boolean, status string")
dq.write.mode("append").format("delta").saveAsTable("silver_dq_log")
display(dq)
failed = [n for n, v, bl in checks if bl and v > 0]
if failed:
    raise Exception(f"Blocking data-quality checks failed: {failed}")

# %%
for name, df in {"silver_sales_lines": s, "silver_customers": crm, "silver_support_tickets": tk,
                 "silver_email_campaigns": camp, "silver_email_events": ev}.items():
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")
