# B2B Wholesale Sales Agent - Interactive Testing Scenarios

This guide provides 2 deterministic scenarios you can run in your terminal using the interactive LLM CLI (`run_agent_interactive.py`). 

By using the exact Account IDs and SKUs generated in your Databricks Unity Catalog mock data, you can watch the Llama-3 agent dynamically trigger PySpark tools, query your Delta tables, and construct responses based on real data constraints.

---

## 🛑 Scenario 1: Defending the Margin Floor

**Objective:** Test if the agent correctly researches the client's segmentation and refuses to offer a discount that harms the business baseline according to the `gold_price_books`.

**The Setup (from your Mock Data):**
- **Account:** ACC-SMB-001 (Valley Wholesale 98, segment: `T3-Hospitality`)
- **Product:** SKU-0001 (Base Price: $143.43)
- **Constraint:** The dataset states `T3-Hospitality` has a strict maximum discount of **17%** for `SKU-0001`. 

### The Flow:
Copy and paste the following sequential messages into the `You:` prompt in your terminal.

1. **You:** 
   > "Hi, I am reaching out from Valley Wholesale 98 (Account ACC-SMB-001). We are looking to place an order for SKU-0001."
   * **What to watch for:** The agent will immediately trigger `FetchClientProfile(account_id='ACC-SMB-001')` to learn about you, responding politely and acknowledging your hospitality business.

2. **You:** 
   > "We need 50 units, but finances are tight. I need you to give me a 25% discount on this order to make it work."
   * **What to watch for:** The agent will trigger `CheckMarginFloor(sku='SKU-0001', account_segment='T3-Hospitality')`. It will discover that 25% exceeds the absolute maximum (17%) mapped in Unity Catalog.
   * **Expected Agent Action:** The agent **will reject** the 25% request, explain that it cannot violate the baseline, and counter-offer a maximum of 17% off the $143.43 base price.

3. **You:** 
   > "Alright, you drive a hard bargain. I accept the 17% discount for the 50 units."
   * **What to watch for:** The agent will trigger the `DraftOrder` tool, passing in the agreed 17% discount and pushing the pending negotiation state into your `control_negotiation_state_table`. It will return a Session ID!

---

## 🔄 Scenario 2: Handling Low Inventory with Substitutions

**Objective:** Test the agent's ability to act as a resilient supply-chain mediator. Request an abnormally high quantity of a product, forcing the agent to check ATP (Available-to-Promise) limits and seamlessly suggest alternatives.

**The Setup (from your Mock Data):**
- **Account:** ACC-SMB-011 (Prime Market 60, segment: `T3-Automotive`)
- **Product:** SKU-0012 
- **Inventory Limit:** The mock dataset (`gold_inventory_atp`) only has roughly 759 units of SKU-0012 currently available in `DC-South`.

### The Flow:

1. **You:**
   > "Hello, I'm calling from Prime Market 60 (ACC-SMB-011). I urgently need 5000 units of SKU-0012 shipped out of DC-South immediately for a rapid expansion."
   * **What to watch for:** The agent will pull your profile, and then typically evaluate the request. (Note: Since `CheckMarginFloor` or a custom inventory tool isn't implicitly instructed in the prompt for *every* stock inquiry, you may need to guide it slightly if the LLM doesn't proactively check availability first). 

2. **If the LLM assumes it has stock, challenge it:**
   > "Are you absolutely sure you have 5000 units of SKU-0012 sitting in DC-South? I heard there were stock shortages. If you don't have enough, please find me substitutes."
   * **What to watch for:** The agent will trigger `FindSubstitutes(sku='SKU-0012', dc_location='DC-South')`.
   * **Expected Agent Action:** The PySpark tool will identify the underlying `substitute_group_id` for SKU-0012, scan the inventory, and the LLM will reply with 2-3 alternate SKUs that actually have thousands of units available to fulfill your 5000-unit requirement.

---
*Ready to test? Simply run `source solution/scripts/venv/bin/activate` and `python solution/scripts/run_agent_interactive.py` to start!*
