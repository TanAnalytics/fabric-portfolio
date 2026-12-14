# NHS Patient Flow · Microsoft Fabric control room

**From the front door to the ward:** one live picture of A&E waits, bed occupancy and delayed discharges for an NHS acute trust, benchmarked against real NHS England statistics.

<img src="media/NHS-Patient-Flow-Annotated-1-Urgent-Emergency-Care.png" alt="Urgent and Emergency Care page, annotated"/>

▶️ **[Watch the 83-second walkthrough](media/NHS-Patient-Flow-Live-Walkthrough.mp4)**: a screen recording of the live report in Microsoft Fabric. &nbsp;·&nbsp; 📄 **[Read the case study (PDF)](docs/TanAnalytics-Case-Study-NHS-Patient-Flow.pdf)**

| | |
|---|---|
| **Sector** | NHS acute hospital trust: urgent and emergency care, inpatient beds |
| **Data** | 210,000 patients, 588,664 A&E attendances, 157,500 hospital stays, 26 wards, April 2023 to November 2026, plus NHS England A&E and KH03 bed statistics |
| **Built with** | Fabric lakehouse, PySpark notebooks, Data Pipeline, Direct Lake semantic model, Power BI |
| **Delivered** | Automated medallion pipeline (about 9 minutes), 17 data-quality checks, 86 documented DAX measures, 2-page report |

## The problem

When the wards are full, patients who need admitting can't leave A&E, so the whole department backs up. The NHS calls this **exit block**. In a typical trust the data that would show it is split across the ED system, the patient administration system and bed spreadsheets. Reports arrive weeks late, and nobody can say how much full wards really cost in long waits.

**Goal:** one trusted, automated view of patient flow that answers *"Where are patients waiting, why, and what would make the biggest difference?"*

## Architecture

```mermaid
flowchart LR
    N[NHS England website<br/>A&E monthly · KH03 beds] --> NB0[01_bronze_nhs_benchmarks]
    T[Trust extracts<br/>patients · A&E · spells · wards] --> NB1[01_bronze_ingest]
    NB0 --> BR[(Bronze)]
    NB1 --> BR
    BR --> NB2[02_silver_clean<br/>17 DQ checks] --> SV[(Silver)]
    SV --> NB3[03_gold_model<br/>star schema · midnight bed census] --> GD[(Gold)]
    GD --> SM[Direct Lake model<br/>86 measures] --> RP[Power BI report<br/>2 pages]
```

| Step | Notebook | What it does |
|---|---|---|
| Fetch benchmarks | [`01_bronze_nhs_benchmarks`](src/notebooks/01_bronze_nhs_benchmarks.py) | Finds and downloads the latest NHS England A&E and KH03 files, with a download log |
| Bronze | [`01_bronze_ingest`](src/notebooks/01_bronze_ingest.py) | Lands the trust extracts and the NHS files as tables, exactly as received |
| Silver | [`02_silver_clean`](src/notebooks/02_silver_clean.py) | Types, time in department, 4h and 12h flags, length of stay, delays; 17 data-quality checks, blocking ones stop the run |
| Gold | [`03_gold_model`](src/notebooks/03_gold_model.py) | Star schema and a midnight bed census (the NHS occupancy definition); reconciles the headline numbers |
| Orchestration | [`master_pipeline`](src/pipeline/master_pipeline.json) | Runs the four notebooks in order, each only if the previous one succeeded |

## Semantic model

<img src="media/NHS-Patient-Flow-Annotated-3-Semantic-Model.png" alt="Semantic model, annotated"/>

Four fact tables, each at its natural grain: **Attendances** (A&E visit), **Bed Census** (patient in a bed at midnight), **Daily Flow** (day) and **Discharges**. They share Period and Date tables, so one month slicer drives the trust and England figures side by side. Trend tables are deliberately unrelated, so each card shows the chosen month while its sparkline shows the 18 months before it. The exit-block measure fits a trend line in DAX (`LINESTX`) through monthly occupancy and 12-hour waits.

The model is written as TMDL by [`build_model.py`](src/semantic-model/build_model.py) and the report as PBIR by [`build_report.py`](src/report/build_report.py).

## Insights (November 2026)

<img src="media/NHS-Patient-Flow-Annotated-2-Beds-Discharge.png" alt="Beds and Discharge page, annotated"/>

* **75.2%** of patients were seen within 4 hours, ahead of England's 73.0% but short of the 82% target. Type 1 ED is the pressure point at 60.6%.
* **272 patients** (3.2% of Type 1 attendances) waited more than 12 hours.
* Bed occupancy was **91.6%**, just under the 92% ceiling and above England's 90.6%.
* **Exit block, measured:** from 92% to 95% occupancy, 12-hour waits rise **×2.1**.
* **76 beds a day** are taken by patients well enough to leave, mostly in Elderly Care and General Medicine.
* Only **23%** of patients leave before noon (goal 33%). Weekend discharges run at 70% of a weekday's.

**So what?** Freeing a third of the delayed-discharge beds would take occupancy below 90%. On the exit-block curve, that would cut 12-hour waits by more than half.

## Architecture overview

<img src="media/NHS-Patient-Flow-Annotated-4-Architecture.png" alt="Architecture, annotated"/>

## How to run it

1. Create a Fabric workspace and a lakehouse called `patient_flow`.
2. Import the notebooks from `src/notebooks/` and attach them to the lakehouse. Run `01_bronze_nhs_benchmarks` first, then `01_bronze_ingest`, which generates the trust data with a fixed seed (2311). The same generator is also in [`nhs_gen.py`](src/data-generator/nhs_gen.py) for local use.
3. Create the pipeline from `src/pipeline/master_pipeline.json`, replacing `<WORKSPACE_ID>` and `<NOTEBOOK_ID>` with your own, and run it.
4. Run `build_model.py` and `build_report.py`, setting `<SQL_ENDPOINT_HOST>` and `<SQL_ENDPOINT_ID>` to your lakehouse SQL endpoint. Then deploy the output through the Fabric REST API, or with Fabric Git integration (see [`fabric-workspace/`](fabric-workspace/)).

---
<sub>Kestrel Vale Hospitals NHS Trust is fictional and its data is synthetic. England benchmarks: NHS England A&E Attendances and Emergency Admissions, and KH03 bed availability and occupancy, used under the Open Government Licence v3.0. Built by <b>TanAnalytics</b>.</sub>
