# B2B Wholesale Sales Representative Agent - Project Status

This document formally tracks the implementation state of the B2B Wholesale Sales Manager Agent against the agreed Phase-0 Design specifications. It catalogs features that have been successfully scaffolded, those remaining in the P0/P1 scope, and optional P2 future enhancements.

## 🟢 1. Scaffolded Features (Built & Complete)

The following components have been fully coded, validated, and packaged within the `solution/` directory, ready for Databricks execution.

### Data Foundation (Phase 1)
- **Unity Catalog Initialization (`00_bootstrap/`)**: Scripts strictly defining the Bronze, Silver, Control, and Gold layers (e.g., Accounts, Product Catalogs, Pricing, ATP Inventory).
- **Synthetic Scaled Mock Data (`04_load_mock_data.py`)**: Code dynamically generates 100 Accounts, 50 Products, 200 Reorder Patterns, and Promotions, bypassing the need for an active ERP connection in early development.
- **Batch Ingestion Architecture (`01_bronze_ingest.py`)**: Standardized scheduled notebook tasks for raw interaction ingestion (with DLT fallback snippets included).
- **Databricks Asset Bundle (`databricks.yml`)**: Continuous integration template pointing to `b2b_wholesale_agent_dev` executing on serverless compute.

### Agent Orchestration (Phase 2)
- **UC Utils Connector (`b2b_agent_core/utils.py`)**: A database utility safely querying Databricks Unity Catalog, handling dynamic context switches between local PySpark and REST SQL Warehouses.
- **Granular Retrieval Tools (`tools/retrieval.py`)**:
    - `FetchClientProfile`: Extracts deep SMB contextual data.
    - `CheckMarginFloor`: Protects baseline profit percentages during negotiations.
    - `FindSubstitutes`: Intelligently queries alternative inventory if a requested SKU is out-of-stock.
    - `DraftOrder`: Registers pending purchase agreements into the `control_negotiation_state_table`.
- **LangChain Router (`chains/langchain_router.py`)**: Central orchestrator binding the `Llama-3-70B` Foundation model to the built-in retrieved tools mapped strictly to the persona guidelines.
- **Model Deployment Script (`02_deploy_agent_endpoint.py`)**: Script packing the LangChain code into MLflow and provisioning scalable REST endpoints.

### Advanced Agent Capabilities (Phase 3)
- **Complex Trigger Outreach**: Scheduled job (`03_outreach/01_trigger_job.py`) scans `gold_reorder_patterns` and proactively triggers outbound Llama-3 messages.
- **Multi-step Negotiation State Loop**: The agent reads state from Unity Catalog (`turn_count`, `current_discount_offered`) to dynamically adjust its aggressiveness and strictly enforce a 3-turn limit to protect margins.
- **ERP Order Submit (HITL)**: `SubmitToERP` tool mocks pushing to a simulated external ERP endpoint securely. The order is automatically flagged as `Pending_HITL` for human review.
- **Contract Suggestions**: `DraftContractTerm` tool actively surveys volume history in `gold_reorder_patterns` and dynamically proposes 6-month or 12-month bulk subscription terms.
- **Comprehensive Audit Logging**: Tool executions, response codes, and conversational intents are seamlessly persisted in `control_tool_execution_log` and `control_interaction_log` tables for observability.

### Production Enhancements (Phase 4)
- **ROI & Telemetry Dashboards**: `04_dashboards/01_telemetry_queries.py` contains native Databricks AI/BI SQL queries calculating Net-New Revenue Drafted, Model Error Rates, and A/B Performance metrics off the control plane schemas.
- **A/B Testing Engine**: The `langchain_router.py` initialization algorithm natively pseudo-randomizes between `Aggressive_V1` and `Consultative_V1` personas, routing variant performance data to the `control_interaction_log`.

---

## 🟡 2. Pending Implementation (P2 Backlog)

These features represent the current target backlog for the next phase of active development.

### Outstanding P2 Features (Enhancements)
- **Multi-channel Capabilities (WhatsApp/SMS)**: Creating inbound Azure/AWS webhooks to bind raw SMS traffic to the deployed Databricks Model Serving REST Endpoint.

---

## ⚪ 3. Future Roadmap (P2 / "Good to Build" Enhancements)

These represent major strategic uplifts outside the immediate prototyping scope but valuable for long-term production.

- **Automated ERP Write-Back (Idempotent Integration)**: Upgrading the mocked ERP submission to automated direct-fire payloads mapping to SAP/Manhattan APIs, bypassing the strict HITL manual review once hallucination metrics fall below a threshold.
- **Dynamic Variable Pricing Models**: Integrating a bespoke ML forecaster to modify the `margin_floor_price` daily based on external macro influences (e.g., fuel costs impacting freight).
- **Embedded Generative UI (Databricks Apps)**: Creating a self-serve frontend portal utilizing Databricks Apps to allow human sales managers to interactively tweak agent instructions, review flagged negotiations, and tune A/B parameters.
- **Enterprise IAM & RLS Governance**: Implementing strict Row Level Security (RLS) on Unity Catalog tables to restrict data access if an agent is only assigned to a particular regional segment.
