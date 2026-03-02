# B2B Wholesale Sales Agent: Technical Architecture

## 1. Solution Architecture

The solution follows a multi-layered **Data Intelligence Architecture**. It separates the "Brain" (Databricks) from the "Vocal Cords" (Webhooks/Portals), ensuring enterprise-grade governance while remaining channel-agnostic.

![B2B Wholesale Sales Agent Component Architecture](./b2b_agent_architecture.png)

```mermaid
flowchart TD
    %% Integration Layer (The "Vocal Cords")
    subgraph L0[Customer Engagement Channels]
        PORTAL[("B2B Commerce Portal\n(Shopify/Magento widget)")]
        EMAIL[("Autonomous Email\n(SendGrid/O365)")]
        SMS[("SMS / WhatsApp\n(Twilio Webhooks)")]
    end

    %% Trigger Engine
    subgraph T0[Trigger Engine]
        T1[Scheduled Job:\nPeriodic Reorder Anomaly]
        T2[Rules Engine:\nDC Stock Clearance Promo]
    end

    %% Brain
    subgraph L2[Databricks Agent Environment]
        Orchestrator{Agent Router / Chain}
        Orchestrator --> |Retrieve Context| UC[(Unity Catalog Context Tables)]
        
        %% Model Layer (A/B Routing)
        Orchestrator <--> Routing[MLflow A/B Prompt Router]
        Routing <--> LLM[Databricks Model Serving\n(Llama 3 Instruct)]
        LLM -.-> |Decides next action| Tools
        
        %% Tools
        subgraph Tools Region
            Tools(Tool Registry)
            Tools --> Sub[Find Substitutes]
            Tools --> Pricing[Check Margin Floors & State]
            Tools --> Contract[Draft Contract Terms]
            Tools --> ERP[Submit ERP Order]
            
            %% Note for Mocking
            ERP -.-> Note1[[*MOCKED ENDPOINT*\nGated by HITL.]]
        end
        
        %% Guardrails
        Tools --> Validator[Deterministic Validators\nPolicy Engine]
        Validator --> |Approved| Action[Execute Tool]
        Validator --> |Violated| Fallback[Reject/HITL Hand-off]
        
        %% State & Feedback
        Action --> Audit[(Control Plane:\nAudit & State)]
        Audit -.-> FeedbackLoop((Automated\nFeedback Loop/Tuning)) --> Orchestrator
    end
    
    %% AI/BI & Data Foundation
    subgraph L1[Data Foundation & Telemetry (Unity Catalog)]
        B_ERP[("Bronze: ERP Orders\nCRM Accounts")]
        S_CLEAN[("Silver: Cleansed History")]
        G_MASTER[("Gold: Inventory ATP\nAccount Master")]
        
        B_ERP --> S_CLEAN --> G_MASTER
        G_MASTER --> UC
    end
    
    Audit --> DB_SQL[Databricks SQL / AI BI Dashboards]
    
    %% Connections
    L0 --> |REST API HTTP Request| Orchestrator
    T0 --> |Invoke Endpoint| Orchestrator
    Action --> ExternalERP((External ERP System\nSAP/Manhattan/Oracle))
```

### Key Components
1.  **Engagement Layer (Channels)**: The Databricks environment exposes a REST API that downstream consumer applications (Twilio for texting, Webhooks for Email flow, Javascript widgets for web portals) invoke.
2.  **Trigger Engine**: Proactive Databricks workflows that scan 'Gold' tables looking for anomalies. If an account is "due" to reorder, it wakes up the Agent automatically.
3.  **Intelligence Layer**: Powered by native Model Serving (e.g., Llama 3 70B). It uses an MLflow A/B Testing routing layer to dynamically insert different negotiation personas (Aggressive vs Consultative) to track conversion analytics.
4.  **Control Plane (Governance)**: A strict set of Unity Catalog tables (`control_interaction_log`, `control_tool_execution_log`, `control_negotiation_state_table`) that persist every step the agent takes. It serves as the memory mechanism for multi-turn conversations and the source of truth for telemetry dashboards.

## 2. Component Detail

### A. Data Engineering (Bootstrap)
*   **Pipeline**: `00_bootstrap`
*   **bronze / silver**: Assumes upstream data engineering passes cleaned ERP and CRM data.
*   **gold_tables**: Derives aggregates like `inventory_atp` (Available to Promise) and `reorder_patterns` to understand recurring temporal relationships between accounts and specific SKUs.

### B. Machine Learning & Agents (MLflow)
*   **Orchestration**: `langchain_router.py` acts as the traffic cop.
*   **Determinism Constraints**: The LLM is forbidden from hallucinating policy. It operates entirely off python tools (`b2b_agent_core/tools/retrieval.py`) executing safe, read-only SQL queries against Unity Catalog. 

### C. Dashboards & Telemetry (Databricks AI/BI)
*   **Capabilities**: Native SQL dashboards pull directly from the Control Plane tracking:
    *   Net-New Revenue Drafted.
    *   Average Discount Offered (Margin Impact).
    *   A/B Test Conversion splits.

## 3. Security & Governance
*   **Secret Scopes**: External API tokens (e.g., to the ERP system or Twilio) are entirely managed by Databricks `dbutils.secrets`, keeping credentials out of code.
*   **Audit**: All Agent actions, including the specific prompt variant used, the latency of the API, and the stringified response of the LLM are logged in `control_interaction_log` for complete SOX compliance and human review.
