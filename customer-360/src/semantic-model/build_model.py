import uuid, os, json, base64, sys
OUT=sys.argv[1]; os.makedirs(OUT+"/definition/tables",exist_ok=True)
g=lambda: str(uuid.uuid5(uuid.NAMESPACE_URL, "tananalytics-c360/"+str(g.n)+str(setattr(g,'n',g.n+1)))); g.n=0
TM={"date":"dateTime","integer":"int64","long":"int64","string":"string","double":"double","decimal":"decimal","boolean":"boolean"}
T={
 "Date":("gold_dim_date",[("date","date",0,{"isKey":"","formatString":"dd mmm yyyy"}),("date_key","integer",1,{}),("year","integer",0,{}),("month_start","date",0,{"formatString":"mmm yy"}),("month_label","string",0,{"sortByColumn":"month_start"})]),
 "Customer":("gold_dim_customer",[("customer_id","string",0,{}),("customer_label","string",0,{}),("first_order_date","date",0,{"formatString":"dd mmm yyyy"}),("last_order_date","date",0,{"formatString":"dd mmm yyyy"}),("orders","long",0,{}),("gross_revenue","decimal",1,{}),("country","string",0,{}),("returns_value","decimal",1,{}),("net_revenue","decimal",1,{}),("recency_days","integer",0,{}),("r_score","integer",0,{}),("f_score","integer",0,{}),("m_score","integer",0,{}),("rfm_segment","string",0,{}),("is_lapsed","boolean",0,{}),("cohort_month","date",0,{"formatString":"mmm yy"}),("lapse_risk_score","double",1,{}),("crm_account_id","string",0,{}),("signup_date","date",0,{"formatString":"dd mmm yyyy"}),("acquisition_channel","string",0,{}),("customer_type","string",0,{}),("uk_region","string",0,{}),("marketing_consent","boolean",0,{}),("preferred_contact","string",0,{}),("account_manager","string",0,{}),("is_synthetic","boolean",1,{}),("tickets","long",1,{}),("avg_csat","double",1,{}),("emails_sent","long",1,{}),("emails_opened","long",1,{}),("emails_clicked","long",1,{})]),
 "Segment":("gold_dim_segment",[("segment_order","integer",1,{}),("rfm_segment","string",0,{"sortByColumn":"segment_order"}),("colour_hex","string",0,{}),("description","string",0,{})]),
 "Product":("gold_dim_product",[("stock_code","string",0,{}),("product","string",0,{})]),
 "Sales":("gold_fact_sales",[("invoice","string",1,{}),("date_key","integer",1,{}),("invoice_date","date",1,{}),("customer_id","string",1,{}),("stock_code","string",1,{}),("quantity","integer",1,{}),("unit_price","decimal",1,{}),("line_value","decimal",1,{}),("is_return","boolean",1,{})]),
 "Tickets":("gold_fact_tickets",[("ticket_id","string",0,{}),("customer_id","string",1,{}),("date_key","integer",1,{}),("opened_date","date",0,{"formatString":"dd mmm yyyy"}),("category","string",0,{}),("priority","string",0,{}),("channel","string",0,{}),("resolution_hours","double",1,{}),("csat_score","integer",0,{})]),
 "Email":("gold_fact_email",[("customer_id","string",1,{}),("campaign_id","string",0,{}),("date_key","integer",1,{}),("opened","integer",1,{}),("clicked","integer",1,{}),("unsubscribed","integer",1,{})]),
 "Email Funnel":("gold_email_funnel",[("customer_id","string",1,{}),("stage_order","integer",1,{}),("stage","string",0,{"sortByColumn":"stage_order"}),("emails","long",1,{})]),
 "Cohort Retention":("gold_cohort_retention",[("cohort_month","date",0,{"formatString":"mmm yy"}),("months_since","integer",0,{}),("active_customers","long",1,{}),("cohort_size","long",1,{}),("retention_pct","double",1,{})]),
}
GBP='\\£#,0'; PCT='0.0%'
M={
 "Customer":[
  ("Full Month Flag","IF(MAX('Date'[month_start]) < DATE(2011,12,1), 1)","0","1 for complete months (data ends 9 Dec 2011)"),
  ("Repeat Sub",'"bought more than once"',"",""),
  ("Marketing Consent",'IF(HASONEVALUE(Customer[marketing_consent]), IF(VALUES(Customer[marketing_consent]), "Opted in", "Opted out"))',"",""),
  ("Customers","COUNTROWS(Customer)","#,0","Customers with at least one order"),
  ("Active Customers 90d","CALCULATE([Customers], Customer[recency_days] <= 90)","#,0",""),
  ("Active 90d Label",'FORMAT([Active Customers 90d], "#,0") & " active in last 90 days"',"",""),
  ("Net Revenue","SUM(Customer[net_revenue])",GBP,"Lifetime sales minus returns"),
  ("Returns Label",'"after £" & FORMAT(-SUM(Customer[returns_value]) / 1000, "#,0") & "k returns"',"",""),
  ("Repeat Rate","DIVIDE(CALCULATE([Customers], Customer[orders] > 1), [Customers])","0%","Share of customers with 2+ orders"),
  ("Avg Customer Value","DIVIDE([Net Revenue], [Customers])",GBP,"Average lifetime net revenue per customer"),
  ("Median Value Label",'"median £" & FORMAT(MEDIAN(Customer[net_revenue]), "#,0")',"",""),
  ("Lapsed Rate","DIVIDE(CALCULATE([Customers], Customer[is_lapsed] = TRUE()), [Customers])","0%","No order in 180+ days"),
  ("Revenue At Stake Label",'"£" & FORMAT(CALCULATE([Net Revenue], Customer[is_lapsed] = TRUE()) / 1000000, "0.0") & "m revenue at stake"',"",""),
  ("Customer Share","DIVIDE([Customers], CALCULATE([Customers], ALL(Segment)))","0%","Share of customers"),
  ("Revenue Share","DIVIDE([Net Revenue], CALCULATE([Net Revenue], ALL(Segment)))","0%","Share of revenue"),
  ("Lifetime Orders","SUM(Customer[orders])","#,0",""),
  ("Days Since Last Order","MIN(Customer[recency_days])","#,0",""),
  ("Median Recency Label",'"median customer: " & FORMAT(MEDIANX(ALL(Customer), Customer[recency_days]), "0")',"",""),
  ("Avg Order Value","DIVIDE([Net Revenue], [Lifetime Orders])",GBP,""),
  ("AOV Label",'"avg £" & FORMAT([Avg Order Value], "#,0") & " per order"',"",""),
  ("Top Percent Label",'VAR v = [Net Revenue] RETURN "top " & FORMAT(DIVIDE(COUNTROWS(FILTER(ALL(Customer), Customer[net_revenue] > v)), COUNTROWS(ALL(Customer))), "0.0%") & " of customers"',"",""),
  ("Lapse Risk","AVERAGE(Customer[lapse_risk_score])","0.0%","0 = low, 1 = high"),
  ("Lapse Risk Label",'VAR r = [Lapse Risk] RETURN "Lapse risk: " & IF(r < 1/3, "low", IF(r < 2/3, "medium", "high"))',"",""),
  ("Gauge Min","0","0",""),("Gauge Max","1","0",""),
  ("New Customers","CALCULATE(COUNTROWS(Customer), TREATAS(VALUES('Date'[date]), Customer[first_order_date]))","#,0","Customers whose first order fell in the period"),
  ("Customers Gone Quiet","CALCULATE(COUNTROWS(Customer), TREATAS(VALUES('Date'[date]), Customer[last_order_date]))","#,0","Customers whose last order fell in the period"),
  ("Selected Customer",'SELECTEDVALUE(Customer[customer_label], "Select a customer") & "  ·  " & SELECTEDVALUE(Customer[crm_account_id], "")',"",""),
  ("Profile Subtitle",'SELECTEDVALUE(Customer[customer_type], "") & " · " & SELECTEDVALUE(Customer[uk_region], "")',"",""),
  ("Segment Label",'SELECTEDVALUE(Customer[rfm_segment], "")',"",""),
  ("Lapse Badge",'IF([Lapse Risk] < 1/3, "Low lapse risk", IF([Lapse Risk] < 2/3, "Medium lapse risk", "High lapse risk"))',"",""),
  ("RFM Label",'"R" & SELECTEDVALUE(Customer[r_score]) & " · F" & SELECTEDVALUE(Customer[f_score]) & " · M" & SELECTEDVALUE(Customer[m_score])',"",""),
 ],
 "Sales":[
  ("Sales Value","SUM(Sales[line_value])",GBP,"Net sales incl. returns"),
  ("Active Buyers","CALCULATE(DISTINCTCOUNT(Sales[customer_id]), Sales[is_return] = FALSE())","#,0","Customers who bought in the period"),
  ("Orders In Period","CALCULATE(DISTINCTCOUNT(Sales[invoice]), Sales[is_return] = FALSE())","#,0",""),
  ("Orders Per Buyer","DIVIDE([Orders In Period], [Active Buyers])","0.00",""),
  ("Sales Per Buyer","DIVIDE([Sales Value], [Active Buyers])",GBP,""),
 ],
 "Tickets":[
  ("Ticket Count","COUNTROWS(Tickets)","#,0",""),
  ("Ticket Label",'FORMAT([Ticket Count], "#,0") & " support tickets"',"",""),
  ("Avg CSAT","AVERAGE(Tickets[csat_score])","0.00","Synthetic"),
  ("CSAT Label",'FORMAT([Avg CSAT], "0.00") & " / 5"',"",""),
  ("Customer CSAT Label",'IF(ISBLANK([Avg CSAT]), "no CSAT returned", "avg CSAT " & FORMAT([Avg CSAT], "0.0") & " / 5")',"",""),
  ("Avg Resolution Hours","AVERAGE(Tickets[resolution_hours])","0",""),
  ("CSAT Stars",'IF(ISEMPTY(Tickets), BLANK(), IF(ISBLANK(MAX(Tickets[csat_score])), "–", REPT("★", MAX(Tickets[csat_score]))))',"",""),
 ],
 "Email":[
  ("Emails Sent","COUNTROWS(Email)","#,0",""),
  ("Open Rate","DIVIDE(SUM(Email[opened]), [Emails Sent])","0%",""),
  ("Click Rate","DIVIDE(SUM(Email[clicked]), [Emails Sent])","0%",""),
 ],
 "Email Funnel":[("Funnel Emails","SUM('Email Funnel'[emails])","#,0","")],
 "Cohort Retention":[("Retention %","DIVIDE(SUM('Cohort Retention'[active_customers]), SUM('Cohort Retention'[cohort_size]))","0%","Share of a monthly cohort buying again N months later")],
}
def q(n): return f"'{n}'"
for t,(ent,cols) in T.items():
    L=[f"table {q(t)}", f"\tlineageTag: {g()}"]
    if t=="Date": L.insert(1,"\tdataCategory: Time")
    L.append("")
    for name,desc_,fmt,expr_ in []: pass
    for (mn,ex,fmt,ds) in M.get(t,[]):
        if ds: L.append(f"\t/// {ds}")
        L.append(f"\tmeasure '{mn}' = {ex}")
        if fmt: L.append(f"\t\tformatString: {fmt}")
        L.append(f"\t\tlineageTag: {g()}"); L.append("")
    for c,ty,hid,ex in cols:
        L.append(f"\tcolumn {c}"); L.append(f"\t\tdataType: {TM[ty]}")
        if "isKey" in ex: L.append("\t\tisKey")
        if hid: L.append("\t\tisHidden")
        if "formatString" in ex: L.append(f"\t\tformatString: {ex['formatString']}")
        L.append(f"\t\tlineageTag: {g()}")
        L.append(f"\t\tsummarizeBy: none"); L.append(f"\t\tsourceColumn: {c}")
        if "sortByColumn" in ex: L.append(f"\t\tsortByColumn: {ex['sortByColumn']}")
        L.append("")
    L+= [f"\tpartition {q(t)} = entity","\t\tmode: directLake","\t\tsource",f"\t\t\tentityName: {ent}","\t\t\tschemaName: dbo","\t\t\texpressionSource: DatabaseQuery",""]
    open(f"{OUT}/definition/tables/{t}.tmdl","w").write("\n".join(L))
