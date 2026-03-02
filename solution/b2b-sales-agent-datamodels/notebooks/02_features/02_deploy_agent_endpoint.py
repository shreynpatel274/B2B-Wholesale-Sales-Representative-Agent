# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Deploy Agent Endpoint
# MAGIC 
# MAGIC This notebook registers the B2B Sales Representative Agent into MLflow and provisions the Databricks Model Serving endpoint.
# MAGIC This acts as the secure, scalable API for our multi-channel webhook (WhatsApp/SMS/Portal).

# COMMAND ----------
# MAGIC %pip install mlflow[databricks] langchain langchain-community pydantic databricks-sdk langgraph databricks-langchain pandas
# MAGIC dbutils.library.restartPython()

# COMMAND ----------
import mlflow
import uuid
import os
import sys

# Append bundle root so Workspace can securely locate our custom python module
try:
    notebook_dir = os.path.dirname(os.path.abspath(__file__))
except NameError:
    notebook_dir = os.getcwd()
    
# If run interactively, go up two directories. If run via Workflow bundle, CWD is already the bundle root.
sys.path.append(notebook_dir)
sys.path.append(os.path.abspath(os.path.join(notebook_dir, '..', '..')))

from b2b_agent_core.chains.langchain_router import B2BSalesAgentRouter
from databricks.sdk import WorkspaceClient

w = WorkspaceClient()

# Configuration mapping to bundle arguments
MODEL_NAME = "b2b_wholesale_agent"
ENDPOINT_NAME = "b2b-agent-dev" 
CATALOG = "b2b_wholesale_agent_dev"
SCHEMA = "retail"

# COMMAND ----------
# MAGIC %md
# MAGIC ## 1) Log the Agent logic to Unity Catalog via MLflow

# COMMAND ----------

# Initialize our custom LangChain Router
b2b_agent = B2BSalesAgentRouter()

# Set UC as the MLflow registry
mlflow.set_registry_uri("databricks-uc")

print(f"Logging Base Agent to UC Registry: {CATALOG}.{SCHEMA}.{MODEL_NAME}...")

with mlflow.start_run() as run:
    # We log the LangChain agent. Note: In a fully productionized setup requiring 
    # granular control, we would use the `mlflow.pyfunc` flavor with a custom wrapper.
    # We are mocking the standard approach for Phase-1 scaffolding.
    
    # Models-from-Code: MLflow requires a file path instead of an in-memory object
    driver_path = os.path.normpath(os.path.join(notebook_dir, '..', '..', 'b2b_agent_core', 'chains', 'driver.py'))
    
    # Unity Catalog strictly requires Model Signatures for governance
    from mlflow.models import infer_signature
    
    # Define example input and output dictionaries matching our Router's `invoke` contract
    input_ex = {"messages": [{"role": "user", "content": "I need 50 cases of SKU-0001 under Net 30 terms."}]}
    output_ex = {"output": "Let me check the margin floor and draft that order for you."}
    signature = infer_signature(input_ex, output_ex)
    
    b2b_core_path = os.path.normpath(os.path.join(notebook_dir, '..', '..', 'b2b_agent_core'))
    mlflow.langchain.log_model(
        lc_model=driver_path, 
        artifact_path="agent_model",
        registered_model_name=f"{CATALOG}.{SCHEMA}.{MODEL_NAME}",
        signature=signature,
        input_example=input_ex,
        code_paths=[b2b_core_path],
        pip_requirements=[
            "langchain==0.2.14",
            "langchain-community==0.2.12",
            "databricks-langchain==0.1.0",
            "langgraph==0.2.9",
            "pydantic>=2.0.0",
            "databricks-sdk"
        ]
    )

print("Model logged and registered successfully.")

# COMMAND ----------
# MAGIC %md
# MAGIC ## 2) Provision the Databricks Model Serving Endpoint

# COMMAND ----------
from databricks.sdk.service.serving import EndpointCoreConfigInput, ServedEntityInput

# Fetch the latest version of the registered model using UC-compatible search methods
from mlflow.tracking.client import MlflowClient
client = MlflowClient()
versions = client.search_model_versions(f"name='{CATALOG}.{SCHEMA}.{MODEL_NAME}'")
latest_version = max([int(v.version) for v in versions])

print(f"Deploying Model Version {latest_version} to Endpoint: {ENDPOINT_NAME}...")

try:
    # Check if endpoint already exists
    w.serving_endpoints.get(ENDPOINT_NAME)
    print(f"Endpoint '{ENDPOINT_NAME}' exists. Initiating update...")
    
    w.serving_endpoints.update_config(
        name=ENDPOINT_NAME,
        served_entities=[
            ServedEntityInput(
                entity_name=f"{CATALOG}.{SCHEMA}.{MODEL_NAME}",
                entity_version=latest_version,
                workload_size="Small",
                scale_to_zero_enabled=True # Cost savings for Dev
            )
        ]
    )
    print("Update request submitted.")
    
except Exception as e:
    # Endpoint doesn't exist, create it
    print(f"Endpoint '{ENDPOINT_NAME}' not found. Creating new...")
    
    w.serving_endpoints.create(
        name=ENDPOINT_NAME,
        config=EndpointCoreConfigInput(
            name=ENDPOINT_NAME,
            served_entities=[
                ServedEntityInput(
                    entity_name=f"{CATALOG}.{SCHEMA}.{MODEL_NAME}",
                    entity_version=latest_version,
                    workload_size="Small",
                    scale_to_zero_enabled=True
                )
            ]
        )
    )
    print("Endpoint creation submitted.")

print("NOTE: Provisioning a new endpoint or updating an existing one takes approximately 10-15 minutes.")