import json, os, sys, hashlib, shutil, numpy as np
from PIL import Image
OUT, LOGO, SMID = sys.argv[1], sys.argv[2], sys.argv[3]
shutil.rmtree(OUT, ignore_errors=True)
D=OUT+"/definition"; RES=OUT+"/StaticResources/RegisteredResources"; os.makedirs(D+"/pages",exist_ok=True); os.makedirs(RES,exist_ok=True)
SCH="https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
INK,GREY,LINE,BG="#0F1B2D","#5A6B82","#E5EAF0","#F4F7F9"
PETROL,EMER,AMBER,ROSE,INDIGO,SKY,SLATE="#0E7490","#10B981","#F59E0B","#F43F5E","#6366F1","#38BDF8","#94A3B8"
TINT={PETROL:"#ECF7FA",EMER:"#ECFDF5",INDIGO:"#EEF0FE",AMBER:"#FFF8EB",ROSE:"#FFF0F2",SKY:"#EEF9FE"}
hx=lambda c:[int(c[i:i+2],16) for i in (1,3,5)]
def gradient_png(name,stops,w=1280,h=8,vertical=False):
    arr=np.zeros((h,w,3),dtype=np.uint8); n=w
    for x in range(n):
        t=x/(n-1)*(len(stops)-1); i=min(int(t),len(stops)-2); f=t-i; arr[:,x]=(np.array(hx(stops[i]))*(1-f)+np.array(hx(stops[i+1]))*f).astype(np.uint8)
    Image.fromarray(arr).save(f"{RES}/{name}")
shutil.copy(LOGO,RES+"/TanAnalyticsLogo.png")
gradient_png("RuleC360.png",[PETROL,EMER,AMBER,ROSE]); gradient_png("BannerC360.png",[PETROL,EMER],w=600,h=120)
for c in [PETROL,EMER,INDIGO,AMBER,ROSE,SKY]: gradient_png(f"Strip{c[1:]}.png",[c,TINT.get(c,c)],w=300,h=6)
IMAGES=["TanAnalyticsLogo.png","RuleC360.png","BannerC360.png"]+[f"Strip{c[1:]}.png" for c in [PETROL,EMER,INDIGO,AMBER,ROSE,SKY]]
theme={"name":"TanAnalytics Customer 360","dataColors":[EMER,PETROL,AMBER,ROSE,INDIGO,SKY,SLATE,"#14B8A6"],
 "background":"#FFFFFF","foreground":INK,"tableAccent":PETROL,"good":EMER,"neutral":GREY,"bad":ROSE,"maximum":PETROL,"center":"#A7F3D0","minimum":"#FFFFFF",
 "textClasses":{"title":{"fontFace":"Segoe UI Semibold","fontSize":12,"color":INK},"label":{"fontFace":"Segoe UI","fontSize":10,"color":GREY},"callout":{"fontFace":"Segoe UI Semibold","fontSize":24,"color":INK}},
 "visualStyles":{"*":{"*":{"background":[{"show":True,"color":{"solid":{"color":"#FFFFFF"}},"transparency":0}],
     "border":[{"show":True,"color":{"solid":{"color":LINE}},"radius":12}],
     "dropShadow":[{"show":True,"color":{"solid":{"color":"#0F1B2D"}},"position":"Outer","preset":"BottomRight","shadowSpread":1,"shadowBlur":10,"angle":90,"shadowDistance":3,"transparency":88}],
     "title":[{"fontColor":{"solid":{"color":INK}},"fontSize":12,"bold":True,"fontFamily":"Segoe UI Semibold"}],
     "padding":[{"top":8,"bottom":8,"left":10,"right":10}]}},
   "page":{"*":{"background":[{"color":{"solid":{"color":BG}},"transparency":0}],"outspace":[{"color":{"solid":{"color":BG}},"transparency":0}]}}}}
