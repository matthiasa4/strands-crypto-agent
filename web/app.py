import json
import os
import re
from typing import Tuple

import requests
from flask import Flask, Response, jsonify, request

try:
    import boto3  # type: ignore
except Exception:  # pragma: no cover
    boto3 = None  # Fallback if not installed; local mode will still work

AGENT_URL = os.environ.get("CRYPTO_AGENT_URL",
                           "http://127.0.0.1:8080/invocations")

# AgentCore remote configuration
# Standard names (preferred) with compatibility fallbacks
AGENT_RUNTIME_ARN = os.environ.get("AGENT_RUNTIME_ARN") or os.environ.get(
    "AGENTCORE_AGENT_ARN")
AWS_REGION = os.environ.get("AWS_REGION") or os.environ.get(
    "AWS_DEFAULT_REGION")

app = Flask(__name__)


def _extract_text_and_html(response_text: str) -> Tuple[str, str]:
    if not response_text:
        return "", ""
    cleaned = re.sub(r"^```[a-zA-Z]*\n|\n```$",
                     "",
                     response_text.strip(),
                     flags=re.MULTILINE)
    html_match = re.search(
        r"(<!doctype html[\s\S]*?</html>|<html[\s\S]*?</html>)", cleaned,
        re.IGNORECASE)
    if html_match:
        html_block = html_match.group(1)
        text_part = cleaned[:html_match.start()].strip()
        return text_part, html_block
    return cleaned, ""


def _invoke_agentcore(prompt: str) -> str:
    """Invoke a remotely deployed AgentCore runtime using boto3 and return raw text.

    Simplified: only handles non-streaming responses. If the runtime is configured
    for streaming, this function may raise due to missing non-streaming body.
    """
    if not boto3:
        raise RuntimeError(
            "boto3 is not installed. Please add boto3 to requirements and install."
        )
    if not AGENT_RUNTIME_ARN:
        raise RuntimeError("AGENT_RUNTIME_ARN is not set.")

    client_kwargs = {"region_name": AWS_REGION} if AWS_REGION else {}
    agent_core_client = boto3.client("bedrock-agentcore", **client_kwargs)

    payload = json.dumps({"prompt": prompt}).encode()
    response = agent_core_client.invoke_agent_runtime(
        agentRuntimeArn=AGENT_RUNTIME_ARN,
        payload=payload,
    )

    # Expect a non-streaming body
    resp_stream = response.get("response")
    if not hasattr(resp_stream, "read"):
        raise RuntimeError(
            "AgentCore returned a streaming response; streaming is not supported in this mode."
        )

    body = resp_stream.read()
    print(f"Raw response: {body}")

    # Try JSON first
    if body:
        try:
            obj = json.loads(body)
            # If the service returned a JSON string, return it directly
            if isinstance(obj, str):
                return obj
            if isinstance(obj, dict):
                if "output" in obj and isinstance(
                        obj["output"], dict) and isinstance(
                            obj["output"].get("message"), str):
                    return obj["output"]["message"]
                if "content" in obj:
                    content = obj["content"]
                    if isinstance(content, list) and content and isinstance(
                            content[0], dict) and "text" in content[0]:
                        return str(content[0]["text"])
                if isinstance(obj.get("message"), str):
                    return obj["message"]
            return json.dumps(obj)
        except Exception:
            pass

    # Fallback to decoding as UTF-8 text
    try:
        return body.decode("utf-8") if body else ""
    except Exception:
        return ""


