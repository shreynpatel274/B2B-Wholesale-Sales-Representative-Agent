# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Create Control Tables
# MAGIC 
# MAGIC This notebook creates the strictly defined Control Plane tables mapping to Phase-0 Spec.
# MAGIC This layer is crucial for managing Agentic state (Multi-turn conversations, audit tracking, telemetry).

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

# Agent State & Execution Tables (Control Plane)

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.control_interaction_log (
    interaction_id STRING NOT NULL,
    account_id STRING NOT NULL,
    timestamp TIMESTAMP,
    channel STRING, -- Email, SMS, WhatsApp, Portal
    message_direction STRING, -- Inbound/Outbound
    payload_text STRING,
    detected_intent STRING,
    ab_test_variant STRING
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.control_negotiation_state_table (
    session_id STRING,
    account_id STRING,
    status STRING, -- Active, Won, Lost, Paused
    current_basket_skus STRING, -- Stored as JSON string representation
    current_discount_offered DOUBLE,
    turn_count INT,
    margin_floor_hit BOOLEAN
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.control_agent_decisions_audit (
    decision_id STRING NOT NULL,
    session_id STRING,
    timestamp TIMESTAMP,
    rationale STRING,
    tool_called STRING,
    policy_violation_flag BOOLEAN
) USING delta
""")

spark.sql(f"""
CREATE TABLE IF NOT EXISTS {catalog_name}.{schema_name}.control_tool_execution_log (
    execution_id STRING NOT NULL,
    tool_name STRING,
    request_payload STRING,
    response_code INT,
    latency_ms DOUBLE
) USING delta
""")

print("Successfully created all Control plane tables.")
