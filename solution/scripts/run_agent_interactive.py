import os
import sys

# Add the bundle directory to sys.path so it can find b2b_agent_core
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'b2b-sales-agent-datamodels'))

from b2b_agent_core.chains.langchain_router import B2BSalesAgentRouter

print("="*60)
print("🤖 B2B Wholesale Sales Agent - Interactive CLI 🤖")
print("="*60)
print("Initializing LangChain, Databricks LLM, and Unity Catalog Tools...")

try:
    # Auto-detect custom profile from config if ENV is missing
    if not os.environ.get("DATABRICKS_CONFIG_PROFILE"):
        import configparser
        cfg_path = os.path.expanduser("~/.databrickscfg")
        if os.path.exists(cfg_path):
            parser = configparser.ConfigParser()
            parser.read(cfg_path)
            sections = parser.sections()
            if sections and "DEFAULT" not in sections:
                os.environ["DATABRICKS_CONFIG_PROFILE"] = sections[0]

    # Initialize the core router
    import databricks.sdk as sdk
    config = sdk.core.Config()
    if not config.host:
         raise ValueError("No Databricks Host found in ~/.databrickscfg")
    agent_router = B2BSalesAgentRouter()
except Exception as e:
    print(f"\n❌ Error Initializing Agent: {str(e)}")
    print("Please ensure your ~/.databrickscfg has a valid profile, or export DATABRICKS_CONFIG_PROFILE.")
    sys.exit(1)

print("\n✅ Initialization Successful! Connecting to Llama 3 on Databricks.")
print("The agent has full access to the Mock Data in Unity Catalog.")
print("Type 'exit' or 'quit' to end the session.\n")
print("-" * 60)

# Memory for multi-turn conversations
chat_history = []

while True:
    try:
        user_input = input("\nYou: ")
        if not user_input.strip():
            continue
            
        if user_input.lower() in ["exit", "quit", "q"]:
            print("Session ended. Goodbye!")
            break
            
        print("\n⏳ Agent is thinking... (invoking tools if necessary)")
        
        # Invoke the LangChain agent
        response = agent_router.invoke(user_input=user_input, chat_history=chat_history)
        
        # Extract the final output string from the response dict
        agent_reply = response.get("output", "No response generated.")
        print(f"\n🎯 Agent: {agent_reply}")
        
        # Append to localized chat history to maintain conversational state
        chat_history.append(("human", user_input))
        chat_history.append(("ai", agent_reply))
        
    except KeyboardInterrupt:
        print("\nSession ended by user.")
        break
    except Exception as e:
        print(f"\n❌ An error occurred during execution: {str(e)}")
