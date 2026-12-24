# Databricks notebook source
# MAGIC %md
# MAGIC # Gold: how far off were Fingrid's forecasts?
# MAGIC The Databricks SQL version of `sql/analysis/13_forecast_scorecard.sql`, checked at the
# MAGIC end against the numbers PostgreSQL published in `docs/data/forecast_scorecard.json`.

# COMMAND ----------

import json

spark.conf.set("spark.sql.session.timeZone", "UTC")

# The notebook runs from databricks/ inside a Git folder, so the repository is one level up.
with open("../docs/data/forecast_scorecard.json", encoding="utf-8") as fh:
    published = json.load(fh)

window = {"start": published["window_start"], "end": published["window_end_exclusive"]}
window

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE VIEW workspace.grid.forecast_vs_actual AS
WITH pairs AS (
    SELECT * FROM VALUES ('wind',        'day_ahead', 75,  246),
                         ('wind',        'intraday',  75,  245),
                         ('consumption', 'day_ahead', 124, 165),
                         ('consumption', 'intraday',  124, 166)
      AS t (variable, product, actual_id, forecast_id)
)
SELECT p.variable, p.product, a.start_time,
       a.value           AS actual_mw,
       f.value           AS forecast_mw,
       a.value - f.value AS error_mw,
       c.value           AS capacity_mw
FROM pairs p
JOIN workspace.grid.silver_observation a
  ON a.dataset_id = p.actual_id
JOIN workspace.grid.silver_observation f
  ON f.dataset_id = p.forecast_id AND f.start_time = a.start_time
LEFT JOIN workspace.grid.silver_observation c
  ON p.variable = 'wind' AND c.dataset_id = 268
 AND c.start_time = date_trunc('HOUR', a.start_time)
""")

# COMMAND ----------

spark.sql("""
CREATE OR REPLACE TABLE workspace.grid.gold_forecast_scorecard AS
SELECT variable, product,
       count(*)                                                     AS slots,
       avg(abs(error_mw))                                           AS mae_mw,
       avg(error_mw)                                                AS bias_mw,
       sqrt(avg(error_mw * error_mw))                               AS rmse_mw,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY abs(error_mw))  AS p95_abs_error_mw,
       100 * sum(abs(error_mw)) / nullif(sum(actual_mw), 0)         AS wape_pct,
       100 * avg(abs(error_mw)) / nullif(avg(capacity_mw), 0)       AS mae_pct_of_capacity,
       avg(actual_mw)                                               AS mean_actual_mw,
       avg(capacity_mw)                                             AS mean_capacity_mw
FROM workspace.grid.forecast_vs_actual
WHERE start_time >= CAST(:start AS TIMESTAMP)
  AND start_time <  CAST(:end AS TIMESTAMP)
GROUP BY variable, product
""", args=window)

result = spark.table("workspace.grid.gold_forecast_scorecard").orderBy("variable", "product")
display(result)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Same answer as PostgreSQL?
# MAGIC A snapshot newer than the JSON can differ slightly, because Fingrid revises recent values.

# COMMAND ----------

ours = {(r["variable"], r["product"]): r.asDict() for r in result.collect()}
differences = []
for expected in published["summary"]:
    key = (expected["variable"], expected["product"])
    for column in ("slots", "mae_mw", "bias_mw", "rmse_mw", "p95_abs_error_mw"):
        got = ours.get(key, {}).get(column)
        # The published values are rounded to one decimal.
        if got is None or abs(got - expected[column]) > 0.051:
            differences.append((key, column, expected[column], got))

print("All compared values match." if not differences else f"{len(differences)} differences:")
for d in differences:
    print(d)
