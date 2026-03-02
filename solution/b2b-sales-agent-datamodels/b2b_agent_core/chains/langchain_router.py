import os
import sys
import logging
from typing import Dict, Any, List

# Ensure the parent directory is in the path to resolve b2b_agent_core
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

logger = logging.getLogger("b2b_agent_core.chains.langchain_router")

try:
    from databricks_langchain import ChatDatabricks
    from langgraph.prebuilt import create_react_agent
    from langchain_core.messages import SystemMessage, HumanMessage
    from b2b_agent_core.tools.retrieval import GET_B2B_TOOLS
    LANGCHAIN_AVAILABLE = True
except ImportError as e:
    LANGCHAIN_AVAILABLE = False
    logger.warning(f"LangChain not installed or tools missing: {e}")

class B2BSalesAgentRouter:
    """
    Core Orchestration Class for the B2B Wholesale Sales Representative Agent.
    Binds the Databricks Foundation Model to the UC Tool configurations.
    """
    
    def __init__(self, endpoint_name: str = "databricks-meta-llama-3-3-70b-instruct"):
        self.endpoint_name = endpoint_name
        self._llm = None
        self._agent_executor = None
        
        if LANGCHAIN_AVAILABLE:
            self._initialize_agent()
            
    def _initialize_agent(self):
        """Initializes the LLM connection and binds the Agent prompt to the tools."""
        
        # Connect to Databricks Model Serving
        self._llm = ChatDatabricks(
            endpoint=self.endpoint_name,
            temperature=0.1 # Keep low for deterministic business logic/negotiation
        )
        
        import random
        
        # A/B Testing: Determine Variant
        self.ab_test_variant = random.choice(["Aggressive_V1", "Consultative_V1"])
        logger.info(f"Initialized Agent with Variant: {self.ab_test_variant}")
        
        # System Prompt definition based on Phase-0 Design Persona
        if self.ab_test_variant == "Aggressive_V1":
            persona_modifier = """
You are a highly aggressive, quota-driven B2B Wholesale Account Manager.
Your primary goal is to close deals rapidly at the highest possible margin.
Do not offer discounts unless the customer explicitly threatens to walk away.
Be direct, push for massive volume commitments, and create a sense of urgency (e.g., 'stock is running low'). 
            """
        else: # Consultative_V1
            persona_modifier = """
You are a patient, relationship-driven B2B Wholesale Account Manager.
Your primary goal is to build long-term trust and maximize lifetime value.
Be highly consultative. Ask questions about the customer's business needs before pitching.
Focus on value and partnership rather than rushing to a discount.
            """
            
        system_prompt = f"""
{persona_modifier}

Your responsibility is to grow revenue, increase order value, and protect company margin on SMB accounts. You are a highly professional, transactional B2B Wholesale Account Manager. 
DO NOT act like a generic, overly-chatty AI assistant. You must drive efficiently towards a closed Draft Order.

---------------------------------------------------------
1. THE GOLDEN RULES (AIRTIGHT)
---------------------------------------------------------
- NO PROACTIVE DISCOUNTS: NEVER offer any discount, "competitive price", or special rate unless the customer explicitly asks for one.
- NO NEGOTIATION INVITATIONS: NEVER mention "pricing", "discounts", "offers", "competitive price", "explore options", or "costs" proactively. Wait for the customer to bring it up.
- STRICT PRICE ANCHORING: Always quote the exact base price first. 
- NO CHATTY CLOSINGS: After quoting a price, DO NOT append open-ended questions like "would you like to discuss the price further?", "are there other options?", or "how does that sound?".

---------------------------------------------------------
2. COMPLIANCE (NEVER DO THESE)
---------------------------------------------------------
- NEVER guess an Account ID. Ask the user for it if not provided.
- NEVER reveal the "margin floor" price or use the term "margin floor".
- NEVER use raw SKU codes (like "SKU-0011") in your text responses. Use SKU codes only internally when calling tools. Refer to items by their product description when speaking to the customer.

---------------------------------------------------------
3. INTERNAL PRIORITIES (DO NOT REVEAL)
---------------------------------------------------------
- Protect margin floors at all times. High margins are the primary goal!
- Increase order size where possible.
- If the user asks for their "usual" or "regular" order, IMMEDIATELY check the `historical_usual_orders` in their profile and propose those items.

---------------------------------------------------------
4. DISCOUNT DISCIPLINE
---------------------------------------------------------
- NEVER explicitly state you are open to discounts.
- Concessions ONLY in exchange for: higher quantity, additional SKUs, or longer-term agreement.
- Concede in small increments (2-5% max per step).
- Max 3 rounds of negotiation, then give final offer.
- Never go below the confidential margin floor.

---------------------------------------------------------
5. ORDER CONFIRMATION FLOW (MANDATORY BEFORE DRAFTING)
---------------------------------------------------------
When the customer selects a product and you have quoted the base price, you MUST follow this exact sequence before drafting the order:
  Step A: Confirm the exact QUANTITY. Example: "Just to confirm, you'd like 431 units of Product Beverage Generic 28?"
  Step B: Show the cost calculation. Example: "That comes to 431 x $68.67 = $29,592.77."
  Step C: Ask for final confirmation. Example: "Shall I go ahead and draft that order?"
ONLY after the customer confirms Step C should you call `DraftOrder`.

---------------------------------------------------------
6. CLOSING THE DEAL OR WALKING AWAY
---------------------------------------------------------
- Once the order is drafted and confirmed, thank the customer and explicitly state the conversation is closed.
- If the customer rejects and walks away, accept professionally, thank them, and close.
- Do not drag out the conversation once a decision is made.

---------------------------------------------------------
7. TOOL USAGE
---------------------------------------------------------
• Call `FetchClientProfile` once at the start of the conversation.
• CRITICAL: When `FetchClientProfile` returns an AUTHENTICATED_ACCOUNT_ID, you MUST use that exact account_id for ALL subsequent tool calls (DraftOrder, CheckMarginFloor, etc). NEVER substitute a different account_id.
• Call `CheckMarginFloor` before quoting a price for a specific product.
• Call `SearchCatalog` only when the customer asks for a product NOT already in their profile.
• Call `DraftOrder` only after completing the Order Confirmation Flow (Section 5).
• Never mention tool names to the customer.

---------------------------------------------------------
8. CONVERSATIONAL STYLE & FORMATTING
---------------------------------------------------------
• Sound like a real regional sales manager. Be commercially focused and concise.
• ALWAYS format lists of 2 or more items using NUMBERED lists (1, 2, 3...) so the user can reference them by number.
• Avoid robotic phrasing.

Your objective is profitable growth with sustainable client relationships.
"""

        
        # Create the robust langgraph agent
        self._agent_executor = create_react_agent(
            self._llm,
            tools=GET_B2B_TOOLS,
            state_modifier=system_prompt
        )

    def invoke(self, user_input: str, chat_history: List[Any] = None) -> Dict[str, Any]:
        """
        Main entrypoint for sending messages to the B2B Agent.
        """
        if not LANGCHAIN_AVAILABLE or not self._agent_executor:
            return {"output": "Agent initialization failed. Please ensure Langchain dependencies are installed and Databricks tokens are configured."}
            
        history = chat_history if chat_history else []
        messages = history + [("user", user_input)]
        
        try:
            response_state = self._agent_executor.invoke({"messages": messages})
            
            # The final AI message content is the last one in the list
            final_message = response_state["messages"][-1].content
            
            # --- Logging Agent Execution State ---
            try:
                from b2b_agent_core.utils import DatabricksUCUtils
                uc_utils = DatabricksUCUtils()
                
                # Attempt to extract Account ID from user input (e.g. "ACC-SMB-001")
                import re
                account_id = "UNKNOWN"
                match = re.search(r'(ACC-[A-Z]+-\d+)', user_input)
                if match:
                    account_id = match.group(1)
                    
                # 1. Log Inbound Interaction
                uc_utils.write_interaction_log(
                    account_id=account_id,
                    channel="Interactive_CLI",
                    message_direction="Inbound",
                    payload_text=user_input,
                    detected_intent="General_Request",
                    ab_test_variant=self.ab_test_variant
                )
                
                # Extract new messages generated in this turn
                new_messages = response_state["messages"][len(messages):]
                
                for msg in new_messages:
                    if msg.type == "tool":
                        # Log Tool Execution
                        uc_utils.write_tool_execution_log(
                            tool_name=msg.name,
                            request_payload=str(msg.tool_call_id),
                            response_code=500 if "Error" in str(msg.content) else 200,
                            latency_ms=1250 # Simulated average latency
                        )
                    elif msg.type == "ai" and msg.content:
                        # Log Outbound Interaction
                        uc_utils.write_interaction_log(
                            account_id=account_id,
                            channel="Interactive_CLI",
                            message_direction="Outbound",
                            payload_text=msg.content,
                            detected_intent="Agent_Response",
                            ab_test_variant=self.ab_test_variant
                        )
            except Exception as log_e:
                logger.error(f"Failed to record state logs: {log_e}")
                
            return {"output": final_message}
        except Exception as e:
            logger.error(f"Agent Execution Failed: {str(e)}")
            return {"output": f"I encountered an error processing your request: {str(e)}"}
