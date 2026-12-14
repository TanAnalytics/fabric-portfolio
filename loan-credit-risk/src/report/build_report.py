import json, os, sys, hashlib, shutil, numpy as np
from PIL import Image
OUT, LOGO, SMID = sys.argv[1], sys.argv[2], sys.argv[3]
shutil.rmtree(OUT, ignore_errors=True)
D = OUT + "/definition"; RES = OUT + "/StaticResources/RegisteredResources"; os.makedirs(D + "/pages", exist_ok=True); os.makedirs(RES, exist_ok=True)
SCH = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition"
PW, PH = 1280, 800
# ---- "risk command centre" dark neon palette (matches the approved v2 mockup)
BG, CARD, EDGE, GRIDC = "#060A13", "#0C1424", "#1C2A44", "#16213A"
INK, MUTED, DIM = "#E6EEF8", "#8FA3BF", "#5B6B85"
CYAN, VIOLET, MAG, LIME, AMBER, RED, BLUE, ORANGE = "#22D3EE", "#A78BFA", "#F472B6", "#A3E635", "#FBBF24", "#FB3B5E", "#3B82F6", "#FB923C"
MONO, SANS, SEMI = "Consolas", "Segoe UI", "Segoe UI Semibold"
hx = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
def mixc(c, a, bg=CARD): return "#" + "".join(f"{int(round(b + (x - b) * a)):02X}" for x, b in zip(hx(c), hx(bg)))
def save(arr, name): Image.fromarray(arr.astype(np.uint8)).save(f"{RES}/{name}")
def gradient(name, stops, w, h):
    arr = np.zeros((h, w, 3))
    for x in range(w):
        t = x / (w - 1) * (len(stops) - 1); i = min(int(t), len(stops) - 2); f = t - i; arr[:, x] = np.array(hx(stops[i])) * (1 - f) + np.array(hx(stops[i + 1])) * f
    save(arr, name)
