# Databricks notebook source
# MAGIC %md
# MAGIC # 🤖 Complex Trigger Outreach Job
# MAGIC This notebook acts as the scheduled trigger engine. It scans the `gold_reorder_patterns` and `gold_promotional_calendar` tables to find accounts that are due for a reorder or eligible for a targeted clearance promotion.
# MAGIC 
# MAGIC For every eligible account, it generates a proactive, personalized outreach message using the Llama 3 Agent and logs the attempt into `control.interaction_log`.

# COMMAND ----------

# MAGIC %pip install -q -r ../../scripts/requirements.txt
# MAGIC dbutils.library.restartPython()

# COMMAND ----------

import uuid
from datetime import datetime
import pandas as pd

# Assume catalog and schema are passed as parameters from the bundle
catalog = dbutils.widgets.get("catalog") if "catalog" in [w.name for w in dbutils.widgets.getAll()] else "b2b_wholesale_agent_dev"
schema = dbutils.widgets.get("schema") if "schema" in [w.name for w in dbutils.widgets.getAll()] else "retail"

print(f"Running Trigger Outreach Job on {catalog}.{schema}")

# COMMAND ----------

# 1. Initialize Databricks UC Utils
import sys
import os

# Add the agent core module to path so we can import it
sys.path.append(os.path.abspath(os.path.join(os.getcwd(), "../../")))
from b2b_agent_core.utils import DatabricksUCUtils
from b2b_agent_core.chains.langchain_router import B2BSalesAgentRouter

uc_utils = DatabricksUCUtils(catalog=catalog, schema=schema)
agent_router = B2BSalesAgentRouter()

# COMMAND ----------

# 2. Scan `gold_reorder_patterns` for Accounts Due for Replenishment
# In a real scenario, this would compare `next_expected_date` with `current_date()`.
# For Phase-0, we'll scan for all active patterns just to demonstrate the loop.

query_anomalies = f"""
    SELECT r.account_id, r.sku, r.usual_qty, r.rhythm_type, p.description
    FROM {catalog}.{schema}.gold_reorder_patterns r
    JOIN {catalog}.{schema}.gold_product_catalog p ON r.sku = p.sku
"""

try:
    df_due = uc_utils.execute_query(query_anomalies)
    print(f"Found {len(df_due)} accounts due for outreach.")
except Exception as e:
    print(f"Failed to fetch reorder patterns: {e}")
    df_due = pd.DataFrame()

# COMMAND ----------

# 3. Execute Proactive Agent Outreach
# For each account due for a reorder, we spin up the agent and ask it to draft a personalized message.

outreach_logs = []

for index, row in df_due.iterrows():
    account_id = row['account_id']
    sku = row['sku']
    qty = row['usual_qty']
    desc = row['description']
    rhythm = row['rhythm_type']
    
    print(f"\n--- Processing Outreach for {account_id} ---")
    
    # Construct a hidden System Prompt for the Agent to draft an outbound message
    drafting_prompt = f"""
    You are initiating a proactive outbound message to the Account: {account_id}.
    They are coming up on their {rhythm} reorder schedule for {qty} units of {sku} ({desc}).
    
    Draft a friendly, concise, 2-to-3 sentence B2B email checking in to see if they need to place their expected order.
    Do NOT offer discounts. Assume the role of their dedicated Account Manager.
    """
    
    # Invoke the agent directly to draft the message
    try:
        response = agent_router.agent.invoke(
            {"messages": [("user", drafting_prompt)]}
        )
        agent_message = response["messages"][-1].content
        print(f"Drafted Message:\n{agent_message}")
        
        # 4. Log the interaction to the Control Plane
        interaction_id = str(uuid.uuid4())
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        safe_message = agent_message.replace("'", "''")
        
        insert_log_query = f"""
        INSERT INTO {catalog}.{schema}.control_interaction_log 
        (interaction_id, account_id, timestamp, channel, message_direction, payload_text, detected_intent, ab_test_variant)
        VALUES ('{interaction_id}', '{account_id}', '{timestamp}', 'Email', 'Outbound', '{safe_message}', 'Proactive_Reorder', 'Standard_V1')
        """
        uc_utils.execute_query(insert_log_query)
        print(f"Logged outreach to control_interaction_log.")
        
    except Exception as e:
        print(f"Agent failed to draft message for {account_id}: {e}")

print("\nOutreach Job Complete.")
