# B2B Agent: Concepts & Capabilities Primer

**Target Audience:** VP of Sales, Revenue Operations, Digital Transformation Leads.  
**Goal:** Understand the *business problem* regarding the unmanaged "Long Tail" of wholesale accounts, and how this Agentic AI solution transforms them into a proactive revenue engine.

---

## Part 1: The Business Challenge (Why are we doing this?)

In B2B wholesale, distribution, and manufacturing, the classic Pareto Principle (80/20 rule) dominates logic. 20% of the enterprise clients generate 80% of the revenue. Because human sales representatives are expensive, they naturally focus entirely on wining and dining the top 20%.

This leaves the bottom 80% (the "Long Tail" of SMBs) suffering from three critical failures:

### 1. The "Reactive Ignorance" Problem
*   **The Problem:** The SMB account is theoretically "managed" by an inside sales rep with 500 other accounts. The only time the SMB orders is when they actively remember to log into your portal or call you.
*   **The Reality:** If your competitor runs a proactive email campaign, that SMB simply buys from them this week. You lose revenue through sheer friction.
*   **Our Solution:** **Autonomous Trigger Outreach**. The AI agent tracks the exact purchase rhythm. If Valley Wholesale buys cups every two weeks, on Day 13 the AI proactively texts them: *"Time to reorder cups. Draft the usual 20 cases?"*

### 2. The "Blank Check" Margin Leakage
*   **The Problem:** To save time on low-value accounts, sales reps often grant "blanket discounts" (e.g., flat 15% off) to get them off the phone quickly.
*   **The Reality:** You might give 15% off to an account on an item that was highly constrained in inventory, effectively losing margin on a product that would have sold at full price elsewhere.
*   **Our Solution:** **Deterministic Pricing Tools**. The AI negotiates *dynamically* per session. It executes a `CheckMarginFloor` tool against real-time Databricks inventory data. It will fight for every percentage point of margin automatically.

### 3. The "Channel Friction" Trap
*   **The Problem:** B2B companies spend millions building sophisticated web portals, but stockroom managers find it easier to text their sales rep. If the rep is busy, the text goes unanswered.
*   **Our Solution:** **Omnichannel Orchestration**. Provide the exact same Agentic AI experience whether the customer is chatting in a web widget, replying to an email thread, or sending a raw SMS message via Twilio.

---

## Part 2: Key Concepts Dictionary

*   **Turn Count**: The number of back-and-forth messages in a negotiation. Our Agent enforces a strict cap (e.g., max 3 turns) to prevent infinite loops and ensure it walks away if margins aren't met.
*   **A/B Testing Variants**: Routing different subsets of customers to different "Personas" of the agent. 
    *   *Aggressive*: Optimized for immediate transaction and maximum margin.
    *   *Consultative*: Optimized for LTV (Lifetime Value), asking questions and offering volume discounts proactively.
*   **HITL (Human-in-the-loop)**: The agent has permission to negotiate and draft the order, but the actual `SubmitToERP` action requires a human sales manager to click "Approve" before inventory is committed.

---

## Part 3: A "Day in the Life" (User Journey)

### 8:00 AM: The Trigger
The Databricks workflow completes its morning job scanning `gold_reorder_patterns`. It identifies that **Valley Wholesale** is 4 days overdue for their monthly bulk paper order. The workflow automatically pings the Agent Endpoint.

### 8:05 AM: Autonomous Outreach (Email/SMS)
The agent synthesizes a personalized email (or SMS) based on the account profile:
*"Hi Mike, noticed you might be running low on standard bulk paper based on your usual monthly cadence. I also see we have a promotion running on Premium Stock. Want me to draft an order blending both to get you an extra 5% off?"*

### 10:30 AM: The Customer Replies
Mike replies from his phone: *"Can't afford Premium right now. Just give me 50 cases of standard. But Competitor Y is offering them at $8/case. Can you match?"*

### 10:31 AM: Agent Evaluation & Tool Execution
The email is routed via Webhook back to the Databricks Agent. 
1. The Agent invokes `CheckMarginFloor` for standard paper. Databricks SQL responds that the absolute floor price is $8.20. 
2. The Agent cannot breach the floor. It replies: *"I can go down to $8.20/case, but if you buy 60 cases instead of 50, I can waive the freight fee."*

### 11:00 AM: Agreement & Draft
Mike replies: *"Deal."*
The Agent executes the `DraftOrder` tool. It creates a record in `control_negotiation_state_table` marked as `Pending_HITL`.

### 1:00 PM: The Copilot Mode (Human Review)
Sarah, the Sales Director, logs into her Databricks AI Apps dashboard. She sees 40 orders drafted autonomously this morning. She reviews Valley Wholesale's negotiation logs. Satisfied, she clicks "Approve." The order is seamlessly pushed via API into SAP/Manhattan to execute. 

### Result
Zero human sales rep intervention required. Higher margin protected. The customer feels proactively serviced. Revenue is guaranteed.