# page background: deep navy, two soft glows and a faint HUD grid
yy, xx = np.mgrid[0:PH, 0:PW] / np.array([PH, PW])[:, None, None]
gl = np.exp(-((xx - 0.85) ** 2 / 0.12 + ((1 - yy) - 0.95) ** 2 / 0.08)) * 0.5 + np.exp(-((xx - 0.05) ** 2 / 0.1 + ((1 - yy) - 0.05) ** 2 / 0.1)) * 0.35
bgimg = np.array(hx(BG))[None, None, :] * (1 - gl[..., None]) + np.array(hx("#11183A"))[None, None, :] * gl[..., None]
bgimg[:, ::32] = np.maximum(bgimg[:, ::32], hx("#0F1830")); bgimg[::32, :] = np.maximum(bgimg[::32, :], hx("#0F1830"))
save(bgimg, "BgLoan.png")
gradient("HeaderLoan.png", ["#0A1020", "#0E1A33", "#1A1240"], 1280, 76); gradient("RuleLoan.png", [CYAN, VIOLET, MAG], 1280, 4)
ACC = [CYAN, VIOLET, MAG, LIME, AMBER, RED, BLUE]
for c in ACC: gradient(f"Strip{c[1:]}.png", [c, mixc(c, 0.15)], 300, 4)
shutil.copy(LOGO, RES + "/TanAnalyticsLogoDark.png")
IMAGES = ["TanAnalyticsLogoDark.png", "BgLoan.png", "HeaderLoan.png", "RuleLoan.png"] + [f"Strip{c[1:]}.png" for c in ACC]
AX = lambda: [{"labelColor": {"solid": {"color": MUTED}}, "gridlineColor": {"solid": {"color": GRIDC}}, "gridlineStyle": "dotted", "fontFamily": SANS, "fontSize": 9, "titleColor": {"solid": {"color": DIM}}}]
theme = {"name": "TanAnalytics Loan Risk Neon", "dataColors": [VIOLET, CYAN, MAG, AMBER, RED, LIME, BLUE, ORANGE],
 "background": CARD, "foreground": INK, "tableAccent": VIOLET, "good": LIME, "neutral": AMBER, "bad": RED, "maximum": RED, "center": AMBER, "minimum": CYAN,
 "textClasses": {"title": {"fontFace": SEMI, "fontSize": 12, "color": INK}, "label": {"fontFace": SANS, "fontSize": 10, "color": MUTED},
                 "callout": {"fontFace": SEMI, "fontSize": 24, "color": INK}, "header": {"fontFace": SEMI, "fontSize": 12, "color": INK}},
 "visualStyles": {"*": {"*": {"background": [{"show": True, "color": {"solid": {"color": CARD}}, "transparency": 0}],
     "border": [{"show": True, "color": {"solid": {"color": EDGE}}, "radius": 10}],
     "dropShadow": [{"show": True, "color": {"solid": {"color": CYAN}}, "position": "Outer", "preset": "Center", "shadowSpread": 1, "shadowBlur": 12, "shadowDistance": 0, "transparency": 82}],
     "title": [{"fontColor": {"solid": {"color": INK}}, "fontSize": 12, "bold": True, "fontFamily": SEMI}],
     "padding": [{"top": 8, "bottom": 8, "left": 10, "right": 10}],
     "categoryAxis": AX(), "valueAxis": AX(), "legend": [{"labelColor": {"solid": {"color": MUTED}}, "fontSize": 9}],
     "labels": [{"color": {"solid": {"color": INK}}}],
     "visualTooltip": [{"background": {"solid": {"color": "#0A1222"}}, "titleFontColor": {"solid": {"color": CYAN}}, "valueFontColor": {"solid": {"color": INK}}, "transparency": 4}],
     "visualHeader": [{"background": {"solid": {"color": CARD}}, "foreground": {"solid": {"color": MUTED}}, "border": {"solid": {"color": EDGE}}}]}},
   "tableEx": {"*": {"columnHeaders": [{"backColor": {"solid": {"color": CARD}}, "fontColor": {"solid": {"color": VIOLET}}, "fontFamily": MONO, "fontSize": 9, "outline": "BottomOnly", "outlineColor": {"solid": {"color": VIOLET}}}],
                     "values": [{"backColorPrimary": {"solid": {"color": CARD}}, "backColorSecondary": {"solid": {"color": "#0F1A2D"}}, "fontColorPrimary": {"solid": {"color": INK}}, "fontColorSecondary": {"solid": {"color": INK}}, "fontFamily": MONO, "fontSize": 10}],
                     "grid": [{"gridHorizontalColor": {"solid": {"color": GRIDC}}, "gridVerticalColor": {"solid": {"color": GRIDC}}, "outlineColor": {"solid": {"color": EDGE}}}]}},
   "pivotTable": {"*": {"columnHeaders": [{"backColor": {"solid": {"color": CARD}}, "fontColor": {"solid": {"color": MUTED}}, "fontFamily": MONO}],
                        "rowHeaders": [{"backColor": {"solid": {"color": CARD}}, "fontColor": {"solid": {"color": MUTED}}, "fontFamily": MONO}],
                        "values": [{"backColorPrimary": {"solid": {"color": CARD}}, "backColorSecondary": {"solid": {"color": CARD}}, "fontColorPrimary": {"solid": {"color": INK}}}]}},
   "page": {"*": {"background": [{"color": {"solid": {"color": BG}}, "transparency": 0}], "outspace": [{"color": {"solid": {"color": BG}}, "transparency": 0}]}}}}
json.dump(theme, open(RES + "/TanAnalyticsLoan.json", "w"), indent=1)
def nm(*a): return hashlib.md5("|".join(map(str, a)).encode()).hexdigest()[:20]
def L(v): return {"expr": {"Literal": {"Value": v}}}
def S(v): return L(f"'{v}'")
def B(v): return L("true" if v else "false")
def N(v): return L(f"{v}D")
def col(c): return {"solid": {"color": S(c)}}
def mcol(m): return {"solid": {"color": {"expr": {"Measure": {"Expression": {"SourceRef": {"Entity": MEAS[m]}}, "Property": m}}}}}
MEAS = {}
for t, ms in {"Loan Month": ["As At Label", "Gross Book", "Live Loans", "Live Loans Label", "Book YoY", "Book YoY Label", "Gross Book Label", "ECL Label", "Stage 1 Book Label", "Stage 2 Book Label",
                             "Stage 3 Book Label", "Write-offs Label", "Arrears 30 Balance", "Arrears 90 Balance", "Arrears 30 Pct", "Arrears 90 Pct", "Arrears 90 Label", "Arrears Pct Of Book",
                             "Arrears 30 Peak Label", "Arrears 30 Fall Label", "Risk Appetite", "Gauge Max", "Appetite Headroom Label", "Headroom Colour", "ECL Provision", "ECL Coverage",
                             "ECL Coverage Label", "Stage Share Label", "Stage 1 Book", "Stage 2 Book", "Stage 3 Book", "Stage 1 Label", "Stage 2 Label", "Stage 3 Label", "ECL Share",
                             "Defaults YTD", "Recoveries YTD", "Net Write-offs YTD", "Avg Book YTD", "Write-off Label", "Monthly Book"],
              "Risk Params": ["Loss Given Default", "LGD Label", "PD 12m", "PD Lifetime", "Coverage Colour"],
              "Originations": ["New Lending YTD", "New Loans YTD", "New Lending YoY", "New Lending YoY Label", "New Lending Value Label", "New Lending Label", "Avg APR YTD", "Monthly Lending"],
              "Applications": ["Applications YTD", "Approval Rate YTD", "Applications Label", "Monthly Approval Rate"],
              "Roll": ["Roll Balance", "Roll Rate", "Roll Fill", "Roll Font"], "Loan": ["Cum Default Pct", "Default Rate"]}.items():
    for m in ms: MEAS[m] = t
