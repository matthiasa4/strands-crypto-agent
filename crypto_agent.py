import asyncio
import os
from strands import Agent
from strands.tools.mcp.mcp_client import MCPClient
from mcp.client.sse import sse_client
from bedrock_agentcore.runtime import BedrockAgentCoreApp

print("Initializing Crypto Agent with CoinGecko MCP Server...")

# Configuration
MCP_SSE_URL = "https://mcp.api.coingecko.com/sse"
TOKEN = os.environ.get("COINGECKO_API_TOKEN")


def create_coingecko_transport():
    """Create SSE transport for CoinGecko remote MCP server with optional auth."""
    headers = {}
    if TOKEN:
        headers["x-cg-demo-api-key"] = TOKEN

    return sse_client(
        MCP_SSE_URL,
        headers=headers,
        timeout=60,
        sse_read_timeout=60 * 60 * 24,
    )


# Create MCP client for CoinGecko
coingecko_mcp_client = MCPClient(transport_callable=create_coingecko_transport)

# AgentCore app
app = BedrockAgentCoreApp()

SYSTEM_PROMPT = os.environ.get(
    "SYSTEM_PROMPT",
    (
        "You are a crypto assistant. When the request involves price history, time ranges, or symbol comparisons, "
        "use the chart_render tool to generate a single clear chart with appropriate labels and ranges. "
        "Include exactly one HTML block from the tool output in your final message so the UI can render the chart. "
        "If a chart is not useful, answer concisely."
    ),
)


@app.entrypoint
def main(payload):
    """AgentCore entrypoint: invoke the crypto agent using MCP tools.

    Expected payload keys:
    - "prompt": user message (preferred)
    - "user_input": alternative key supported for compatibility
    """
    # Resolve user message from payload
    user_message = (
        (payload or {}).get("prompt")
        or (payload or {}).get("user_input")
        or "Hello"
    )

    try:
        # Create an agent with MCP tools from CoinGecko server
        with coingecko_mcp_client:
            # Discover tools from MCP server
            crypto_tools = coingecko_mcp_client.list_tools_sync()

            print(
                "Available CoinGecko tools:",
                [tool.tool_name for tool in crypto_tools],
            )
            print("Total crypto tools available:", len(crypto_tools))

            if not crypto_tools:
                print(
                    "Warning: No tools were loaded from the CoinGecko MCP server."
                )
                print("Please check your connection and server availability.")
                if not TOKEN:
                    print(
                        "Note: COINGECKO_API_TOKEN environment variable not set."
                    )
                    print("You may need an API token for this service.")

            # Optionally include local ChartRender tool
            try:
                from chart_render_tool import chart_render

                all_tools = crypto_tools + [chart_render]
            except Exception:
                all_tools = crypto_tools

            agent = Agent(tools=all_tools, system_prompt=SYSTEM_PROMPT)

            # Run the agent with the user's message
            result = agent(user_message)

            # Align return shape with AgentCore examples (string response)
            return getattr(result, "message", str(result))
    except Exception as e:
        # Graceful error string (mirrors insurance example behavior)
        return f"I'm sorry, I encountered an error: {str(e)}. Please try again later."


if __name__ == "__main__":
    app.run()

    # print("\nCrypto Agent initialized with CoinGecko tools!")
    # print("You can now ask questions about cryptocurrencies, prices, market data, and more.")
    # print("Examples:")
    # print("- 'What is the current price of Bitcoin?'")
    # print("- 'Show me the top 10 cryptocurrencies by market cap'")
    # print("- 'What are the trending coins today?'")
    # print("Type 'quit' or 'exit' to stop.\n")

    # while True:
    #     try:
    #         user_input = input("You: ").strip()

    #         if user_input.lower() in ['quit', 'exit', 'q']:
    #             print("Goodbye!")
    #             break

    #         if not user_input:
    #             continue

    #         print("Crypto Agent:", end=" ")
    #         response = agent(user_input)
    #         print(response)
    #         print()

    #     except KeyboardInterrupt:
    #         print("\nGoodbye!")
    #         break
    #     except Exception as e:
    #         print(f"Error: {e}")
    #         print()
