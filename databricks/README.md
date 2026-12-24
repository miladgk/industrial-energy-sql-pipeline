# The forecast scorecard on Databricks

A second implementation of one analysis, as a medallion pipeline on
[Databricks Free Edition](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations).
The live site keeps running on PostgreSQL.

| Notebook | Writes |
|---|---|
| `01_bronze.py` | `workspace.grid.bronze_observation`: the snapshot CSV as it is |
| `02_silver.py` | `workspace.grid.silver_observation`: typed, unique, checked |
| `03_gold_forecast_scorecard.py` | `workspace.grid.gold_forecast_scorecard`, compared with the PostgreSQL result |

## Run it

1. Download `fingrid_observation.csv.gz` from the
   [warehouse snapshot release](https://github.com/miladgk/industrial-energy-sql-pipeline/releases/tag/warehouse-snapshot).
2. In Databricks: **Workspace > Create > Git folder**, with this repository's URL, then pick
   this branch.
3. Run `01_bronze.py` (upload the file when it says so), then `02` and `03`, on serverless compute.

The data is uploaded by hand because Free Edition restricts outbound internet access.
