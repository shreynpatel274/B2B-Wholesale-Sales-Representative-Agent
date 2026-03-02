import logging
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field
try:
    from langchain.tools import tool
except ImportError:
    # Dummy decorator if running locally without LangChain
    def tool(*args, **kwargs):
        def decorator(func):
            return func
        return decorator

from b2b_agent_core.utils import DatabricksUCUtils

logger = logging.getLogger("b2b_agent_core.tools.retrieval")

# Define our UC connection
uc_utils = DatabricksUCUtils()

# ==========================================
# Tool Schemas definition (Pydantic)
# ==========================================

class FetchClientProfileInput(BaseModel):
    account_id: Optional[str] = Field(None, description="The unique SMB identifier, e.g., 'ACC-SMB-001'")
    account_name: Optional[str] = Field(None, description="The name of the company, e.g., 'City Mart', or 'Valley Bistro'. Provide this if the user does not provide an exact account ID.")

class SearchCatalogInput(BaseModel):
    category: Optional[str] = Field(None, description="The category to search for, e.g., 'Beverage', 'Packaging', 'Consumables'")
    search_term: Optional[str] = Field(None, description="A keyword to search for in the product description")

class CheckMarginFloorInput(BaseModel):
    sku: str = Field(description="The product SKU code, e.g., 'COF-BEANS-01'")
    account_segment: str = Field(description="The segment of the account, e.g., 'T3-Hospitality'")

class FindSubstitutesInput(BaseModel):
    sku: str = Field(description="The product SKU code that is out of stock or requires replacement")
    dc_location: str = Field(description="The distribution center to check, e.g., 'DC-East'")

class DraftOrderInput(BaseModel):
    account_id: str = Field(description="The unique SMB identifier")
    skus: str = Field(description="Comma-separated list of SKUs to order")
    quantities: str = Field(description="Comma-separated list of quantities for each SKU")
    agreed_discounts: str = Field(description="Comma-separated list of agreed discount percentages, or 0.0")

class CheckNegotiationStateInput(BaseModel):
    account_id: str = Field(description="The unique SMB identifier to check state for")

class SubmitToERPInput(BaseModel):
    session_id: str = Field(description="The Session ID of the drafted order to submit")
    account_id: str = Field(description="The account ID placing the order")

class DraftContractTermInput(BaseModel):
    account_id: str = Field(description="The account ID to survey volume history for")
    sku: str = Field(description="The product SKU to propose a subscription term for")

# ==========================================
# Tool Implementations
# ==========================================

@tool("FetchClientProfile", args_schema=FetchClientProfileInput)
def fetch_client_profile(account_id: Optional[str] = None, account_name: Optional[str] = None) -> str:
    """
    Retrieves the granular client profile from the Gold Layer based on ID or Company Name.
    Crucial for personalizing conversations and understanding account health.
    """
    logger.info(f"Tool Executed: FetchClientProfile for id={account_id}, name={account_name}")
    
    if not account_id and not account_name:
        return "Error: You must provide either an account_id or an account_name."
    
    where_clause = f"a.account_id = '{account_id}'" if account_id else f"LOWER(a.account_name) LIKE LOWER('%{account_name}%')"
    
    query = f"""
    SELECT a.*, c.primary_contact_name, c.role, c.channel_preference, c.best_time_to_contact
    FROM {{catalog}}.{{schema}}.gold_account_master a
    JOIN {{catalog}}.{{schema}}.gold_contact_preferences c ON a.account_id = c.account_id
    WHERE {where_clause}
    LIMIT 1
    """
    
    try:
        df = uc_utils.execute_query(query)
        if df.empty:
            lookup_val = account_id if account_id else account_name
            return f"Error: Account matching '{lookup_val}' not found. Ask the user to clarify their company name."
            
        record = df.iloc[0].to_dict()
        real_account_id = record['account_id']
        
        # Now automatically fetch their Top 3 historical reorder patterns (usual orders)
        reorder_query = f"""
        SELECT p.sku, c.description, p.usual_qty, p.rhythm_type
        FROM {{catalog}}.{{schema}}.gold_reorder_patterns p
        JOIN {{catalog}}.{{schema}}.gold_product_catalog c ON p.sku = c.sku
        WHERE p.account_id = '{real_account_id}'
        ORDER BY p.usual_qty DESC
        LIMIT 3
        """
        try:
            reorder_df = uc_utils.execute_query(reorder_query)
            if not reorder_df.empty:
                record["historical_usual_orders"] = reorder_df.to_dict(orient='records')
            else:
                record["historical_usual_orders"] = "No usual order history found."
        except Exception as e:
            record["historical_usual_orders"] = f"Failed to load order history: {str(e)}"
        
        # Return the fully enriched profile to the LLM with the account_id prominently displayed
        return f"AUTHENTICATED_ACCOUNT_ID: {real_account_id}\nYou MUST use this exact account_id ({real_account_id}) for ALL subsequent tool calls (DraftOrder, CheckMarginFloor, etc).\nProfile: {str(record)}"
    except Exception as e:
        return f"Database query failed: {str(e)}"

