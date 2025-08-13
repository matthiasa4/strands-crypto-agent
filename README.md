## Strands Crypto agents

This repo contains a few examples using Strands SDK, integrating with MCP servers to leverage tooling and LangFuse for observability.

- Crypto agent:
  - **agents.crypto_agent**: Crypto assistant using the CoinGecko MCP server. Optionally uses a local Chart render tool to return embeddable HTML charts.
  - **web.app**: Minimal Flask UI that calls the agent and renders returned charts.
  - Functionality:
    - **Answer crypto questions** using CoinGecko tools (prices, market data, trending, comparisons, etc.).
    - **Return a chart as HTML** when the response benefits from visualization (time ranges, symbol comparisons).

- Knowledge agent:
  - **agents.knowledge_agent**: Example multi-source agent combining Notion and Perplexity via MCP (optional, requires API keys and Node for the MCP servers).
  - Functionality: e.g. check your existing reading list for articles to read on a certain topic or leveraging Perplexity to find you new materials to add to that reading list


### Project structure
```
agents/            # Agent entrypoints
  crypto_agent.py
  knowledge_agent.py
tools/             # Custom tools
  chart_render.py
web/               # Simple web UI
  app.py
Dockerfile
requirements.txt
README.md
```

### Setup
1. Python 3.11+ recommended
2. Install deps:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure environment:
   - Copy the example and fill values:
     ```bash
     cp .env.example .env
     ```
   - Minimum to run:
     - Crypto agent: `COINGECKO_API_TOKEN`, `SYSTEM_PROMPT` (optional)
     - Remote AgentCore: `AGENT_RUNTIME_ARN`
     - Knowledge agent: `NOTION_API_TOKEN`, `PERPLEXITY_API_TOKEN`

### Run the Crypto Agent (local)
```bash
python -m agents.crypto_agent
```
This starts an AgentCore app that listens on `:8080/invocations`.

### Deploy to AgentCore with the Starter Toolkit

```bash
agentcore configure --entrypoint my_agent.py
agentcore launch  # Ready to run on Bedrock AgentCore
```

See the guide: [From Local Development to Bedrock AgentCore](https://github.com/aws/bedrock-agentcore-starter-toolkit/tree/main?tab=readme-ov-file#-from-local-development-to-bedrock-agentcore).

### Web UI (calls the local agent)
```bash
python -m web.app
```
Open `http://127.0.0.1:8000` and ask a question. When the agent includes an HTML chart, it will render below the answer.

The web app can also call a remote AgentCore runtime if `AGENT_RUNTIME_ARN` is set.

### Knowledge Agent
Requires Node and API keys for Notion and Perplexity.
```bash
python -m agents.knowledge_agent
```