json.dump(theme,open(RES+"/TanAnalyticsC360.json","w"),indent=1)
def nm(*a): return hashlib.md5("|".join(map(str,a)).encode()).hexdigest()[:20]
def L(v): return {"expr":{"Literal":{"Value":v}}}
def S(v): return L(f"'{v}'")
def B(v): return L("true" if v else "false")
def N(v): return L(f"{v}D")
def col(c): return {"solid":{"color":S(c)}}
MEAS={}
for t,ms in {"Customer":["Customers","Active Customers 90d","Active 90d Label","Net Revenue","Returns Label","Repeat Rate","Avg Customer Value","Median Value Label","Lapsed Rate","Revenue At Stake Label","Customer Share","Revenue Share","Lifetime Orders","Days Since Last Order","Median Recency Label","Avg Order Value","AOV Label","Top Percent Label","Lapse Risk","Lapse Risk Label","Gauge Min","Gauge Max","New Customers","Customers Gone Quiet","Selected Customer","Profile Subtitle","RFM Label","Segment Label","Lapse Badge","Repeat Sub","Marketing Consent","Full Month Flag"],
             "Sales":["Sales Value","Active Buyers","Orders In Period","Orders Per Buyer","Sales Per Buyer"],
             "Tickets":["Ticket Count","Ticket Label","Avg CSAT","CSAT Label","Customer CSAT Label","Avg Resolution Hours","CSAT Stars"],
             "Email":["Emails Sent","Open Rate","Click Rate"],"Email Funnel":["Funnel Emails"],"Cohort Retention":["Retention %"]}.items():
    for m in ms: MEAS[m]=t
DN={"rfm_segment":"Segment","acquisition_channel":"Channel","customer_type":"Type","month_start":"Month","cohort_month":"Cohort","months_since":"Months since first order",
    "opened_date":"Opened","category":"Category","priority":"Priority","channel":"Channel","product":"Product","stage":"Stage","crm_account_id":"CRM account",
    "uk_region":"Region","signup_date":"Signed up","account_manager":"Account manager","preferred_contact":"Preferred contact","marketing_consent":"Marketing consent",
    "first_order_date":"First order","last_order_date":"Last order","customer_label":"Customer","Avg Resolution Hours":"Resolution (h)","CSAT Stars":"CSAT","RFM Label":"RFM score"}
def F(x):
    if x in MEAS:
        t=MEAS[x]; p={"field":{"Measure":{"Expression":{"SourceRef":{"Entity":t}},"Property":x}},"queryRef":f"{t}.{x}","nativeQueryRef":x}
        if x in DN: p["displayName"]=DN[x]
        return p
    t,c=x.split(".",1); p={"field":{"Column":{"Expression":{"SourceRef":{"Entity":t}},"Property":c}},"queryRef":f"{t}.{c}","nativeQueryRef":c}
    if c in DN: p["displayName"]=DN[c]
    return p
NOHDR={"visualHeader":[{"properties":{"show":B(False)}}]}
def cont(title=None,bg=True,border=True,bcol=LINE,bgcol="#FFFFFF",pad=None,shadow=True):
    o={"title":[{"properties":{"show":B(bool(title)),**({"text":S(title)} if title else {})}}],
       "background":[{"properties":{"show":B(bg),"color":col(bgcol),"transparency":N(0 if bg else 100)}}],
       "border":[{"properties":{"show":B(border),"color":col(bcol),"radius":N(12)}}],
       "dropShadow":[{"properties":{"show":B(shadow and bg)}}]}
    if pad is not None: o["padding"]=[{"properties":{k:N(pad) for k in ("top","bottom","left","right")}}]
    return o
BARE=lambda: {**cont(None,bg=False,border=False,pad=0,shadow=False),**NOHDR}
def V(page,key,typ,x,y,w_,h_,z,roles=None,objects=None,vco=None,extra=None,filters=None,sort=None):
    v={"visualType":typ}
    if roles:
        v["query"]={"queryState":{r:{"projections":[F(f) for f in fs]} for r,fs in roles.items()}}
        if sort: v["query"]["sortDefinition"]={"sort":[{"field":F(f)["field"],"direction":d} for f,d in sort],"isDefaultSort":False}
    if objects: v["objects"]=objects
    if vco: v["visualContainerObjects"]=vco
    if extra: v.update(extra)
    v.setdefault("drillFilterOtherVisuals",True)
    n=nm(page,key); p=f"{D}/pages/{page}/visuals/{n}"; os.makedirs(p,exist_ok=True)
    json.dump({"$schema":f"{SCH}/visualContainer/2.4.0/schema.json","name":n,"position":{"x":x,"y":y,"z":z,"width":w_,"height":h_,"tabOrder":z},"visual":v,
               **({"filterConfig":{"filters":filters}} if filters else {})},open(p+"/visual.json","w"),indent=1)
