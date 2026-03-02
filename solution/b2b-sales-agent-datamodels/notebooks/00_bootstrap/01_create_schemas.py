# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Create Schemas
# MAGIC 
# MAGIC This notebook creates the necessary schemas in Unity Catalog for the B2B Sales Representative Agent.
# MAGIC It is parameterized to run via Databricks Asset Bundles across dev/qa/prod environments.

# COMMAND ----------
import logging
logger = logging.getLogger("b2b_sales_agent")

def get_dbutils():
    try:
        from pyspark.dbutils import DBUtils
        return DBUtils(spark)
    except Exception:
        return None

dbutils = get_dbutils()
if dbutils:
    # Create widgets with default values
    dbutils.widgets.text("catalog", "b2b_wholesale_agent_dev", "Catalog Name")
    dbutils.widgets.text("schema", "retail", "Schema Name")
    
    catalog_name = dbutils.widgets.get("catalog")
    schema_name = dbutils.widgets.get("schema")
else:
    # Fallbacks for local testing
    catalog_name = "b2b_wholesale_agent_dev"
    schema_name = "retail"

# COMMAND ----------
# MAGIC %md
# MAGIC ## Create Catalog

# COMMAND ----------
print(f"Ensuring catalog '{catalog_name}' exists...")
spark.sql(f"CREATE CATALOG IF NOT EXISTS {catalog_name}")
spark.sql(f"USE CATALOG {catalog_name}")

# COMMAND ----------
# MAGIC %md
# MAGIC ## Create Schema

# COMMAND ----------
print(f"Ensuring schema '{schema_name}' exists in catalog '{catalog_name}'...")
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {catalog_name}.{schema_name}")

print(f"Successfully bootstrapped schemas.")
