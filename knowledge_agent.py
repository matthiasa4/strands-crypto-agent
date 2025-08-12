from strands import Agent
from strands.tools.mcp.mcp_client import MCPClient
import os
from mcp import StdioServerParameters, stdio_client
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Check if API keys are loaded
notion_api_key = os.getenv(
    'NOTION_API_TOKEN')  # Changed from NOTION_API_KEY to NOTION_API_TOKEN
if not notion_api_key or notion_api_key == 'your_notion_api_key_here':
    print("ERROR: NOTION_API_TOKEN not found or not properly configured!")
    print("Please:")
    print("1. Create a .env file in this directory")
    print("2. Add: NOTION_API_TOKEN=your_actual_api_key")
    print("3. Get your API key from https://www.notion.so/my-integrations")
    exit(1)

perplexity_api_key = os.getenv('PERPLEXITY_API_TOKEN')
if not perplexity_api_key:
    print("ERROR: PERPLEXITY_API_TOKEN not found or not properly configured!")
    print("Please:")
    print("1. Add to your .env file: PERPLEXITY_API_TOKEN=your_actual_api_key")
    print("2. Get your API key from https://www.perplexity.ai/settings/api")
    exit(1)

print(f"✓ NOTION_API_TOKEN loaded: {notion_api_key}")
print(f"✓ PERPLEXITY_API_TOKEN loaded: {perplexity_api_key[:20]}...")


def create_notion_transport():
    return stdio_client(
        StdioServerParameters(command="npx",
                              args=["@suekou/mcp-notion-server"],
                              env={"NOTION_API_TOKEN": notion_api_key}))


def create_perplexity_transport():
    return stdio_client(
        StdioServerParameters(command="npx",
                              args=["server-perplexity-ask"],
                              env={"PERPLEXITY_API_KEY": perplexity_api_key}))


notion_mcp_client = MCPClient(transport_callable=create_notion_transport)
perplexity_mcp_client = MCPClient(
    transport_callable=create_perplexity_transport)

# Create an agent with MCP tools from both servers
with notion_mcp_client, perplexity_mcp_client:
    # Get the tools from both MCP servers
    notion_tools = notion_mcp_client.list_tools_sync()
    perplexity_tools = perplexity_mcp_client.list_tools_sync()

    # Combine tools from both servers
    all_tools = notion_tools + perplexity_tools

    print("Available Notion tools:", [tool.tool_name for tool in notion_tools])
    print("Available Perplexity tools:",
          [tool.tool_name for tool in perplexity_tools])
    print("Total tools available:", len(all_tools))

    # # Test Notion functionality
    # try:
    #     # Call the notion_search tool with the same parameters
    #     result = notion_mcp_client.call_tool_sync(tool_use_id="1",
    #                                               name="notion_search",
    #                                               arguments={
    #                                                   "query": "Reading",
    #                                                   "sort": {
    #                                                       "timestamp":
    #                                                       "last_edited_time",
    #                                                       "direction":
    #                                                       "ascending"
    #                                                   },
    #                                                   "filter": {
    #                                                       "property": "object",
    #                                                       "value": "database"
    #                                                   },
    #                                                   "page_size": 100
    #                                               })

    #     print("\n=== Notion MCP Tool Call Result ===")
    #     print(f"Tool: notion_search")
    #     print(f"Result: {result}")
    #     print("===================================\n")

    # except Exception as e:
    #     print(f"Error calling Notion MCP tool: {e}")
    #     print()

    # # Test Perplexity functionality
    # try:
    #     # Test a simple search query with Perplexity
    #     result = perplexity_mcp_client.call_tool_sync(
    #         tool_use_id="2",
    #         name="ask_perplexity",
    #         arguments={
    #             "query": "What are the latest AI developments in 2024?"
    #         })

    #     print("\n=== Perplexity MCP Tool Call Result ===")
    #     print(f"Tool: ask_perplexity")
    #     print(f"Query: What are the latest AI developments in 2024?")
    #     print(f"Result: {result}")
    #     print("======================================\n")

    # except Exception as e:
    #     print(f"Error calling Perplexity MCP tool: {e}")
    #     print()

    # Create an agent with tools from both servers
    agent = Agent(tools=all_tools)

    print("Multi-MCP Agent initialized with Notion and Perplexity tools!")
    print(
        "You can now chat with the agent. It can access both Notion and real-time web information."
    )
    print("Type 'quit' or 'exit' to stop.\n")

    while True:
        try:
            user_input = input("You: ").strip()

            if user_input.lower() in ['quit', 'exit', 'q']:
                print("Goodbye!")
                break

            if not user_input:
                continue

            print("Agent:", end=" ")
            response = agent(user_input)
            print(response)
            print()

        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except Exception as e:
            print(f"Error: {e}")
            print()