@app.get("/")
def home() -> Response:
    html = """
<!doctype html>
<html lang=\"en\">
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>Crypto Agent</title>
    <style>
      :root {
        --bg: #f7f9fc;
        --card: #ffffff;
        --text: #0f172a;
        --muted: #475569;
        --primary: #6c5ce7;
        --primary-600: #5a4bd9;
        --border: #e5e7eb;
        --ring: rgba(108, 92, 231, 0.35);
      }
      * { box-sizing: border-box; }
      html, body { height: 100%; }
      body {
        margin: 0; padding: 32px; color: var(--text);
        font-family: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Ubuntu, \"Helvetica Neue\", Arial;
        background: radial-gradient(1200px 600px at 10% -10%, #eef2ff 0%, transparent 60%),
                    radial-gradient(1200px 600px at 110% 10%, #eff6ff 0%, transparent 60%),
                    var(--bg);
      }
      .container { max-width: 1100px; margin: 0 auto; }
      .header { margin-bottom: 20px; }
      .title { margin: 0; font-size: 28px; font-weight: 700; letter-spacing: .2px; }
      .subtitle { margin: 6px 0 0; color: var(--muted); }

      .grid { display: grid; grid-template-columns: 1.1fr .9fr; gap: 18px; align-items: stretch; }
      @media (max-width: 960px) { .grid { grid-template-columns: 1fr; } }

      .card {
        background: var(--card); border: 1px solid var(--border); border-radius: 12px;
        box-shadow: 0 10px 30px rgba(2, 6, 23, .04);
      }
      .card .card-body { padding: 16px; }
      .section-title { font-weight: 600; font-size: 14px; color: var(--muted); margin: 0 0 10px; }

      .input { width: 100%; min-height: 92px; padding: 12px 14px; resize: vertical;
        border: 1px solid var(--border); border-radius: 10px; outline: none; background: #fff; color: var(--text);
      }
      .input:focus { border-color: var(--primary); box-shadow: 0 0 0 4px var(--ring); }

      .actions { display: flex; gap: 10px; align-items: center; margin-top: 10px; flex-wrap: wrap; }
      .btn {
        appearance: none; border: none; border-radius: 10px; padding: 10px 14px; font-weight: 600; cursor: pointer;
        background: var(--primary); color: #fff; box-shadow: 0 6px 16px rgba(108, 92, 231, .25);
        transition: transform .05s ease, background .15s ease;
      }
      .btn:hover { background: var(--primary-600); }
      .btn:active { transform: translateY(1px); }

      .chip { border: 1px dashed var(--border); border-radius: 999px; padding: 6px 10px; color: var(--muted); cursor: pointer; }
      .chip:hover { border-color: var(--primary); color: var(--primary-600); }

      #answer { white-space: pre-wrap; border: 1px solid var(--border); border-radius: 10px; padding: 12px; min-height: 96px; background: #fff; }
      .chart-wrap { margin-top: 12px; }
      iframe { width: 100%; height: 480px; border: 1px solid var(--border); border-radius: 12px; background: #fff; }
    </style>
  </head>
  <body>
    <div class=\"container\">
      <header class=\"header\">
        <h1 class=\"title\">Crypto Agent</h1>
        <p class=\"subtitle\">Ask about crypto; when helpful, the agent returns a chart.</p>
      </header>

      <div class=\"grid\">
        <div class=\"card\">
          <div class=\"card-body\">
            <div class=\"section-title\">Your question</div>
            <textarea id=\"prompt\" class=\"input\" placeholder=\"e.g., Show Bitcoin daily prices for Jan 1-8, 2025\"></textarea>
            <div class=\"actions\">
              <button id=\"send\" class=\"btn\">Ask</button>
              <span class=\"chip\" data-example=\"What's the current market cap of Ethereum?\">ETH market cap</span>
              <span class=\"chip\" data-example=\"Show Bitcoin daily prices for Jan 1-8, 2025\">BTC week chart</span>
              <span class=\"chip\" data-example=\"Top gainers today\">Top gainers</span>
            </div>
          </div>
        </div>

        <div class=\"card\">
          <div class=\"card-body\">
            <div class=\"section-title\">Answer</div>
            <div id=\"answer\"></div>
          </div>
        </div>
      </div>

      <div class=\"card chart-wrap\">
        <div class=\"card-body\">
          <div class=\"section-title\">Chart</div>
          <div id=\"chartWrap\" style=\"display:none;\"> 
            <iframe id=\"chartFrame\" sandbox=\"allow-scripts allow-same-origin\"></iframe>
          </div>
        </div>
      </div>
    </div>

    <script>
      const sendBtn = document.getElementById('send');
      const promptEl = document.getElementById('prompt');
      const answerEl = document.getElementById('answer');
      const chartWrap = document.getElementById('chartWrap');
      const chartFrame = document.getElementById('chartFrame');
      const chips = document.querySelectorAll('.chip');

      async function ask() {
        const prompt = promptEl.value.trim();
        if (!prompt) return;
        answerEl.textContent = 'Thinking…';
        chartWrap.style.display = 'none';
        // Clear iframe completely
        chartFrame.removeAttribute('srcdoc');
        chartFrame.src = 'about:blank';

        try {
          const res = await fetch('/ask', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt })
          });
          const data = await res.json();

          if (data.error) {
            answerEl.textContent = 'Error: ' + data.error;
            return;
          }

          answerEl.textContent = data.text || '';

          if (data.chart_html) {
            // Revoke previous blob URL to avoid memory leaks
            if (chartFrame.dataset.prevUrl) {
              URL.revokeObjectURL(chartFrame.dataset.prevUrl);
            }
            const blob = new Blob([data.chart_html], { type: 'text/html' });
            const url = URL.createObjectURL(blob);
            chartFrame.dataset.prevUrl = url;
            chartFrame.src = url;
            chartWrap.style.display = 'block';
          }
        } catch (error) {
          console.error('Request failed:', error);
          answerEl.textContent = 'Request failed: ' + error.message;
        }
      }

      sendBtn.addEventListener('click', ask);
      promptEl.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); ask(); } });
      chips.forEach(ch => ch.addEventListener('click', () => { promptEl.value = ch.dataset.example; ask(); }));
    </script>
  </body>
</html>
    """
    return Response(html, mimetype="text/html")


