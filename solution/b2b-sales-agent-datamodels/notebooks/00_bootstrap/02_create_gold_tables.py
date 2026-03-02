# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Create Gold Tables
# MAGIC 
# MAGIC This notebook creates the strictly defined datamodel for the Agentic Intelligence layers.

# COMMAND ----------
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

# Context Tables (Gold Layer)
# Mapping perfectly to Phase-0 Spec

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_account_master (
    account_id STRING NOT NULL,
    account_name STRING,
    segment STRING,
    industry_vertical STRING,
    sla_level STRING,
    credit_limit_remaining DOUBLE,
    payment_terms STRING,
    account_health_score INT,
    onboarding_date DATE
) USING delta
TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_contact_preferences (
    contact_id STRING NOT NULL,
    account_id STRING NOT NULL,
    primary_contact_name STRING,
    role STRING,
    channel_preference STRING,
    opt_out_flag BOOLEAN,
    best_time_to_contact STRING
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_product_catalog (
    sku STRING NOT NULL,
    description STRING,
    category STRING,
    subcategory STRING,
    substitute_group_id STRING,
    is_eco_friendly BOOLEAN,
    moq INT,
    lead_time_days INT,
    pack_size STRING,
    brand_tier STRING
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_price_books (
    sku STRING NOT NULL,
    segment STRING NOT NULL,
    base_price DOUBLE,
    margin_floor_price DOUBLE,
    max_discount_pct DOUBLE
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_inventory_atp (
    sku STRING NOT NULL,
    dc_location STRING NOT NULL,
    available_qty INT,
    blocked_qty INT,
    incoming_po_qty INT,
    next_replenish_date DATE
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_promotional_calendar (
    promo_id STRING NOT NULL,
    dc_location STRING,
    target_skus ARRAY<STRING>,
    discount_pct DOUBLE,
    start_date DATE,
    end_date DATE,
    rule_criteria STRING
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.gold_reorder_patterns (
    account_id STRING NOT NULL,
    sku STRING NOT NULL,
    usual_qty INT,
    rhythm_type STRING,
    last_order_date DATE,
    next_expected_date DATE
) USING delta
""")

print("Successfully created all Gold layer tables.")
