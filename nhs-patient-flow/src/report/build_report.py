import json, os, sys, hashlib, shutil, numpy as np
from PIL import Image
OUT, LOGO, SMID = sys.argv[1], sys.argv[2], sys.argv[3]
shutil.rmtree(OUT, ignore_errors=True)
D = OUT + "/definition"; RES = OUT + "/StaticResources/RegisteredResources"; os.makedirs(D + "/pages", exist_ok=True); os.makedirs(RES, exist_ok=True)
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
PW, PH = 1280, 800
# ---- "clinical control room": deep-teal header with an ECG trace, white cards, RAG pills (matches the approved mockup)
INK, GREY, LINE, BG, CARD = "#0B1F24", "#55676D", "#DCE5E8", "#EEF3F4", "#FFFFFF"
DEEP, TEAL, AQUA, SKY, AMBER, ROSE, SLATE, VIO = "#053B44", "#0F766E", "#2DD4BF", "#0EA5E9", "#F59E0B", "#E11D48", "#64748B", "#7C3AED"
R_, A_, G_ = "#DC2626", "#F59E0B", "#16A34A"
SANS, SEMI = "Segoe UI", "Segoe UI Semibold"
hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def save(arr, name): Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(f"{RES}/{name}")
def gradient(stops, w, h):
    arr = np.zeros((h, w, 3))
    for x in range(w):
        t = x / (w - 1) * (len(stops) - 1); i = min(int(t), len(stops) - 2); f = t - i; arr[:, x] = np.array(hx(stops[i])) * (1 - f) + np.array(hx(stops[i + 1])) * f
    return arr
hdr = gradient([DEEP, "#075E63", "#0E7C78"], 2560, 152)
xs = np.arange(2560); base = 76 + 3 * np.sin(xs / 9.0)
for p0 in [1120, 1420, 1720]:   # faint ECG trace across the header
    d_ = xs - p0; base = base - np.where(np.abs(d_) < 10, 60 * np.sign(np.sin(d_ / 3.2)) * (1 - np.abs(d_) / 10), 0)
for x in range(900, 2000):
    y0 = int(base[x]); y1 = int(base[x + 1]) if x + 1 < 2560 else y0
    for y in range(min(y0, y1) - 1, max(y0, y1) + 2):
        if 0 <= y < 152: hdr[y, x] = hdr[y, x] * 0.62 + np.array(hx(AQUA)) * 0.38
