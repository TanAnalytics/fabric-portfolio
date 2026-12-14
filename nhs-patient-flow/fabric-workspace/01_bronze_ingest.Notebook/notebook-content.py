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

# # 01 Bronze: generate the trust's patient-flow extracts and ingest the NHS England benchmarks
# **Kestrel Vale Hospitals NHS Trust is fictional.** Patient-level NHS data is not open (and must never be used in a portfolio), so this notebook
# generates a **seeded synthetic** set of extracts shaped like a trust's systems: the emergency department system (A&E attendances, Type 1 ED
# and a co-located Type 3 urgent treatment centre), the patient administration system (inpatient spells, wards, medically optimised dates) and a patient index.
# Behaviour is calibrated to published NHS England figures: ~29% Type 1 conversion to admission, G&A occupancy in the low-to-mid 90s,
# winter pressure, exit block that grows sharply as occupancy passes ~88%, weekend discharge dips, and a patient-flow improvement programme from spring 2025.
# 
# The real **NHS England** statistics landed by `01a_bronze_nhs_benchmarks` (Open Government Licence v3.0) are parsed here into bronze tables:
# monthly A&E performance for England, and KH03 overnight bed availability and occupancy for every trust by quarter.
# 
# Steps: (1) generate with a fixed seed, (2) write raw CSV files to `Files/raw/trust_systems/`, (3) ingest each into a `bronze_` table as strings,
# (4) parse the NHS England files into `bronze_nhse_ae_monthly` and `bronze_nhse_kh03_trust`.


# CELL ********************

# Seeded synthetic patient flow for "Kestrel Vale Hospitals NHS Trust" (fictional): one acute site with a Type 1 emergency
# department and a co-located urgent treatment centre (Type 3). Pure numpy/pandas. No real patient data.
import numpy as np, pandas as pd
SPECS = {  # specialty: (G&A beds, share of emergency admissions for adults <75, share for 75+)
    "General Medicine": (178, .30, .18), "Elderly Care": (223, .02, .46), "Respiratory": (92, .12, .12), "Cardiology": (84, .12, .09),
    "General Surgery": (114, .20, .07), "Trauma & Orthopaedics": (87, .12, .07), "Gynaecology": (28, .07, .0), "Paediatrics": (30, .0, .0)}
