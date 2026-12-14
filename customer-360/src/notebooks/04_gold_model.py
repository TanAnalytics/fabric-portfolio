# %% [markdown]
# # 04 Gold: Customer 360 star schema
# Snapshot date: 10 Dec 2011 (the day after the last transaction).
# - `gold_dim_customer`: one row per customer with CRM profile, lifetime metrics, RFM scores and segment, lapse flag,
#   service and email summary, cohort month, and a 0-1 lapse-risk score
# - `gold_dim_segment`, `gold_dim_date`, `gold_dim_product`
# - `gold_fact_sales` (line level, customers only), `gold_fact_tickets`, `gold_fact_email`, `gold_email_funnel`
# - `gold_cohort_retention`: % of each monthly cohort buying again N months later (feeds the heatmap)
#
# RFM: quintiles 1-5 (ties broken by customer ID). Segments: Champions R>=4,F>=4 · Loyal R>=3,F>=3 · New R>=4,F=1 ·
# Promising R>=3,F<=2 · Can't lose R<=2,F>=4 · At risk R<=2,F=3 · Hibernating otherwise. Lapsed = no order in 180+ days.

# %%
from pyspark.sql import functions as F, Window
SNAPSHOT = "2011-12-10"
sales = spark.table("silver_sales_lines").filter("has_customer")
crm = spark.table("silver_customers"); tk = spark.table("silver_support_tickets"); ev = spark.table("silver_email_events")

# %%
pos = sales.filter("NOT is_return AND quantity > 0")
life = (pos.groupBy("customer_id").agg(F.min("invoice_date").alias("first_order_date"), F.max("invoice_date").alias("last_order_date"),
                                       F.countDistinct("invoice").alias("orders"), F.sum("line_value").alias("gross_revenue"),
                                       F.first("country").alias("country"))
        .join(sales.filter("is_return").groupBy("customer_id").agg(F.sum("line_value").alias("returns_value")), "customer_id", "left")
        .fillna({"returns_value": 0})
        .withColumn("net_revenue", (F.col("gross_revenue") + F.col("returns_value")).cast("decimal(14,2)"))
        .withColumn("recency_days", F.datediff(F.lit(SNAPSHOT), "last_order_date")))
w = lambda col, asc=True: Window.orderBy(F.col(col).asc() if asc else F.col(col).desc(), F.col("customer_id"))
rfm = (life.withColumn("r_score", 6 - F.ntile(5).over(w("recency_days")))
           .withColumn("f_score", F.ntile(5).over(w("orders")))
           .withColumn("m_score", F.ntile(5).over(w("net_revenue"))))
R, Fq = F.col("r_score"), F.col("f_score")
rfm = (rfm.withColumn("rfm_segment",
          F.when((R >= 4) & (Fq >= 4), "Champions").when((R >= 3) & (Fq >= 3), "Loyal").when((R >= 4) & (Fq <= 1), "New")
           .when((R >= 3) & (Fq <= 2), "Promising").when((R <= 2) & (Fq >= 4), "Can't lose").when((R <= 2) & (Fq == 3), "At risk")
           .otherwise("Hibernating"))
          .withColumn("is_lapsed", F.col("recency_days") > 180)
          .withColumn("cohort_month", F.trunc("first_order_date", "month"))
          .withColumn("lapse_risk_score", F.round(F.least(F.col("recency_days") / 365, F.lit(1.0)) * 0.6 + F.when(F.col("orders") < 3, 0.4).otherwise(0.0), 3)))
svc = tk.groupBy("customer_id").agg(F.count("*").alias("tickets"), F.avg("csat_score").alias("avg_csat"))
em = ev.groupBy("customer_id").agg(F.count("*").alias("emails_sent"), F.sum(F.col("opened").cast("int")).alias("emails_opened"),
                                   F.sum(F.col("clicked").cast("int")).alias("emails_clicked"))
dim_customer = (rfm.join(crm, "customer_id", "left").join(svc, "customer_id", "left").join(em, "customer_id", "left")
                .fillna({"tickets": 0, "emails_sent": 0, "emails_opened": 0, "emails_clicked": 0})
                .withColumn("customer_label", F.concat(F.lit("Customer "), F.col("customer_id"))))

