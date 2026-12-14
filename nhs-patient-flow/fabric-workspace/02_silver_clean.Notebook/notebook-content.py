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

# # 02 Silver: type, clean and validate the trust extracts and the NHS England benchmarks
# - `silver_patients`, `silver_wards`: typed reference data
# - `silver_ae_attendances`: typed A&E attendances with time in department (minutes), 4-hour and 12-hour flags, pathway (admitted or not)
# - `silver_inpatient_spells`: typed hospital stays with length of stay, delayed-discharge (NCTR) days and an `is_open` flag for patients still in hospital
# - `silver_nhse_ae_monthly`: England A&E performance by month (real, NHS England, OGL v3.0)
# - `silver_nhse_beds_quarterly`: England general & acute (G&A) beds available and occupied by quarter (KH03, OGL v3.0)
# - `silver_dq_log`: every check for this run is appended; the notebook fails if a blocking check fails


# CELL ********************

from pyspark.sql import functions as F, Window
from datetime import datetime, timezone
RUN_TS = datetime.now(timezone.utc).isoformat()
EXTRACT_END = "2026-12-01 00:00:00"     # extracts run to the end of 30 Nov 2026
T = lambda c: F.trim(F.col(c)); TS = lambda c: F.to_timestamp(F.nullif(F.trim(F.col(c)), F.lit("")))
I = lambda c: F.col(c).cast("int")
bp, ba, bs, bw = (spark.table(f"bronze_{n}") for n in ["patients", "ae_attendances", "inpatient_spells", "wards"])
raw = {"patients": bp.count(), "ae": ba.count(), "spells": bs.count(), "wards": bw.count()}
bp, ba, bs, bw = bp.dropDuplicates(["patient_id"]), ba.dropDuplicates(["attendance_id"]), bs.dropDuplicates(["spell_id"]), bw.dropDuplicates(["ward_id"])

pat = bp.select(T("patient_id").alias("patient_id"), I("age_at_1_apr_2023").alias("age_at_1_apr_2023"), T("sex").alias("sex"), I("imd_decile").alias("imd_decile"))
wards = bw.select(T("ward_id").alias("ward_id"), T("ward_name").alias("ward_name"), T("specialty").alias("specialty"),
                  I("core_beds").alias("core_beds"), I("escalation_beds").alias("escalation_beds"))

ae = (ba.select(T("attendance_id").alias("attendance_id"), T("patient_id").alias("patient_id"), I("dept_type").alias("dept_type"),
                TS("arrival_ts").alias("arrival_ts"), T("arrival_mode").alias("arrival_mode"), I("triage_category").alias("triage_category"),
                I("age_on_arrival").alias("age_on_arrival"), TS("decision_to_admit_ts").alias("decision_to_admit_ts"), TS("departure_ts").alias("departure_ts"),
                T("disposition").alias("disposition"))
      .withColumn("dept_label", F.when(F.col("dept_type") == 1, "Type 1 ED").otherwise("Type 3 UTC"))
      .withColumn("is_admitted", F.col("disposition") == "Admitted")
      .withColumn("arrival_date", F.to_date("arrival_ts"))
      .withColumn("minutes_in_dept", (F.unix_timestamp("departure_ts") - F.unix_timestamp("arrival_ts")) / 60.0)
      .withColumn("within_4h", F.col("minutes_in_dept") <= 240)
      .withColumn("over_12h", F.col("minutes_in_dept") > 720)
      .withColumn("minutes_dta_to_departure", (F.unix_timestamp("departure_ts") - F.unix_timestamp("decision_to_admit_ts")) / 60.0))

sp = (bs.select(T("spell_id").alias("spell_id"), T("patient_id").alias("patient_id"), F.nullif(T("attendance_id"), F.lit("")).alias("attendance_id"),
                T("admission_method").alias("admission_method"), T("specialty").alias("specialty"), T("ward_id").alias("ward_id"),
                TS("admission_ts").alias("admission_ts"), TS("medically_optimised_ts").alias("medically_optimised_ts"), TS("discharge_ts").alias("discharge_ts"),
                F.nullif(T("discharge_destination"), F.lit("")).alias("discharge_destination"), I("age_on_admission").alias("age_on_admission"))
      .withColumn("mo_after_discharge", F.col("medically_optimised_ts") > F.col("discharge_ts"))
      # ward systems sometimes stamp "medically optimised" a few hours after the discharge time: cap it at discharge (logged as a WARN below)
      .withColumn("medically_optimised_ts", F.when(F.col("mo_after_discharge"), F.col("discharge_ts")).otherwise(F.col("medically_optimised_ts")))
      .withColumn("is_open", F.col("discharge_ts").isNull())
      .withColumn("is_elective", F.col("admission_method") == "Elective")
      .withColumn("los_days", (F.unix_timestamp("discharge_ts") - F.unix_timestamp("admission_ts")) / 86400.0)
      .withColumn("nctr_days", F.when(F.col("medically_optimised_ts").isNotNull(),
                  (F.unix_timestamp(F.coalesce("discharge_ts", F.lit(EXTRACT_END).cast("timestamp"))) - F.unix_timestamp("medically_optimised_ts")) / 86400.0)))


# CELL ********************

