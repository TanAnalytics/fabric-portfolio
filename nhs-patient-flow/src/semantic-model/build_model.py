import uuid, os, json, sys
OUT = sys.argv[1]; os.makedirs(OUT + "/definition/tables", exist_ok=True)
g = lambda: str(uuid.uuid5(uuid.NAMESPACE_URL, "tananalytics-nhs/" + str(g.n) + str(setattr(g, 'n', g.n + 1)))); g.n = 0
TM = {"date": "dateTime", "integer": "int64", "long": "int64", "string": "string", "double": "double", "boolean": "boolean"}
PCT1, PCT0, N0, N1 = "0.0%", "0%", "#,0", "#,0.0"
H = lambda c, t="integer": (c, t, 1, {})          # hidden column
C = lambda c, t="string", **k: (c, t, 0, k)
T = {
 "Period": ("gold_dim_month", [H("month_key"), C("month_start", "date", formatString="mmm yyyy"), H("month_end", "date"), C("year", "integer", formatString="0"),
            C("month_label", sortByColumn="month_key"), C("month_short", sortByColumn="month_key"), H("fy_start_year"), C("fy_label", sortByColumn="fy_start_year"),
            H("days_in_month"), H("is_winter", "boolean"), C("ae_4h_target", "double", formatString=PCT0), H("month_index")]),
 "Date": ("gold_dim_date", [C("date", "date", formatString="dd mmm yyyy"), H("month_key"), H("weekday_num"), C("weekday", sortByColumn="weekday_num"), H("is_weekend", "boolean"), H("is_winter", "boolean")]),
 "Trend Month": ("gold_dim_trend_month", [H("month_key"), C("month_start", "date", formatString="mmm yy"), C("month_label", sortByColumn="month_key"), C("month_short", sortByColumn="month_key"),
                 H("month_index"), C("fy_label"), H("ae_4h_target", "double")]),
 "Trend Date": ("gold_dim_trend_date", [C("date", "date", formatString="dd mmm yy"), H("month_key"), H("month_index")]),
 "Hour": ("gold_dim_hour", [H("hour"), C("hour_label", sortByColumn="hour")]),
 "Triage": ("gold_dim_triage", [H("triage_category"), C("triage_label", sortByColumn="triage_category"), C("triage_name", sortByColumn="triage_category")]),
 "Pathway": ("gold_dim_pathway", [H("pathway_order"), C("pathway", sortByColumn="pathway_order")]),
 "Time Band": ("gold_dim_time_band", [H("time_band"), C("band_hours", "double", formatString="0.0"), C("band_label", sortByColumn="time_band")]),
 "Department": ("gold_dim_dept", [H("dept_type"), C("dept_label", sortByColumn="dept_type")]),
 "Ward": ("gold_dim_ward", [H("ward_id", "string"), C("ward_name"), C("ward_specialty"), C("core_beds", "integer"), C("escalation_beds", "integer")]),
 "Specialty": ("gold_dim_specialty", [H("specialty_order"), C("specialty", sortByColumn="specialty_order")]),
 "Attendances": ("gold_fact_ae", [H("attendance_id", "string"), H("arrival_date", "date"), H("month_key"), H("arrival_hour"), H("dept_type"), H("triage_category"),
                 C("arrival_mode"), H("is_ambulance"), H("pathway", "string"), H("is_admitted"), C("minutes_in_dept", "double"), H("within_4h"), H("over_12h"), H("time_band")]),
 "Bed Census": ("gold_fact_bed_day", [H("date", "date"), H("ward_id", "string"), H("specialty", "string"), H("occupied"), H("nctr"), H("long_stay_21"), H("month_key")]),
 "Daily Flow": ("gold_fact_daily", [H("date", "date"), H("month_key"), H("occupied", "long"), H("nctr", "long"), H("long_stay_21", "long"), H("admissions", "long"), H("discharges", "long"),
                H("discharges_before_noon", "long"), H("available_beds"), H("occupancy", "double"), H("occupancy_7d", "double")]),
 "Discharges": ("gold_fact_discharges", [H("spell_id", "string"), H("discharge_date", "date"), H("month_key"), H("specialty", "string"), H("ward_id", "string"), C("admission_method"),
                H("is_elective"), C("los_days", "double", formatString="0.0"), H("before_noon"), C("discharge_destination")]),
 "England AE": ("gold_bench_england_ae", [H("month_key"), H("eng_pct_4h_all", "double"), H("eng_pct_4h_type1", "double"), H("eng_type1_attendances", "double"),
                H("eng_total_attendances", "double"), H("eng_12h_dta_waits", "double")]),
 "England Beds": ("gold_bench_england_beds", [H("month_key"), C("quarter_label"), H("eng_ga_beds_available", "double"), H("eng_ga_beds_occupied", "double"), H("eng_ga_occupancy", "double")]),
}
K = "VAR k = MAX(Period[month_key]) "
FY = "VAR fy = MAX(Period[fy_start_year]) "
FYTD = "REMOVEFILTERS(Period), Period[fy_start_year] = fy, Period[month_key] <= k"
T1 = "Department[dept_type] = 1"
# trend measures sit on the unrelated 'Trend Month' axis: show history up to the month picked in the Period slicer
def trend(expr, last=None):
    win = f"mi <= ki && mi > ki - {last}" if last else "m <= k"
    return ("VAR k = MAX(Period[month_key]) VAR ki = MAX(Period[month_index]) VAR m = SELECTEDVALUE('Trend Month'[month_key]) VAR mi = SELECTEDVALUE('Trend Month'[month_index]) "
            f"RETURN IF(NOT ISBLANK(m) && {win}, CALCULATE({expr}, REMOVEFILTERS(Period), Period[month_key] = m))")
