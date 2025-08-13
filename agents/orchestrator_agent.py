import os

from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent, tool
from strands.telemetry import StrandsTelemetry

from agents.crypto_agent import main as crypto_entrypoint
from agents.knowledge_agent import run_knowledge_agent_once

strands_telemetry = StrandsTelemetry().setup_otlp_exporter()


@tool
def crypto_assistant(query: str) -> str:
    """Route crypto-related queries (prices, markets, charts) to the crypto agent.

    Pass the user's query to the crypto agent entrypoint. The crypto agent already
    discovers CoinGecko MCP tools and may render charts via the chart_render tool.
    Returns the agent response as a string.
    """
    payload = {"prompt": query}
    try:
        result = crypto_entrypoint(payload)
        return str(result)
    except Exception as e:
        return f"Error in crypto assistant: {str(e)}"


@tool
def knowledge_assistant(query: str) -> str:
    """Route knowledge/research queries to the knowledge agent (Notion + Perplexity)."""
    try:
        return run_knowledge_agent_once(query)
    except Exception as e:
        return f"Error in knowledge assistant: {str(e)}"


ORCHESTRATOR_PROMPT = """
You are an orchestrator. Decide when to call specialized tools:
- Use crypto_assistant for cryptocurrency prices, symbols, comparisons, market data, or charts
- Use knowledge_assistant for general research, knowledge retrieval, or web Q&A (Notion/Perplexity)
- Answer directly if no specialist is needed
Always prefer a single best tool. Include tool outputs verbatim where required (e.g., HTML blocks from chart_render).
"""


def create_orchestrator() -> Agent:
    return Agent(
        system_prompt=ORCHESTRATOR_PROMPT,
        tools=[crypto_assistant, knowledge_assistant],
    )


def run_orchestrator(prompt: str) -> str:
    agent = create_orchestrator()
    response = agent(prompt)
    return str(response)


# AgentCore app exposure (mirrors crypto_agent.py)
app = BedrockAgentCoreApp()


@app.entrypoint
def main(payload):
    """AgentCore entrypoint: invoke the orchestrator agent.

    Expected payload keys:
    - "prompt": user message (preferred)
    - "user_input": alternative key supported for compatibility
    """
    user_message = ((payload or {}).get("prompt")
                    or (payload or {}).get("user_input") or "Hello")

    try:
        result = run_orchestrator(user_message)
        return result
    except Exception as e:
        return f"I'm sorry, I encountered an error: {str(e)}. Please try again later."


if __name__ == "__main__":
    app.run()