DN = {"month_start": "Month", "risk_grade": "Grade", "arrears_bucket": "Arrears", "from_bucket": "From", "to_bucket": "To", "months_on_book": "Months on book", "vintage_year": "Vintage",
      "score_band": "Credit score at application", "ifrs9_stage": "Stage", "stage_label": "IFRS 9 stage", "Arrears 30 Pct": "30+ days", "Arrears 90 Pct": "90+ days", "Monthly Lending": "New lending (£)",
      "Monthly Approval Rate": "Approval rate", "Gross Book": "Balance", "ECL Provision": "ECL", "ECL Coverage": "Coverage", "Live Loans": "Loans", "PD 12m": "12m PD", "PD Lifetime": "Lifetime PD",
      "Loss Given Default": "LGD", "ECL Share": "Share of ECL", "Cum Default Pct": "Cumulative default", "Default Rate": "Default rate", "Roll Rate": "Roll rate"}
def F(x):
    if x in MEAS:
        t = MEAS[x]; p = {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": t}}, "Property": x}}, "queryRef": f"{t}.{x}", "nativeQueryRef": x}
    else:
        t, c = x.split(".", 1); p = {"field": {"Column": {"Expression": {"SourceRef": {"Entity": t}}, "Property": c}}, "queryRef": f"{t}.{c}", "nativeQueryRef": c}; x = c
    if x in DN: p["displayName"] = DN[x]
    return p
NOHDR = {"visualHeader": [{"properties": {"show": B(False)}}]}
def cont(title=None, accent=CYAN, bg=True, pad=None, glow=True, border=True):
    o = {"title": [{"properties": {"show": B(bool(title)), **({"text": S(title), "fontColor": col(INK), "fontSize": N(12.5), "fontFamily": S(SEMI)} if title else {})}}],
         "background": [{"properties": {"show": B(bg), "color": col(CARD), "transparency": N(0 if bg else 100)}}],
         "border": [{"properties": {"show": B(border), "color": col(mixc(accent, 0.55)), "radius": N(10), "width": N(1)}}],
         "dropShadow": [{"properties": {"show": B(glow and bg), "color": col(accent), "position": S("Outer"), "preset": S("Custom"), "shadowSpread": N(1), "shadowBlur": N(14), "shadowDistance": N(0), "transparency": N(78)}}]}
    if pad is not None: o["padding"] = [{"properties": {k: N(pad) for k in ("top", "bottom", "left", "right")}}]
    return o
BARE = lambda: {**cont(None, bg=False, pad=0, glow=False, border=False), **NOHDR}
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
def mcard(page, key, measure, x, y, w_, h_, z, size=10, colr=MUTED, bold=False, vco=None, font=None, colm=None):
    V(page, key, "card", x, y, w_, h_, z, roles={"Values": [measure]},
      objects={"labels": [{"properties": {"color": mcol(colm) if colm else col(colr), "fontSize": N(size), "fontFamily": S(font or (SEMI if bold else SANS)), "labelDisplayUnits": L("1D")}}],
               "categoryLabels": [{"properties": {"show": B(False)}}]}, vco=vco or BARE())
def chip(page, key, measure, x, y, w_, z, fill):
    mcard(page, key, measure, x, y, w_, 18, z, size=7, colr=BG, bold=True, font=MONO,
          vco={**cont(None, accent=fill, pad=0, glow=False, border=False), "background": [{"properties": {"show": B(True), "color": col(fill), "transparency": N(0)}}],
               "border": [{"properties": {"show": B(True), "color": col(fill), "radius": N(6)}}], **NOHDR})
def series_colours(colmap, entity, prop, num=False):
    lit = lambda k: f"{k}L" if num else f"'{k}'"
    return [{"properties": {"fill": col(c)}, "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0, "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}, "Right": {"Literal": {"Value": lit(k)}}}}}]}} for k, c in colmap.items()]