@tool("SearchCatalog", args_schema=SearchCatalogInput)
def search_catalog(category: Optional[str] = None, search_term: Optional[str] = None) -> str:
    """
    Looks up products in the product catalog based on category or search terms.
    Use this to find actual SKUs and product descriptions for the customer.
    """
    logger.info(f"Tool Executed: SearchCatalog for category={category}, search_term={search_term}")
    
    where_clauses = []
    if category:
        clean_cat = category.replace("'", "").replace('"', '')
        where_clauses.append(f"LOWER(category) LIKE LOWER('%{clean_cat}%')")
    if search_term:
        clean_term = search_term.replace("'", "").replace('"', '')
        where_clauses.append(f"(LOWER(description) LIKE LOWER('%{clean_term}%') OR LOWER(sku) LIKE LOWER('%{clean_term}%'))")
        
    where_sql = " AND ".join(where_clauses)
    if not where_sql:
        where_sql = "1=1"
        
    query = f"""
    SELECT sku, description, category, brand_tier 
    FROM {{catalog}}.{{schema}}.gold_product_catalog
    WHERE {where_sql}
    LIMIT 10
    """
    
    try:
        df = uc_utils.execute_query(query)
        if df.empty:
            return "No products found matching the search criteria."
            
        records = df.to_dict(orient='records')
        return str(records)
    except Exception as e:
        return f"Database query failed: {str(e)}"

@tool("CheckMarginFloor", args_schema=CheckMarginFloorInput)
def check_margin_floor(sku: str, account_segment: str) -> str:
    """
    Validates the maximum allowable discount for a specific SKU and Account Segment.
    Returns the absolute margin floor price and the max discount percentage.
    """
    logger.info(f"Tool Executed: CheckMarginFloor for {sku} in {account_segment}")
    
    query = f"""
    SELECT base_price, margin_floor_price, max_discount_pct 
    FROM {{catalog}}.{{schema}}.gold_price_books
    WHERE sku = '{sku}' AND segment = '{account_segment}'
    """
    
    try:
        df = uc_utils.execute_query(query)
        if df.empty:
            return f"Error: No pricing guidelines found for {sku} in segment {account_segment}."
            
        record = df.iloc[0].to_dict()
        return str(record)
    except Exception as e:
        return f"Database query failed: {str(e)}"

