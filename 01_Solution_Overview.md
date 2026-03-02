# B2B Wholesale Sales Agent: Solution Overview

## 1. Introduction
This accelerator provides a Data & AI framework for automating B2B sales and account management. It answers the question: *"How can we proactively engage our thousands of SMB clients to drive volume, protect margin, and prevent churn without hiring more human reps?"*

## 2. End-to-End Real World Flow
While Databricks operates as the heavily governed "brain" behind the scenes, B2B customers and internal teams interact with the agent through standard channels:

*   **The "Conversational Commerce" Widget (B2B Portal)**: Buyers log into their standard wholesale portal (e.g., Shopify B2B). A chat widget initiates: *"Hi Valley Wholesale, you usually order 100 cases of Beverage X on Tuesdays. Should I draft that order for you?"*
*   **Autonomous Email Inbox**: Customers email `sales@distributor.com` asking for bulk paper pricing. The Databricks endpoint reads the unstructured email, executes pricing tools, and autonomously replies with a margin-protected quote.
*   **SMS / WhatsApp (Text-to-Order)**: A buyer in a stockroom texts *"Out of SKU-123, send a replacement"*. A Twilio webhook hits Databricks. The agent finds an in-stock substitute and texts back confirming the order draft.
*   **The "Copilot" Mode (Internal UI)**: Human sales managers use a Databricks Apps UI to govern the agent. They see a dashboard of 50 accounts the agent recommends reaching out to, along with pre-calculated, AI-drafted emails. The human simply clicks "Approve."

## 3. Data Foundation (Medallion Architecture)
*   **Bronze**: Raw ingestion of ERP Orders, CRM Account data, and external Comms.
*   **Silver**: Cleaned and joined histories.
*   **Gold**: Business-ready aggregates (e.g., `account_master`, `product_catalog`, `inventory_atp`).
*   **Control Plane**: Strict audit tables tracking every LLM decision, interaction, and multi-turn negotiation state.

## 4. Agent Intelligence & Orchestration
*   **Model Serving**: Powered by Llama 3 (or equivalent) hosted natively on Databricks.
*   **A/B Testing Engine**: The orchestrator (`langchain_router.py`) pseudo-randomly assigns a persona (Aggressive vs Consultative) giving Marketing teams real data on which prompts convert best.
*   **LangGraph State**: The agent loops through "Thought -> Action -> Observation" cycles, querying Unity Catalog dynamically before answering the user.

## 5. Tooling Constraints
The LLM does not hallucinate policy. It relies on strict Python functions:
*   `FetchClientProfile`
*   `CheckMarginFloor`
*   `FindSubstitutes`
*   `DraftOrder` (writes back to `control_negotiation_state_table`)

## 6. Execution & Deployment
The project is structured as a **Databricks Asset Bundle (DAB)**. By running `databricks bundle deploy`, the entire environment—from data ingestion pipelines, schema creation, to the Model Serving REST Endpoint—deploys as a unified artifact.
