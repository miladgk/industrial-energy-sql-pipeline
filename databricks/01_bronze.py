# Databricks notebook source
# MAGIC %md
# MAGIC # Bronze: the warehouse snapshot as a Delta table
# MAGIC Loads `fingrid_observation.csv.gz` (uploaded to a Unity Catalog volume) without changing
# MAGIC any value. Everything stays text, so a bad row cannot be silently turned into NULL here.

# COMMAND ----------

spark.sql("CREATE SCHEMA IF NOT EXISTS workspace.grid")
spark.sql("CREATE VOLUME IF NOT EXISTS workspace.grid.landing")

# COMMAND ----------

# MAGIC %md
# MAGIC Upload the file now: **Catalog > workspace > grid > landing > Upload to this volume**.
# MAGIC Then run the rest of the notebook.

# COMMAND ----------

from pyspark.sql import functions as F

SOURCE = "/Volumes/workspace/grid/landing/fingrid_observation.csv.gz"

bronze = (spark.read
          .option("header", True)
          .csv(SOURCE)
          .withColumn("source_file", F.col("_metadata.file_name"))
          .withColumn("ingested_at", F.current_timestamp()))

bronze.write.mode("overwrite").saveAsTable("workspace.grid.bronze_observation")

# COMMAND ----------

display(spark.sql("""
    SELECT count(*) AS rows, count(DISTINCT dataset_id) AS datasets,
           min(start_time) AS first_start, max(start_time) AS last_start
    FROM workspace.grid.bronze_observation
"""))
