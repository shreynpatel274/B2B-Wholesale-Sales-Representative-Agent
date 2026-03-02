# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - B2B Agent ROI & Telemetry Queries
# MAGIC 
# MAGIC This notebook contains the foundational SQL queries designed for Databricks AI/BI Dashboards.
# MAGIC These dashboards quantify the effectiveness of the B2B Wholesale Agent, specifically looking at:
# MAGIC 1. Net-New Revenue Generated
# MAGIC 2. Margin Protected (Discount Discipline)
# MAGIC 3. Tool Execution & Error Rates
# MAGIC 4. A/B Testing Persona Performance

# COMMAND ----------
# MAGIC %md
# MAGIC ### Configuration

# COMMAND ----------
dbutils.widgets.text("catalog", "b2b_wholesale_agent_dev", "Catalog Name")
dbutils.widgets.text("schema", "retail", "Schema Name")

catalog_name = dbutils.widgets.get("catalog")
schema_name = dbutils.widgets.get("schema")

print(f"Executing telemetry against: {catalog_name}.{schema_name}")

# COMMAND ----------
# MAGIC %md
# MAGIC ### Query 1: Net-New Revenue & Margin Protected
# MAGIC Calculates the total value of orders successfully drafted, adjusting for the negotiated discount.

# COMMAND ----------
# MAGIC %sql
# MAGIC -- Calculates Average Draft Value and overall Pipeline Value
# MAGIC SELECT 
# MAGIC     status,
# MAGIC     COUNT(session_id) as total_negotiations,
# MAGIC     AVG(current_discount_offered) as avg_discount_pct,
# MAGIC     SUM(CASE WHEN status = 'Pending_HITL' THEN 1 ELSE 0 END) as orders_awaiting_approval
# MAGIC FROM ${catalog}.${schema}.control_negotiation_state_table
# MAGIC GROUP BY status

# COMMAND ----------
# MAGIC %md
# MAGIC ### Query 2: Tool Execution Health
# MAGIC Identifies hallucination rates or errors connecting to the DB/ERP.

# COMMAND ----------
# MAGIC %sql
# MAGIC SELECT 
# MAGIC     tool_name,
# MAGIC     COUNT(execution_id) as total_calls,
# MAGIC     SUM(CASE WHEN response_code = 200 THEN 1 ELSE 0 END) as successful_calls,
# MAGIC     SUM(CASE WHEN response_code != 200 THEN 1 ELSE 0 END) as failed_calls,
# MAGIC     ROUND(AVG(latency_ms), 2) as avg_latency_ms
# MAGIC FROM ${catalog}.${schema}.control_tool_execution_log
# MAGIC GROUP BY tool_name
# MAGIC ORDER BY failed_calls DESC

# COMMAND ----------
# MAGIC %md
# MAGIC ### Query 3: A/B Testing Pipeline
# MAGIC Compares the "Aggressive" vs "Consultative" system prompts.

# COMMAND ----------
# MAGIC %sql
# MAGIC SELECT 
# MAGIC     ab_test_variant,
# MAGIC     COUNT(interaction_id) as total_interactions,
# MAGIC     SUM(CASE WHEN detected_intent = 'Agent_Response' THEN 1 ELSE 0 END) as total_agent_replies
# MAGIC FROM ${catalog}.${schema}.control_interaction_log
# MAGIC GROUP BY ab_test_variant
# MAGIC ORDER BY total_interactions DESC

# COMMAND ----------
# MAGIC %md
# MAGIC ### Query 4: Negotiation Turn Analysis
# MAGIC Identifies if the agent is getting stuck in infinite loops.

# COMMAND ----------
# MAGIC %sql
# MAGIC SELECT 
# MAGIC     account_id,
# MAGIC     turn_count,
# MAGIC     margin_floor_hit,
# MAGIC     status
# MAGIC FROM ${catalog}.${schema}.control_negotiation_state_table
# MAGIC WHERE turn_count > 2
# MAGIC ORDER BY turn_count DESC
