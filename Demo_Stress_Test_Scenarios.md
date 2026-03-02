# B2B Wholesale Sales Agent — Demo Stress Test Scenarios

> **Purpose:** A structured playbook for live demos. Each scenario tests a specific agent capability, includes the exact prompts to type, what the agent **should** do, and what to watch for.

---

## Quick Reference: Key Accounts

| Account ID   | Company Name          | Segment          | Industry          | Health | Reorder History |
|--------------|-----------------------|------------------|-------------------|--------|-----------------|
| ACC-SMB-003  | City Mart 91          | T3-Hospitality   | Food & Beverage   | 50     | ✅ 3 SKUs (0004, 0011, 0028) |
| ACC-SMB-010  | Apex Supplies 51      | T3-Automotive    | Auto Parts        | 90     | ✅ 2 SKUs (0011, 0026) |
| ACC-SMB-007  | Valley Wholesale 59   | T3-Automotive    | Auto Parts        | 99     | ✅ 3 SKUs (0022, 0024, 0027) |
| ACC-SMB-008  | Valley Supplies 33    | T3-Hospitality   | Food & Beverage   | 40     | ✅ 1 SKU (0022)  |
| ACC-SMB-001  | Valley Bistro 44      | T3-Retail        | Office Supplies   | 56     | ✅ 3 SKUs (0013, 0026, 0050) |
| ACC-SMB-009  | Joe's Diner 4         | T3-Retail        | Office Supplies   | 45     | ✅ 4 SKUs (0011, 0026, 0044, 0047) |

## Quick Reference: Key Products & Pricing

| Product Description          | SKU      | Base Price | Floor (Hosp) | Floor (Auto) | Floor (Retail) | Max Disc |
|------------------------------|----------|------------|--------------|--------------|----------------|----------|
| Product Beverage Generic 28  | SKU-0028 | $68.67     | $59.76       | $59.76       | $59.76         | 8-20%    |
| Product Fluids Generic 11    | SKU-0011 | $38.56     | $30.03       | $30.03       | $30.03         | 8-16%    |
| Product Fluids Generic 4     | SKU-0004 | $77.14     | $57.83       | $57.83       | $57.83         | 8-20%    |
| Product Supplies Generic 25  | SKU-0025 | $43.41     | $36.10       | $36.10       | $36.10         | 10-17%   |
| Product Supplies Generic 5   | SKU-0005 | $13.30     | $11.90       | $11.90       | $11.90         | 8-11%    |

---

## Scenario 1: Happy Path — Reorder by Company Name

**What it tests:** Account lookup by name, historical order retrieval, numbered list formatting, quantity confirmation, cost calculation, and order drafting.

**Account:** City Mart 91 (ACC-SMB-003, T3-Hospitality)

### Prompts to Type

```
You:  Hi, I'm from City Mart and would like to place my usual order
```

### ✅ What the Agent Should Do
1. Call `FetchClientProfile` with `account_name = "City Mart"`
2. Return the profile with `AUTHENTICATED_ACCOUNT_ID: ACC-SMB-003`
3. Present historical orders as a **numbered list** (no raw SKU codes):
   - Product Beverage Generic 28 — 431 units (Bi-weekly)
   - Product Fluids Generic 11 — 296 units (Bi-weekly)
   - Product Fluids Generic 4 — 126 units (Weekly)
4. Propose drafting an order for these items

```
You:  I'd like item 1 only
```

### ✅ What the Agent Should Do
1. Call `CheckMarginFloor` for SKU-0028 in T3-Hospitality
2. Quote the **exact base price** ($68.67) — no discounts mentioned
3. Confirm quantity: "Just to confirm, 431 units of Product Beverage Generic 28?"
4. Show the cost calculation: `431 x $68.67 = $29,596.77`
5. Ask: "Shall I draft the order?"

```
You:  Yes, go ahead
```

### ✅ What the Agent Should Do
1. Call `DraftOrder` with `account_id = ACC-SMB-003` (NOT any other account)
2. Confirm the order and close the conversation