@tool("FindSubstitutes", args_schema=FindSubstitutesInput)
def find_substitutes(sku: str, dc_location: str) -> str:
    """
    Look up alternative products if the requested SKU is out of stock.
    Returns available substitutes in the same product group alongside real-time ATP (Available To Promise) inventory.
    """
    logger.info(f"Tool Executed: FindSubstitutes for {sku} at {dc_location}")
    
    # 1. First find the substitute group ID
    group_query = f"""
    SELECT substitute_group_id FROM {{catalog}}.{{schema}}.gold_product_catalog
    WHERE sku = '{sku}'
    """
    
    try:
        group_df = uc_utils.execute_query(group_query)
        if group_df.empty:
            return f"Error: Product {sku} not found."
            
        sub_group_id = group_df.iloc[0]['substitute_group_id']
        
        # 2. Find all other SKUs in that group with active inventory
        avail_query = f"""
        SELECT p.sku, p.description, p.brand_tier, i.available_qty
        FROM {{catalog}}.{{schema}}.gold_product_catalog p
        JOIN {{catalog}}.{{schema}}.gold_inventory_atp i ON p.sku = i.sku
        WHERE p.substitute_group_id = '{sub_group_id}'
        AND i.dc_location = '{dc_location}'
        AND p.sku != '{sku}'
        AND i.available_qty > 0
        ORDER BY i.available_qty DESC
        LIMIT 3
        """
        
        avail_df = uc_utils.execute_query(avail_query)
        if avail_df.empty:
            return f"No suitable substitutes with available inventory found for {sku}."
            
        # Convert list of dictionaries to string
        records = avail_df.to_dict(orient='records')
        return str(records)
    except Exception as e:
        return f"Database query failed: {str(e)}"

@tool("DraftOrder", args_schema=DraftOrderInput)
def draft_order(account_id: str, skus: str, quantities: str, agreed_discounts: str) -> str:
    """
    Registers the final negotiation outcome into the control plane as Pending/Draft.
    This mimics submitting an order to the ERP system (MOCKED ENDPOINT).
    """
    logger.info(f"Tool Executed: DraftOrder for {account_id}")
    import uuid
    
    # Generate mock session/order ID
    session_id = str(uuid.uuid4())
    
    # Construct JSON payload representing the order
    import json
    sku_list = skus.split(",")
    qty_list = quantities.split(",")
    
    basket = [{"sku": s.strip(), "qty": q.strip()} for s, q in zip(sku_list, qty_list)]
    basket_json = json.dumps(basket)
    
    # Assuming agreed_discounts is the average or max discount offered
    discount_val = 0.0
    try:
        discount_val = float(agreed_discounts.split(",")[0])
    except:
        pass

    # Safely convert to avoid SQL injection on insert
    safe_basket = basket_json.replace("'", "''")
    # Escape curly braces so uc_utils.execute_query's .format() doesn't fail on the JSON String
    safe_basket = safe_basket.replace("{", "{{").replace("}", "}}")

    query = f"""
    INSERT INTO {{catalog}}.{{schema}}.control_negotiation_state_table 
    (session_id, account_id, status, current_basket_skus, current_discount_offered, turn_count, margin_floor_hit)
    VALUES ('{session_id}', '{account_id}', 'Draft', '{safe_basket}', {discount_val}, 1, false)
    """
    
    try:
        uc_utils.execute_query(query)
        
        # Log this automated agent decision
        uc_utils.write_audit_log(
            session_id=session_id,
            rationale="Client agreed to drafted terms.",
            tool_called="DraftOrder",
            policy_violation=False
        )
        
        return f"SUCCESS: Order successfully drafted. Reference Session ID: {session_id}. Inform the client that their order has been logged with our fulfillment team and they will receive an official invoice shortly."
    except Exception as e:
        logger.error(f"DraftOrder Failed: {str(e)}")
        return f"Error drafting order: {str(e)}"

@tool("CheckNegotiationState", args_schema=CheckNegotiationStateInput)
def check_negotiation_state(account_id: str) -> str:
    """
    Checks the current state of any active draft or negotiation for this account.
    Returns the current turn_count. Use this to determine if you've been negotiating too long.
    """
    logger.info(f"Tool Executed: CheckNegotiationState for {account_id}")
    
    query = f"""
    SELECT session_id, status, turn_count, current_discount_offered
    FROM {{catalog}}.{{schema}}.control_negotiation_state_table
    WHERE account_id = '{account_id}' AND status = 'Draft'
    ORDER BY session_id DESC LIMIT 1
    """
    
    try:
        df = uc_utils.execute_query(query)
        if df.empty:
            return "No active negotiations found. Turn count is 0."
            
        record = df.iloc[0].to_dict()
        return str(record)
    except Exception as e:
        return f"Database query failed: {str(e)}"

