# Customer 360 · Microsoft Fabric & Power BI

**Every customer on one page:** real sales joined with CRM, service and email data in Microsoft Fabric, with RFM segments, cohort retention and a lapse-risk score for every customer.

<img src="media/Customer-360-Annotated-1-Customer-Health.png" alt="Customer Health page, annotated"/>

▶️ **[Watch the 83-second walkthrough](media/Customer-360-Live-Walkthrough.mp4)**: a screen recording of the live report in Microsoft Fabric &nbsp;·&nbsp; 📄 **[Read the case study (PDF)](docs/TanAnalytics-Case-Study-Customer-360.pdf)**

| | |
|---|---|
| **Sector** | Retail and e-commerce: a UK online gift-ware seller with retail and wholesale customers |
| **Data** | About 1.07 million real invoice lines (UCI Online Retail II, December 2009 to December 2011), plus synthetic CRM profiles, 12,486 support tickets and email events keyed to the same customer IDs |
| **Built with** | Fabric lakehouse, PySpark notebooks, Data Pipeline, Direct Lake semantic model, Power BI |
| **Delivered** | 4-notebook medallion pipeline, 11 data-quality checks (5 blocking), RFM segmentation and lapse-risk scoring, 30 DAX measures, 2-page report |

## The problem

Most businesses know their total sales, but not their customers. Orders, CRM profiles, complaints and email engagement sit in different systems. Averages hide the few customers who carry the business: an average customer value of £2,796 hides a median of £840. Customers who quietly stop buying are noticed months too late. And returns, duplicates and postage lines distort every number unless they are cleaned the same way every time.

**Goal:** one trusted view of every customer that answers *"Who are our best customers, who is drifting away, and where should we act first?"*

## Architecture

```mermaid
flowchart LR
    U[UCI Online Retail II<br/>real sales · CC BY 4.0] --> NB1[01_bronze_ingest]
    NB2[02_bronze_crm_synthetic<br/>CRM · tickets · email, seeded] --> BR[(Bronze)]
    NB1 --> BR
    BR --> NB3[03_silver_clean<br/>11 DQ checks] --> SV[(Silver)]
    SV --> NB4[04_gold_model<br/>star schema · RFM · lapse risk · cohorts] --> GD[(Gold)]
    GD --> SM[Direct Lake model<br/>30 measures] --> RP[Power BI report<br/>2 pages]
```

| Step | Notebook | What it does |
|---|---|---|
| Bronze: real sales | [`01_bronze_ingest`](src/notebooks/01_bronze_ingest.py) | Downloads UCI Online Retail II and lands both yearly sheets as text, exactly as received |
| Bronze: synthetic CRM | [`02_bronze_crm_synthetic`](src/notebooks/02_bronze_crm_synthetic.py) | Generates CRM profiles, support tickets and email campaigns with a fixed seed, keyed to the real customer IDs and anchored to each customer's real behaviour. No names, emails or addresses |
| Silver | [`03_silver_clean`](src/notebooks/03_silver_clean.py) | Removes exact duplicates, postage, bank charges, test codes and zero prices, and flags returns. Then runs 11 checks; blocking ones stop the run |
| Gold | [`04_gold_model`](src/notebooks/04_gold_model.py) | Star schema, RFM quintiles and seven segments, lapse flag (180+ days), lapse-risk score, cohort retention and the email funnel, as at 10 December 2011 |
| Orchestration | [`master_pipeline`](src/pipeline/master_pipeline.json) | Runs the four notebooks in order, each only if the previous one succeeded |

## Semantic model

<img src="media/Customer-360-Annotated-3-Semantic-Model.png" alt="Semantic model, annotated"/>

**Customer** is the hub. Profile, lifetime metrics, RFM segment, lapse flag and risk score all sit on one row per customer, so the single customer view needs no complex DAX. **Sales**, **Tickets**, **Email** and **Email Funnel** all link to it. Cohort retention is pre-aggregated in gold as its own table, so the heatmap is instant. Synthetic tables are labelled in the lakehouse, the model and on every visual.

The model is written as TMDL by [`build_model.py`](src/semantic-model/build_model.py) and the report as PBIR by [`build_report.py`](src/report/build_report.py).

## Insights (as at 10 December 2011)

<img src="media/Customer-360-Annotated-2-Single-Customer-View.png" alt="Single Customer View page, annotated"/>

* **5,852 customers** spent **£16.4M** after £709k of returns, and 72% bought more than once.
* **Champions are 25% of customers but 70% of revenue.** Hibernating customers are 26% of the base but 4% of revenue.
* **41% have lapsed** (no order in 180+ days), and they used to bring in **£2.1m**.
* Customers acquired in early 2010 came back far more often than later cohorts.
* Retail customers lapse at 43% to 47% in every channel, against 23% to 28% for wholesale. *(Channel and type are synthetic CRM attributes.)*
* **Single customer view:** customer 17949 is a Champion with £98K of lifetime revenue (top 0.2%) over 116 orders, 16 support tickets (CSAT 4.0) and a 12% email click rate. Their lapse risk is 0.3%.

**So what?** Protect the Champions, and target win-back at lapsed customers. Winning back just 10% of the £2.1m at stake is worth about £210k.

## Architecture overview

<img src="media/Customer-360-Annotated-4-Architecture.png" alt="Architecture, annotated"/>

## How to run it

1. Create a Fabric workspace and a lakehouse called `customer360`.
2. Import the notebooks from `src/notebooks/`, attach them to the lakehouse and run them in order. `01_bronze_ingest` downloads the UCI file, and `02_bronze_crm_synthetic` generates the CRM layers with a fixed seed (360).
3. Create the pipeline from `src/pipeline/master_pipeline.json`, replacing `<WORKSPACE_ID>` and `<NOTEBOOK_ID>` with your own.
4. Run `build_model.py` and `build_report.py`, setting `<SQL_ENDPOINT_HOST>` and `<SQL_ENDPOINT_ID>` to your lakehouse SQL endpoint. Then deploy through the Fabric REST API, or with Fabric Git integration (see [`fabric-workspace/`](fabric-workspace/)).

---
<sub>Sales data: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository, CC BY 4.0, https://doi.org/10.24432/C5CG6D. CRM profiles, support tickets and email events are synthetic, generated with a fixed seed and keyed to the real customer IDs; no personal data is created. Built by <b>TanAnalytics</b>.</sub>