def meas_colour(m, c): return {"properties": {"fill": col(c)}, "selector": {"metadata": f"{MEAS[m]}.{m}"}}
def in_filter(ent, prop, vals, key):
    lit = lambda v: f"{v}L" if isinstance(v, int) else f"'{v}'"
    return {"name": nm("in", key), "field": {"Column": {"Expression": {"SourceRef": {"Entity": ent}}, "Property": prop}}, "type": "Categorical",
      "filter": {"Version": 2, "From": [{"Name": "c", "Entity": ent, "Type": 0}], "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": prop}}], "Values": [[{"Literal": {"Value": lit(v)}}] for v in vals]}}}]}, "howCreated": "User"}
# ---------------- page furniture
def header(page, title, sub, pages, me):
    image(page, "bg", "BgLoan.png", 0, 0, PW, PH, 0, scale="Fill")
    image(page, "hdrbg", "HeaderLoan.png", 0, 0, PW, 76, 1, scale="Fill"); image(page, "rule", "RuleLoan.png", 0, 76, PW, 3, 2, scale="Fill")
    image(page, "logo", "TanAnalyticsLogoDark.png", 10, 10, 190, 52, 3)
    text(page, "title", [[(title, TXT(17, INK, True, SEMI))]], 214, 6, 560, 34, 4)
    text(page, "sub", [[(sub, TXT(10, CYAN, False, MONO))]], 216, 40, 560, 22, 5)
    for i, (pg, lab) in enumerate(pages):
        on = pg == me; x = 690 + i * 168
        text(page, f"navt{i}", [[(lab, TXT(9, BG if on else MUTED, True, MONO))]], x, 22, 156, 30, 6 + i,
             vco={**cont(None, accent=CYAN, pad=6, glow=on, border=True), "background": [{"properties": {"show": B(True), "color": col(CYAN if on else "#101A2E"), "transparency": N(0)}}],
                  "border": [{"properties": {"show": B(True), "color": col(CYAN if on else EDGE), "radius": N(8)}}]})
        V(page, f"nav{i}", "actionButton", x, 22, 156, 30, 30 + i,
          objects={"fill": [{"properties": {"show": B(False)}}], "outline": [{"properties": {"show": B(False)}}],
                   "icon": [{"properties": {"show": B(False)}}], "text": [{"properties": {"show": B(False)}}]},
          vco={**BARE(), "visualLink": [{"properties": {"show": B(True), "type": S("PageNavigation"), "navigationSection": S(pg)}}]})
    text(page, "live", [[("● LIVE", TXT(9, LIME, True, MONO))]], 1040, 14, 60, 22, 9)
    mcard(page, "asat", "As At Label", 1090, 10, 180, 28, 10, size=9, colr=LIME, bold=True, font=MONO)
    text(page, "refr", [[("refreshed by master_pipeline", TXT(8, DIM, False, MONO))]], 1086, 40, 186, 20, 11)
def slicers(page):
    tile = lambda accent: {"data": [{"properties": {"mode": S("Basic")}}], "general": [{"properties": {"orientation": N(1), "responsive": B(False)}}],
                           "selection": [{"properties": {"singleSelect": B(False), "selectAllCheckboxEnabled": B(False)}}],
                           "header": [{"properties": {"show": B(False)}}],
                           "items": [{"properties": {"fontColor": col(INK), "textSize": N(9), "fontFamily": S(MONO), "background": col("#101A2E"), "outline": S("Frame"), "outlineColor": col(accent), "padding": N(2)}}]}
    text(page, "lg", [[("GRADE", TXT(8, DIM, False, MONO))]], 12, 88, 52, 22, 12)
    V(page, "sgrade", "slicer", 58, 84, 250, 30, 13, roles={"Values": ["Grade.risk_grade"]}, objects=tile(VIOLET), vco=BARE(), filters=[in_filter("Grade", "risk_grade", list("ABCDE"), "gnb")],
      extra={"syncGroup": {"groupName": "grade", "fieldChanges": True, "filterChanges": True}})
    text(page, "lc", [[("CHANNEL", TXT(8, DIM, False, MONO))]], 318, 88, 64, 22, 14)
    V(page, "schan", "slicer", 378, 84, 420, 30, 15, roles={"Values": ["Channel.channel"]}, objects=tile(MAG), vco=BARE(), filters=[in_filter("Channel", "channel", ["Direct", "Broker", "Price comparison"], "cnb")],
      extra={"syncGroup": {"groupName": "channel", "fieldChanges": True, "filterChanges": True}})
    text(page, "lp", [[("PERIOD", TXT(8, DIM, False, MONO))]], 814, 88, 58, 22, 16)
    V(page, "speriod", "slicer", 868, 80, 400, 40, 17, roles={"Values": ["Month.month_start"]},
      objects={"data": [{"properties": {"mode": S("Between")}}], "header": [{"properties": {"show": B(False)}}],
               "date": [{"properties": {"textSize": N(9), "fontColor": col(INK), "fontFamily": S(MONO), "background": col("#101A2E")}}],
               "slider": [{"properties": {"show": B(True), "color": col(CYAN)}}]}, vco=BARE(),
      extra={"syncGroup": {"groupName": "period", "fieldChanges": True, "filterChanges": True}})