SEG = [(1, "Champions", "#10B981", "Bought recently and often"), (2, "Loyal", "#0E7490", "Regular buyers"),
       (3, "Promising", "#38BDF8", "Recent, few orders"), (4, "New", "#6366F1", "First order very recently"),
       (5, "At risk", "#F59E0B", "Used to buy, gone quiet"), (6, "Can't lose", "#F43F5E", "Big past buyers, now lapsing"),
       (7, "Hibernating", "#94A3B8", "Low value, long gone")]
dim_segment = spark.createDataFrame(SEG, "segment_order int, rfm_segment string, colour_hex string, description string")

d = (spark.sql("SELECT explode(sequence(to_date('2009-12-01'), to_date('2011-12-31'), interval 1 day)) AS date")
     .withColumn("date_key", F.date_format("date", "yyyyMMdd").cast("int")).withColumn("year", F.year("date"))
     .withColumn("month_start", F.trunc("date", "month")).withColumn("month_label", F.date_format("date", "MMM yy")))
prod = (pos.groupBy("stock_code", "description").count()
        .withColumn("rn", F.row_number().over(Window.partitionBy("stock_code").orderBy(F.desc("count"), "description")))
        .filter("rn = 1").select("stock_code", F.initcap("description").alias("product")))

# %%
fact_sales = sales.select("invoice", F.date_format("invoice_date", "yyyyMMdd").cast("int").alias("date_key"), "invoice_date",
                          "customer_id", "stock_code", "quantity", "unit_price", "line_value", "is_return")
fact_tickets = tk.select("ticket_id", "customer_id", F.date_format("opened_at", "yyyyMMdd").cast("int").alias("date_key"),
                         F.to_date("opened_at").alias("opened_date"), "category", "priority", "channel", "resolution_hours", "csat_score")
fact_email = ev.select("customer_id", "campaign_id", F.date_format("sent_date", "yyyyMMdd").cast("int").alias("date_key"),
                       F.col("opened").cast("int").alias("opened"), F.col("clicked").cast("int").alias("clicked"),
                       F.col("unsubscribed").cast("int").alias("unsubscribed"))
funnel = (ev.groupBy("customer_id").agg(F.count("*").alias("Sent"), F.sum(F.col("opened").cast("int")).alias("Opened"),
                                        F.sum(F.col("clicked").cast("int")).alias("Clicked"))
          .select("customer_id", F.expr("stack(3, 1, 'Sent', Sent, 2, 'Opened', Opened, 3, 'Clicked', Clicked) AS (stage_order, stage, emails)")))

# %%
m = pos.select("customer_id", F.trunc("invoice_date", "month").alias("m")).distinct()
coh = m.join(rfm.select("customer_id", "cohort_month"), "customer_id").withColumn("months_since", F.months_between("m", "cohort_month").cast("int"))
size = coh.filter("months_since = 0").groupBy("cohort_month").agg(F.count("*").alias("cohort_size"))
cohort = (coh.groupBy("cohort_month", "months_since").agg(F.count("*").alias("active_customers")).join(size, "cohort_month")
          .withColumn("retention_pct", F.round(F.col("active_customers") / F.col("cohort_size"), 4)).filter("months_since <= 12"))

# %%
tables = {"gold_dim_customer": dim_customer, "gold_dim_segment": dim_segment, "gold_dim_date": d, "gold_dim_product": prod,
          "gold_fact_sales": fact_sales, "gold_fact_tickets": fact_tickets, "gold_fact_email": fact_email,
          "gold_email_funnel": funnel, "gold_cohort_retention": cohort}
for name, df in tables.items():
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")

# %%
# Reconciliation: customer lifetime revenue must equal the customer sales lines
c_rev = float(spark.table("gold_dim_customer").agg(F.sum("net_revenue")).first()[0])
f_rev = float(spark.table("gold_fact_sales").join(spark.table("gold_dim_customer").select("customer_id"), "customer_id").agg(F.sum("line_value")).first()[0])
assert abs(c_rev - f_rev) < 1, f"Revenue does not reconcile: {c_rev} vs {f_rev}"
print(f"Reconciled net revenue £{c_rev:,.0f} across {spark.table('gold_dim_customer').count():,} customers")