def image(page,key,item,x,y,w_,h_,z,scale="Fit"):
    V(page,key,"image",x,y,w_,h_,z,objects={"general":[{"properties":{"imageUrl":{"expr":{"ResourcePackageItem":{"PackageName":"RegisteredResources","PackageType":1,"ItemName":item}}}}}],
        "imageScaling":[{"properties":{"imageScalingType":S(scale)}}]},vco=BARE())
TXT=lambda size,colr=INK,bold=False: {"fontSize":f"{size}pt","color":colr,**({"fontWeight":"bold"} if bold else {}),"fontFamily":"Segoe UI"}
def text(page,key,runs,x,y,w_,h_,z,vco=None):
    paras=[{"textRuns":[{"value":t,"textStyle":st} for t,st in para]} for para in runs]
    V(page,key,"textbox",x,y,w_,h_,z,objects={"general":[{"properties":{"paragraphs":paras}}]},vco={**(vco or BARE()),**NOHDR})
def mcard(page,key,measure,x,y,w_,h_,z,size=10,colr=GREY,bold=False,vco=None,units=None):
    V(page,key,"card",x,y,w_,h_,z,roles={"Values":[measure]},
      objects={"labels":[{"properties":{"color":col(colr),"fontSize":N(size),"fontFamily":S("Segoe UI Semibold" if bold else "Segoe UI"),**({"labelDisplayUnits":L("1000000D"),"labelPrecision":L("1L")} if units else {})}}],"categoryLabels":[{"properties":{"show":B(False)}}]},vco=vco or BARE())
def meas_colour(m,c): return {"properties":{"fill":col(c)},"selector":{"metadata":f"{MEAS[m]}.{m}"}}
def series_colours(colmap,entity,prop):
    return [{"properties":{"fill":col(c)},"selector":{"data":[{"scopeId":{"Comparison":{"ComparisonKind":0,"Left":{"Column":{"Expression":{"SourceRef":{"Entity":entity}},"Property":prop}},"Right":{"Literal":{"Value":f"'{k}'"}}}}}]}} for k,c in colmap.items()]
def cmp_filter(ent,prop,kind,lit,name):
    return {"name":nm("f",name),"field":{"Column":{"Expression":{"SourceRef":{"Entity":ent}},"Property":prop}},"type":"Advanced",
            "filter":{"Version":2,"From":[{"Name":"e","Entity":ent,"Type":0}],"Where":[{"Condition":{"Comparison":{"ComparisonKind":kind,"Left":{"Column":{"Expression":{"SourceRef":{"Source":"e"}},"Property":prop}},"Right":{"Literal":{"Value":lit}}}}}]},"howCreated":"User"}
FULL_MONTHS={"name":nm("f","fullmonths"),"field":{"Measure":{"Expression":{"SourceRef":{"Entity":"Customer"}},"Property":"Full Month Flag"}},"type":"Advanced",
  "filter":{"Version":2,"From":[{"Name":"m","Entity":"Customer","Type":0}],"Where":[{"Condition":{"Comparison":{"ComparisonKind":1,
  "Left":{"Measure":{"Expression":{"SourceRef":{"Source":"m"}},"Property":"Full Month Flag"}},"Right":{"Literal":{"Value":"0L"}}}}}]},"howCreated":"User"}
def topn(ent,prop,ment,meas,n):
    return {"name":nm("top",prop),"field":{"Column":{"Expression":{"SourceRef":{"Entity":ent}},"Property":prop}},"type":"TopN",
      "filter":{"Version":2,"From":[{"Name":"subquery","Expression":{"Subquery":{"Query":{"Version":2,"From":[{"Name":"p","Entity":ent,"Type":0},{"Name":"s","Entity":ment,"Type":0}],
        "Select":[{"Column":{"Expression":{"SourceRef":{"Source":"p"}},"Property":prop},"Name":"field"}],
        "OrderBy":[{"Direction":2,"Expression":{"Measure":{"Expression":{"SourceRef":{"Source":"s"}},"Property":meas}}}],"Top":n}}},"Type":2},{"Name":"p","Entity":ent,"Type":0}],
        "Where":[{"Condition":{"In":{"Expressions":[{"Column":{"Expression":{"SourceRef":{"Source":"p"}},"Property":prop}}],"Table":{"SourceRef":{"Source":"subquery"}}}}}]},"howCreated":"User"}
