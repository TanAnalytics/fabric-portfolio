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

# # 01a Bronze: download the real NHS England benchmark statistics
# Real, national figures used as benchmarks for the fictional trust. Published by NHS England under the
# **Open Government Licence v3.0** (https://www.england.nhs.uk/terms-and-conditions-2/).
# - **A&E Attendances and Emergency Admissions**: the monthly time series (attendances, 4-hour performance, 12-hour waits from decision to admit, emergency admissions)
# - **Bed Availability and Occupancy (KH03)**: the overnight beds time series CSVs plus the quarterly web files for 2023-24 to 2026-27
#   (general & acute beds available and occupied, by quarter)
# 
# The notebook reads each statistics page, finds the current time-series file link and saves the original file unchanged to `Files/raw/nhs_england/`.


# CELL ********************

import os, re, requests, json
from datetime import datetime, timezone
UA = {"User-Agent": "Mozilla/5.0 (TanAnalytics portfolio; Microsoft Fabric notebook)"}
RAW = "/lakehouse/default/Files/raw/nhs_england"
os.makedirs(RAW, exist_ok=True)
PAGES = {
    "ae": ("https://www.england.nhs.uk/statistics/statistical-work-areas/ae-waiting-times-and-activity/", r"Monthly-AE-Time-Series"),
    "beds": ("https://www.england.nhs.uk/statistics/statistical-work-areas/bed-availability-and-occupancy/bed-data-overnight/",
             r"KH03-(Occupied|Available)-Overnight-only\.csv|Beds-Open-Overnight-Web_File-Q[1-4]-20(23-24|24-25|25-26)|NHS-organisations-in-England-Quarter-[1-4]-2026-27-Overnight"),
}
manifest = []
for key, (page, pat) in PAGES.items():
    html = requests.get(page, headers=UA, timeout=60).text
    open(f"{RAW}/{key}_page.html", "w").write(html)
    links = sorted(set(re.findall(r'href="(https://www\.england\.nhs\.uk/statistics/wp-content/uploads/[^"]+\.(?:xlsx?|csv))"', html)))
    hits = [l for l in links if re.search(pat, l)]
    print(key, len(links), "links;", len(hits), "time-series:", hits[:5])
    for url in (hits[:1] if key == "ae" else hits):
        name = url.rsplit("/", 1)[-1]
        r = requests.get(url, headers=UA, timeout=120); r.raise_for_status()
        open(f"{RAW}/{name}", "wb").write(r.content)
        manifest.append({"dataset": key, "url": url, "file": name, "bytes": len(r.content), "downloaded_at": datetime.now(timezone.utc).isoformat()})
json.dump(manifest, open(f"{RAW}/manifest.json", "w"), indent=1)
print(json.dumps(manifest, indent=1))
assert any(m["dataset"] == "ae" for m in manifest), "no A&E time series found"

