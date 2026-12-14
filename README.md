<p align="center"><img src="assets/TanAnalytics-Logo.png" alt="TanAnalytics" height="70"/></p>

<h1 align="center">TanAnalytics · Microsoft Fabric & Power BI portfolio</h1>

<p align="center"><b>End-to-end analytics builds in Microsoft Fabric:</b> medallion lakehouses in PySpark, orchestrated pipelines with data-quality gates, Direct Lake semantic models and Power BI reports that people actually use.</p>

<p align="center">
<img src="https://img.shields.io/badge/Microsoft%20Fabric-0078D4?style=flat-square" alt="Microsoft Fabric"/>
<img src="https://img.shields.io/badge/Power%20BI-F2C811?style=flat-square&logoColor=black" alt="Power BI"/>
<img src="https://img.shields.io/badge/PySpark-E25A1C?style=flat-square" alt="PySpark"/>
<img src="https://img.shields.io/badge/DAX-6D28D9?style=flat-square" alt="DAX"/>
<img src="https://img.shields.io/badge/Direct%20Lake-0E7C7B?style=flat-square" alt="Direct Lake"/>
<img src="https://img.shields.io/badge/DP--600%20certified-107C10?style=flat-square" alt="DP-600 certified"/>
</p>

---

## Projects

| | Project | What it shows |
|---|---|---|
| <img src="nhs-patient-flow/media/NHS-Patient-Flow-Report-p1.png" width="260"/> | **[NHS Patient Flow](nhs-patient-flow/)**<br/>Healthcare · operations | A&E 4-hour and 12-hour waits, bed occupancy and delayed discharges on one screen, benchmarked against real NHS England statistics. Measures the "exit block" effect: from 92% to 95% occupancy, 12-hour waits more than double. |
| <img src="loan-credit-risk/media/Loan-Credit-Risk-Report-p1.png" width="260"/> | **[Loan Credit Risk & IFRS 9](loan-credit-risk/)**<br/>Financial services · credit risk | Arrears, roll rates, vintages and a loan-level IFRS 9 expected credit loss engine for a UK consumer lender. Stage 2 loans are 4.4% of the book but carry 34% of the provision. |
| <img src="customer-360/media/Customer-360-Report-p1.png" width="260"/> | **[Customer 360](customer-360/)**<br/>Retail · customer analytics | 1 million real sales lines joined with CRM, service and email data. RFM segments, cohort retention and lapse risk: Champions are 25% of customers but 70% of revenue, and £2.1m sits with lapsed customers. |

More projects (marketing attribution, subscription analytics, supply chain) are being added.

## How every project is built

```mermaid
flowchart LR
    S[Source systems<br/>and open data] --> B[Bronze<br/>raw, as received]
    B --> SV[Silver<br/>typed, cleaned,<br/>data-quality checks]
    SV --> G[Gold<br/>star schema,<br/>business logic]
    G --> M[Direct Lake<br/>semantic model]
    M --> R[Power BI report]
    P([master_pipeline:<br/>each step runs only if<br/>the previous one succeeded]) -.-> B & SV & G
```

* **Lakehouse first.** PySpark notebooks land raw data untouched, clean and validate it, then shape it into a star schema.
* **Quality gates.** Blocking data-quality checks stop the pipeline before bad data reaches a report, and every run is logged.
* **Direct Lake.** Power BI reads the gold Delta tables straight from OneLake, so there's no import refresh to schedule.
* **Documented models.** Every core DAX measure carries a plain-English description.
* **Honest data.** Where real data can't be shared, projects use seeded synthetic data and say so clearly. Public benchmarks are credited.

## Repository layout

```
<project>/
├── README.md            project write-up
├── src/
│   ├── data-generator/  seeded synthetic data generator (where used)
│   ├── notebooks/       Fabric PySpark notebooks: bronze, silver, gold
│   ├── pipeline/        master pipeline definition
│   ├── semantic-model/  script that writes the TMDL semantic model
│   └── report/          script that writes the PBIR report
├── fabric-workspace/    item definitions synced by Fabric Git integration
├── media/               report pages, annotated images, walkthrough video
└── docs/                branded case study (PDF)
```

## Work with TanAnalytics

TanAnalytics is a UK practice building Microsoft Fabric and Power BI solutions that turn scattered operational data into decisions. If you have a similar challenge, get in touch through Upwork.

<sub>All organisations in these projects are fictional. Synthetic data is labelled as such in each project.</sub>