@tool("SubmitToERP", args_schema=SubmitToERPInput)
def submit_to_erp(session_id: str, account_id: str) -> str:
    """
    Submits a finalized draft order to the backend ERP system (e.g., SAP, Manhattan).
    Because this is an automated agent, all orders are queued in a Human-in-the-Loop (HITL) review state first.
    """
    logger.info(f"Tool Executed: SubmitToERP for session {session_id}")
    
    # In a real environment, we would securely fetch the API key from Databricks Secrets
    # e.g., api_key = dbutils.secrets.get(scope="b2b_agent_scope", key="erp_api_key")
    # headers = {"Authorization": f"Bearer {api_key}"}
    # requests.post("https://api.erp.example.com/orders", json=payload, headers=headers)
    
    # For Phase-0/1, we mock the REST call and update the control table to 'Pending_HITL'
    query = f"""
    UPDATE {{catalog}}.{{schema}}.control_negotiation_state_table
    SET status = 'Pending_HITL'
    WHERE session_id = '{session_id}' AND account_id = '{account_id}'
    """
    
    try:
        uc_utils.execute_query(query)
        
        # Log this automated agent decision
        uc_utils.write_audit_log(
            session_id=session_id,
            rationale=f"Agent requested ERP submission. Order flagged for HITL review using secure scopes.",
            tool_called="SubmitToERP",
            policy_violation=False
        )
        
        return f"SUCCESS: Order {session_id} has been queued for Final Human Review before ERP submission. Please inform the client."
    except Exception as e:
        logger.error(f"SubmitToERP Failed: {str(e)}")
        return f"Error submitting to ERP: {str(e)}"

@tool("DraftContractTerm", args_schema=DraftContractTermInput)
def draft_contract_term(account_id: str, sku: str) -> str:
    """
    Actively surveys volume history and returns a proposed bulk subscription term (6 or 12 months) for a given account and SKU.
    Use this to lock in recurring revenue when an account demonstrates consistent reorder rhythms.
    """
    logger.info(f"Tool Executed: DraftContractTerm for {account_id} and {sku}")
    
    # 1. Survey the volume history from the reorder patterns table
    query = f"""
    SELECT usual_qty, rhythm_type
    FROM {{catalog}}.{{schema}}.gold_reorder_patterns
    WHERE account_id = '{account_id}' AND sku = '{sku}'
    """
    
    try:
        df = uc_utils.execute_query(query)
        if df.empty:
            return f"No consistent reorder history found for {sku} to justify a contract."
            
        record = df.iloc[0].to_dict()
        qty = record.get("usual_qty", 0)
        rhythm = record.get("rhythm_type", "Unknown")
        
        # 2. Logic to propose terms based on historical volume
        if qty >= 500:
            proposal = f"PROPOSAL: 12-Month Subscription Contract at {qty} units per {rhythm}. Guaranteed 12% locked-in discount."
        elif qty >= 100:
            proposal = f"PROPOSAL: 6-Month Subscription Contract at {qty} units per {rhythm}. Guaranteed 8% locked-in discount."
        else:
            return f"Volume history ({qty} units per {rhythm}) is too low to justify a distinct contract. Standard spot pricing applies."
            
        # Log this automated agent decision
        uc_utils.write_audit_log(
            session_id="CONTRACT_DRAFT",
            rationale=f"Agent generated contract proposal based on volume history.",
            tool_called="DraftContractTerm",
            policy_violation=False
        )
        
        return proposal
    except Exception as e:
        logger.error(f"DraftContractTerm Failed: {str(e)}")
        return f"Error drafting contract term: {str(e)}"

# Collection of all tools for the Router
GET_B2B_TOOLS = [
    fetch_client_profile, 
    search_catalog,
    check_margin_floor, 
    check_negotiation_state,
    find_substitutes, 
    draft_order,
    submit_to_erp,
    draft_contract_term
]