M = {
 "Attendances": [
  ("Days In Period", "SUM(Period[days_in_month])", N0, "Calendar days in the selected month(s)"),
  ("Month Label", '"as at " & FORMAT(MAX(Period[month_end]), "dd mmm yyyy")', "", ""),
  ("Total Attendances", "COUNTROWS(Attendances)", N0, "A&E attendances (Type 1 emergency department and Type 3 urgent treatment centre)"),
  ("Attendances per Day", "DIVIDE([Total Attendances], [Days In Period])", N0, "Attendances divided by calendar days"),
  ("Type 1 Attendances", f"CALCULATE([Total Attendances], {T1})", N0, ""),
  ("Pct Within 4h", "DIVIDE(SUM(Attendances[within_4h]), [Total Attendances])", PCT1, "NHS 4-hour standard: share of patients admitted, transferred or discharged within 4 hours of arrival"),
  ("Type 1 Pct Within 4h", f"CALCULATE([Pct Within 4h], {T1})", PCT1, "4-hour performance for the Type 1 emergency department only"),
  ("12h Waits", f"CALCULATE(SUM(Attendances[over_12h]), {T1})", N0, "Type 1 patients who spent more than 12 hours in the department from arrival"),
  ("Pct Over 12h", "DIVIDE([12h Waits], [Type 1 Attendances])", PCT1, "12-hour waits from arrival as a share of Type 1 attendances"),
  ("Ambulance per Day", f"DIVIDE(CALCULATE(SUM(Attendances[is_ambulance]), {T1}), [Days In Period])", N0, "Type 1 arrivals by ambulance per day"),
  ("Ambulance Share", f"DIVIDE(CALCULATE(SUM(Attendances[is_ambulance]), {T1}), [Type 1 Attendances])", PCT0, ""),
  ("Conversion Rate", f"DIVIDE(CALCULATE(SUM(Attendances[is_admitted]), {T1}), [Type 1 Attendances])", PCT1, "Share of Type 1 attendances admitted to a ward"),
  ("England Pct 4h", "AVERAGE('England AE'[eng_pct_4h_all])", PCT1, "NHS England, all types, same month (OGL v3.0)"),
  ("England Type 1 Pct 4h", "AVERAGE('England AE'[eng_pct_4h_type1])", PCT1, "NHS England, Type 1 departments, same month"),
  ("Target 4h", "MAX(Period[ae_4h_target])", PCT0, "4-hour ambition for March of the financial year in NHS planning guidance (76% 23/24, 78% 24/25 and 25/26, 82% 26/27)"),
  ("Pct 4h Label", 'FORMAT([Pct Within 4h], "0.0%")', "", ""),
  ("Type 1 4h Label", 'FORMAT([Type 1 Pct Within 4h], "0.0%")', "", ""),
  ("Pct 12h Label", 'FORMAT([Pct Over 12h], "0.0%")', "", ""),
  ("Conversion Label", 'FORMAT([Conversion Rate], "0.0%")', "", ""),
  ("4h Sub Label", '"England " & FORMAT([England Pct 4h], "0.0%") & " · target " & FORMAT([Target 4h], "0%") & " by Mar " & FORMAT(MOD(MAX(Period[fy_start_year]) + 1, 100), "00")', "", ""),
  ("4h Chip", 'VAR gap = [Pct Within 4h] - [Target 4h] RETURN IF(gap >= 0, "ON TARGET", IF(gap > -0.03, "NEAR", "BELOW"))', "", ""),
  ("4h Chip Colour", 'VAR gap = [Pct Within 4h] - [Target 4h] RETURN IF(gap >= 0, "#16A34A", IF(gap > -0.03, "#F59E0B", "#DC2626"))', "", ""),
  ("T1 Sub Label", '"England Type 1 " & FORMAT([England Type 1 Pct 4h], "0.0%")', "", ""),
  ("12h Sub Label", 'FORMAT([12h Waits], "#,0") & " patients · Type 1"', "", ""),
  ("12h Chip", 'IF([Pct Over 12h] > 0.02, "RED", "GREEN")', "", "RAG on 12-hour waits: red above 2% of Type 1 attendances"),
  ("12h Chip Colour", 'IF([Pct Over 12h] > 0.02, "#DC2626", "#16A34A")', "", ""),
  ("Attendances Sub Label", 'FORMAT(DIVIDE([Type 1 Attendances], [Days In Period]), "#,0") & " Type 1 · " & FORMAT(DIVIDE([Total Attendances] - [Type 1 Attendances], [Days In Period]), "#,0") & " UTC"', "", ""),
  ("Ambulance Sub Label", 'FORMAT([Ambulance Share], "0%") & " of Type 1 arrivals"', "", ""),
  ("Trend Pct 4h", trend("[Pct Within 4h]"), PCT1, "Trust 4-hour performance by month, up to the selected month"),
  ("Trend England 4h", trend("[England Pct 4h]"), PCT1, ""),
  ("Trend Target 4h", "VAR k = MAX(Period[month_key]) VAR m = SELECTEDVALUE('Trend Month'[month_key]) RETURN IF(m <= k && m >= 202404, MAX('Trend Month'[ae_4h_target]))", PCT0, ""),
  ("Trend Pct 12h", trend("[Pct Over 12h]", 20), PCT1, "12-hour waits, last 20 months"),
  ("Trend Pct 12h All", trend("[Pct Over 12h]"), PCT1, "12-hour waits by month, up to the selected month"),
  ("Trend 12h Colour", 'VAR v = [Trend Pct 12h] RETURN IF(v > 0.08, "#DC2626", IF(v > 0.04, "#F59E0B", "#16A34A"))', "", ""),
  ("Spark Pct 4h", trend("[Pct Within 4h]", 18), PCT1, ""),
  ("Spark Type 1 4h", trend("[Type 1 Pct Within 4h]", 18), PCT1, ""),
  ("Spark Pct 12h", trend("[Pct Over 12h]", 18), PCT1, ""),
  ("Spark Attendances", trend("[Attendances per Day]", 18), N0, ""),
  ("Spark Ambulance", trend("[Ambulance per Day]", 18), N0, ""),
  ("Spark Conversion", trend("[Conversion Rate]", 18), PCT1, ""),
  ("Arrivals per Hour FYTD", K + FY + f"RETURN DIVIDE(CALCULATE(COUNTROWS(Attendances), {T1}, {FYTD}), CALCULATE(COUNTROWS('Daily Flow'), {FYTD}))", N0,
   "Average Type 1 arrivals in each hour of each weekday, financial year to date"),
  ("Heatmap Fill", K + FY + "VAR v = [Arrivals per Hour FYTD] VAR mx = MAXX(CROSSJOIN(ALL('Date'[weekday], 'Date'[weekday_num]), ALL(Hour[hour], Hour[hour_label])), [Arrivals per Hour FYTD]) "
   "VAR a = DIVIDE(v, mx) RETURN SWITCH(TRUE(), a < 0.2, \"#F0FDFA\", a < 0.35, \"#CCFBF1\", a < 0.5, \"#99F6E4\", a < 0.62, \"#5EEAD4\", a < 0.74, \"#2DD4BF\", a < 0.86, \"#14B8A6\", a < 0.94, \"#0F766E\", \"#053B44\")", "", ""),
  ("Heatmap Font", K + FY + "VAR mx = MAXX(CROSSJOIN(ALL('Date'[weekday], 'Date'[weekday_num]), ALL(Hour[hour], Hour[hour_label])), [Arrivals per Hour FYTD]) RETURN IF(DIVIDE([Arrivals per Hour FYTD], mx) >= 0.74, \"#FFFFFF\", \"#0B1F24\")", "", ""),
  ("Patients per Month FYTD", K + FY + f"RETURN DIVIDE(CALCULATE(COUNTROWS(Attendances), {T1}, {FYTD}), CALCULATE(COUNTROWS(Period), {FYTD}))", N0,
   "Type 1 patients per month in each half-hour band of time in department, financial year to date"),
  ("Pct 4h FYTD", K + FY + f"RETURN CALCULATE([Pct Within 4h], {T1}, {FYTD})", PCT0, "Type 1 4-hour performance, financial year to date"),
  ("FYTD Label", 'MAX(Period[fy_label]) & " to " & FORMAT(MAX(Period[month_start]), "mmm yy")', "", ""),
 ],
 "Daily Flow": [
  ("Bed Occupancy", "DIVIDE(SUM('Daily Flow'[occupied]), SUM('Daily Flow'[available_beds]))", PCT1,
   "G&A bed occupancy at midnight: occupied beds / beds open (core beds, plus escalation beds December to March), averaged over the days"),
  ("England Occupancy", K + "VAR q = CALCULATE(MAX('England Beds'[month_key]), REMOVEFILTERS(Period), 'England Beds'[month_key] <= k) RETURN CALCULATE(AVERAGE('England Beds'[eng_ga_occupancy]), REMOVEFILTERS(Period), 'England Beds'[month_key] = q)", PCT1,
   "Latest published England G&A occupancy (KH03, quarterly) at or before the selected month"),
  ("Occupancy Sub Label", K + "VAR q = CALCULATE(MAX('England Beds'[month_key]), REMOVEFILTERS(Period), 'England Beds'[month_key] <= k) RETURN \"England \" & FORMAT([England Occupancy], \"0.0%\") & \" (KH03, \" & CALCULATE(MAX('England Beds'[quarter_label]), REMOVEFILTERS(Period), 'England Beds'[month_key] = q) & \")\"", "", ""),
  ("Occupancy Label", 'FORMAT([Bed Occupancy], "0.0%")', "", ""),
  ("Occupancy Chip", 'IF([Bed Occupancy] > 0.92, "ABOVE 92%", "≤ 92%")', "", "92% is the occupancy ceiling used in NHS planning"),
  ("Occupancy Chip Colour", 'IF([Bed Occupancy] > 0.92, "#F59E0B", "#16A34A")', "", ""),
  ("Delayed Discharges per Day", "DIVIDE(SUM('Daily Flow'[nctr]), [Days In Period])", N0, "Patients at midnight who no longer meet the criteria to reside (medically optimised) but are still in a bed"),
  ("NCTR Sub Label", '"patients a day · " & FORMAT(DIVIDE(SUM(\'Daily Flow\'[nctr]), SUM(\'Daily Flow\'[occupied])), "0%") & " of occupied beds"', "", ""),
  ("Long Stay per Day", "DIVIDE(SUM('Daily Flow'[long_stay_21]), [Days In Period])", N0, "Patients at midnight who have been in hospital 21 days or more"),
  ("Admissions per Day FYTD", K + FY + f"RETURN CALCULATE(AVERAGE('Daily Flow'[admissions]), {FYTD})", N0, "Average admissions on each weekday, financial year to date"),
  ("Discharges per Day FYTD", K + FY + f"RETURN CALCULATE(AVERAGE('Daily Flow'[discharges]), {FYTD})", N0, "Average discharges on each weekday, financial year to date"),
  ("Weekend Discharge Rate", "DIVIDE(CALCULATE(AVERAGE('Daily Flow'[discharges]), 'Date'[is_weekend] = TRUE()), CALCULATE(AVERAGE('Daily Flow'[discharges]), 'Date'[is_weekend] = FALSE()))", PCT0,
   "Average discharges on a Saturday or Sunday as a share of an average weekday"),
  ("Weekend Rate Label", 'FORMAT([Weekend Discharge Rate], "0%")', "", ""),
  ("Beds Label", 'FORMAT(SUM(Ward[core_beds]), "#,0") & " G&A beds · " & COUNTROWS(Ward) & " wards"', "", ""),
  ("Trend Occupancy 7d", "VAR k = MAX(Period[month_key]) VAR d = SELECTEDVALUE('Trend Date'[date]) VAR km = SELECTEDVALUE('Trend Date'[month_key]) "
   "RETURN IF(NOT ISBLANK(d) && km <= k, CALCULATE(SUM('Daily Flow'[occupancy_7d]), REMOVEFILTERS(Period), 'Daily Flow'[date] = d))", PCT1, "7-day rolling average G&A occupancy"),
  ("Trend England Occupancy", "VAR k = MAX(Period[month_key]) VAR km = SELECTEDVALUE('Trend Date'[month_key]) VAR qk = INT(km / 100) * 100 + ROUNDUP(MOD(km, 100) / 3, 0) * 3 "
   "RETURN IF(NOT ISBLANK(km) && km <= k, CALCULATE(AVERAGE('England Beds'[eng_ga_occupancy]), REMOVEFILTERS(Period), 'England Beds'[month_key] = qk))", PCT1, "England G&A occupancy for the quarter (KH03)"),
  ("Planning Ceiling", "0.92", PCT0, ""),
  ("Trend Occupancy", trend("[Bed Occupancy]"), PCT1, "Monthly G&A occupancy"),
  ("Exit Block Multiplier", "VAR k = MAX(Period[month_key]) VAR t = FILTER(ADDCOLUMNS(CALCULATETABLE(VALUES(Period[month_key]), REMOVEFILTERS(Period), Period[month_key] <= k), "
   "\"@x\", VAR mk = Period[month_key] RETURN CALCULATE([Bed Occupancy], REMOVEFILTERS(Period), Period[month_key] = mk) * 100, \"@y\", VAR mk = Period[month_key] RETURN CALCULATE([Pct Over 12h], REMOVEFILTERS(Period), Period[month_key] = mk)), [@y] > 0) "
   "VAR fit = LINESTX(t, LN(MAX([@y], 0.003)), [@x]) RETURN EXP(MAXX(fit, [Slope1]) * 3)", "0.0",
   "Exit block: log-linear fit of monthly 12-hour waits on occupancy; how many times 12-hour waits multiply when occupancy rises 3 points (e.g. 92% to 95%)"),
  ("Exit Block Label", '"92% → 95% occupancy:  12-hour waits ×" & FORMAT([Exit Block Multiplier], "0.0")', "", ""),
  ("Spark Occupancy", trend("[Bed Occupancy]", 18), PCT1, ""),
  ("Spark NCTR", trend("[Delayed Discharges per Day]", 18), N0, ""),
  ("Spark Long Stay", trend("[Long Stay per Day]", 18), N0, ""),
 ],
 "Bed Census": [
  ("Delayed Beds", "DIVIDE(SUM('Bed Census'[nctr]), [Days In Period])", N0, "Beds a day occupied by patients with no criteria to reside, by the patient's specialty or ward"),
  ("Ward Occupied", "DIVIDE(SUM('Bed Census'[occupied]), [Days In Period])", N0, "Average patients in the ward at midnight"),
  ("Ward Occupancy", "DIVIDE([Ward Occupied], SUM(Ward[core_beds]))", PCT0, "Average midnight occupancy against the ward's core beds; above 100% means escalation beds were open"),
  ("Ward Delayed", "DIVIDE(SUM('Bed Census'[nctr]), [Days In Period])", N0, ""),
  ("Ward Beds Label", 'VAR c = SUM(Ward[core_beds]) VAR e = SUM(Ward[escalation_beds]) RETURN IF(HASONEVALUE(Ward[ward_id]), c & IF(e > 0, "+" & e), FORMAT(c, "#,0"))', "", "Core beds, plus escalation beds where the ward has them"),
  ("Ward Colour", 'VAR r = [Ward Occupancy] RETURN IF(r >= 1, "#DC2626", IF(r >= 0.92, "#F59E0B", "#16A34A"))', "", "Red: escalation beds open (over 100% of core); amber: 92-100%; green: below 92%"),
 ],
 "Discharges": [
  ("Total Discharges", "COUNTROWS(Discharges)", N0, ""),
  ("NE Avg LOS", "CALCULATE(AVERAGE(Discharges[los_days]), Discharges[is_elective] = 0)", "0.0", "Average length of stay in days for non-elective patients discharged in the period"),
  ("NE Median LOS", "CALCULATE(MEDIAN(Discharges[los_days]), Discharges[is_elective] = 0)", "0.0", ""),
  ("LOS Label", 'FORMAT([NE Avg LOS], "0.0") & " days"', "", ""),
  ("LOS Sub Label", '"non-elective · median " & FORMAT([NE Median LOS], "0.0") & " days"', "", ""),
  ("Pct Before Noon", "DIVIDE(SUM(Discharges[before_noon]), [Total Discharges])", PCT0, "Share of discharges that leave the ward before 12:00 (goal 33%)"),
  ("Noon Label", 'FORMAT([Pct Before Noon], "0%")', "", ""),
  ("Noon Chip", 'IF([Pct Before Noon] < 0.25, "RED", IF([Pct Before Noon] < 0.33, "AMBER", "GREEN"))', "", ""),
  ("Noon Chip Colour", 'IF([Pct Before Noon] < 0.25, "#DC2626", IF([Pct Before Noon] < 0.33, "#F59E0B", "#16A34A"))', "", ""),
  ("Spark LOS", trend("[NE Avg LOS]", 18), "0.0", ""),
  ("Spark Noon", trend("[Pct Before Noon]", 18), PCT0, ""),
 ],
}
def q(n): return f"'{n}'"
for t, (ent, cols) in T.items():
    L = [f"table {q(t)}", f"\tlineageTag: {g()}", ""]
    for (mn, ex, fmt, ds) in M.get(t, []):
        if ds: L.append(f"\t/// {ds}")
        L.append(f"\tmeasure '{mn}' = {ex}")
        if fmt: L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tlineageTag: {g()}"); L.append("")
    for c, ty, hid, ex in cols:
        L.append(f"\tcolumn {c}"); L.append(f"\t\tdataType: {TM[ty]}")
        if hid: L.append("\t\tisHidden")
        if "formatString" in ex: L.append(f"\t\tformatString: {ex['formatString']}")
        L.append(f"\t\tlineageTag: {g()}"); L.append("\t\tsummarizeBy: none"); L.append(f"\t\tsourceColumn: {c}")
        if "sortByColumn" in ex: L.append(f"\t\tsortByColumn: {ex['sortByColumn']}")
        L.append("")
    L += [f"\tpartition {q(t)} = entity", "\t\tmode: directLake", "\t\tsource", f"\t\t\tentityName: {ent}", "\t\t\tschemaName: dbo", "\t\t\texpressionSource: DatabaseQuery", ""]
    open(f"{OUT}/definition/tables/{t}.tmdl", "w").write("\n".join(L))
