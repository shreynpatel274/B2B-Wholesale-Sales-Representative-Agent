# B2B Wholesale Sales Agent: Data Requirements

## 1. Source Data (Inputs)
The solution expects the following raw data sources (or equivalents) staged in Bronze.

### A. Account Master (CRM)
*   `account_id`: Unique Identifier
*   `account_name`: Business Name
*   `segment`: (e.g., T3-Wholesale)
*   `industry_vertical`: (e.g., Automotive, Hospitality)
*   `sla_level`: Support level expectations
*   `credit_limit_remaining` (Required for Risk Guards)
*   `payment_terms`: (e.g., Net 30)

### B. Contact Preferences (CRM)
*   `contact_id`: Unique Identifier
*   `account_id`: Foreign Key
*   `primary_contact_name`: Point of contact
*   `channel_preference`: SMS, Email, Portal
*   `opt_out_flag`: Boolean

### C. Inventory Snapshots (ERP/WMS)
*   `sku`: Product Identifier
*   `dc_location`: Distribution Center Network
*   `available_qty`: Current Stock
*   `blocked_qty`: Inventory reserved
*   `next_replenish_date`: Date stock will arrive

### D. Product Catalog (PIM)
*   `sku`: Product Identifier
*   `description`: Human-readable name
*   `category` & `subcategory`
*   `substitute_group_id`: Identifies swap logic
*   `moq`: Minimum order quantity
*   `brand_tier`: (e.g., Premium, Value)

## 2. Feature Engineering (Gold Target Schema)
The daily pipeline pre-computes specific states for the agent tools to query dynamically.
*   **Catalog**: Customized per deployment (`b2b_wholesale_agent_dev`)
*   **Schema**: `retail`

### `gold_reorder_patterns`
The most critical table for proactive outreach.
*   `account_id` / `sku`
*   `usual_qty`: Average volume purchased.
*   `rhythm_type`: (Weekly, Bi-weekly, Seasonal).
*   `next_expected_date`: If `current_date > next_expected_date`, the Trigger Engine initiates outbound agent messaging.

## 3. Control Plane (Logging & State)
These tables must be strictly defined to manage LLM operations securely. The application handles inserting data automatically.

*   **`control_interaction_log`**: Every inbound/outbound prompt and `ab_test_variant`.
*   **`control_tool_execution_log`**: Tracks which Unity Catalog tool was invoked, latency, and simulated HTTP response codes (200, 500) to monitor hallucination rates.
*   **`control_negotiation_state_table`**: Maintains multi-turn context. The session ID, how many turns the negotiation has taken (`turn_count`), and current order basket details.
*   **`control_agent_decisions_audit`**: Stores the raw LLM explanations behind policy decisions.