save(hdr, "HeaderNhs.png"); save(gradient([AQUA, SKY, AMBER], 1280, 4), "RuleNhs.png")
ACC = [TEAL, SKY, ROSE, AQUA, AMBER, VIO, SLATE]
for c in ACC: save(gradient([c, c], 300, 4), f"Strip{c[1:]}.png")
# logo on a white rounded pill
lg = Image.open(LOGO).convert("RGBA"); pw_, ph_ = 400, 110
pill = Image.new("RGBA", (pw_, ph_), (0, 0, 0, 0)); m = np.zeros((ph_, pw_), np.uint8); r = 40
yy, xx = np.mgrid[0:ph_, 0:pw_]; inside = ((xx >= r) & (xx < pw_ - r)) | ((yy >= r) & (yy < ph_ - r))
for cx, cy in [(r, r), (pw_ - r - 1, r), (r, ph_ - r - 1), (pw_ - r - 1, ph_ - r - 1)]: inside |= (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r
m[inside] = 255; white = Image.new("RGBA", (pw_, ph_), (255, 255, 255, 255)); pill.paste(white, (0, 0), Image.fromarray(m))
lg.thumbnail((pw_ - 40, ph_ - 24)); pill.alpha_composite(lg, ((pw_ - lg.width) // 2, (ph_ - lg.height) // 2)); pill.save(RES + "/TanAnalyticsLogoPill.png")
IMAGES = ["TanAnalyticsLogoPill.png", "HeaderNhs.png", "RuleNhs.png"] + [f"Strip{c[1:]}.png" for c in ACC]
AX = lambda: [{"labelColor": {"solid": {"color": GREY}}, "gridlineColor": {"solid": {"color": LINE}}, "fontFamily": SANS, "fontSize": 9}]
theme = {"name": "TanAnalytics NHS Patient Flow", "dataColors": [TEAL, SKY, ROSE, AMBER, VIO, SLATE, AQUA, DEEP],
 "background": CARD, "foreground": INK, "tableAccent": TEAL, "good": G_, "neutral": A_, "bad": R_, "maximum": DEEP, "center": AQUA, "minimum": "#F0FDFA",
 "textClasses": {"title": {"fontFace": SEMI, "fontSize": 12, "color": INK}, "label": {"fontFace": SANS, "fontSize": 10, "color": GREY},
                 "callout": {"fontFace": SEMI, "fontSize": 24, "color": INK}, "header": {"fontFace": SEMI, "fontSize": 12, "color": INK}},
 "visualStyles": {"*": {"*": {"background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
     "border": [{"show": True, "color": {"solid": {"color": LINE}}, "radius": 10}],
     "dropShadow": [{"show": True, "color": {"solid": {"color": "#0B1F24"}}, "position": "Outer", "preset": "BottomRight", "shadowSpread": 0, "shadowBlur": 8, "shadowDistance": 2, "transparency": 88}],
     "title": [{"fontColor": {"solid": {"color": INK}}, "fontSize": 12, "bold": True, "fontFamily": SEMI}],
     "padding": [{"top": 8, "bottom": 8, "left": 10, "right": 10}],
     "categoryAxis": AX(), "valueAxis": AX(), "legend": [{"labelColor": {"solid": {"color": GREY}}, "fontSize": 9}],
     "visualTooltip": [{"background": {"solid": {"color": "#FFFFFF"}}, "titleFontColor": {"solid": {"color": TEAL}}, "valueFontColor": {"solid": {"color": INK}}, "transparency": 0}]}},
   "tableEx": {"*": {"columnHeaders": [{"backColor": {"solid": {"color": DEEP}}, "fontColor": {"solid": {"color": "#FFFFFF"}}, "fontFamily": SEMI, "fontSize": 9, "outline": "None"}],
                     "values": [{"backColorPrimary": {"solid": {"color": "#F0FDFA"}}, "backColorSecondary": {"solid": {"color": "#FFFFFF"}}, "fontColorPrimary": {"solid": {"color": INK}}, "fontColorSecondary": {"solid": {"color": INK}}, "fontSize": 10}],
                     "grid": [{"gridHorizontalColor": {"solid": {"color": LINE}}, "gridVerticalColor": {"solid": {"color": CARD}}, "outlineColor": {"solid": {"color": LINE}}}]}},
   "pivotTable": {"*": {"columnHeaders": [{"backColor": {"solid": {"color": CARD}}, "fontColor": {"solid": {"color": GREY}}}],
                        "rowHeaders": [{"backColor": {"solid": {"color": CARD}}, "fontColor": {"solid": {"color": GREY}}}],
                        "values": [{"backColorPrimary": {"solid": {"color": CARD}}, "backColorSecondary": {"solid": {"color": CARD}}, "fontColorPrimary": {"solid": {"color": INK}}}]}},
   "page": {"*": {"background": [{"color": {"solid": {"color": BG}}, "transparency": 0}], "outspace": [{"color": {"solid": {"color": BG}}, "transparency": 0}]}}}}
json.dump(theme, open(RES + "/TanAnalyticsNhs.json", "w"), indent=1)
def nm(*a): return hashlib.md5("|".join(map(str, a)).encode()).hexdigest()[:20]
def L(v): return {"expr": {"Literal": {"Value": v}}}
def S(v): return L(f"'{v}'")
def B(v): return L("true" if v else "false")
def N(v): return L(f"{v}D")
def col(c): return {"solid": {"color": S(c)}}
def mcol(m): return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": MEAS[m]}}, "Property": m}}}}}
# measure -> table, read from the model builder so names stay in step
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "semantic-model", "build_model.py")).read().split("def q(n)")[0].replace("OUT = sys.argv[1]; os.makedirs(OUT + \"/definition/tables\", exist_ok=True)", "")
_ns = {}; exec(_src, _ns); MEAS = {mn: t for t, ms in _ns["M"].items() for mn, *_ in ms}
DN = {"month_start": "Month", "Trend Pct 4h": "Kestrel Vale", "Trend England 4h": "England", "Trend Target 4h": "Target", "band_label": "Hours in department", "pathway": "Pathway",
      "Patients per Month FYTD": "Patients a month", "triage_label": "Triage", "Pct 4h FYTD": "4-hour %", "month_short": "Month", "Trend Pct 12h": "12-hour waits",
      "Trend Occupancy 7d": "Kestrel Vale (7-day avg)", "Trend England Occupancy": "England (KH03, quarter)", "date": "Date", "Trend Occupancy": "G&A occupancy", "Trend Pct 12h All": "12-hour waits",
      "month_label": "Month", "fy_label": "Financial year", "weekday": "Weekday", "Admissions per Day FYTD": "Admissions", "Discharges per Day FYTD": "Discharges",
      "specialty": "Specialty", "Delayed Beds": "Beds a day", "ward_name": "Ward", "ward_specialty": "Specialty", "Ward Beds Label": "Beds", "Ward Occupancy": "Occupied",
      "Ward Delayed": "NCTR", "hour_label": "Hour", "hour": "Hour", "Arrivals per Hour FYTD": "Arrivals"}
def F(x):
    if x in MEAS:
        t = MEAS[x]; p = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": x}}, "queryRef": f"{t}.{x}", "nativeQueryRef": x}
    else:
        t, c = x.split(".", 1); p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c}; x = c
    if x in DN: p["displayName"] = DN[x]
    return p
