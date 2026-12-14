# %% [markdown]
# # 01 Bronze: ingest
# Downloads UCI Online Retail II (UK online gift-ware retailer, Dec 2009 to Dec 2011, CC BY 4.0)
# into `Files/raw/uci` and lands both yearly sheets untransformed as the Delta table `bronze_online_retail`.
# Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii
# Citation: Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D

# %%
import requests, os, io, zipfile, hashlib
from datetime import datetime, timezone
import pandas as pd
from pyspark.sql import functions as F

URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
RAW_DIR = "/lakehouse/default/Files/raw/uci"
os.makedirs(RAW_DIR, exist_ok=True)
r = requests.get(URL, timeout=600)
r.raise_for_status()
open(f"{RAW_DIR}/online_retail_ii.zip", "wb").write(r.content)
zipfile.ZipFile(io.BytesIO(r.content)).extractall(RAW_DIR)
print("Downloaded", len(r.content), "bytes, md5", hashlib.md5(r.content).hexdigest(), "->", os.listdir(RAW_DIR))

# %%
# The workbook has one sheet per year; keep every value as text so bronze is a faithful copy
xlsx = [f for f in os.listdir(RAW_DIR) if f.lower().endswith(".xlsx")][0]
sheets = pd.read_excel(f"{RAW_DIR}/{xlsx}", sheet_name=None, dtype=str)
frames = []
for name, pdf in sheets.items():
    pdf.columns = [c.strip().replace(" ", "_") for c in pdf.columns]
    pdf["_source_sheet"] = name
    frames.append(pdf)
    print(name, len(pdf))
raw = pd.concat(frames, ignore_index=True)
raw.to_csv(f"{RAW_DIR}/online_retail_ii.csv", index=False)

# %%
run_ts = datetime.now(timezone.utc).isoformat()
df = (spark.createDataFrame(raw.fillna(""))
      .withColumn("_source_file", F.lit(xlsx))
      .withColumn("_ingested_at", F.lit(run_ts).cast("timestamp")))
df.write.mode("overwrite").option("overwriteSchema", "true").format("delta").saveAsTable("bronze_online_retail")
rows = spark.table("bronze_online_retail").count()
print(f"bronze_online_retail: {rows:,} rows")
assert rows > 1_000_000, "Unexpectedly few rows in bronze"
