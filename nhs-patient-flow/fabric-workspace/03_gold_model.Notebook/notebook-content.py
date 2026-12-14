# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "5ea9f447-3295-45d6-bc62-4c026b888f8a",
# META       "default_lakehouse_name": "patient_flow",
# META       "default_lakehouse_workspace_id": "3d0aa1e4-0b5e-4acf-9a83-2c0d1e0707e4"
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 03 Gold: star schema for the patient flow report
# **Dimensions:** `gold_dim_month` (reporting month, FY label, A&E 4-hour target), `gold_dim_date` (weekday), `gold_dim_hour`, `gold_dim_triage`,
# `gold_dim_pathway`, `gold_dim_time_band` (half-hour bands of time in department), `gold_dim_dept`, `gold_dim_ward`, `gold_dim_specialty`,
# plus `gold_dim_trend_month` and `gold_dim_trend_date` (unrelated copies used as chart axes so trends can show history before the selected month)
# 
# **Facts:**
# - `gold_fact_ae`: one row per A&E attendance (4-hour and 12-hour flags, pathway, time band)
# - `gold_fact_bed_day`: midnight bed census by date, ward and the patient's specialty (occupied, delayed discharge (NCTR), 21+ day stays)
# - `gold_fact_daily`: one row per day for the trust (beds available, occupied, occupancy and 7-day average, admissions, discharges)
# - `gold_fact_discharges`: one row per discharge (length of stay, before noon, elective or not)
# - `gold_bench_england_ae`, `gold_bench_england_beds`: real NHS England benchmarks (OGL v3.0)


# CELL ********************

from pyspark.sql import functions as F, Window
START, END_DAY = "2023-04-01", "2026-11-30"
MK = lambda c: (F.year(c) * 100 + F.month(c)).cast("int")
ae = spark.table("silver_ae_attendances"); sp = spark.table("silver_inpatient_spells"); wards = spark.table("silver_wards")

# ---- calendar
dates = spark.sql(f"SELECT explode(sequence(to_date('{START}'), to_date('{END_DAY}'), interval 1 day)) AS date")
dim_date = (dates.withColumn("month_key", MK("date")).withColumn("weekday_num", ((F.dayofweek("date") + 5) % 7 + 1).cast("int"))   # 1 = Monday
            .withColumn("weekday", F.date_format("date", "E")).withColumn("is_weekend", F.col("weekday_num") >= 6)
            .withColumn("is_winter", F.month("date").isin(12, 1, 2, 3)))
fy = F.when(F.month("month_start") >= 4, F.year("month_start")).otherwise(F.year("month_start") - 1)
TARGET = F.create_map(*[x for k, v in {2023: .76, 2024: .78, 2025: .78, 2026: .82}.items() for x in (F.lit(k), F.lit(v))])   # NHS planning guidance, 4-hour by March
dim_month = (dates.select(F.trunc("date", "month").alias("month_start")).distinct()
             .withColumn("month_end", F.last_day("month_start")).withColumn("month_key", MK("month_start")).withColumn("year", F.year("month_start"))
             .withColumn("month_label", F.date_format("month_start", "MMM yyyy")).withColumn("month_short", F.date_format("month_start", "MMM yy"))
             .withColumn("fy_start_year", fy).withColumn("fy_label", F.concat(F.lit("FY "), (fy % 100).cast("string"), F.lit("/"), ((fy + 1) % 100).cast("string")))
             .withColumn("days_in_month", F.dayofmonth("month_end")).withColumn("is_winter", F.month("month_start").isin(12, 1, 2, 3))
             .withColumn("ae_4h_target", TARGET[fy])
             .withColumn("month_index", (F.row_number().over(Window.orderBy("month_key")) - 1).cast("int")))
dim_trend_month = dim_month.select("month_key", "month_start", "month_label", "month_short", "month_index", "fy_label", "ae_4h_target")
dim_trend_date = dim_date.select("date", "month_key").join(dim_month.select("month_key", "month_index"), "month_key")
dim_hour = spark.range(24).select(F.col("id").cast("int").alias("hour")).withColumn("hour_label", F.format_string("%02d:00", "hour"))
dim_triage = spark.createDataFrame([(1, "Cat 1", "Immediate"), (2, "Cat 2", "Very urgent"), (3, "Cat 3", "Urgent"), (4, "Cat 4", "Standard"), (5, "Cat 5", "Non-urgent")],
                                   "triage_category int, triage_label string, triage_name string")