NOHDR = {"visualHeader": [{"properties": {"show": B(False)}}]}
def cont(title=None, bg=True, pad=None, shadow=True, border=True, fill=CARD):
    o = {"title": [{"properties": {"show": B(bool(title)), **({"text": S(title), "fontColor": col(INK), "fontSize": N(12.5), "fontFamily": S(SEMI)} if title else {})}}],
         "background": [{"properties": {"show": B(bg), "color": col(fill), "transparency": N(0 if bg else 100)}}],
         "border": [{"properties": {"show": B(border), "color": col(LINE), "radius": N(10), "width": N(1)}}],
         "dropShadow": [{"properties": {"show": B(shadow and bg), "color": col(INK), "position": S("Outer"), "preset": S("Custom"), "shadowSpread": N(0), "shadowBlur": N(10), "shadowDistance": N(2), "angle": N(90), "transparency": N(88)}}]}
    if pad is not None: o["padding"] = [{"properties": {k: N(pad) for k in ("top", "bottom", "left", "right")}}]
    return o
BARE = lambda: {**cont(None, bg=False, pad=0, shadow=False, border=False), **NOHDR}
def V(page, key, typ, x, y, w_, h_, z, roles=None, objects=None, vco=None, extra=None, filters=None, sort=None):
    v = {"visualType": typ}
    if roles:
        v["query"] = {"queryState": {r: {"projections": [F(f) for f in fs]} for r, fs in roles.items()}}
        if sort: v["query"]["sortDefinition"] = {"sort": [{"field": F(f)["field"], "direction": d} for f, d in sort], "isDefaultSort": False}
    if objects: v["objects"] = objects
    if vco: v["visualContainerObjects"] = vco
    if extra: v.update(extra)
    v.setdefault("drillFilterOtherVisuals", True)
    n = nm(page, key); p = f"{D}/pages/{page}/visuals/{n}"; os.makedirs(p, exist_ok=True)
    json.dump({"$schema": f"{SCH}/visualContainer/2.4.0/schema.json", "name": n, "position": {"x": x, "y": y, "z": z, "width": w_, "height": h_, "tabOrder": z}, "visual": v,
               **({"filterConfig": {"filters": filters}} if filters else {})}, open(p + "/visual.json", "w"), indent=1)
def image(page, key, item, x, y, w_, h_, z, scale="Fit"):
    V(page, key, "image", x, y, w_, h_, z, objects={"general": [{"properties": {"imageUrl": {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": item}}}}}],
        "imageScaling": [{"properties": {"imageScalingType": S(scale)}}]}, vco=BARE())
TXT = lambda size, colr=INK, bold=False, font=SANS: {"fontSize": f"{size}pt", "color": colr, **({"fontWeight": "bold"} if bold else {}), "fontFamily": font}
def text(page, key, runs, x, y, w_, h_, z, vco=None):
    paras = [{"textRuns": [{"value": t, "textStyle": st} for t, st in para]} for para in runs]
    V(page, key, "textbox", x, y, w_, h_, z, objects={"general": [{"properties": {"paragraphs": paras}}]}, vco={**(vco or BARE()), **NOHDR})
def mcard(page, key, measure, x, y, w_, h_, z, size=10, colr=GREY, bold=False, vco=None, colm=None, align=None):
    V(page, key, "card", x, y, w_, h_, z, roles={"Values": [measure]},
      objects={"labels": [{"properties": {"color": mcol(colm) if colm else col(colr), "fontSize": N(size), "fontFamily": S(SEMI if bold else SANS), "labelDisplayUnits": L("1D")}}],
               "categoryLabels": [{"properties": {"show": B(False)}}]}, vco=vco or BARE())
def chip(page, key, measure, colour_measure, x, y, w_, z):
    mcard(page, key, measure, x, y, w_, 20, z, size=7.5, colr="#FFFFFF", bold=True,
          vco={**cont(None, pad=0, shadow=False, border=False), "background": [{"properties": {"show": B(True), "color": mcol(colour_measure), "transparency": N(0)}}],
               "border": [{"properties": {"show": B(True), "color": mcol(colour_measure), "radius": N(8)}}], **NOHDR})
def series_colours(colmap, entity, prop):
    return [{"properties": {"fill": col(c)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}, "Right": {"Literal": {"Value": f"'{k}'"}}}}}]}} for k, c in colmap.items()]
