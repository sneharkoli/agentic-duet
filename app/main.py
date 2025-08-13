"""
FastAPI wrapper for Agentic Duet (Ollama-only). Open http://localhost:8000
Choose models & topic in the UI and watch the debate in real time.
"""
import os
import asyncio
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.responses import HTMLResponse
from agentic_duet import Agent

APP_TITLE = "Agentic Duet — Offline (Ollama)"

app = FastAPI(title=APP_TITLE)

HTML = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1"/>
  <title>Agentic Duet (Offline)</title>
  <style>
    body{font-family:system-ui,Arial,sans-serif;margin:0;background:#0b1020;color:#e9edf8}
    header{padding:16px 20px;background:#0f1530;position:sticky;top:0}
    .row{display:flex;gap:8px;flex-wrap:wrap}
    input,select,button{padding:10px;border-radius:8px;border:1px solid #2a335a;background:#11193b;color:#e9edf8}
    button{cursor:pointer}
    #chat{height:75vh;overflow:auto;padding:16px}
    .msg{margin-bottom:14px;padding:12px;border-radius:12px;background:#121b3e}
    .speaker{font-weight:700;color:#a1b6ff}
    .controls{display:flex;gap:8px;margin-top:10px}
    .tiny{opacity:.8;font-size:12px}
  </style>
</head>
<body>
<header>
  <div class="row">
    <input id="topic" style="flex:2" placeholder="Topic..." value="Is mathematics discovered or invented?"/>
    <input id="a_model" style="flex:1" placeholder="Agent A model" value="qwen2:latest"/>
    <input id="b_model" style="flex:1" placeholder="Agent B model" value="phi3:latest"/>
    <button id="start">Start</button>
  </div>
  <div class="tiny">Tip: Make sure the models are available in your local Ollama. Example models: qwen2:latest, phi3:latest.
  </div>
</header>
<div id="chat"></div>
<div id="loader" style="display:none;text-align:center;padding:20px;">
  <span>Processing...</span>
  <span style="font-size:2em;">⏳</span>
</div>
<script>
  let ws;
  const elChat = document.getElementById('chat');
  const elLoader = document.getElementById('loader');
  const btn = document.getElementById('start');

  function addMsg(speaker, text){
    const el = document.createElement('div');
    el.className = 'msg';
    el.innerHTML = `<span class='speaker'>${speaker}:</span> ${text}`;
    elChat.appendChild(el); elChat.scrollTop = elChat.scrollHeight;
  }

  btn.onclick = () => {
    elChat.innerHTML = '';
    elLoader.style.display = 'block'; // Show loader
    const topic = encodeURIComponent(document.getElementById('topic').value);
    const aModel = encodeURIComponent(document.getElementById('a_model').value);
    const bModel = encodeURIComponent(document.getElementById('b_model').value);
    if(ws) ws.close();
    ws = new WebSocket(`ws://${location.host}/ws?topic=${topic}&a_model=${aModel}&b_model=${bModel}`);
    ws.onmessage = ev => {
      elLoader.style.display = 'none'; // Hide loader on first message
      const d = JSON.parse(ev.data);
      addMsg(d.speaker, d.text);
    };
    ws.onclose = () => { elLoader.style.display = 'none'; };
  };
</script>
</body>
</html>
"""

@app.get("/")
async def root():
    return HTMLResponse(HTML)

@app.websocket("/ws")
async def ws_endpoint(
    websocket: WebSocket,
    topic: str = Query("Is mathematics discovered or invented?"),
    a_model: str = Query("qwen2:latest"),
    b_model: str = Query("phi3:latest"),
):
    await websocket.accept()
    base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    a = Agent(name="A (Proposer)", role="proposer", model=a_model, base_url=base_url)
    b = Agent(name="B (Challenger)", role="challenger", model=b_model, base_url=base_url)
    history: List[dict] = []  # type: ignore
    try:
        for turn in range(int(os.getenv("MAX_TURNS", "16"))):
            agent = a if turn % 2 == 0 else b
            reply = agent.respond(topic=topic, history=history)
            print(f"Turn {turn}: {agent.name} replied: {reply}")  # Debug print
            item = {"speaker": agent.name, "text": reply}
            history.append(item)
            await websocket.send_json(item)
            await asyncio.sleep(0.2)
    except WebSocketDisconnect:
        return