import os

from dotenv import load_dotenv
from mcp import StdioServerParameters, stdio_client
from strands import Agent
from strands.telemetry import StrandsTelemetry
from strands.tools.mcp.mcp_client import MCPClient

strands_telemetry = StrandsTelemetry().setup_otlp_exporter()


def run_knowledge_agent_once(prompt: str) -> str:
    """Run the knowledge agent once with a given prompt and return the response as string.

    Sets up Notion and Perplexity MCP clients, composes their tools, and invokes a Strands Agent.
    Returns a user-friendly error string if required environment variables are missing.
    """
    load_dotenv()

    notion_api_key = os.getenv('NOTION_API_TOKEN')
    perplexity_api_key = os.getenv('PERPLEXITY_API_TOKEN')

    if not notion_api_key:
        return (
            "Knowledge agent error: NOTION_API_TOKEN is not configured. "
            "Create a .env with NOTION_API_TOKEN or export it in the environment."
        )
    if not perplexity_api_key:
        return (
            "Knowledge agent error: PERPLEXITY_API_TOKEN is not configured. "
            "Add PERPLEXITY_API_TOKEN to .env or export it in the environment."
        )

    def create_notion_transport():
        return stdio_client(
            StdioServerParameters(
                command="npx",
                args=["@suekou/mcp-notion-server"],
                env={"NOTION_API_TOKEN": notion_api_key},
            )
        )

    def create_perplexity_transport():
        return stdio_client(
            StdioServerParameters(
                command="npx",
                args=["server-perplexity-ask"],
                env={"PERPLEXITY_API_KEY": perplexity_api_key},
            )
        )

    notion_mcp_client = MCPClient(transport_callable=create_notion_transport)
    perplexity_mcp_client = MCPClient(transport_callable=create_perplexity_transport)

    with notion_mcp_client, perplexity_mcp_client:
        notion_tools = notion_mcp_client.list_tools_sync()
        perplexity_tools = perplexity_mcp_client.list_tools_sync()
        all_tools = notion_tools + perplexity_tools

        agent = Agent(tools=all_tools)
        response = agent(prompt)
        return str(response)


def main():
    load_dotenv()

    notion_api_key = os.getenv('NOTION_API_TOKEN')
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

    with notion_mcp_client, perplexity_mcp_client:
        notion_tools = notion_mcp_client.list_tools_sync()
        perplexity_tools = perplexity_mcp_client.list_tools_sync()
        all_tools = notion_tools + perplexity_tools

        print("Available Notion tools:", [tool.tool_name for tool in notion_tools])
        print("Available Perplexity tools:",
              [tool.tool_name for tool in perplexity_tools])
        print("Total tools available:", len(all_tools))

        agent = Agent(tools=all_tools)

        print("Multi-MCP Agent initialized with Notion and Perplexity tools!")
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


if __name__ == "__main__":
    main()