WARDS_PER = {"General Medicine": 6, "Elderly Care": 7, "Respiratory": 3, "Cardiology": 2, "General Surgery": 3, "Trauma & Orthopaedics": 3, "Gynaecology": 1, "Paediatrics": 1}
BIRDS = ["Heron", "Kingfisher", "Curlew", "Osprey", "Wren", "Lapwing", "Merlin", "Plover", "Avocet", "Skylark", "Redwing", "Dunlin", "Fieldfare", "Siskin", "Linnet", "Swift", "Puffin", "Teal", "Egret", "Raven", "Kestrel", "Bittern", "Goldcrest", "Nightjar", "Sandpiper", "Starling"]
def generate(seed=2311, start="2023-04-01", end="2026-11-30"):
    rng = np.random.default_rng(seed)
    START = pd.Timestamp(start); start = START - pd.Timedelta(days=120)     # 120-day warm-up so the wards are full on day one
    days = pd.date_range(start, end, freq="D"); nd = len(days); di = np.arange(nd)
    doy = days.dayofyear.values; dow = days.dayofweek.values
    winter = np.exp(-(((doy - 15 + 182) % 365 - 182) / 38.0) ** 2)                  # peaks mid-January
    improve = 1 / (1 + np.exp(-(di - (pd.Timestamp("2025-06-01") - days[0]).days) / 45))   # flow programme from spring 2025
    # ---------- wards and bed base (+ winter escalation beds)
    wards = []; wid = 0
    for sp, (beds, *_r) in SPECS.items():
        k = WARDS_PER[sp]; split = np.full(k, beds // k); split[: beds - split.sum()] += 1
        for b in split:
            wards.append(dict(ward_id=f"W{wid + 1:02d}", ward_name=f"{BIRDS[wid]} Ward", specialty=sp, core_beds=int(b), escalation_beds=int(4 if sp in ("General Medicine", "Elderly Care", "Respiratory") else 0))); wid += 1
    wards = pd.DataFrame(wards)
    # ---------- patients (a pool, with frequent re-attenders)
    NP = 210000
    age = np.clip(np.concatenate([rng.integers(0, 16, int(NP * .2)), rng.normal(44, 17, int(NP * .55)).astype(int), rng.normal(81, 7, NP - int(NP * .2) - int(NP * .55)).astype(int)]), 0, 104)
    rng.shuffle(age)
    patients = pd.DataFrame(dict(patient_id=[f"P{1000000 + i}" for i in range(NP)], age_at_start=age, sex=rng.choice(["Female", "Male"], NP, p=[.52, .48]),
                                 imd_decile=rng.choice(np.arange(1, 11), NP, p=np.array([14, 13, 12, 11, 10, 9, 9, 8, 7, 7]) / 100.0)))
    pw = 1 / (np.arange(NP) + 50) ** 0.35; pw /= pw.sum()
    # ---------- A&E arrivals
    growth = 1.022 ** (di / 365)
    dowf = np.array([1.12, 1.03, 1.0, .99, 1.0, .93, .93])[dow]
    lam1 = 262 * growth * dowf * (1 + .07 * winter); lam3 = 150 * growth * np.array([1.08, 1, 1, 1, 1.02, 1.05, 1.07])[dow] * (1 - .05 * winter)
    n1 = rng.poisson(lam1); n3 = rng.poisson(lam3)
    hour_p = np.array([2.2, 1.8, 1.5, 1.3, 1.2, 1.2, 1.6, 2.5, 4.0, 5.6, 6.6, 6.8, 6.6, 6.2, 5.9, 5.7, 5.6, 5.6, 5.5, 5.0, 4.4, 3.8, 3.2, 2.6]); hour_p /= hour_p.sum()
    def arrivals(n, typ):
        d = np.repeat(di, n); N = len(d)
        ts = days[d] + pd.to_timedelta(rng.choice(24, N, p=hour_p), "h") + pd.to_timedelta(rng.integers(0, 3600, N), "s")
        return pd.DataFrame(dict(day=d, arrival_ts=ts, dept_type=typ))
    ae = pd.concat([arrivals(n1, 1), arrivals(n3, 3)], ignore_index=True).sort_values("arrival_ts", ignore_index=True)
    N = len(ae); t1 = ae.dept_type.values == 1
    pid = rng.choice(NP, N, p=pw); ae["patient_id"] = patients.patient_id.values[pid]
    yrs = (ae.day.values / 365.0).astype(int); a = np.clip(patients.age_at_start.values[pid] + yrs, 0, 106); ae["age"] = a
    old = a >= 75; child = a < 16
    acuity = np.where(t1, rng.choice([1, 2, 3, 4, 5], N, p=[.02, .17, .46, .30, .05]), rng.choice([3, 4, 5], N, p=[.12, .63, .25]))
    acuity = np.where(t1 & old & (acuity >= 4) & (rng.random(N) < .5), 3, acuity)
    ae["triage_category"] = acuity
    ae["arrival_mode"] = np.where(t1 & (rng.random(N) < np.select([acuity <= 2, old], [.75, .62], .22)), "Ambulance", "Walk-in")
    p_adm = np.where(t1, np.select([acuity == 1, acuity == 2, acuity == 3], [.82, .58, .30], .06) * np.where(old, 1.55, np.where(child, .45, 1)), 0)
    admit = rng.random(N) < np.clip(p_adm, 0, .95)
    ae["is_admitted"] = admit
    # ---------- inpatient spells: emergency via A&E, other emergency (GP / SDEC), elective
    def spec_for(ages):
        out = np.empty(len(ages), dtype=object); sp = list(SPECS)
        ad = np.array([SPECS[s][1] for s in sp]); el = np.array([SPECS[s][2] for s in sp])
        for mask, p in [(ages >= 75, el / el.sum()), ((ages >= 16) & (ages < 75), ad / ad.sum())]:
            out[mask] = rng.choice(sp, mask.sum(), p=p)
        out[ages < 16] = "Paediatrics"; return out
    adm = ae[admit].copy(); adm["method"] = "Emergency via A&E"
    oth_n = rng.poisson(lam1 * .075 * np.where(dow < 5, 1.15, .6)); od = np.repeat(di, oth_n)
    oth = pd.DataFrame(dict(day=od, patient_id=patients.patient_id.values[rng.choice(NP, len(od), p=pw)], method="Other emergency (GP / SDEC)"))
    oth["age"] = np.clip(patients.set_index("patient_id").age_at_start.reindex(oth.patient_id).values + (od / 365).astype(int), 0, 106)
    oth["arrival_ts"] = days[od] + pd.to_timedelta(rng.normal(14, 2.5, len(od)).clip(8, 21) * 3600, "s")
    el_n = rng.poisson(np.where(dow < 5, 21, 1.5) * (1 - .35 * winter)); ed_ = np.repeat(di, el_n)
    ele = pd.DataFrame(dict(day=ed_, patient_id=patients.patient_id.values[rng.choice(NP, len(ed_))], method="Elective"))
    ele["age"] = np.clip(rng.normal(62, 15, len(ed_)), 18, 95).astype(int)
    ele["arrival_ts"] = days[ed_] + pd.to_timedelta(rng.normal(8, .7, len(ed_)).clip(6.5, 11) * 3600, "s")
    sp = pd.concat([adm[["day", "patient_id", "age", "method", "arrival_ts"]], oth, ele], ignore_index=True)
    S = len(sp); ages = sp.age.values
    sp["specialty"] = spec_for(ages)
    elmask = sp.method.values == "Elective"
    sp.loc[elmask, "specialty"] = rng.choice(["General Surgery", "Trauma & Orthopaedics", "Gynaecology", "Cardiology"], elmask.sum(), p=[.42, .38, .12, .08])
    # length of stay (days): emergency lognormal by age, shortened by the flow programme; elective short
    imp = improve[sp.day.values]
    mu = np.select([elmask, ages >= 75, ages < 16], [np.log(2.2), np.log(6.8), np.log(1.4)], np.log(3.4)) - .08 * imp
    los_clin = np.exp(rng.normal(mu, np.where(elmask, .55, .85)))
    # delayed discharge (no criteria to reside): mostly older patients, worse in winter, eased by the programme
    p_delay = np.where(elmask, .02, np.where(ages >= 75, .36, .08)) * (1 + .35 * winter[sp.day.values]) * (1 - .2 * imp)
    delay = np.where(rng.random(S) < p_delay, rng.gamma(1.4, 4.2 * (1 - .25 * imp)), 0)
    sp["los_clinical_days"] = los_clin; sp["delay_days"] = delay
    # ---------- pass 1: occupancy to drive exit block (time from decision to admit to leaving A&E)
    adm_t = sp.arrival_ts.values.astype("datetime64[s]").astype(np.int64) / 86400.0 - days[0].value / 8.64e13
    dis_t = adm_t + los_clin + delay
    beds_core = wards.core_beds.sum(); esc = wards.escalation_beds.sum() * (winter > .3)
    occ_count = np.zeros(nd)
    for lo, hi in zip(adm_t, dis_t):  # midnight census
        a0, a1 = int(np.ceil(lo)), int(min(np.floor(hi), nd - 1))
        if a1 >= a0: occ_count[a0:a1 + 1] += 1
    occ = occ_count / (beds_core + esc)
    # ---------- A&E times
    o = occ[ae.day.values]; press = np.clip(o - .845, 0, None)
    vol = n1[ae.day.values] / lam1.mean()
    imp_a = improve[ae.day.values]
    to_dec = np.exp(rng.normal(np.log(np.where(t1, 3.3, 1.15)) + .35 * (vol - 1) - .06 * imp_a, np.where(t1, .5, .45)))   # hours to decision / treatment end
    to_dec = to_dec * np.where(t1, np.array([0, .75, .85, 1.08, .82, .62])[acuity], 1)   # minors (Cat 4-5) are seen and treated faster
    wait_adm = rng.exponential(.8 + 260 * press ** 1.5 * (1 - .3 * imp_a))      # decision to admit -> left department
    dur_h = np.where(admit, to_dec + wait_adm, to_dec * np.where(t1, 1, .9))
    left = (~admit) & (rng.random(N) < np.where(t1, .03, .02))
    dur_h = np.where(left, dur_h * .7, dur_h)
    ae["decision_to_admit_ts"] = (ae.arrival_ts + pd.to_timedelta(to_dec * 3600, "s")).where(admit)
    ae["departure_ts"] = ae.arrival_ts + pd.to_timedelta(np.round(dur_h * 3600), "s")
    ae["disposition"] = np.select([admit, left, t1 & (rng.random(N) < .07)], ["Admitted", "Left before treatment", "Referred to other service"], "Discharged home / GP follow-up")
    ae["attendance_id"] = [f"AE{2000000 + i}" for i in range(N)]
    # ---------- finalise spells
    sp["attendance_id"] = None; sp.loc[: admit.sum() - 1, "attendance_id"] = ae.attendance_id.values[admit]
    adm_ts = sp.arrival_ts.copy(); adm_ts.iloc[: admit.sum()] = ae.departure_ts.values[admit]
    sp["admission_ts"] = adm_ts
    fit = sp.admission_ts + pd.to_timedelta(sp.los_clinical_days * 86400, "s")
    sp["medically_optimised_ts"] = fit.where(sp.delay_days > 0)
    dd = fit + pd.to_timedelta(sp.delay_days * 86400, "s")
    # discharge clock: pushed to the afternoon, fewer at weekends; the programme lifts morning discharges
    dday = dd.dt.normalize(); dhour = np.where(rng.random(S) < .13 + .10 * improve[np.clip((dday - days[0]).dt.days.values, 0, nd - 1)], rng.uniform(9, 12, S), rng.normal(16, 2.2, S).clip(12, 23))
    wk = dday.dt.dayofweek.values >= 5; push = wk & (rng.random(S) < .3) & (sp.method.values != "Elective")
    dday = dday + pd.to_timedelta(np.where(push, 7 - dday.dt.dayofweek.values, 0), "D")
    disc = dday + pd.to_timedelta(dhour * 3600, "s")
    disc = disc.where(disc > sp.admission_ts + pd.Timedelta(hours=4), sp.admission_ts + pd.Timedelta(hours=6))
    died = rng.random(S) < np.where(ages >= 75, .055, .01) * np.where(elmask, .1, 1)
    sp["discharge_destination"] = np.select([died, (ages >= 75) & (sp.delay_days > 0) & (rng.random(S) < .55), (sp.delay_days > 0) & (rng.random(S) < .3)],
                                            ["Died", "Care home / nursing home", "Home with care package"], "Usual place of residence")
    END = pd.Timestamp(end) + pd.Timedelta(days=1)
    sp["discharge_ts"] = disc.where(disc < END)            # still in hospital at the extract date -> no discharge yet
    sp.loc[sp.discharge_ts.isna(), "discharge_destination"] = None
    sp.loc[sp.medically_optimised_ts >= END, "medically_optimised_ts"] = pd.NaT
    # ward allocation within specialty (outliers 6%: placed on another specialty's ward)
    wmap = wards.groupby("specialty").ward_id.apply(list).to_dict(); allw = wards.ward_id.values
    sp["ward_id"] = [rng.choice(allw) if rng.random() < .06 else rng.choice(wmap[s]) for s in sp.specialty.values]
    sp = sp.sort_values("admission_ts", ignore_index=True); sp["spell_id"] = [f"SP{500000 + i}" for i in range(len(sp))]
    sp = sp[["spell_id", "patient_id", "attendance_id", "method", "specialty", "ward_id", "admission_ts", "medically_optimised_ts", "discharge_ts", "discharge_destination", "age"]].rename(columns={"age": "age_on_admission", "method": "admission_method"})
    ae = ae[["attendance_id", "patient_id", "dept_type", "arrival_ts", "arrival_mode", "triage_category", "age", "decision_to_admit_ts", "departure_ts", "disposition"]].rename(columns={"age": "age_on_arrival"})
    ae = ae[(ae.arrival_ts >= START) & (ae.arrival_ts < END)]
    sp = sp[sp.discharge_ts.isna() | (sp.discharge_ts >= START)].reset_index(drop=True)
    sp.loc[sp.admission_ts < START, "attendance_id"] = None          # admitted before the extract window; A&E record not extracted
    patients = patients.rename(columns={"age_at_start": "age_at_1_apr_2023"})
    return dict(patients=patients, ae_attendances=ae, inpatient_spells=sp, wards=wards)


# CELL ********************

import os, glob, re
from pyspark.sql import functions as F
data = generate(seed=2311)
RAW = "Files/raw/trust_systems"
os.makedirs(f"/lakehouse/default/{RAW}", exist_ok=True)
for name, pdf in data.items():
    pdf = pdf.copy()
    for c in pdf.columns:
        if pd.api.types.is_datetime64_any_dtype(pdf[c]): pdf[c] = pdf[c].dt.strftime("%Y-%m-%d %H:%M:%S")
    pdf.to_csv(f"/lakehouse/default/{RAW}/{name}.csv", index=False)
    print(f"{name}: {len(pdf):,} rows")


# CELL ********************

counts = {}
for name in data:
    df = (spark.read.option("header", True).option("inferSchema", False).csv(f"{RAW}/{name}.csv")
          .withColumn("_source_file", F.lit(f"{RAW}/{name}.csv")).withColumn("_ingested_at", F.current_timestamp()))
    df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable(f"bronze_{name}")
    counts[name] = spark.table(f"bronze_{name}").count()
print(counts)


# CELL ********************

# NHS England benchmarks (real, OGL v3.0): parse the original files saved by 01a_bronze_nhs_benchmarks
import importlib.util, subprocess, sys
if importlib.util.find_spec("xlrd") is None:   # the A&E time series is a legacy .xls file
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "xlrd"])