# NHS England benchmarks (strings in bronze)
nae = (spark.table("bronze_nhse_ae_monthly")
       .select(F.to_date(F.substring("period", 1, 10)).alias("month_start"),
               F.col("percentage_in_4_hours_or_less_all").cast("double").alias("eng_pct_4h_all"),
               F.col("percentage_in_4_hours_or_less_type_1").cast("double").alias("eng_pct_4h_type1"),
               F.col("type_1_departments_major_a_and_e").cast("double").alias("eng_type1_attendances"),
               F.col("total_attendances").cast("double").alias("eng_total_attendances"),
               F.col("number_of_patients_spending_gt_12_hours_from_decision_to_admit_to_admission").cast("double").alias("eng_12h_dta_waits"),
               F.col("source_file"))
       .withColumn("month_key", (F.year("month_start") * 100 + F.month("month_start")).cast("int"))
       .dropDuplicates(["month_key"]))
QEND = F.create_map(*[x for k, v in {"June": 6, "September": 9, "December": 12, "March": 3}.items() for x in (F.lit(k), F.lit(v))])
kh = (spark.table("bronze_nhse_kh03_trust").filter(F.trim("org_name") == "England")
      .withColumn("fy_start", F.substring("year", 1, 4).cast("int")).withColumn("q_month", QEND[F.trim("period_end")])
      .withColumn("q_year", F.when(F.col("q_month") == 3, F.col("fy_start") + 1).otherwise(F.col("fy_start")))
      .withColumn("month_key", (F.col("q_year") * 100 + F.col("q_month")).cast("int"))
      .withColumn("rev", F.lower("source_file").contains("revised").cast("int") + F.lower("source_file").contains("final").cast("int"))
      .withColumn("rn", F.row_number().over(Window.partitionBy("month_key").orderBy(F.desc("rev"), F.desc("source_file"))))
      .filter("rn = 1")
      .select("month_key", F.col("year").alias("financial_year"), F.trim("period_end").alias("quarter_end"),
              F.col("avail_ga").cast("double").alias("eng_ga_beds_available"), F.col("occ_ga").cast("double").alias("eng_ga_beds_occupied"), "source_file")
      .withColumn("eng_ga_occupancy", F.col("eng_ga_beds_occupied") / F.col("eng_ga_beds_available")))


# CELL ********************

dta_admits = ae.filter("is_admitted AND dept_type = 1")
checks = [
    ("duplicate_rows_removed", sum(raw.values()) - pat.count() - ae.count() - sp.count() - wards.count(), False),
    ("unparsed_timestamps", ae.filter("arrival_ts IS NULL OR departure_ts IS NULL").count() + sp.filter("admission_ts IS NULL").count(), True),
    ("departure_before_arrival", ae.filter("minutes_in_dept < 0").count(), True),
    ("admitted_without_decision_to_admit", ae.filter("is_admitted AND decision_to_admit_ts IS NULL").count(), True),
    ("decision_outside_attendance", ae.filter("decision_to_admit_ts < arrival_ts OR decision_to_admit_ts > departure_ts").count(), True),
    ("unknown_triage_category", ae.filter("triage_category NOT BETWEEN 1 AND 5 OR triage_category IS NULL").count(), True),
    ("attendance_unknown_patient", ae.join(pat, "patient_id", "left_anti").count(), True),
    ("discharge_before_admission", sp.filter("los_days < 0").count(), True),
    ("medically_optimised_before_admission", sp.filter("medically_optimised_ts < admission_ts").count(), True),
    ("medically_optimised_after_discharge_capped", sp.filter("mo_after_discharge").count(), False),
    ("spell_unknown_ward", sp.join(wards, "ward_id", "left_anti").count(), True),
    ("spell_attendance_before_extract", sp.filter("attendance_id IS NOT NULL").join(ae, "attendance_id", "left_anti").count(), False),
    ("spell_admitted_before_extract_start", sp.filter("admission_ts < '2023-04-01'").count(), False),   # warm-up stays already in hospital on 1 Apr 2023
    ("patients_still_in_hospital", sp.filter("is_open").count(), False),
    ("ward_without_beds", wards.filter("core_beds <= 0").count(), True),
    ("nhse_ae_months", 0 if nae.filter("month_key >= 202304").count() >= 44 else 1, True),
    ("nhse_beds_quarters", 0 if kh.count() >= 14 else 1, True),
]
dq = spark.createDataFrame([(RUN_TS, n, int(v), b, "FAIL" if (v > 0 and b) else ("WARN" if v > 0 else "PASS")) for n, v, b in checks],
                           "run_ts string, check_name string, failing_rows long, blocking boolean, status string")
dq.write.mode("append").format("delta").saveAsTable("silver_dq_log")
display(dq)
failed = [n for n, v, b in checks if b and v > 0]
if failed:
    raise Exception(f"Blocking data-quality checks failed: {failed}")


# CELL ********************

sp = sp.drop("mo_after_discharge")
out = {"silver_patients": pat, "silver_wards": wards, "silver_ae_attendances": ae, "silver_inpatient_spells": sp,
       "silver_nhse_ae_monthly": nae, "silver_nhse_beds_quarterly": kh}
for name, df in out.items():
    df.withColumn("_silver_loaded_at", F.lit(RUN_TS).cast("timestamp")).write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(name)
    print(f"{name}: {spark.table(name).count():,} rows")