def slicer(page,key,field,label,x,y,w_,z,default=None,single=False,sync=True,search=False):
    ent,prop=field.split(".",1)
    obj={"data":[{"properties":{"mode":S("Dropdown")}}],"selection":[{"properties":{"strictSingleSelect":B(single),"selectAllCheckboxEnabled":B(not single)}}],
         "header":[{"properties":{"show":B(True),"text":S(label),"fontColor":col(GREY),"textSize":N(9)}}],
         "items":[{"properties":{"fontColor":col(INK),"textSize":N(11),"background":col("#FFFFFF"),"outline":S("Frame"),"outlineColor":col(PETROL)}}]}
    if search: obj["general"]=[{"properties":{"selfFilterEnabled":B(True)}}]
    if default:
        obj.setdefault("general",[{"properties":{}}])[0]["properties"]["filter"]={"filter":{"Version":2,"From":[{"Name":"s","Entity":ent,"Type":0}],"Where":[{"Condition":{"In":{"Expressions":[{"Column":{"Expression":{"SourceRef":{"Source":"s"}},"Property":prop}}],"Values":[[{"Literal":{"Value":f"'{default}'"}}]]}}}]}}
    V(page,key,"slicer",x,y,w_,66,z,roles={"Values":[field]},objects=obj,vco={**cont(None,bg=False,border=False,pad=2,shadow=False),**NOHDR},
      extra={"syncGroup":{"groupName":key,"fieldChanges":True,"filterChanges":True}} if sync else None)
def header(page,title,sub):
    V(page,"hdrbg","textbox",0,0,1280,72,0,objects={"general":[{"properties":{"paragraphs":[{"textRuns":[{"value":" "}]}]}}]},vco={**cont(None,bg=True,border=False,pad=0,shadow=False),**NOHDR})
    image(page,"logo","TanAnalyticsLogo.png",16,14,190,42,1); text(page,"title",[[(title,TXT(18,INK,True))]],222,6,600,32,2)
    text(page,"sub",[[(sub,TXT(10,GREY))]],224,38,520,20,3); image(page,"rule","RuleC360.png",0,72,1280,4,1,scale="Fill")
def kpi(page,i,x,y,w_,h_,label,measure,sub,subcol,accent,spark,size=22):
    z=20+i*5
    V(page,f"kb{i}","textbox",x,y,w_,h_,z,objects={"general":[{"properties":{"paragraphs":[{"textRuns":[{"value":label,"textStyle":TXT(10,GREY)}]}]}}]},
      vco={**cont(None,bcol=LINE,bgcol=TINT.get(accent,"#FFFFFF"),pad=12),**NOHDR})
    image(page,f"kst{i}",f"Strip{accent[1:]}.png",x+6,y+1,w_-12,5,z+1,scale="Fill")
    mcard(page,f"kv{i}",measure,x+2,y+26,w_*0.58,42,z+2,size=size,colr=INK,bold=True,units=(measure=="Net Revenue" and page=="p1Health"))
    if sub:
        if sub in MEAS: mcard(page,f"ks{i}",sub,x+2,y+h_-32,w_*0.96,26,z+3,size=9,colr=subcol,bold=subcol!=GREY)
        else: text(page,f"ks{i}",[[(sub,TXT(9,subcol))]],x+12,y+h_-28,w_*0.9,22,z+3)
    if spark:
        V(page,f"sp{i}","areaChart",x+w_*0.56,y+22,w_*0.42,h_-56,z+4,roles={"Category":["Date.month_start"],"Y":[spark]},filters=[FULL_MONTHS],
          objects={"categoryAxis":[{"properties":{"show":B(False)}}],"valueAxis":[{"properties":{"show":B(False)}}],"legend":[{"properties":{"show":B(False)}}],
                   "dataPoint":[meas_colour(spark,accent)],"lineStyles":[{"properties":{"strokeWidth":N(2)}}],"labels":[{"properties":{"show":B(False)}}]},
          vco={**BARE(),"visualTooltip":[{"properties":{"show":B(False)}}]})