def meas_colour(m, c): return {"properties": {"fill": col(c)}, "selector": {"metadata": f"{MEAS[m]}.{m}"}}
def in_filter(ent, prop, vals, key):
    lit = lambda v: f"{v}L" if isinstance(v, int) else f"'{v}'"
    return {"name": nm("in", key), "field": {"Column": {"Expression": {"SourceRef": {"Entity": ent}}, "Property": prop}}, "type": "Categorical",
      "filter": {"Version": 2, "From": [{"Name": "c", "Entity": ent, "Type": 0}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": prop}}], "Values": [[{"Literal": {"Value": lit(v)}}] for v in vals]}}}]}, "howCreated": "User"}
# ---------------- page furniture
P1, P2 = "p1UrgentCare", "p2BedsDischarge"; PAGES = [(P1, "Urgent & Emergency Care"), (P2, "Beds & Discharge")]
def header(page, title, sub, me, pill2):
    image(page, "hdrbg", "HeaderNhs.png", 0, 0, PW, 76, 1, scale="Fill"); image(page, "rule", "RuleNhs.png", 0, 76, PW, 3, 2, scale="Fill")
    image(page, "logo", "TanAnalyticsLogoPill.png", 12, 12, 190, 52, 3)
    text(page, "title", [[(title, TXT(16, "#FFFFFF", True, SEMI))]], 214, 6, 520, 34, 4)
    text(page, "sub", [[(sub, TXT(9.5, "#99F6E4"))]], 216, 40, 520, 24, 5)
    for i, (pg, lab) in enumerate(PAGES):
        on = pg == me; x = 742 + i * 176
        text(page, f"navt{i}", [[(lab, TXT(9, DEEP if on else "#CCFBF1", True, SEMI))]], x, 10, 168, 28, 6 + i,
             vco={**cont(None, pad=5, shadow=False, border=True), "background": [{"properties": {"show": B(True), "color": col(AQUA if on else "#0B4F57"), "transparency": N(0)}}],
                  "border": [{"properties": {"show": B(True), "color": col(AQUA if on else "#127C7A"), "radius": N(14)}}]})
        V(page, f"nav{i}", "actionButton", x, 10, 168, 28, 30 + i,
          objects={"fill": [{"properties": {"show": B(False)}}], "outline": [{"properties": {"show": B(False)}}],
                   "icon": [{"properties": {"show": B(False)}}], "text": [{"properties": {"show": B(False)}}]},
          vco={**BARE(), "visualLink": [{"properties": {"show": B(True), "type": S("PageNavigation"), "navigationSection": S(pg)}}]})
    mcard(page, "pill2", pill2, 742, 44, 344, 24, 9, size=9, colr="#CCFBF1", bold=True) if pill2 in MEAS else text(page, "pill2", [[(pill2, TXT(9, "#CCFBF1", True, SEMI))]], 742, 44, 344, 26, 9)
    text(page, "lmon", [[("MONTH", TXT(8, "#99F6E4", True, SEMI))]], 1098, 6, 80, 20, 10)
    V(page, "smonth", "slicer", 1096, 24, 172, 40, 11, roles={"Values": ["Period.month_label"]},
      objects={"data": [{"properties": {"mode": S("Dropdown")}}], "header": [{"properties": {"show": B(False)}}],
               "selection": [{"properties": {"singleSelect": B(True), "strictSingleSelect": B(True)}}],
               "general": [{"properties": {"filter": {"filter": {"Version": 2, "From": [{"Name": "s", "Entity": "Period", "Type": 0}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": "month_label"}}], "Values": [[{"Literal": {"Value": "'Nov 2026'"}}]]}}}]}}}}],
               "items": [{"properties": {"fontColor": col(DEEP), "textSize": N(11), "fontFamily": S(SEMI), "background": col(AQUA)}}]},
      vco={**BARE(), "background": [{"properties": {"show": B(True), "color": col(AQUA), "transparency": N(0)}}], "border": [{"properties": {"show": B(True), "color": col(AQUA), "radius": N(10)}}]},
      extra={"syncGroup": {"groupName": "month", "fieldChanges": True, "filterChanges": True}})
KW = (PW - 24 - 5 * 10) / 6
def kpi(page, i, label, value, sub, accent, chipm=None, chipc=None, spark=None):
    x, y, h_ = 12 + i * (KW + 10), 88, 106; z = 20 + i * 6
    text(page, f"kb{i}", [[(label, TXT(9.5, GREY))]], x, y, KW, h_, z, vco={**cont(None, pad=9), **NOHDR})
    image(page, f"kst{i}", f"Strip{accent[1:]}.png", x + 1, y + 1, KW - 2, 4, z + 1, scale="Fill")
    mcard(page, f"kv{i}", value, x + 2, y + 30, KW * 0.6, 42, z + 2, size=20, colr=INK, bold=True)
    if sub in MEAS: mcard(page, f"ks{i}", sub, x + 2, y + h_ - 30, KW - 4, 26, z + 3, size=8, colr=GREY)
    else: text(page, f"ks{i}", [[(sub, TXT(8, GREY))]], x + 8, y + h_ - 28, KW - 12, 24, z + 3)
    if chipm: chip(page, f"kc{i}", chipm, chipc, x + KW - 80, y + 9, 72, z + 4)
    if spark:
        V(page, f"sp{i}", "areaChart", x + KW * 0.56, y + 36, KW * 0.42, 36, z + 5, roles={"Category": ["Trend Month.month_start"], "Y": [spark]},
          objects={"categoryAxis": [{"properties": {"show": B(False)}}], "valueAxis": [{"properties": {"show": B(False)}}], "legend": [{"properties": {"show": B(False)}}],
                   "dataPoint": [meas_colour(spark, accent)], "lineStyles": [{"properties": {"strokeWidth": N(2), "showMarker": B(False)}}], "labels": [{"properties": {"show": B(False)}}]},
          vco={**BARE(), "visualTooltip": [{"properties": {"show": B(False)}}]})
LEG = lambda pos="Top": [{"properties": {"show": B(True), "position": S(pos), "showTitle": B(False), "fontSize": N(9), "labelColor": col(GREY)}}]
AXO = lambda **k: [{"properties": {"showAxisTitle": B(False), "labelColor": col(GREY), "fontSize": N(9), "gridlineShow": B(k.get("grid", True)), "gridlineColor": col(LINE), **{kk: v for kk, v in k.items() if kk != "grid"}}}]
def refline(v, label, colr=R_):
    return [{"properties": {"show": B(True), "value": N(v), "lineColor": col(colr), "transparency": N(0), "width": N(2), "style": S("dashed"),
             "dataLabelShow": B(True), "dataLabelText": S("Name"), "displayName": S(label), "dataLabelColor": col(colr), "dataLabelHorizontalPosition": S("left"), "dataLabelVerticalPosition": S("above")},
             "selector": {"id": "1"}}]
FOOT = ("Data: Kestrel Vale Hospitals NHS Trust is fictional (seeded synthetic patient-level extracts, Apr 2023 – Nov 2026). England benchmarks: NHS England A&E Attendances and "
        "KH03 bed statistics, Open Government Licence v3.0 · Direct Lake on the patient_flow lakehouse (gold)")
PATH = {"Not admitted": SKY, "Admitted": ROSE}
# ================= PAGE 1
os.makedirs(f"{D}/pages/{P1}", exist_ok=True)
header(P1, "NHS Patient Flow — Urgent & Emergency Care", "Kestrel Vale Hospitals NHS Trust (fictional) · A&E 4-hour standard · 12-hour waits · demand", P1, "Type 1 ED + urgent treatment centre")
kpi(P1, 0, "4-hour, all types", "Pct 4h Label", "4h Sub Label", TEAL, "4h Chip", "4h Chip Colour", "Spark Pct 4h")
kpi(P1, 1, "Type 1 ED in 4 hours", "Type 1 4h Label", "T1 Sub Label", SKY, None, None, "Spark Type 1 4h")
kpi(P1, 2, "12-hour waits", "Pct 12h Label", "12h Sub Label", ROSE, "12h Chip", "12h Chip Colour", "Spark Pct 12h")
kpi(P1, 3, "Attendances per day", "Attendances per Day", "Attendances Sub Label", AQUA, None, None, "Spark Attendances")
kpi(P1, 4, "Ambulance arrivals per day", "Ambulance per Day", "Ambulance Sub Label", AMBER, None, None, "Spark Ambulance")
kpi(P1, 5, "Admitted from A&E", "Conversion Label", "Type 1 conversion rate", VIO, None, None, "Spark Conversion")
V(P1, "trend4h", "lineChart", 12, 206, 712, 296, 60, roles={"Category": ["Trend Month.month_start"], "Y": ["Trend Pct 4h", "Trend England 4h", "Trend Target 4h"]},
  objects={"legend": LEG(), "dataPoint": [meas_colour("Trend Pct 4h", TEAL), meas_colour("Trend England 4h", SLATE), meas_colour("Trend Target 4h", R_)],
           "lineStyles": [{"properties": {"strokeWidth": N(3), "showMarker": B(False), "lineChartType": S("smooth")}},
                          {"properties": {"strokeLineStyle": S("dashed"), "strokeWidth": N(2), "lineChartType": S("step")}, "selector": {"metadata": "Attendances.Trend Target 4h"}},
                          {"properties": {"strokeWidth": N(2)}, "selector": {"metadata": "Attendances.Trend England 4h"}}],
           "categoryAxis": AXO(grid=False), "valueAxis": AXO(start=N(0.62), end=N(0.88)), "zoom": [{"properties": {"show": B(False)}}]},
  vco=cont("4-hour performance — trust vs England (all types) and the planning target"))
V(P1, "heat", "pivotTable", 736, 206, 532, 296, 61, roles={"Rows": ["Date.weekday"], "Columns": ["Hour.hour"], "Values": ["Arrivals per Hour FYTD"]},
  objects={"values": [{"properties": {"backColor": mcol("Heatmap Fill"), "fontColor": mcol("Heatmap Font"), "fontSize": N(6.5)},
                       "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "Attendances.Arrivals per Hour FYTD"}},
                      {"properties": {"fontSize": N(7)}}],
           "columnHeaders": [{"properties": {"fontSize": N(6.5), "fontColor": col(GREY), "backColor": col(CARD), "alignment": S("Center")}}],
           "rowHeaders": [{"properties": {"fontSize": N(8), "fontColor": col(GREY), "backColor": col(CARD)}}],
           "subTotals": [{"properties": {"rowSubtotals": B(False), "columnSubtotals": B(False)}}],
           "grid": [{"properties": {"gridVertical": B(True), "gridVerticalColor": col(CARD), "gridVerticalWeight": N(1), "gridHorizontal": B(True), "gridHorizontalColor": col(CARD), "gridHorizontalWeight": N(2), "rowPadding": N(5), "outlineColor": col(CARD)}}]},
  vco=cont("When patients arrive — Type 1 arrivals by hour of day, FY to date", pad=4))
V(P1, "hist", "columnChart", 12, 514, 520, 258, 62, roles={"Category": ["Time Band.band_hours"], "Series": ["Pathway.pathway"], "Y": ["Patients per Month FYTD"]},
  objects={"dataPoint": series_colours(PATH, "Pathway", "pathway"), "legend": LEG(),
           "categoryAxis": [{"properties": {"axisType": S("Scalar"), "showAxisTitle": B(True), "titleText": S("hours in department"), "titleColor": col(GREY), "labelColor": col(GREY), "fontSize": N(9), "gridlineShow": B(False), "start": N(-0.25), "end": N(24)}}],
           "valueAxis": AXO(), "labels": [{"properties": {"show": B(False)}}],
           "xAxisReferenceLine": [{"properties": {"show": B(True), "value": N(v), "lineColor": col(INK), "transparency": N(20), "width": N(1), "style": S("dotted"), "dataLabelShow": B(True),
                                   "dataLabelText": S("Name"), "displayName": S(lab), "dataLabelColor": col(INK), "dataLabelVerticalPosition": S("above"), "dataLabelHorizontalPosition": S("right")}, "selector": {"id": str(i + 1)}}
                                  for i, (v, lab) in enumerate([(3.75, "4 h"), (11.75, "12 h")])]},
  vco=cont("Time in department — Type 1 patients a month, by half hour (FY to date)"))
V(P1, "triage", "clusteredBarChart", 544, 514, 330, 258, 63, roles={"Category": ["Triage.triage_label"], "Series": ["Pathway.pathway"], "Y": ["Pct 4h FYTD"]},
  sort=[("Triage.triage_label", "Ascending")],
  objects={"dataPoint": series_colours(PATH, "Pathway", "pathway"), "legend": LEG("Bottom"), "categoryAxis": AXO(grid=False, fontSize=N(10)), "valueAxis": AXO(show=B(False), start=N(0), end=N(1.15)),
           "labels": [{"properties": {"show": B(True), "color": col(INK), "fontSize": N(8.5)}}]},
  vco=cont("4-hour % by triage and pathway"))
V(P1, "p12", "clusteredColumnChart", 886, 514, 382, 258, 64, roles={"Category": ["Trend Month.month_start"], "Y": ["Trend Pct 12h"]},
  objects={"dataPoint": [{"properties": {"fill": mcol("Trend 12h Colour")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}}],
           "legend": [{"properties": {"show": B(False)}}], "categoryAxis": [{"properties": {"axisType": S("Scalar"), "showAxisTitle": B(False), "labelColor": col(GREY), "fontSize": N(8), "gridlineShow": B(False)}}], "valueAxis": AXO(start=N(0)),
           "labels": [{"properties": {"show": B(False)}}]},
  vco=cont("12-hour waits — % of Type 1, last 20 months"))
text(P1, "p12key", [[("■ > 8%  ", TXT(8, R_, True)), ("■ 4–8%  ", TXT(8, A_, True)), ("■ < 4%", TXT(8, G_, True))]], 1120, 548, 146, 22, 71)
text(P1, "foot", [[(FOOT, TXT(7.5, GREY))]], 12, 776, 1256, 20, 99)
# ================= PAGE 2
os.makedirs(f"{D}/pages/{P2}", exist_ok=True)
header(P2, "NHS Patient Flow — Beds & Discharge", "general & acute beds · exit block · delayed discharges · length of stay", P2, "Beds Label")
kpi(P2, 0, "Bed occupancy", "Occupancy Label", "Occupancy Sub Label", TEAL, "Occupancy Chip", "Occupancy Chip Colour", "Spark Occupancy")
kpi(P2, 1, "Delayed discharges (NCTR)", "Delayed Discharges per Day", "NCTR Sub Label", ROSE, None, None, "Spark NCTR")
kpi(P2, 2, "Long-stay patients (21+ days)", "Long Stay per Day", "patients a day in a G&A bed", AMBER, None, None, "Spark Long Stay")
kpi(P2, 3, "Average length of stay", "LOS Label", "LOS Sub Label", SKY, None, None, "Spark LOS")
kpi(P2, 4, "Before-noon exits", "Noon Label", "of all discharges · goal 33%", VIO, "Noon Chip", "Noon Chip Colour", "Spark Noon")
kpi(P2, 5, "Weekend discharge rate", "Weekend Rate Label", "of a weekday's discharges", SLATE)
V(P2, "occ", "lineChart", 12, 206, 712, 296, 60, roles={"Category": ["Trend Date.date"], "Y": ["Trend Occupancy 7d", "Trend England Occupancy"]},
  objects={"legend": LEG(), "dataPoint": [meas_colour("Trend Occupancy 7d", TEAL), meas_colour("Trend England Occupancy", SLATE)],
           "lineStyles": [{"properties": {"strokeWidth": N(2), "showMarker": B(False)}},
                          {"properties": {"strokeWidth": N(2.5), "lineChartType": S("step"), "strokeLineStyle": S("dotted")}, "selector": {"metadata": "Daily Flow.Trend England Occupancy"}}],
           "categoryAxis": [{"properties": {"axisType": S("Scalar"), "showAxisTitle": B(False), "labelColor": col(GREY), "fontSize": N(9), "gridlineShow": B(False)}}],
           "valueAxis": AXO(start=N(0.8), end=N(1.04)), "y1AxisReferenceLine": refline(0.92, "92% planning ceiling", "#B91C1C"), "zoom": [{"properties": {"show": B(False)}}]},
  vco=cont("G&A bed occupancy — 7-day average vs 92% and England"))
V(P2, "exit", "scatterChart", 736, 206, 532, 296, 61, roles={"Category": ["Trend Month.month_label"], "Series": ["Trend Month.fy_label"], "X": ["Trend Occupancy"], "Y": ["Trend Pct 12h All"]},
  objects={"dataPoint": series_colours({"FY 23/24": "#99F6E4", "FY 24/25": AQUA, "FY 25/26": TEAL, "FY 26/27": ROSE}, "Trend Month", "fy_label"),
           "legend": LEG("Bottom"), "categoryAxis": AXO(showAxisTitle=B(True), titleColor=col(GREY)), "valueAxis": AXO(showAxisTitle=B(True), titleColor=col(GREY), start=N(0)),
           "markers": [{"properties": {"markerSize": N(7)}}], "bubbles": [{"properties": {"bubbleSize": N(-8)}}]},
  vco=cont("Exit block — full wards drive 12-hour waits (a dot per month)"))
mcard(P2, "exitlab", "Exit Block Label", 1000, 466, 260, 26, 72, size=9.5, colr=INK, bold=True,
      vco={**cont(None, pad=4, shadow=False, border=True, fill="#FFFBEB"), "border": [{"properties": {"show": B(True), "color": col(AMBER), "radius": N(8)}}], **NOHDR})
V(P2, "wk", "clusteredColumnChart", 12, 514, 382, 258, 62, roles={"Category": ["Date.weekday"], "Y": ["Admissions per Day FYTD", "Discharges per Day FYTD"]},
  sort=[("Date.weekday", "Ascending")],
  objects={"dataPoint": [meas_colour("Admissions per Day FYTD", SKY), meas_colour("Discharges per Day FYTD", TEAL)], "legend": LEG(),
           "categoryAxis": AXO(grid=False, fontSize=N(10)), "valueAxis": AXO(start=N(0)), "labels": [{"properties": {"show": B(True), "fontSize": N(8), "color": col(INK), "labelPrecision": L("0L")}}]},
  vco=cont("Admissions vs discharges a day, FY to date"))
V(P2, "spec", "clusteredBarChart", 406, 514, 382, 258, 63, roles={"Category": ["Specialty.specialty"], "Y": ["Delayed Beds"]}, sort=[("Delayed Beds", "Descending")],
  objects={"dataPoint": [meas_colour("Delayed Beds", ROSE)], "legend": [{"properties": {"show": B(False)}}], "categoryAxis": AXO(grid=False, fontSize=N(10), maxMarginFactor=N(45)),
           "valueAxis": AXO(show=B(False), start=N(0)), "labels": [{"properties": {"show": B(True), "fontSize": N(9), "color": col(INK), "labelPrecision": L("0L")}}]},
  vco=cont("Beds a day lost to delayed discharge"))
V(P2, "wards", "tableEx", 800, 514, 468, 258, 64, roles={"Values": ["Ward.ward_name", "Ward.ward_specialty", "Ward Beds Label", "Ward Occupancy", "Ward Delayed"]},
  sort=[("Ward Occupancy", "Descending")],
  objects={"values": [{"properties": {"fontSize": N(9.5)}},
                      {"properties": {"fontColor": mcol("Ward Colour")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "Bed Census.Ward Occupancy"}}],
           "grid": [{"properties": {"rowPadding": N(3), "gridHorizontal": B(False)}}], "total": [{"properties": {"totals": B(False)}}],
           "columnHeaders": [{"properties": {"fontSize": N(9)}}],
           "columnFormatting": [{"properties": {"alignment": S("Right")}, "selector": {"metadata": "Bed Census.Ward Beds Label"}}]},
  vco=cont("Ward board — fullest first (red = over core beds)"))
text(P2, "foot", [[(FOOT.replace("seeded synthetic patient-level extracts, ", "synthetic, ").replace(" (gold)", "") + " · NCTR = no criteria to reside", TXT(7.5, GREY))]], 12, 776, 1256, 20, 99)
for p, dn in [(P1, "Urgent & Emergency Care"), (P2, "Beds & Discharge")]:
    json.dump({"$schema": f"{SCH}/page/2.0.0/schema.json", "name": p, "displayName": dn, "displayOption": "FitToPage", "height": PH, "width": PW}, open(f"{D}/pages/{p}/page.json", "w"), indent=1)
json.dump({"$schema": f"{SCH}/pagesMetadata/1.0.0/schema.json", "pageOrder": [P1, P2], "activePageName": P1}, open(f"{D}/pages/pages.json", "w"), indent=1)
json.dump({"$schema": f"{SCH}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, open(f"{D}/version.json", "w"), indent=1)
json.dump({"$schema": f"{SCH}/report/1.0.0/schema.json", "themeCollection": {"customTheme": {"name": "TanAnalyticsNhs.json", "reportVersionAtImport": "5.55", "type": "RegisteredResources"}},
  "layoutOptimization": "None", "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "TanAnalyticsNhs.json", "path": "TanAnalyticsNhs.json", "type": "CustomTheme"}] +
  [{"name": i, "path": i, "type": "Image"} for i in IMAGES]}]}, open(f"{D}/report.json", "w"), indent=1)
json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
  "datasetReference": {"byConnection": {"connectionString": f"semanticmodelid={SMID}"}}}, open(OUT + "/definition.pbir", "w"), indent=1)
print("ok")