R=[("Sales","date_key","Date","date_key"),("Tickets","date_key","Date","date_key"),("Email","date_key","Date","date_key"),
   ("Sales","customer_id","Customer","customer_id"),("Tickets","customer_id","Customer","customer_id"),("Email","customer_id","Customer","customer_id"),
   ("Email Funnel","customer_id","Customer","customer_id"),("Sales","stock_code","Product","stock_code"),("Customer","rfm_segment","Segment","rfm_segment")]
open(f"{OUT}/definition/relationships.tmdl","w").write("\n".join(f"relationship {g()}\n\tfromColumn: {q(a)}.{b}\n\ttoColumn: {q(c)}.{d}\n" for a,b,c,d in R))
open(f"{OUT}/definition/expressions.tmdl","w").write(f'''expression DatabaseQuery =
		let
		    database = Sql.Database("<SQL_ENDPOINT_HOST>", "<SQL_ENDPOINT_ID>")
		in
		    database
	lineageTag: {g()}

	annotation PBI_IncludeFutureArtifacts = False
''')
open(f"{OUT}/definition/model.tmdl","w").write("model Model\n\tculture: en-GB\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-GB\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"+"".join(f"ref table {q(t)}\n" for t in T))
open(f"{OUT}/definition/database.tmdl","w").write("database\n\tcompatibilityLevel: 1604\n")
open(f"{OUT}/definition.pbism","w").write(json.dumps({"version":"4.2","settings":{}},indent=2))
