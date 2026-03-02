# Deployment Guide: B2B Wholesale Sales Agent

This document outlines the strict execution order required to deploy the Databricks data foundation, provision the Unified Catalog datasets, and host the Model Serving API.

---

## Prerequisites

1. Active Databricks environment matching the `host` defined in `solution/b2b-sales-agent-datamodels/databricks.yml`.
2. Active Databricks CLI configured locally (`~/.databrickscfg`).
3. You should be in the directory containing the Databricks configuration:
   ```bash
   cd solution/b2b-sales-agent-datamodels
   ```

---

## Stage 1: Provisioning the Data Foundation

This stage relies entirely on **Databricks Asset Bundles**. The bundle will securely upload the bootstrap notebooks to your workspace and run them sequentially on serverless compute.

1. **Deploy the Bundle Assets:**
   ```bash
   databricks bundle deploy -t dev
   ```
   *Expected Outcome*: The notebooks, environments, and job definitions are synced to your Databricks Workspace under your designated user folder or service principal path.

2. **Run the Initialization Job:**
   The `b2b_agent_bootstrap` job executes the 4 core notebooks in sequence: Schema mapping -> Gold Tables -> Control Tables -> Mock Data Injection.
   ```bash
   databricks bundle run b2b_agent_bootstrap -t dev
   ```
   *Expected Outcome*: 
   - `b2b_wholesale_agent_dev.retail` schema created.
   - Datamodel initialized.
   - 100 Accounts and Inventory rows successfully loaded.

## Stage 2: Verifying Local Connection (Optional)

Before deploying the Agent into the cluster, you can verify your local machine successfully negotiates with the UC datasets using the utility scripts.

1. Ensure Databricks variables are set in your terminal:
   ```bash
   export DATABRICKS_HOST="<your_workspace_url>"
   export DATABRICKS_TOKEN="<your_pat_token>"
   export DATABRICKS_SQL_WAREHOUSE_ID="e08b77699967402e"
   ```
2. Run the LangChain bindings validation test:
   ```bash
   cd ../scripts
   python test_agent_tools.py
   ```
   *Expected Outcome*: Successful CLI responses mimicking an LLM dynamically pulling profiles and testing margin boundaries for Account *ACC-SMB-001*.

## Stage 3: Provisioning the API Endpoint

This stage uploads the Python orchestration code as an MLflow artifact and opens a REST accessible API endpoint that your multi-channel tools (WhatsApp, SMS, Email) can directly invoke.

1. Log into your Databricks Workspace via the Web Browser.
2. Navigate to your Workspace directory and open the synced notebook:
   `solution/b2b-sales-agent-datamodels/notebooks/02_features/02_deploy_agent_endpoint`
3. Click **Run All**.
   
   *Under the hood*:
   - Initializes `B2BSalesAgentRouter()`.
   - Packages the LangChain components via `mlflow.langchain.log_model()`.
   - Provisions Serverless Compute endpoint: `b2b-agent-dev`.
   
   *Expected Outcome*: Within 10-15 minutes, the Databricks "Serving" UI tab will show a fully scaled `b2b-agent-dev` endpoint in status "Ready". You can then query it interactively via the UI's Test functionality or copy the REST URL.

## Stage 4: Dashboards & Telemetry (Phase 4)

Once the agent execution test completes locally or via the deployment endpoint, verify the tracking telemetry and ROI metrics.

1. Navigate to the Databricks Workspace repository:
   `solution/b2b-sales-agent-datamodels/notebooks/04_dashboards/01_telemetry_queries`
2. **Run All** in the notebook to execute the tracking SQL.
   
   *Expected Outcome*: The notebook calculates four metrics off the Control Plane:
   - Net-New Revenue & Margin Protected
   - Tool Execution Error/Health rates
   - A/B Testing Persona Performance (`Aggressive_V1` vs `Consultative_V1`)
   - Negotiation Turn Analysis constraints
