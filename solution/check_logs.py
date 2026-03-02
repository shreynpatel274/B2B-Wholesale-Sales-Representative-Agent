import sys
import os
sys.path.append(os.path.join(os.getcwd(), 'b2b-sales-agent-datamodels'))
from b2b_agent_core.utils import DatabricksUCUtils
import pandas as pd

pd.set_option('display.max_columns', None)
uc = DatabricksUCUtils()

print('=== INTERACTIONS LOG ===')
try:
    interactions = uc.execute_query('SELECT * FROM b2b_wholesale_agent_dev.retail.control_interaction_log ORDER BY timestamp DESC LIMIT 5')
    print(interactions[['interaction_id', 'message_direction', 'payload_text']].to_string())
except Exception as e:
    print('Failed to read interactions:', e)

print('\n=== TOOL EXECUTION LOG ===')
try:
    tools = uc.execute_query('SELECT * FROM b2b_wholesale_agent_dev.retail.control_tool_execution_log ORDER BY execution_id DESC LIMIT 5')
    print(tools[['execution_id', 'tool_name', 'response_code']].to_string())
except Exception as e:
    print('Failed to read tools:', e)