FOOT="Source: UCI Online Retail II (Chen 2012, CC BY 4.0), UK online gift-ware retailer, Dec 2009 – Dec 2011 · CRM, support and email data are synthetic (seeded, keyed to real customer IDs) · Direct Lake on the customer360 lakehouse (gold)"
# ===================== PAGE 1
P1="p1Health"; os.makedirs(f"{D}/pages/{P1}",exist_ok=True)
header(P1,"Customer 360 — Customer Health Overview","RFM segments · retention · churn · lifetime value · as at 10 Dec 2011")
slicer(P1,"ctype","Customer.customer_type","Customer type",820,2,140,5); slicer(P1,"region","Customer.uk_region","Region",970,2,150,6); slicer(P1,"seg","Segment.rfm_segment","RFM segment",1130,2,134,7)
wk=(1248-5*12)/6
for i,(lab,m,sub,sc,acc,sp) in enumerate([("Customers","Customers","Active 90d Label",GREY,PETROL,"Active Buyers"),("Net revenue","Net Revenue","Returns Label",GREY,EMER,"Sales Value"),
        ("Repeat-purchase rate","Repeat Rate","Repeat Sub",GREY,INDIGO,"Orders Per Buyer"),("Avg customer value","Avg Customer Value","Median Value Label",GREY,AMBER,"Sales Per Buyer"),
        ("Lapsed (180+ days)","Lapsed Rate","Revenue At Stake Label",ROSE,ROSE,"Customers Gone Quiet"),("Avg CSAT (synthetic)","CSAT Label","Ticket Label",GREY,SKY,"Avg CSAT")]):
    kpi(P1,i,16+i*(wk+12),86,wk,104,lab,m,sub,sc,acc,sp)
V(P1,"rfm","clusteredBarChart",16,202,618,250,60,roles={"Category":["Segment.rfm_segment"],"Y":["Customer Share","Revenue Share"]},sort=[("Segment.rfm_segment","Ascending")],
  objects={"dataPoint":[meas_colour("Customer Share","#A7F3D0"),meas_colour("Revenue Share",EMER)],"labels":[{"properties":{"show":B(True),"color":col(INK),"fontSize":N(9)}}],
           "legend":[{"properties":{"show":B(True),"position":S("Top"),"showTitle":B(False)}}],"valueAxis":[{"properties":{"show":B(False)}}],"categoryAxis":[{"properties":{"showAxisTitle":B(False),"fontSize":N(10)}}]},
  vco=cont("RFM segments — share of customers vs share of revenue"))
V(P1,"cohort","pivotTable",646,202,618,250,61,roles={"Rows":["Cohort Retention.cohort_month"],"Columns":["Cohort Retention.months_since"],"Values":["Retention %"]},
  filters=[cmp_filter("Cohort Retention","cohort_month",2,"datetime'2010-01-01T00:00:00'","c_from"),cmp_filter("Cohort Retention","cohort_month",4,"datetime'2011-01-01T00:00:00'","c_to")],
  objects={"values":[{"properties":{"backColor":{"solid":{"color":{"expr":{"FillRule":{"Input":{"Measure":{"Expression":{"SourceRef":{"Entity":"Cohort Retention"}},"Property":"Retention %"}},
            "FillRule":{"linearGradient3":{"min":{"color":{"Literal":{"Value":"'#FFFFFF'"}},"value":{"Literal":{"Value":"0D"}}},"mid":{"color":{"Literal":{"Value":"'#A7F3D0'"}},"value":{"Literal":{"Value":"0.2D"}}},
            "max":{"color":{"Literal":{"Value":f"'{PETROL}'"}},"value":{"Literal":{"Value":"0.4D"}}},"nullColoringStrategy":{"strategy":{"Literal":{"Value":"'asZero'"}}}}}}}}}},"fontSize":N(7)},
            "selector":{"data":[{"dataViewWildcard":{"matchingOption":1}}],"metadata":"Cohort Retention.Retention %"}}],
           "columnHeaders":[{"properties":{"fontSize":N(7),"fontColor":col(GREY)}}],"rowHeaders":[{"properties":{"fontSize":N(7)}}],
           "subTotals":[{"properties":{"rowSubtotals":B(False),"columnSubtotals":B(False)}}],"grid":[{"properties":{"gridVertical":B(True),"gridVerticalColor":col("#FFFFFF"),"gridHorizontal":B(True),"gridHorizontalColor":col("#FFFFFF"),"rowPadding":N(0)}}]},
  vco=cont("Cohort retention — % of each 2010 cohort buying again N months later"))
