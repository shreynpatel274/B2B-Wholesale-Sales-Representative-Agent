import os
import sys

# MLflow Models-from-code executes this file as __main__ in a fresh container.
# We must explicitly add the parent directory to sys.path so it can find `b2b_agent_core`
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(os.path.dirname(current_dir))
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

import mlflow
from b2b_agent_core.chains.langchain_router import B2BSalesAgentRouter

# Initialize the router
router = B2BSalesAgentRouter()

# The LangGraph compiled state graph is the actual LangChain construct
chain = router._agent_executor

# Tell MLflow that this is the model to serve (Models-from-Code pattern)
mlflow.models.set_model(chain)