dim_pathway = spark.createDataFrame([(1, "Not admitted"), (2, "Admitted")], "pathway_order int, pathway string")
dim_band = (spark.range(48).select(F.col("id").cast("int").alias("time_band"))
            .withColumn("band_hours", F.col("time_band") / 2.0)
            .withColumn("band_label", F.when(F.col("time_band") == 47, "23.5h+").otherwise(F.concat(F.format_number(F.col("time_band") / 2.0, 1), F.lit("h")))))
dim_dept = spark.createDataFrame([(1, "Type 1 ED"), (3, "Type 3 UTC")], "dept_type int, dept_label string")
dim_ward = wards.select("ward_id", "ward_name", F.col("specialty").alias("ward_specialty"), "core_beds", "escalation_beds")
SPEC = ["Elderly Care", "General Medicine", "Respiratory", "Cardiology", "General Surgery", "Trauma & Orthopaedics", "Gynaecology", "Paediatrics"]
dim_spec = spark.createDataFrame(list(enumerate(SPEC, 1)), "specialty_order int, specialty string")


# CELL ********************

# ---- A&E attendances
fact_ae = (ae.filter(F.col("arrival_date").between(START, END_DAY))
           .select("attendance_id", "arrival_date", MK("arrival_date").alias("month_key"), F.hour("arrival_ts").alias("arrival_hour"), "dept_type", "triage_category",
                   "arrival_mode", (F.col("arrival_mode") == "Ambulance").cast("int").alias("is_ambulance"),
                   F.when(F.col("is_admitted"), "Admitted").otherwise("Not admitted").alias("pathway"), F.col("is_admitted").cast("int").alias("is_admitted"),
                   F.round("minutes_in_dept", 1).alias("minutes_in_dept"), F.col("within_4h").cast("int").alias("within_4h"), F.col("over_12h").cast("int").alias("over_12h"),
                   F.least(F.floor(F.col("minutes_in_dept") / 30), F.lit(47)).cast("int").alias("time_band")))

# ---- midnight bed census: a patient occupies a bed on day d if admitted on or before midnight at the end of d and discharged after it
OPEN_END = F.lit("2099-01-01 00:00:00").cast("timestamp")
s = (sp.withColumn("dis", F.coalesce("discharge_ts", OPEN_END)).withColumn("mo", F.coalesce("medically_optimised_ts", OPEN_END))
     .withColumn("d0", F.greatest(F.to_date(F.col("admission_ts") - F.expr("INTERVAL 1 SECOND")), F.lit(START).cast("date")))
     .withColumn("d1", F.least(F.date_sub(F.to_date(F.col("dis") - F.expr("INTERVAL 1 SECOND")), 1), F.lit(END_DAY).cast("date")))
     .filter("d1 >= d0"))
nights = (s.select("spell_id", "ward_id", "specialty", "admission_ts", "mo", F.explode(F.sequence("d0", "d1")).alias("date"))
          .withColumn("t", F.to_timestamp(F.date_add("date", 1))))
fact_bed = (nights.groupBy("date", "ward_id", "specialty")
            .agg(F.count("*").alias("occupied"), F.sum((F.col("mo") <= F.col("t")).cast("int")).alias("nctr"),
                 F.sum(((F.unix_timestamp("t") - F.unix_timestamp("admission_ts")) >= 21 * 86400).cast("int")).alias("long_stay_21"))
            .withColumn("month_key", MK("date")))

# ---- trust daily flow
beds = wards.agg(F.sum("core_beds").alias("core"), F.sum("escalation_beds").alias("esc")).first()
adm = sp.groupBy(F.to_date("admission_ts").alias("date")).agg(F.count("*").alias("admissions"))
dis = (sp.filter("discharge_ts IS NOT NULL").groupBy(F.to_date("discharge_ts").alias("date"))
       .agg(F.count("*").alias("discharges"), F.sum((F.hour("discharge_ts") < 12).cast("int")).alias("discharges_before_noon")))
