# Databricks notebook source
# MAGIC %md
# MAGIC # Silver: typed, unique, checked observations
# MAGIC Gives the columns real types, keeps one row per dataset and time slot, and stops the
# MAGIC run if a row is unusable. PostgreSQL enforces the same rules with `NOT NULL`, a primary
# MAGIC key and a `CHECK` (`sql/schema/13_fingrid_warehouse.sql`).

# COMMAND ----------

from pyspark.sql import functions as F

spark.conf.set("spark.sql.session.timeZone", "UTC")

def utc(column):
    # PostgreSQL writes the offset as "+00"; spell it "+00:00" before casting.
    return F.regexp_replace(column, r"\+00$", "+00:00").cast("timestamp")

typed = (spark.table("workspace.grid.bronze_observation")
         .select(F.col("dataset_id").cast("int").alias("dataset_id"),
                 utc("start_time").alias("start_time"),
                 utc("end_time").alias("end_time"),
                 F.col("value").cast("double").alias("value")))

# COMMAND ----------

bad = typed.filter("dataset_id IS NULL OR start_time IS NULL OR end_time IS NULL "
                   "OR value IS NULL OR end_time <= start_time").count()
assert bad == 0, f"{bad} unusable rows in bronze"

silver = typed.dropDuplicates(["dataset_id", "start_time"])
print(f"duplicates removed: {typed.count() - silver.count()}")

# COMMAND ----------

(silver.write.mode("overwrite")
 .clusterBy("dataset_id", "start_time")   # liquid clustering: the counterpart of partitions + index
 .saveAsTable("workspace.grid.silver_observation"))

# COMMAND ----------

display(spark.sql("""
    SELECT dataset_id, count(*) AS slots, min(start_time) AS first_start, max(end_time) AS newest
    FROM workspace.grid.silver_observation
    GROUP BY dataset_id ORDER BY dataset_id
"""))