# CELL ********************

import pandas as pd, glob, re
from pyspark.sql import functions as F
NH = "/lakehouse/default/Files/raw/nhs_england"
ts = sorted(glob.glob(f"{NH}/Monthly-AE-Time-Series-*.xls"))[-1]
def sheet(name):
    x = pd.read_excel(ts, name, header=13).iloc[:, 1:]
    x = x[x["Period"].apply(lambda v: hasattr(v, "year"))].copy(); x.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in x.columns]; return x
perf = sheet("Performance"); act = sheet("Activity")
ae = act.merge(perf, on="Period", suffixes=("", " (perf)"))
ae = ae[[c for c in ae.columns if not c.startswith("Unnamed") and c != "0.95"]]
snake = lambda c: re.sub(r"_+", "_", re.sub(r"[^0-9a-z]+", "_", c.lower().replace("<", " lt ").replace(">", " gt ").replace("&", " and "))).strip("_")
ae.columns = [snake(c) for c in ae.columns]          # Delta column names cannot contain spaces, brackets or symbols
ae = ae.astype(str); ae["source_file"] = ts.rsplit("/", 1)[-1]
print(ae.columns.tolist())
spark.createDataFrame(ae).write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable("bronze_nhse_ae_monthly")
rows = []
for f in sorted(glob.glob(f"{NH}/*Overnight*.xlsx")):
    raw = pd.read_excel(f, "NHS Trust by Sector", header=None)
    body = raw.iloc[15:, 1:].dropna(how="all")
    body.columns = ["year", "period_end", "region_code", "org_code", "org_name", "avail_total", "avail_ga", "avail_ld", "avail_maternity", "avail_mi", "_gap",
                    "occ_total", "occ_ga", "occ_ld", "occ_maternity", "occ_mi"] + [f"extra_{i}" for i in range(body.shape[1] - 16)]
    body = body[body.org_name.notna()].drop(columns=["_gap"]); body["source_file"] = f.rsplit("/", 1)[-1]
    rows.append(body.astype(str))
kh = pd.concat(rows, ignore_index=True)
spark.createDataFrame(kh).write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable("bronze_nhse_kh03_trust")
print("ae months:", len(ae), "| kh03 rows:", len(kh), "files:", kh.source_file.nunique())
assert counts["ae_attendances"] > 500000 and len(ae) > 150 and kh.source_file.nunique() >= 14