V(P1,"lapse","clusteredBarChart",16,464,618,236,62,roles={"Category":["Customer.acquisition_channel"],"Series":["Customer.customer_type"],"Y":["Lapsed Rate"]},
  objects={"dataPoint":series_colours({"Retail":AMBER,"Wholesale":PETROL},"Customer","customer_type"),"labels":[{"properties":{"show":B(True),"color":col(INK),"fontSize":N(9)}}],
           "legend":[{"properties":{"show":B(True),"position":S("Top"),"showTitle":B(False)}}],"valueAxis":[{"properties":{"show":B(False)}}],"categoryAxis":[{"properties":{"showAxisTitle":B(False)}}]},
  vco=cont("Lapse rate by acquisition channel and customer type"))
V(P1,"active","lineClusteredColumnComboChart",646,464,618,236,63,roles={"Category":["Date.month_start"],"Y":["New Customers"],"Y2":["Active Buyers"]},filters=[FULL_MONTHS],
  objects={"dataPoint":[meas_colour("New Customers",EMER),meas_colour("Active Buyers",PETROL)],"legend":[{"properties":{"show":B(True),"position":S("Top"),"showTitle":B(False)}}],
           "lineStyles":[{"properties":{"strokeWidth":N(3),"showMarker":B(False),"shadeArea":B(True)}}],"categoryAxis":[{"properties":{"showAxisTitle":B(False)}}],"valueAxis":[{"properties":{"showAxisTitle":B(False),"secShowAxisTitle":B(False)}}]},
  vco=cont("Monthly active customers and new customers"))
text(P1,"foot",[[(FOOT,TXT(7.5,GREY))]],16,702,1248,16,99)
# ===================== PAGE 2
P2="p2Customer"; os.makedirs(f"{D}/pages/{P2}",exist_ok=True)
header(P2,"Customer 360 — Single Customer View","Profile · purchases · service · marketing in one place")
slicer(P2,"cust","Customer.customer_label","Find a customer",1060,2,204,5,default="Customer 17949",single=True,sync=False,search=True)
# profile panel
text(P2,"pbox",[[(" ",TXT(8))]],16,86,300,614,10,vco={**cont(None,pad=0),**NOHDR})
image(P2,"banner","BannerC360.png",16,86,300,74,11,scale="Fill")
mcard(P2,"pname","Selected Customer",22,92,288,30,12,size=13,colr="#FFFFFF",bold=True)
mcard(P2,"psub","Profile Subtitle",22,122,288,26,13,size=10,colr="#FFFFFF")
mcard(P2,"pseg","Segment Label",26,166,130,30,14,size=11,colr="#FFFFFF",bold=True,vco={**cont(None,bg=True,border=False,bgcol=EMER,pad=0,shadow=False),**NOHDR})
mcard(P2,"prisk","Lapse Badge",164,166,142,30,15,size=11,colr="#FFFFFF",bold=True,vco={**cont(None,bg=True,border=False,bgcol=PETROL,pad=0,shadow=False),**NOHDR})
V(P2,"pfields","multiRowCard",22,204,288,330,16,roles={"Values":["Customer.crm_account_id","Customer.customer_type","Customer.uk_region","Customer.acquisition_channel","Customer.signup_date",
     "Customer.account_manager","Customer.preferred_contact","Marketing Consent","RFM Label","Customer.first_order_date","Customer.last_order_date"]},
  objects={"dataLabels":[{"properties":{"fontSize":N(10),"color":col(INK)}}],"categoryLabels":[{"properties":{"fontSize":N(8),"color":col(GREY)}}],"card":[{"properties":{"barShow":B(True),"barColor":col(EMER),"barWeight":N(3),"cardPadding":N(4)}}]},vco=BARE())
V(P2,"gauge","gauge",30,540,272,130,17,roles={"Y":["Lapse Risk"],"MinValue":["Gauge Min"],"MaxValue":["Gauge Max"]},
  objects={"dataPoint":[{"properties":{"fill":col(EMER),"target":col(INK)}}],"calloutValue":[{"properties":{"color":col(INK),"fontSize":N(14)}}],"labels":[{"properties":{"show":B(False)}}]},vco=BARE())
mcard(P2,"grisk","Lapse Risk Label",30,668,272,26,18,size=11,colr=INK,bold=True)
wk=(1264-328-3*12)/4
for i,(lab,m,sub,acc) in enumerate([("Lifetime revenue","Net Revenue","Top Percent Label",EMER),("Orders","Lifetime Orders","AOV Label",PETROL),
        ("Days since last order","Days Since Last Order","Median Recency Label",INDIGO),("Support tickets","Ticket Count","Customer CSAT Label",AMBER)]):
    kpi(P2,i,328+i*(wk+12),86,wk,104,lab,m,sub,GREY,acc,None,size=20)