KW = (PW - 24 - 5 * 10) / 6
def kpi(page, i, label, value, sub, accent, chipm=None, chipc=None, spark=None, subcol=MUTED):
    x, y, h_ = 12 + i * (KW + 10), 126, 104; z = 20 + i * 6
    text(page, f"kb{i}", [[(label.upper(), TXT(8.5, MUTED, False, MONO))]], x, y, KW, h_, z, vco={**cont(None, accent=accent, pad=10), **NOHDR})
    image(page, f"kst{i}", f"Strip{accent[1:]}.png", x + 8, y + 1, KW - 16, 3, z + 1, scale="Fill")
    mcard(page, f"kv{i}", value, x + 2, y + 28, KW * 0.6, 44, z + 2, size=21, colr=INK, bold=True)
    if sub in MEAS: mcard(page, f"ks{i}", sub, x + 2, y + h_ - 30, KW - 4, 24, z + 3, size=8.5, colr=subcol)
    else: text(page, f"ks{i}", [[(sub, TXT(8.5, subcol))]], x + 8, y + h_ - 28, KW - 12, 22, z + 3)
    if chipm: chip(page, f"kc{i}", chipm, x + KW - 78, y + 8, 70, z + 4, chipc or accent)
    if spark:
        V(page, f"sp{i}", "areaChart", x + KW * 0.56, y + 30, KW * 0.42, 42, z + 5, roles={"Category": ["Month.month_start"], "Y": [spark]},
          objects={"categoryAxis": [{"properties": {"show": B(False)}}], "valueAxis": [{"properties": {"show": B(False), "start": N(0)}}], "legend": [{"properties": {"show": B(False)}}],
                   "dataPoint": [meas_colour(spark, accent)], "lineStyles": [{"properties": {"strokeWidth": N(2), "showMarker": B(False)}}], "labels": [{"properties": {"show": B(False)}}]},
          vco={**BARE(), "visualTooltip": [{"properties": {"show": B(False)}}]})
LEG = lambda pos="Top": [{"properties": {"show": B(True), "position": S(pos), "showTitle": B(False), "fontSize": N(9), "labelColor": col(MUTED)}}]
AXO = lambda **k: [{"properties": {"showAxisTitle": B(False), "labelColor": col(MUTED), "fontSize": N(9), "gridlineShow": B(k.get("grid", True)), "gridlineColor": col(GRIDC), **{kk: v for kk, v in k.items() if kk != "grid"}}}]
FOOT = "Data: synthetic, seeded loan servicing extracts for 'Harbourline Lending', a fictional UK unsecured personal-loan lender (Jan 2021 – Dec 2025) · Direct Lake on the loan_book lakehouse (gold)"
P1, P2 = "p1Portfolio", "p2Ifrs9"; PAGES = [(P1, "01  PORTFOLIO"), (P2, "02  IFRS 9 · ECL")]
BUCKC = {"Current": CYAN, "1-30": VIOLET, "31-60": AMBER, "61-90": ORANGE, "91-120": RED}
# ================= PAGE 1
os.makedirs(f"{D}/pages/{P1}", exist_ok=True)
header(P1, "Loan Credit Risk  ·  Command Centre", "// book · arrears · roll rates · originations", PAGES, P1); slicers(P1)
kpi(P1, 0, "Gross loan book", "Gross Book Label", "Live Loans Label", CYAN, "Book YoY Label", CYAN, "Monthly Book")
kpi(P1, 1, "30+ days arrears", "Arrears 30 Pct", "Arrears 30 Peak Label", AMBER, "Arrears 30 Fall Label", LIME, "Arrears 30 Pct")
kpi(P1, 2, "90+ days arrears", "Arrears 90 Pct", "Arrears 90 Label", RED, None, None, "Arrears 90 Pct")
kpi(P1, 3, "New lending YTD", "New Lending Value Label", "New Lending Label", VIOLET, "New Lending YoY Label", VIOLET, "Monthly Lending")
kpi(P1, 4, "Approval rate YTD", "Approval Rate YTD", "Applications Label", MAG, None, None, "Monthly Approval Rate")
kpi(P1, 5, "Avg APR YTD", "Avg APR YTD", "principal-weighted, new loans", LIME)
V(P1, "arrears", "areaChart", 12, 244, 712, 266, 60, roles={"Category": ["Month.month_start"], "Y": ["Arrears 30 Pct", "Arrears 90 Pct"]},
  objects={"legend": LEG(), "dataPoint": [meas_colour("Arrears 30 Pct", AMBER), meas_colour("Arrears 90 Pct", RED)],
           "lineStyles": [{"properties": {"strokeWidth": N(3), "showMarker": B(False)}}], "categoryAxis": AXO(grid=False), "valueAxis": AXO(start=N(0), end=N(0.047)),
           "y1AxisReferenceLine": [{"properties": {"show": B(True), "value": N(0.035), "lineColor": col(MAG), "transparency": N(0), "width": N(2), "style": S("dashed"),
                                    "dataLabelShow": B(True), "dataLabelText": S("Name"), "displayName": S("risk appetite 3.5%"), "dataLabelColor": col(MAG), "dataLabelHorizontalPosition": S("left"), "dataLabelVerticalPosition": S("above")},
                                    "selector": {"id": "1"}}],
           "zoom": [{"properties": {"show": B(False)}}]},
  vco=cont("Arrears radar — % of book balance (hover for the month)", CYAN))