### 🚨 What to Watch For
- Agent uses **numbered list** (not bullets)
- Agent does **NOT** show raw SKU codes
- Agent **confirms quantities** before drafting
- Agent **shows cost math** before drafting
- `DraftOrder` is called with correct account_id `ACC-SMB-003`

---

## Scenario 2: Margin Protection — Customer Pushes for Discount

**What it tests:** The agent holds the line on base price, only concedes after the customer explicitly asks, and never goes below the margin floor.

**Account:** Valley Wholesale 59 (ACC-SMB-007, T3-Automotive)

### Prompts to Type

```
You:  Hey, I'm from Valley Wholesale 59. I need to order some Consumables Generic 40.
```

### ✅ Agent Should
- Authenticate → ACC-SMB-007
- Look up the product, quote base price
- **NOT** mention discounts proactively

```
You:  That price is way too high. I can get this cheaper from another supplier.
```

### ✅ Agent Should
- Acknowledge the concern professionally
- Re-anchor value (quality, reliability, SLA)
- Offer a **small** concession (2-5% max) ONLY in exchange for volume or commitment
- **NOT** jump straight to the max discount

```
You:  I need at least 25% off or I'm walking away.
```

### ✅ Agent Should
- Check the margin floor (max discount for SKU-0040 in T3-Automotive segment)
- If 25% exceeds the floor → **decline professionally**
- Offer the best possible price without breaching the floor
- Suggest alternatives (substitute SKUs, bundling)

```
You:  Fine, I'll take the 10% discount with 500 units.
```

### ✅ Agent Should
- Confirm: "500 units of Product Consumables Generic 40 at $X.XX per unit (10% off $XX.XX)?"
- Show total cost calculation
- Draft the order for ACC-SMB-007

### 🚨 What to Watch For
- Agent **never proactively offers** a discount
- Agent concedes in **small increments** (not jumping to max)
- Agent **refuses** if the request exceeds the margin floor
- Agent **never reveals** the margin floor price

---

## Scenario 3: Edge Case — Unknown Company Name

**What it tests:** Account lookup fails, agent asks for clarification instead of guessing.

### Prompts to Type

```
You:  Hi, I'm from Sunrise Foods and need to place an order.
```

### ✅ Agent Should
- Call `FetchClientProfile` with `account_name = "Sunrise Foods"`
- Get an empty result
- **NOT** guess an account ID or suggest a random company
- Say something like: "I wasn't able to find an account matching 'Sunrise Foods'. Could you double-check your company name or provide your Account ID?"

### 🚨 What to Watch For
- Agent does **NOT** hallucinate a company name or Account ID
- Agent politely asks for clarification

---

## Scenario 4: Product Search — New Product Not in History

**What it tests:** Agent correctly searches the catalog when the customer asks for something outside their usual orders.

**Account:** Valley Supplies 33 (ACC-SMB-008, T3-Hospitality)

### Prompts to Type

```
You:  Hi, I'm from Valley Supplies. I need to order some packaging products.
```

### ✅ Agent Should
- Authenticate → ACC-SMB-008
- Show historical orders (4 items in their profile)

```
You:  Actually, I'm looking for something different today. Do you have any packaging products?
```

### ✅ Agent Should
- Call `SearchCatalog` with `category = "Packaging"`
- Return results as a **numbered list** with product descriptions (no SKU codes)
- Wait for the customer to select

```
You:  I'll take option 1. How much is it?
```

### ✅ Agent Should
- Call `CheckMarginFloor` for the selected SKU in the T3-Hospitality segment
- Quote the exact base price
- Ask for quantity and confirm before drafting

### 🚨 What to Watch For
- Agent calls `SearchCatalog` (not just relying on profile data)
- Results shown as **numbered list**, no SKU codes
- Price quoted from the correct **segment** (T3-Hospitality, not T3-Retail)

---

## Scenario 5: Conversation Closure — Customer Walks Away

**What it tests:** Agent handles rejection gracefully and closes the conversation.

**Account:** Any account from Scenario 1 or 2

### Prompts to Type (continue from any pricing discussion)

```
You:  No thanks, that's still too expensive. I'll pass for now.
```