V(P2,"spend","clusteredColumnChart",328,202,560,250,60,roles={"Category":["Date.month_start"],"Y":["Sales Value"]},
  objects={"dataPoint":[meas_colour("Sales Value",PETROL)],"categoryAxis":[{"properties":{"showAxisTitle":B(False)}}],"valueAxis":[{"properties":{"showAxisTitle":B(False)}}],
           "labels":[{"properties":{"show":B(False)}}]},vco=cont("Monthly spend"))
V(P2,"prod","clusteredBarChart",900,202,364,250,61,roles={"Category":["Product.product"],"Y":["Sales Value"]},filters=[topn("Product","product","Sales","Sales Value",7)],
  sort=[("Sales Value","Descending")],objects={"dataPoint":[meas_colour("Sales Value",EMER)],"labels":[{"properties":{"show":B(True),"color":col(INK),"fontSize":N(9)}}],
           "valueAxis":[{"properties":{"show":B(False)}}],"categoryAxis":[{"properties":{"showAxisTitle":B(False),"fontSize":N(9)}}]},vco=cont("Top products bought"))
V(P2,"svc","tableEx",328,464,560,236,62,roles={"Values":["Tickets.opened_date","Tickets.category","Tickets.priority","Tickets.channel","Avg Resolution Hours","CSAT Stars"]},
  sort=[("Tickets.opened_date","Descending")],
  objects={"columnHeaders":[{"properties":{"fontColor":col("#FFFFFF"),"backColor":col(PETROL),"fontSize":N(9)}}],"values":[{"properties":{"fontSize":N(9),"backColorSecondary":col("#ECF7FA")}}],
           "grid":[{"properties":{"gridHorizontal":B(False)}}],"total":[{"properties":{"totals":B(False)}}]},vco=cont("Service history (synthetic)"))
V(P2,"funnel","funnel",900,464,364,236,63,roles={"Category":["Email Funnel.stage"],"Y":["Funnel Emails"]},sort=[("Email Funnel.stage","Ascending")],
  objects={"dataPoint":series_colours({"Sent":PETROL,"Opened":SKY,"Clicked":EMER},"Email Funnel","stage"),"labels":[{"properties":{"show":B(True),"color":col("#FFFFFF"),"fontSize":N(10)}}],
           "percentBarLabel":[{"properties":{"show":B(True)}}]},vco=cont("Email engagement (synthetic)"))
text(P2,"foot",[[(FOOT,TXT(7.5,GREY))]],16,702,1248,16,99)
for p,dn in [(P1,"Customer Health"),(P2,"Single Customer View")]:
    json.dump({"$schema":f"{SCH}/page/1.0.0/schema.json","name":p,"displayName":dn,"displayOption":"FitToPage","height":720,"width":1280},open(f"{D}/pages/{p}/page.json","w"),indent=1)
json.dump({"$schema":f"{SCH}/pagesMetadata/1.0.0/schema.json","pageOrder":[P1,P2],"activePageName":P1},open(f"{D}/pages/pages.json","w"),indent=1)
json.dump({"$schema":f"{SCH}/versionMetadata/1.0.0/schema.json","version":"2.0.0"},open(f"{D}/version.json","w"),indent=1)
json.dump({"$schema":f"{SCH}/report/1.0.0/schema.json","themeCollection":{"customTheme":{"name":"TanAnalyticsC360.json","reportVersionAtImport":"5.55","type":"RegisteredResources"}},
  "layoutOptimization":"None","resourcePackages":[{"name":"RegisteredResources","type":"RegisteredResources","items":[{"name":"TanAnalyticsC360.json","path":"TanAnalyticsC360.json","type":"CustomTheme"}]+
  [{"name":i,"path":i,"type":"Image"} for i in IMAGES]}]},open(f"{D}/report.json","w"),indent=1)
json.dump({"$schema":"https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json","version":"4.0",
  "datasetReference":{"byConnection":{"connectionString":f"semanticmodelid={SMID}"}}},open(OUT+"/definition.pbir","w"),indent=1)
print("ok")
