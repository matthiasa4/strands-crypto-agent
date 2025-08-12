import os
import re
from typing import Tuple

import requests
from flask import Flask, request, jsonify, Response


AGENT_URL = os.environ.get("CRYPTO_AGENT_URL", "http://127.0.0.1:8080/invocations")

app = Flask(__name__)


def _extract_text_and_html(response_text: str) -> Tuple[str, str]:
    if not response_text:
        return "", ""
    cleaned = re.sub(r"^```[a-zA-Z]*\n|\n```$", "", response_text.strip(), flags=re.MULTILINE)
    html_match = re.search(r"(<!doctype html[\s\S]*?</html>|<html[\s\S]*?</html>)", cleaned, re.IGNORECASE)
    if html_match:
        html_block = html_match.group(1)
        text_part = cleaned[: html_match.start()].strip()
        return text_part, html_block
    return cleaned, ""


@app.get("/")
def home() -> Response:
    html = """
<!doctype html>
<html>
  <head>
    <meta charset=\"utf-8\" />
    <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
    <title>Crypto Agent</title>
    <style>
      body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 24px; }
      .row { display: flex; gap: 16px; align-items: stretch; }
      .col { flex: 1; min-width: 320px; }
      textarea { width: 100%; height: 80px; }
      button { padding: 8px 14px; }
      #answer { white-space: pre-wrap; border: 1px solid #ddd; padding: 12px; min-height: 80px; }
      iframe { width: 100%; height: 460px; border: 1px solid #ddd; }
    </style>
  </head>
  <body>
    <h1>Crypto Agent (text + charts)</h1>
    <p>Ask about crypto and, when helpful, the agent will return a chart.</p>
    <div class=\"row\">
      <div class=\"col\">
        <label for=\"prompt\">Your question</label>
        <textarea id=\"prompt\" placeholder=\"e.g., Show Bitcoin daily prices for Jan 1-8, 2025\"></textarea>
        <div style=\"margin-top:8px;\">
          <button id=\"send\">Ask</button>
        </div>
      </div>
      <div class=\"col\">
        <strong>Answer</strong>
        <div id=\"answer\"></div>
      </div>
    </div>
    <div style=\"margin-top:24px;\">
      <strong>Chart</strong>
      <div id=\"chartWrap\" style=\"display:none;\"> 
        <iframe id=\"chartFrame\" sandbox=\"allow-scripts allow-same-origin\"></iframe>
      </div>
    </div>

    <script>
      const sendBtn = document.getElementById('send');
      const promptEl = document.getElementById('prompt');
      const answerEl = document.getElementById('answer');
      const chartWrap = document.getElementById('chartWrap');
      const chartFrame = document.getElementById('chartFrame');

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
          
          console.log('Response data:', data);
          
          if (data.error) {
            answerEl.textContent = 'Error: ' + data.error;
            return;
          }
          
          answerEl.textContent = data.text || '';
          
          if (data.chart_html) {
            console.log('Chart HTML length:', data.chart_html.length);
            console.log('Chart HTML preview:', data.chart_html.substring(0, 200));
            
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
        # Send to the agent running on localhost:8080
        payload = {"prompt": prompt}
        resp = requests.post(AGENT_URL, json=payload, timeout=120)
        resp.raise_for_status()
        raw = resp.text
        
        # Debug: print what we're getting back
        print(f"Raw response: {raw[:200]}...")
        
        # Try to parse as JSON first (in case it's structured)
        try:
            json_resp = resp.json()
            if isinstance(json_resp, dict) and "content" in json_resp:
                # Extract text from structured response
                content = json_resp["content"]
                if isinstance(content, list) and len(content) > 0:
                    raw = content[0].get("text", str(json_resp))
                else:
                    raw = str(json_resp)
        except:
            # If not JSON, use raw text as-is
            pass
        
        text, html = _extract_text_and_html(raw)
        return jsonify({"text": text, "chart_html": html})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Starting crypto web UI on http://127.0.0.1:{port} (agent at {AGENT_URL})")
    app.run(host="127.0.0.1", port=port, debug=True)