@app.post("/ask")
def ask() -> Response:
    data = request.get_json(force=True) or {}
    prompt = data.get("prompt", "").strip()
    if not prompt:
        return jsonify({"error": "Missing prompt"}), 400

    try:
        # Prefer remote AgentCore if AGENT_RUNTIME_ARN is configured
        if AGENT_RUNTIME_ARN:
            raw = _invoke_agentcore(prompt)
        else:
            # Send to the agent running locally via HTTP
            payload = {"prompt": prompt}
            resp = requests.post(AGENT_URL, json=payload, timeout=120)
            resp.raise_for_status()
            raw = resp.text

            # Debug: print what we're getting back
            print(f"Raw response: {raw[:200]}...")

            # Try to parse as JSON first (in case it's structured)
            try:
                json_resp = resp.json()
                # If the endpoint returned a JSON string, use it directly (it will
                # contain real newlines instead of escaped \n)
                if isinstance(json_resp, str):
                    raw = json_resp
                elif isinstance(json_resp, dict) and "content" in json_resp:
                    # Extract text from structured response
                    content = json_resp["content"]
                    if isinstance(content, list) and len(content) > 0:
                        raw = content[0].get("text", str(json_resp))
                    else:
                        raw = str(json_resp)
                elif isinstance(json_resp, dict) and isinstance(
                        json_resp.get("message"), str):
                    raw = json_resp["message"]
            except Exception:
                # If not JSON, use raw text as-is
                pass

        text, html = _extract_text_and_html(raw)
        return jsonify({"text": text, "chart_html": html})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    agent_info = AGENT_RUNTIME_ARN if AGENT_RUNTIME_ARN else AGENT_URL
    print(
        f"Starting crypto web UI on http://127.0.0.1:{port} (agent at {agent_info})"
    )
    app.run(host="127.0.0.1", port=port, debug=True, use_reloader=False)