cen = fact_bed.groupBy("date").agg(F.sum("occupied").alias("occupied"), F.sum("nctr").alias("nctr"), F.sum("long_stay_21").alias("long_stay_21"))
w7 = Window.orderBy("date").rowsBetween(-6, 0)
fact_daily = (dim_date.select("date", "month_key", "is_winter").join(cen, "date", "left").join(adm, "date", "left").join(dis, "date", "left").fillna(0)
              .withColumn("available_beds", F.lit(beds.core) + F.when(F.col("is_winter"), F.lit(beds.esc)).otherwise(0))
              .withColumn("occupancy", F.col("occupied") / F.col("available_beds"))
              .withColumn("occupancy_7d", F.avg("occupancy").over(w7)).drop("is_winter"))

# ---- discharges
fact_dis = (sp.filter(F.to_date("discharge_ts").between(START, END_DAY))
            .select("spell_id", F.to_date("discharge_ts").alias("discharge_date"), MK("discharge_ts").alias("month_key"), "specialty", "ward_id", "admission_method",
                    F.col("is_elective").cast("int").alias("is_elective"), F.round("los_days", 3).alias("los_days"),
                    (F.hour("discharge_ts") < 12).cast("int").alias("before_noon"), "discharge_destination"))

# ---- England benchmarks
bench_ae = spark.table("silver_nhse_ae_monthly").filter(F.col("month_key").between(202304, int(END_DAY[:7].replace("-", "")))) \
    .select("month_key", "eng_pct_4h_all", "eng_pct_4h_type1", "eng_type1_attendances", "eng_total_attendances", "eng_12h_dta_waits")
bench_beds = (spark.table("silver_nhse_beds_quarterly")
              .withColumn("quarter_label", F.concat(F.lit("Q"), F.when(F.col("month_key") % 100 == 6, "1").when(F.col("month_key") % 100 == 9, "2")
                                                    .when(F.col("month_key") % 100 == 12, "3").otherwise("4"), F.lit(" "), F.substring("financial_year", 3, 2), F.lit("/"), F.substring("financial_year", 6, 2)))
              .select("month_key", "quarter_label", "eng_ga_beds_available", "eng_ga_beds_occupied", "eng_ga_occupancy"))


# CELL ********************

out = {"gold_dim_month": dim_month, "gold_dim_date": dim_date, "gold_dim_trend_month": dim_trend_month, "gold_dim_trend_date": dim_trend_date, "gold_dim_hour": dim_hour,
       "gold_dim_triage": dim_triage, "gold_dim_pathway": dim_pathway, "gold_dim_time_band": dim_band, "gold_dim_dept": dim_dept, "gold_dim_ward": dim_ward,
       "gold_dim_specialty": dim_spec, "gold_fact_ae": fact_ae, "gold_fact_bed_day": fact_bed, "gold_fact_daily": fact_daily, "gold_fact_discharges": fact_dis,
       "gold_bench_england_ae": bench_ae, "gold_bench_england_beds": bench_beds}
for name, df in out.items():
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")


# CELL ********************

# reconciliation: November 2026 headline numbers (the approved mockup) and internal consistency
nov = spark.sql("""SELECT AVG(within_4h) AS pct4, SUM(CASE WHEN dept_type = 1 THEN over_12h END) / SUM(CASE WHEN dept_type = 1 THEN 1 END) AS p12, COUNT(*) AS n
                   FROM gold_fact_ae WHERE month_key = 202611""").first()
d = spark.sql("SELECT AVG(occupancy) AS occ, AVG(nctr) AS nctr FROM gold_fact_daily WHERE month_key = 202611").first()
print(nov, d)
assert abs(nov.pct4 - 0.752) < 0.002 and abs(d.occ - 0.916) < 0.002 and abs(d.nctr - 76.5) < 1, "gold does not reconcile to the mockup"
assert spark.table("gold_fact_ae").count() == ae.filter(F.col("arrival_date").between(START, END_DAY)).count()
assert spark.table("gold_fact_daily").count() == spark.table("gold_dim_date").count()
assert spark.sql("SELECT COUNT(*) FROM gold_fact_bed_day b LEFT ANTI JOIN gold_dim_ward w ON b.ward_id = w.ward_id").first()[0] == 0
assert spark.sql("SELECT COUNT(*) FROM gold_fact_bed_day b LEFT ANTI JOIN gold_dim_specialty s ON b.specialty = s.specialty").first()[0] == 0
print("gold reconciles")

