# Loan Credit Risk & IFRS 9 · Microsoft Fabric command centre

**Where is the book heading, and how much should we hold against losses?** A credit risk command centre for a UK consumer lender: arrears, roll rates, vintages and a loan-level IFRS 9 expected credit loss engine, built end to end in Microsoft Fabric.

<img src="media/Loan-Credit-Risk-Annotated-1-Portfolio.png" alt="Portfolio page, annotated"/>

▶️ **[Watch the 88-second walkthrough](media/Loan-Credit-Risk-Live-Walkthrough.mp4)**: a screen recording of the live report in Microsoft Fabric &nbsp;·&nbsp; 📄 **[Read the case study (PDF)](docs/TanAnalytics-Case-Study-Loan-Credit-Risk.pdf)**

| | |
|---|---|
| **Sector** | UK consumer lending: unsecured personal loans, £1,000 to £25,000 over 1 to 5 years |
| **Data** | 72,986 applications, 42,721 loans, 776,591 monthly balance snapshots, 62,805 recovery records, January 2021 to December 2025 |
| **Built with** | Fabric lakehouse, PySpark notebooks, Data Pipeline, Direct Lake semantic model, Power BI |
| **Delivered** | Automated medallion pipeline (about 8 minutes), 13 data-quality checks (9 blocking), loan-level PD · LGD · ECL, 64 DAX measures, 2-page report |

## The problem

Most of a lender's losses start as a missed payment months earlier. Applications, balances and recoveries usually sit in different systems. Month-end impairment is rebuilt by hand in spreadsheets, and a single arrears percentage hides how fast loans roll towards default. Under **IFRS 9** the lender must provide for expected losses up front, and explain to auditors and the board why the number is what it is.

**Goal:** one trusted, automated view of credit risk, from application to recovery, with a provision that can be traced to every loan.

## Architecture

```mermaid
flowchart LR
    A[Decision engine<br/>applications] --> NB1[01_bronze_ingest]
    L[Servicing & collections<br/>loans · monthly balances · recoveries] --> NB1
    NB1 --> BR[(Bronze)]
    BR --> NB2[02_silver_clean<br/>13 DQ checks · IFRS 9 stage] --> SV[(Silver)]
    SV --> NB3[03_gold_model<br/>roll rates · vintages · PD · LGD · ECL] --> GD[(Gold)]
    GD --> SM[Direct Lake model<br/>64 measures] --> RP[Power BI report<br/>2 pages]
```

| Step | Notebook | What it does |
|---|---|---|
| Bronze | [`01_bronze_ingest`](src/notebooks/01_bronze_ingest.py) | Generates the lender's four extracts with a fixed seed, writes them as raw CSV files and loads each into a bronze table as received |
| Silver | [`02_silver_clean`](src/notebooks/02_silver_clean.py) | Types, links loans to applications, orders arrears buckets, flags live, closed and defaulted loans, assigns the IFRS 9 stage; 13 checks, 9 of them blocking |
| Gold | [`03_gold_model`](src/notebooks/03_gold_model.py) | Star schema, roll-rate fact, vintages; measures PD and LGD from history and calculates ECL for every loan at every month-end, then reconciles book and ECL |
| Orchestration | [`master_pipeline`](src/pipeline/master_pipeline.json) | Runs the three notebooks in order, each only if the previous one succeeded |

**IFRS 9 method (simplified, documented):** Stage 1 = up to date, Stage 2 = 1 to 90 days past due, Stage 3 = 91 to 120 days past due. 12-month PD by grade is the share of up-to-date loans at December 2023 that defaulted within 12 months. Lifetime PD for Stage 2 uses a 24-month window, and Stage 3 PD is 100%. LGD = 1 − recoveries ÷ balance at default. **ECL = balance × PD × LGD.**

## Semantic model

<img src="media/Loan-Credit-Risk-Annotated-3-Semantic-Model.png" alt="Semantic model, annotated"/>

Five fact tables around a shared **Loan** and **Month**:

* **Loan Month**: one row per loan per month-end, holding balance, arrears, stage, PD, LGD and ECL. Book, arrears and provision always reconcile.
* **Roll**: bucket now to bucket next month. It powers the roll-rate matrix.
* **Originations**, **Applications** and **Recoveries**.

A disconnected months-on-book table lets every year of lending be compared at the same age. The model is written as TMDL by [`build_model.py`](src/semantic-model/build_model.py) and the report as PBIR by [`build_report.py`](src/report/build_report.py).

## Insights (as at 31 December 2025)

<img src="media/Loan-Credit-Risk-Annotated-2-IFRS9-ECL.png" alt="IFRS 9 page, annotated"/>

* The live book is **£116.5m** across 25,065 loans, up 27% year on year, with **2.61%** of the balance more than 30 days behind.
* Arrears peaked at **4.1% in April 2023**, above the 3.5% risk appetite, during the cost-of-living squeeze, then fell back after lending was tightened.
* **Past 30 days, loans rarely recover:** from 31 to 60 days, 57% of the balance rolls further behind, and 80% at 91 to 120 days defaults.
* The **ECL provision is £5.1m** (4.4% of the book), and loss given default is 66%.
* **Stage 2 is small but expensive:** 4.4% of the balance, but 34% of the provision.
* Grades C and D are 62% of the book but 72% of ECL. For loans written in 2021 to 2023, 26.4% of borrowers scoring 610 to 660 defaulted, against 4.0% above 850.

**So what?** Every £1m of Stage 2 balance brought back up to date releases about £0.31m of provision. The report shows collections exactly where that money sits.

## Architecture overview

<img src="media/Loan-Credit-Risk-Annotated-4-Architecture.png" alt="Architecture, annotated"/>

## How to run it

1. Create a Fabric workspace and a lakehouse called `loan_book`.
2. Import the notebooks from `src/notebooks/`, attach them to the lakehouse and run them in order. `01_bronze_ingest` generates the data with a fixed seed (2026). The same generator is in [`loan_gen.py`](src/data-generator/loan_gen.py) for local use.
3. Create the pipeline from `src/pipeline/master_pipeline.json`, replacing `<WORKSPACE_ID>` and `<NOTEBOOK_ID>` with your own.
4. Run `build_model.py` and `build_report.py`, setting `<SQL_ENDPOINT_HOST>` and `<SQL_ENDPOINT_ID>` to your lakehouse SQL endpoint. Then deploy the output through the Fabric REST API, or with Fabric Git integration (see [`fabric-workspace/`](fabric-workspace/)).

---
<sub>Harbourline Lending is fictional and all loan data is synthetic; no customer data is used. The IFRS 9 method is simplified for illustration (no forward-looking scenarios) and is not accounting advice. Built by <b>TanAnalytics</b>.</sub>