R = [("Attendances", "month_key", "Period", "month_key"), ("Attendances", "arrival_date", "Date", "date"), ("Attendances", "arrival_hour", "Hour", "hour"),
     ("Attendances", "triage_category", "Triage", "triage_category"), ("Attendances", "pathway", "Pathway", "pathway"), ("Attendances", "time_band", "Time Band", "time_band"),
     ("Attendances", "dept_type", "Department", "dept_type"),
     ("Bed Census", "month_key", "Period", "month_key"), ("Bed Census", "date", "Date", "date"), ("Bed Census", "ward_id", "Ward", "ward_id"), ("Bed Census", "specialty", "Specialty", "specialty"),
     ("Daily Flow", "month_key", "Period", "month_key"), ("Daily Flow", "date", "Date", "date"),
     ("Discharges", "month_key", "Period", "month_key"), ("Discharges", "discharge_date", "Date", "date"), ("Discharges", "specialty", "Specialty", "specialty"), ("Discharges", "ward_id", "Ward", "ward_id"),
     ("England AE", "month_key", "Period", "month_key"), ("England Beds", "month_key", "Period", "month_key")]
open(f"{OUT}/definition/relationships.tmdl", "w").write("\n".join(f"relationship {g()}\n\tfromColumn: {q(a)}.{b}\n\ttoColumn: {q(c)}.{d}\n" for a, b, c, d in R))
open(f"{OUT}/definition/expressions.tmdl", "w").write(f'''expression DatabaseQuery =
		let
		    database = Sql.Database("<SQL_ENDPOINT_HOST>", "<SQL_ENDPOINT_ID>")
		in
		    database
	lineageTag: {g()}

	annotation PBI_IncludeFutureArtifacts = False
''')
open(f"{OUT}/definition/model.tmdl", "w").write("model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-GB\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n" + "".join(f"ref table {q(t)}\n" for t in T))
open(f"{OUT}/definition/database.tmdl", "w").write("database\n\tcompatibilityLevel: 1604\n")
open(f"{OUT}/definition.pbism", "w").write(json.dumps({"version": "4.2", "settings": {}}, indent=2))
# name clash check (measure vs column in the same table, case-insensitive)
for t, (ent, cols) in T.items():
    cn = {c.lower() for c, *_ in cols}
    for mn, *_ in M.get(t, []): assert mn.lower() not in cn, (t, mn)
print("ok")
