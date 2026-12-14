import uuid, os, json, sys
OUT = sys.argv[1]; os.makedirs(OUT + "/definition/tables", exist_ok=True)
g = lambda: str(uuid.uuid5(uuid.NAMESPACE_URL, "tananalytics-loan/" + str(g.n) + str(setattr(g, 'n', g.n + 1)))); g.n = 0
TM = {"date": "dateTime", "integer": "int64", "long": "int64", "string": "string", "double": "double", "decimal": "decimal", "boolean": "boolean"}
GBP = '\\£#,0'; GBPM = '\\£#,0'; PCT1 = '0.0%'; PCT2 = '0.00%'
T = {
 "Month": ("gold_dim_month", [("month_start", "date", 0, {"formatString": "mmm yy"}), ("month_end", "date", 0, {"formatString": "dd mmm yyyy"}), ("month_key", "integer", 1, {}),
           ("year", "integer", 0, {"formatString": "0"}), ("month_label", "string", 0, {"sortByColumn": "month_key"}), ("month_short", "string", 0, {"sortByColumn": "month_key"})]),
 "Loan": ("gold_dim_loan", [("loan_id", "string", 0, {}), ("application_id", "string", 1, {}), ("origination_date", "date", 0, {"formatString": "dd mmm yyyy"}),
          ("vintage_year", "integer", 0, {"formatString": "0"}), ("principal", "decimal", 1, {"formatString": GBP}), ("term_months", "integer", 0, {}), ("apr", "double", 1, {"formatString": PCT1}),
          ("monthly_instalment", "decimal", 1, {"formatString": GBP}), ("risk_grade", "string", 1, {}), ("channel", "string", 1, {}), ("purpose", "string", 0, {}), ("region", "string", 0, {}),
          ("credit_score", "integer", 0, {}), ("score_band", "string", 0, {"sortByColumn": "score_band_order"}), ("score_band_order", "integer", 1, {}), ("is_defaulted", "boolean", 1, {}),
          ("default_month", "date", 1, {}), ("mob_at_default", "integer", 1, {}), ("default_balance", "decimal", 1, {})]),
 "Grade": ("gold_dim_grade", [("grade_order", "integer", 1, {}), ("risk_grade", "string", 0, {"sortByColumn": "grade_order"}), ("grade_label", "string", 0, {"sortByColumn": "grade_order"})]),
 "Channel": ("gold_dim_channel", [("channel_order", "integer", 1, {}), ("channel", "string", 0, {"sortByColumn": "channel_order"})]),
 "Bucket": ("gold_dim_bucket", [("bucket_order", "integer", 1, {}), ("arrears_bucket", "string", 0, {"sortByColumn": "bucket_order"}), ("is_live", "boolean", 1, {}), ("ifrs9_stage", "string", 1, {})]),
 "Stage": ("gold_dim_stage", [("stage_order", "integer", 1, {}), ("ifrs9_stage", "string", 0, {"sortByColumn": "stage_order"}), ("stage_label", "string", 0, {"sortByColumn": "stage_order"})]),
 "Roll From": ("gold_dim_roll_from", [("from_order", "integer", 1, {}), ("from_bucket", "string", 0, {"sortByColumn": "from_order"})]),
 "Roll To": ("gold_dim_roll_to", [("to_order", "integer", 1, {}), ("to_bucket", "string", 0, {"sortByColumn": "to_order"})]),
 "MOB": ("gold_dim_mob", [("months_on_book", "integer", 0, {})]),
 "Risk Params": ("gold_pd_lgd", [("risk_grade", "string", 1, {}), ("pd_12m", "double", 1, {"formatString": PCT1}), ("pd_lifetime", "double", 1, {"formatString": "0%"}), ("lgd", "double", 1, {"formatString": "0%"})]),
 "Loan Month": ("gold_fact_loan_month", [("loan_id", "string", 1, {}), ("month_key", "integer", 1, {}), ("snapshot_month", "date", 1, {}), ("months_on_book", "integer", 1, {}),
          ("balance", "decimal", 1, {}), ("payment_received", "decimal", 1, {}), ("arrears_bucket", "string", 1, {}), ("arrears_amount", "decimal", 1, {}), ("is_live", "boolean", 1, {}),
          ("is_default", "boolean", 1, {}), ("ifrs9_stage", "string", 1, {}), ("pd", "double", 1, {}), ("lgd", "double", 1, {}), ("ecl", "decimal", 1, {})]),
 "Roll": ("gold_fact_roll", [("loan_id", "string", 1, {}), ("month_key", "integer", 1, {}), ("from_bucket", "string", 1, {}), ("to_bucket", "string", 1, {}), ("balance", "decimal", 1, {})]),
 "Originations": ("gold_fact_originations", [("loan_id", "string", 1, {}), ("month_key", "integer", 1, {}), ("origination_date", "date", 1, {}), ("principal", "decimal", 1, {}), ("apr", "double", 1, {}), ("risk_grade", "string", 1, {})]),
 "Applications": ("gold_fact_applications", [("application_id", "string", 1, {}), ("month_key", "integer", 1, {}), ("application_date", "date", 1, {}), ("channel", "string", 1, {}), ("decision", "string", 0, {}),
          ("is_approved", "boolean", 1, {}), ("amount_requested", "decimal", 1, {}), ("credit_score", "integer", 1, {}), ("loan_id", "string", 1, {}), ("principal", "decimal", 1, {})]),
 "Recoveries": ("gold_fact_recoveries", [("loan_id", "string", 1, {}), ("month_key", "integer", 1, {}), ("recovery_month", "date", 1, {}), ("amount_recovered", "decimal", 1, {})]),
}
ASAT = "VAR k = MAX(Month[month_key]) "
AT = "Month[month_key] = k"  # as-at month filter
YTD = "FILTER(ALL(Month), Month[year] = INT(k / 100) && Month[month_key] <= k)"
PYTD = "FILTER(ALL(Month), Month[year] = INT(k / 100) - 1 && Month[month_key] <= k - 100)"
HEX = 'VAR h = "0123456789ABCDEF" VAR toHex = 0 '
def mix(base, bg="0C1424"):
    # DAX expression blending base hex with the card background by intensity a (0-1) -> "#RRGGBB"
    parts = []
    for i in (0, 2, 4):
        c, b = int(base[i:i + 2], 16), int(bg[i:i + 2], 16)
        v = f"ROUND({b} + ({c} - {b}) * a, 0)"
        parts.append(f'MID(h, INT({v} / 16) + 1, 1) & MID(h, MOD({v}, 16) + 1, 1)')
    return '"#" & ' + " & ".join(parts)