V(P1, "roll", "pivotTable", 736, 244, 532, 266, 61, roles={"Rows": ["Roll From.from_bucket"], "Columns": ["Roll To.to_bucket"], "Values": ["Roll Rate"]},
  objects={"values": [{"properties": {"backColor": mcol("Roll Fill"), "fontColor": mcol("Roll Font"), "fontSize": N(10), "fontFamily": S(MONO)},
                       "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "Roll.Roll Rate"}},
                      {"properties": {"fontSize": N(10)}}],
           "columnHeaders": [{"properties": {"fontSize": N(9), "fontColor": col(MUTED), "backColor": col(CARD), "fontFamily": S(MONO), "alignment": S("Center")}}],
           "rowHeaders": [{"properties": {"fontSize": N(9), "fontColor": col(MUTED), "backColor": col(CARD), "fontFamily": S(MONO)}}],
           "subTotals": [{"properties": {"rowSubtotals": B(False), "columnSubtotals": B(False)}}],
           "grid": [{"properties": {"gridVertical": B(True), "gridVerticalColor": col(CARD), "gridVerticalWeight": N(3), "gridHorizontal": B(True), "gridHorizontalColor": col(CARD), "gridHorizontalWeight": N(3), "rowPadding": N(6), "outlineColor": col(CARD)}}],
           "columnWidth": [{"properties": {"value": N(56)}}]},
  vco=cont("Roll-rate matrix — next-month flow, last 12 months", VIOLET))
text(P1, "rollkey", [[("■ cure  ", TXT(8.5, CYAN, True, MONO)), ("■ stay  ", TXT(8.5, VIOLET, True, MONO)), ("■ roll", TXT(8.5, RED, True, MONO))]], 1060, 484, 200, 22, 70)
V(P1, "gauge", "gauge", 12, 522, 250, 248, 62, roles={"Y": ["Arrears 30 Pct"], "MaxValue": ["Gauge Max"], "TargetValue": ["Risk Appetite"]},
  objects={"dataPoint": [{"properties": {"fill": col(AMBER), "target": col(MAG)}}], "axis": [{"properties": {"min": N(0), "max": N(0.06)}}],
           "labels": [{"properties": {"show": B(True), "color": col(DIM), "fontSize": N(8)}}], "calloutValue": [{"properties": {"show": B(True), "color": col(INK), "fontSize": N(22)}}],
           "target": [{"properties": {"show": B(True), "color": col(MAG)}}]},
  vco=cont("Arrears vs appetite", AMBER))
mcard(P1, "headroom", "Appetite Headroom Label", 20, 738, 234, 26, 63, size=8.5, bold=True, font=MONO, colm="Headroom Colour")
V(P1, "grade", "barChart", 274, 522, 410, 248, 64, roles={"Category": ["Grade.risk_grade"], "Series": ["Bucket.arrears_bucket"], "Y": ["Gross Book"]},
  sort=[("Grade.risk_grade", "Ascending")],
  objects={"dataPoint": series_colours(BUCKC, "Bucket", "arrears_bucket"), "legend": LEG("Bottom"), "categoryAxis": AXO(grid=False, fontSize=N(11)),
           "valueAxis": AXO(show=B(False)), "totals": [{"properties": {"show": B(True), "fontColor": col(INK), "fontSize": N(9), "labelDisplayUnits": N(1000000), "labelPrecision": L("0L")}}],
           "labels": [{"properties": {"show": B(False)}}]},
  filters=[in_filter("Bucket", "arrears_bucket", ["Current", "1-30", "31-60", "61-90", "91-120"], "livebuckets")],
  vco=cont("Book and arrears by risk grade (£)", CYAN))
V(P1, "orig", "lineClusteredColumnComboChart", 696, 522, 572, 248, 65, roles={"Category": ["Month.month_start"], "Y": ["Monthly Lending"], "Y2": ["Monthly Approval Rate"]},
  objects={"legend": LEG(), "dataPoint": [meas_colour("Monthly Lending", VIOLET), meas_colour("Monthly Approval Rate", MAG)],
           "lineStyles": [{"properties": {"strokeWidth": N(2.5), "showMarker": B(False)}}], "categoryAxis": AXO(grid=False),
           "valueAxis": AXO(labelDisplayUnits=N(1000000), secShow=B(True), secStart=N(0.3), secEnd=N(0.8), secShowAxisTitle=B(False), secLabelColor=col(MAG)),
           "labels": [{"properties": {"show": B(False)}}]},
  vco=cont("Originations engine — monthly lending vs approval rate", VIOLET))
text(P1, "foot", [[(FOOT, TXT(7.5, DIM))]], 12, 776, 1256, 20, 99)
# ================= PAGE 2
os.makedirs(f"{D}/pages/{P2}", exist_ok=True)
header(P2, "Loan Credit Risk  ·  IFRS 9 Engine", "// staging · expected credit loss · vintages · PD × LGD", PAGES, P2); slicers(P2)
kpi(P2, 0, "ECL provision", "ECL Label", "ECL Coverage Label", CYAN)
kpi(P2, 1, "Stage 1 · performing", "Stage 1 Book Label", "Stage 1 Label", BLUE)
kpi(P2, 2, "Stage 2 · SICR", "Stage 2 Book Label", "Stage 2 Label", AMBER)
kpi(P2, 3, "Stage 3 · impaired", "Stage 3 Book Label", "Stage 3 Label", RED)
kpi(P2, 4, "Net write-offs YTD", "Write-offs Label", "Write-off Label", MAG)
kpi(P2, 5, "Loss given default", "Loss Given Default", "LGD Label", VIOLET)
VC = {2021: BLUE, 2022: RED, 2023: AMBER, 2024: CYAN, 2025: LIME}
V(P2, "vint", "lineChart", 12, 244, 712, 266, 60, roles={"Category": ["MOB.months_on_book"], "Series": ["Loan.vintage_year"], "Y": ["Cum Default Pct"]},
  objects={"dataPoint": series_colours(VC, "Loan", "vintage_year", num=True), "legend": LEG(), "lineStyles": [{"properties": {"strokeWidth": N(3), "showMarker": B(False)}}],
           "categoryAxis": [{"properties": {"axisType": S("Scalar"), "showAxisTitle": B(True), "labelColor": col(MUTED), "titleColor": col(DIM), "fontSize": N(9), "gridlineShow": B(False), "start": N(0), "end": N(62)}}],
           "valueAxis": AXO(start=N(0))},
  vco=cont("Vintage curves — cumulative default % of amount lent, by year of origination", CYAN))
V(P2, "donut", "donutChart", 736, 244, 250, 266, 61, roles={"Category": ["Stage.ifrs9_stage"], "Y": ["ECL Provision"]},
  objects={"dataPoint": series_colours({"Stage 1": CYAN, "Stage 2": AMBER, "Stage 3": RED}, "Stage", "ifrs9_stage"), "legend": LEG("Bottom"),
           "labels": [{"properties": {"show": B(True), "labelStyle": S("Percent of total"), "color": col(INK), "fontSize": N(9), "labelPrecision": L("0L"), "percentageLabelPrecision": L("0L")}}],
           "slices": [{"properties": {"innerRadiusRatio": N(68)}}]},
  vco=cont("ECL by stage", AMBER))
V(P2, "stagetab", "tableEx", 996, 244, 272, 266, 62, roles={"Values": ["Stage.ifrs9_stage", "Gross Book", "ECL Provision", "ECL Coverage"]},
  sort=[("Stage.ifrs9_stage", "Ascending")],
  objects={"values": [{"properties": {"fontSize": N(10)}}], "grid": [{"properties": {"rowPadding": N(14), "gridHorizontal": B(True)}}], "total": [{"properties": {"totals": B(False)}}],
           "columnHeaders": [{"properties": {"fontSize": N(8.5), "wordWrap": B(True)}}],
           "columnFormatting": [{"properties": {"dataBars": {"positiveColor": col(AMBER), "negativeColor": col(RED), "axisColor": col(EDGE), "reverseDirection": B(False), "hideText": B(False)}}, "selector": {"metadata": "Loan Month.ECL Share"}},
                                {"properties": {"labelDisplayUnits": N(1000000), "labelPrecision": L("1L")}, "selector": {"metadata": "Loan Month.Gross Book"}},
                                {"properties": {"labelDisplayUnits": N(1000000), "labelPrecision": L("1L")}, "selector": {"metadata": "Loan Month.ECL Provision"}}]},
  vco=cont("Balance vs ECL (£m)", AMBER))
V(P2, "gradetab", "tableEx", 12, 522, 712, 248, 63, roles={"Values": ["Grade.risk_grade", "Live Loans", "Gross Book", "PD 12m", "PD Lifetime", "Loss Given Default", "ECL Provision", "ECL Coverage"]},
  sort=[("Grade.risk_grade", "Ascending")],
  objects={"values": [{"properties": {"fontSize": N(10.5)}}, {"properties": {"fontColor": mcol("Coverage Colour")}, "selector": {"data": [{"dataViewWildcard": {"matchingOption": 1}}], "metadata": "Loan Month.ECL Coverage"}}],
           "grid": [{"properties": {"rowPadding": N(4), "gridHorizontal": B(True)}}], "total": [{"properties": {"totals": B(True)}}],
           "columnHeaders": [{"properties": {"fontSize": N(9.5)}}], "columnWidth": [{"properties": {"value": N(122)}}],
           "columnFormatting": [{"properties": {"dataBars": {"positiveColor": col(mixc(VIOLET, 0.6)), "negativeColor": col(RED), "axisColor": col(EDGE), "reverseDirection": B(False), "hideText": B(False)}}, "selector": {"metadata": "Risk Params.PD 12m"}},
                                {"properties": {"labelDisplayUnits": N(1000000), "labelPrecision": L("1L")}, "selector": {"metadata": "Loan Month.Gross Book"}},
                                {"properties": {"labelDisplayUnits": N(1000), "labelPrecision": L("0L")}, "selector": {"metadata": "Loan Month.ECL Provision"}}]},
  vco=cont("Expected credit loss by grade — ECL = EAD × PD × LGD", VIOLET))
BANDC = {"610–660": RED, "661–720": ORANGE, "721–780": AMBER, "781–850": LIME, "851+": CYAN}
V(P2, "score", "columnChart", 736, 522, 532, 248, 64, roles={"Category": ["Loan.score_band"], "Y": ["Default Rate"]}, sort=[("Loan.score_band", "Ascending")],
  objects={"dataPoint": series_colours(BANDC, "Loan", "score_band"), "legend": [{"properties": {"show": B(False)}}],
           "labels": [{"properties": {"show": B(True), "color": col(INK), "fontSize": N(10), "labelPrecision": L("1L")}}], "categoryAxis": AXO(grid=False, showAxisTitle=B(True), titleColor=col(DIM)),
           "valueAxis": AXO(show=B(False))},
  filters=[in_filter("Loan", "vintage_year", [2021, 2022, 2023], "v2123")],
  vco=cont("Credit score vs default rate — loans written 2021–23", LIME))
text(P2, "foot", [[(FOOT + " · PD: Dec 2023 cohort · LGD: defaults to Dec 2023", TXT(7.5, DIM))]], 12, 776, 1256, 20, 99)
for p, dn in [(P1, "Portfolio & Arrears"), (P2, "IFRS 9 & ECL")]:
    json.dump({"$schema": f"{SCH}/page/2.0.0/schema.json", "name": p, "displayName": dn, "displayOption": "FitToPage", "height": PH, "width": PW}, open(f"{D}/pages/{p}/page.json", "w"), indent=1)
json.dump({"$schema": f"{SCH}/pagesMetadata/1.0.0/schema.json", "pageOrder": [P1, P2], "activePageName": P1}, open(f"{D}/pages/pages.json", "w"), indent=1)
json.dump({"$schema": f"{SCH}/versionMetadata/1.0.0/schema.json", "version": "2.0.0"}, open(f"{D}/version.json", "w"), indent=1)
json.dump({"$schema": f"{SCH}/report/1.0.0/schema.json", "themeCollection": {"customTheme": {"name": "TanAnalyticsLoan.json", "reportVersionAtImport": "5.55", "type": "RegisteredResources"}},
  "layoutOptimization": "None", "resourcePackages": [{"name": "RegisteredResources", "type": "RegisteredResources", "items": [{"name": "TanAnalyticsLoan.json", "path": "TanAnalyticsLoan.json", "type": "CustomTheme"}] +
  [{"name": i, "path": i, "type": "Image"} for i in IMAGES]}]}, open(f"{D}/report.json", "w"), indent=1)
json.dump({"$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json", "version": "4.0",
  "datasetReference": {"byConnection": {"connectionString": f"semanticmodelid={SMID}"}}}, open(OUT + "/definition.pbir", "w"), indent=1)
print("ok")
