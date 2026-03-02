import os
import sys

# Add working directory to path if running locally
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'b2b-sales-agent-datamodels'))

from b2b_agent_core.chains.langchain_router import B2BSalesAgentRouter

print("Initializing B2B Wholesale Sales Agent...")

router = B2BSalesAgentRouter()

print("\n--- Test 1: Fetch Client Profile ---")
# Simulating the LLM asking for context on Joe's Cafe
print("LLM Requesting: FetchClientProfile(account_id='ACC-SMB-001')")
from b2b_agent_core.tools.retrieval import fetch_client_profile
result = fetch_client_profile.invoke({"account_id": "ACC-SMB-001"})
print(f"Tool Output:\n{result}")

print("\n--- Test 2: Check Margin Floors ---")
print("LLM Requesting: CheckMarginFloor(sku='COF-BEANS-01', account_segment='T3-Hospitality')")
from b2b_agent_core.tools.retrieval import check_margin_floor
result = check_margin_floor.invoke({"sku": "COF-BEANS-01", "account_segment": "T3-Hospitality"})
print(f"Tool Output:\n{result}")

print("\nValidation scripts created successfully! Real Databricks LLM invocation requires active Databricks SDK credentials.")