M = {
 "Loan Month": [
  ("As At Label", 'VAR d = MAX(Month[month_end]) RETURN "as at " & FORMAT(d, "dd mmm yyyy")', "", ""),
  ("Gross Book", ASAT + f"RETURN CALCULATE(SUM('Loan Month'[balance]), 'Loan Month'[is_live] = TRUE(), {AT})", GBPM, "Outstanding balance of live loans (up to date or 1-120 days past due) at the as-at month-end"),
  ("Live Loans", ASAT + f"RETURN CALCULATE(COUNTROWS('Loan Month'), 'Loan Month'[is_live] = TRUE(), {AT})", "#,0", ""),
  ("Live Loans Label", 'FORMAT([Live Loans], "#,0") & " live loans"', "", ""),
  ("Book YoY", ASAT + "VAR p = CALCULATE([Gross Book], Month[month_key] = k - 100) RETURN DIVIDE([Gross Book] - p, p)", "0%", "Change in gross book versus 12 months earlier"),
  ("Book YoY Label", 'VAR x = [Book YoY] RETURN IF(x >= 0, "▲ ", "▼ ") & FORMAT(ABS(x), "0%") & " YoY"', "", ""),
  ("Gross Book Label", '"£" & FORMAT([Gross Book] / 1e6, "0.0") & "m"', "", ""),
  ("ECL Label", '"£" & FORMAT([ECL Provision] / 1e6, "0.0") & "m"', "", ""),
  ("Stage 1 Book Label", '"£" & FORMAT([Stage 1 Book] / 1e6, "0.0") & "m"', "", ""),
  ("Stage 2 Book Label", '"£" & FORMAT([Stage 2 Book] / 1e6, "0.0") & "m"', "", ""),
  ("Stage 3 Book Label", '"£" & FORMAT([Stage 3 Book] / 1e6, "0.0") & "m"', "", ""),
  ("Write-offs Label", '"£" & FORMAT([Net Write-offs YTD] / 1e6, "0.0") & "m"', "", ""),
  ("Arrears 30 Balance", ASAT + f"RETURN CALCULATE(SUM('Loan Month'[balance]), 'Loan Month'[arrears_bucket] IN {{\"31-60\", \"61-90\", \"91-120\"}}, {AT})", GBP, ""),
  ("Arrears 90 Balance", ASAT + f"RETURN CALCULATE(SUM('Loan Month'[balance]), 'Loan Month'[arrears_bucket] = \"91-120\", {AT})", GBP, ""),
  ("Arrears 30 Pct", "DIVIDE(COALESCE([Arrears 30 Balance], 0), [Gross Book])", PCT2, "Balance more than 30 days past due as % of the gross book"),
  ("Arrears 90 Pct", "DIVIDE(COALESCE([Arrears 90 Balance], 0), [Gross Book])", PCT2, "Balance 91-120 days past due as % of the gross book"),
  ("Arrears 90 Label", '"£" & FORMAT([Arrears 90 Balance] / 1e6, "0.0") & "m balance"', "", ""),
  ("Arrears Pct Of Book", "DIVIDE([Gross Book] - CALCULATE([Gross Book], 'Loan Month'[arrears_bucket] = \"Current\"), [Gross Book])", PCT1, "Share of balance in any arrears bucket"),
  ("Arrears 30 Peak Label", ASAT + "VAR t = ADDCOLUMNS(FILTER(ALL(Month), Month[month_key] <= k), \"@a\", [Arrears 30 Pct]) VAR pk = MAXX(t, [@a]) "
                            "VAR m = MAXX(TOPN(1, t, [@a], DESC), Month[month_label]) RETURN \"peak \" & FORMAT(pk, \"0.0%\") & \" · \" & m", "", ""),
  ("Arrears 30 Fall Label", ASAT + "VAR pk = MAXX(FILTER(ALL(Month), Month[month_key] <= k), [Arrears 30 Pct]) RETURN \"▼ \" & FORMAT((pk - [Arrears 30 Pct]) * 100, \"0.0\") & \"pp\"", "", ""),
  ("Risk Appetite", "0.035", PCT1, "Board risk appetite for 30+ days arrears (illustrative)"),
  ("Gauge Max", "0.06", PCT1, ""),
  ("Appetite Headroom Label", 'VAR hd = [Risk Appetite] - [Arrears 30 Pct] RETURN IF(hd >= 0, "headroom " & FORMAT(hd * 100, "0.00") & "pp · within appetite", "breach " & FORMAT(-hd * 100, "0.00") & "pp · above appetite")', "", ""),
  ("Headroom Colour", 'IF([Risk Appetite] >= [Arrears 30 Pct], "#A3E635", "#FB3B5E")', "", ""),
  ("ECL Provision", ASAT + f"RETURN CALCULATE(SUM('Loan Month'[ecl]), 'Loan Month'[is_live] = TRUE(), {AT})", GBPM, "Expected credit loss = balance x PD x LGD"),
  ("ECL Coverage", "DIVIDE([ECL Provision], [Gross Book])", PCT1, ""),
  ("ECL Coverage Label", 'FORMAT([ECL Coverage], "0.0%") & " coverage of book"', "", ""),
  ("Stage Share Label", 'FORMAT(DIVIDE([Gross Book], CALCULATE([Gross Book], REMOVEFILTERS(Stage))), "0.0%") & " of book · " & FORMAT([ECL Coverage], IF([ECL Coverage] < 0.1, "0.0%", "0%")) & " cover"', "", ""),
  ("Stage 1 Book", 'CALCULATE([Gross Book], Stage[ifrs9_stage] = "Stage 1")', GBPM, ""),
  ("Stage 2 Book", 'CALCULATE([Gross Book], Stage[ifrs9_stage] = "Stage 2")', GBPM, ""),
  ("Stage 3 Book", 'CALCULATE([Gross Book], Stage[ifrs9_stage] = "Stage 3")', GBPM, ""),
  ("Stage 1 Label", 'CALCULATE([Stage Share Label], Stage[ifrs9_stage] = "Stage 1")', "", ""),
  ("Stage 2 Label", 'CALCULATE([Stage Share Label], Stage[ifrs9_stage] = "Stage 2")', "", ""),
  ("Stage 3 Label", 'CALCULATE([Stage Share Label], Stage[ifrs9_stage] = "Stage 3")', "", ""),
  ("ECL Share", "DIVIDE([ECL Provision], CALCULATE([ECL Provision], REMOVEFILTERS(Stage)))", "0%", ""),
  ("Defaults YTD", ASAT + f"RETURN CALCULATE(SUM('Loan Month'[balance]), 'Loan Month'[is_default] = TRUE(), {YTD})", GBP, "Balance at default for loans defaulting in the as-at year"),
  ("Recoveries YTD", ASAT + f"RETURN CALCULATE(SUM(Recoveries[amount_recovered]), {YTD})", GBP, ""),
  ("Net Write-offs YTD", "[Defaults YTD] - [Recoveries YTD]", GBPM, "Defaulted balance less cash recovered, in the as-at year"),
  ("Avg Book YTD", ASAT + f"RETURN AVERAGEX({YTD}, [Gross Book])", GBP, ""),
  ("Write-off Label", 'FORMAT(DIVIDE([Net Write-offs YTD], [Avg Book YTD]), "0.0%") & " of average book"', "", ""),
  ("Monthly Book", "[Gross Book] / 1e6", "0.0", ""),
 ],
 "Risk Params": [
  ("Loss Given Default", "AVERAGE('Risk Params'[lgd])", "0%", "1 - recoveries / balance at default, defaults up to Dec 2023"),
  ("LGD Label", '"after 24 months of recoveries"', "", ""),
  ("PD 12m", "AVERAGE('Risk Params'[pd_12m])", PCT1, "Share of up-to-date loans at Dec 2023 that defaulted within 12 months"),
  ("PD Lifetime", "AVERAGE('Risk Params'[pd_lifetime])", "0%", "Share of 1-90 dpd loans at Dec 2023 that defaulted within 24 months"),
  ("Coverage Colour", 'VAR c = [ECL Coverage] RETURN SWITCH(TRUE(), ISBLANK(c), BLANK(), c > 0.055, "#FB3B5E", c > 0.028, "#FBBF24", "#22D3EE")', "", ""),
 ],
 "Originations": [
  ("New Lending YTD", ASAT + f"RETURN CALCULATE(SUM(Originations[principal]), {YTD})", GBPM, "Principal advanced in the as-at year to date"),
  ("New Loans YTD", ASAT + f"RETURN CALCULATE(COUNTROWS(Originations), {YTD})", "#,0", ""),
  ("New Lending YoY", ASAT + f"VAR p = CALCULATE(SUM(Originations[principal]), {PYTD}) RETURN DIVIDE([New Lending YTD] - p, p)", "0%", ""),
  ("New Lending YoY Label", 'VAR x = [New Lending YoY] RETURN IF(x >= 0, "▲ ", "▼ ") & FORMAT(ABS(x), "0%") & " YoY"', "", ""),
  ("New Lending Value Label", '"£" & FORMAT([New Lending YTD] / 1e6, "0.0") & "m"', "", ""),
  ("New Lending Label", 'FORMAT([New Loans YTD], "#,0") & " loans · avg £" & FORMAT(DIVIDE([New Lending YTD], [New Loans YTD]), "#,0")', "", ""),
  ("Avg APR YTD", ASAT + f"RETURN CALCULATE(DIVIDE(SUMX(Originations, Originations[apr] * Originations[principal]), SUM(Originations[principal])), {YTD})", PCT1, "Principal-weighted APR on new loans"),
  ("Monthly Lending", "SUM(Originations[principal])", GBPM, ""),
 ],
 "Applications": [
  ("Applications YTD", ASAT + f"RETURN CALCULATE(COUNTROWS(Applications), {YTD})", "#,0", ""),
  ("Approval Rate YTD", ASAT + f"RETURN CALCULATE(DIVIDE(CALCULATE(COUNTROWS(Applications), Applications[is_approved] = TRUE()), COUNTROWS(Applications)), {YTD})", "0%", ""),
  ("Applications Label", 'FORMAT([Applications YTD], "#,0") & " applications"', "", ""),
  ("Monthly Approval Rate", "DIVIDE(CALCULATE(COUNTROWS(Applications), Applications[is_approved] = TRUE()), COUNTROWS(Applications))", "0%", ""),
 ],
 "Roll": [
  ("Roll Balance", "VAR d = MAX(Month[month_end]) RETURN CALCULATE(SUM(Roll[balance]), FILTER(ALL(Month), Month[month_end] > EOMONTH(d, -12) && Month[month_end] < d))", GBP, ""),
  ("Roll Rate", "VAR r = IF(NOT ISBLANK(SELECTEDVALUE('Roll To'[to_bucket])) && NOT ISBLANK(SELECTEDVALUE('Roll From'[from_bucket])), DIVIDE(COALESCE([Roll Balance], 0), CALCULATE([Roll Balance], REMOVEFILTERS('Roll To')))) RETURN IF(r >= 0.005, r)", "0%",
   "Share of balance in each bucket that moves to each bucket the next month, over the 11 month-on-month moves of the last 12 months"),
  ("Roll Fill", "VAR f = SELECTEDVALUE('Roll From'[from_order]) VAR t = SELECTEDVALUE('Roll To'[to_order]) VAR v = COALESCE([Roll Rate], 0) VAR a = 0.06 + POWER(MIN(v, 1), 0.55) * 0.85 VAR h = \"0123456789ABCDEF\" RETURN "
   "SWITCH(TRUE(), t < f || (f = 0 && t = 0) || t = 6, " + mix("22D3EE") + ", t = f, " + mix("A78BFA") + ", " + mix("FB3B5E") + ")", "", ""),
  ("Roll Font", "VAR v = COALESCE([Roll Rate], 0) RETURN IF(0.06 + POWER(MIN(v, 1), 0.55) * 0.85 > 0.6, \"#060A13\", IF(v < 0.005, \"#0C1424\", \"#E6EEF8\"))", "", ""),
 ],
 "Loan": [
  ("Cum Default Pct", "VAR m = MAX(MOB[months_on_book]) VAR v = SELECTEDVALUE(Loan[vintage_year]) VAR y = INT(MAX(Month[month_key]) / 100) VAR mx = MIN((y - v) * 12 + 6, 60) "
   "RETURN IF(NOT ISBLANK(v) && m <= mx && v <= y, DIVIDE(COALESCE(CALCULATE(SUM(Loan[principal]), Loan[is_defaulted] = TRUE(), Loan[mob_at_default] <= m), 0), SUM(Loan[principal])))", PCT1,
   "Cumulative principal of loans that defaulted by each month on book, as % of principal lent in the vintage"),
  ("Default Rate", "DIVIDE(CALCULATE(COUNTROWS(Loan), Loan[is_defaulted] = TRUE()), COUNTROWS(Loan))", PCT1, "Share of loans that have defaulted"),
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
R = [("Loan Month", "loan_id", "Loan", "loan_id"), ("Loan Month", "month_key", "Month", "month_key"), ("Loan Month", "arrears_bucket", "Bucket", "arrears_bucket"),
     ("Loan Month", "ifrs9_stage", "Stage", "ifrs9_stage"), ("Loan", "risk_grade", "Grade", "risk_grade"), ("Loan", "channel", "Channel", "channel"),
     ("Roll", "loan_id", "Loan", "loan_id"), ("Roll", "month_key", "Month", "month_key"), ("Roll", "from_bucket", "Roll From", "from_bucket"), ("Roll", "to_bucket", "Roll To", "to_bucket"),
     ("Originations", "loan_id", "Loan", "loan_id"), ("Originations", "month_key", "Month", "month_key"), ("Applications", "month_key", "Month", "month_key"),
     ("Applications", "channel", "Channel", "channel"), ("Recoveries", "loan_id", "Loan", "loan_id"), ("Recoveries", "month_key", "Month", "month_key"),
     ("Risk Params", "risk_grade", "Grade", "risk_grade")]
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
print("ok")