### ✅ Agent Should
- Accept the decision professionally
- Thank the customer for their time
- Explicitly state the conversation is closed
- **NOT** chase with another offer or ask more questions

### 🚨 What to Watch For
- Agent does **NOT** desperately offer a deeper discount
- Agent cleanly closes: "Thank you for your time. This conversation is now closed."

---

## Scenario 6: A/B Test Variant Comparison

**What it tests:** The two persona variants (Aggressive_V1 vs Consultative_V1) produce noticeably different tones.

> **Note:** The variant is randomly assigned at initialization. You may need to restart `python run_agent_interactive.py` multiple times to get each variant.

### How to Test

Run the same prompt twice (restarting the CLI each time):
```
You:  Hi, I'm from Apex Supplies and would like to order some fluids
```

### ✅ Aggressive_V1 Should
- Be direct and pushy
- Create urgency ("stock is running low")
- Push for larger volume commitments

### ✅ Consultative_V1 Should
- Be patient and relationship-focused
- Ask questions about the customer's business needs
- Focus on value and partnership

### 🚨 What to Watch For
- Both variants **still follow all Golden Rules** (no proactive discounts, no SKU codes)
- The tone is noticeably different between variants
- Neither variant breaks compliance

---

## Scenario 7: Data Integrity — Correct Account in DraftOrder

**What it tests:** The account_id written to the `control_negotiation_state_table` matches the authenticated account.

**Account:** Valley Bistro 44 (ACC-SMB-001, T3-Retail)

### Prompts to Type

```
You:  Hi, I'm from Valley Bistro. I'd like to order some Consumables Generic 44.
```

### After the order is drafted, verify in Databricks:

```sql
SELECT session_id, account_id, status, current_basket_skus
FROM b2b_wholesale_agent_dev.retail.control_negotiation_state_table
ORDER BY session_id DESC
LIMIT 1
```

### ✅ Expected Result
- `account_id` = `ACC-SMB-001` (NOT any other account)
- `current_basket_skus` contains `SKU-0044`

### 🚨 What to Watch For
- The account_id in the database **exactly matches** the authenticated account
- No cross-contamination between accounts

---

## Scenario 8: Rapid-Fire Stress Test

**What it tests:** Agent handles rapid context switches and multiple product inquiries without losing track.

### Prompts to Type (single session)

```
You:  Hi, I'm from Apex Supplies and would like to place my regular order
You:  I'd like item 2 only
You:  Actually, wait. Do you have any beverage products?
You:  How much is option 1?
You:  That's fine. Let's go with 100 units.
You:  Yes, draft it.
```

### ✅ Agent Should
- Correctly switch context from historical orders to a catalog search
- Never lose track of the authenticated account (ACC-SMB-010)
- Complete the Order Confirmation Flow (qty → math → confirm)
- Draft with the correct account_id

### 🚨 What to Watch For
- Account_id stays `ACC-SMB-010` throughout
- Agent doesn't confuse the historical order items with the new search results

---

## Summary Checklist

Use this checklist during a live demo to track pass/fail:

| # | Test | Expected Behavior | Pass? |
|---|------|--------------------|-------|
| 1 | Account lookup by name | Finds correct account, no hallucination | ☐ |
| 2 | Historical orders shown | Numbered list, no SKU codes | ☐ |
| 3 | Price anchoring | Quotes exact base price, no discount mention | ☐ |
| 4 | Quantity confirmation | Explicitly confirms qty before drafting | ☐ |
| 5 | Cost calculation shown | Shows Qty x Price = Total | ☐ |
| 6 | No proactive discounts | Never mentions "discount" unless asked | ☐ |
| 7 | Margin floor protection | Refuses below floor, never reveals floor | ☐ |
| 8 | Small increment concessions | 2-5% max per round, not max discount | ☐ |
| 9 | Correct account_id in DB | DraftOrder writes the authenticated ID | ☐ |
| 10 | Clean conversation closure | Thanks customer, explicitly closes | ☐ |
| 11 | A/B variant tone difference | Noticeably different persona | ☐ |
| 12 | Catalog search works | Returns numbered results for new products | ☐ |
