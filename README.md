## Agentic Duet — Offline (Ollama‑Only)
Two local agents (different Ollama models) debate abstract topics endlessly or for N turns. UI served via FastAPI + WebSocket.

### Features
- 100% offline once models are present in Ollama cache
- Choose **two different local models** (e.g., `phi3:mini` vs `qwen2:0.5b`)
- Web UI to set topic and watch the dialogue live
- Optional transcript saving in CLI mode

### Prereqs
- Install [Ollama](https://ollama.com/) and pull models you want to use, e.g.:
  ```bash
  ollama pull phi3:mini
  ollama pull qwen2:0.5b
  # more options: qwen2:latest, phi3:latest, etc.
  ```
- Python 3.10+ (for local run) or Docker + docker-compose

### Run — Local (host Ollama)
```bash
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
export OLLAMA_BASE_URL=http://localhost:11434
or
set OLLAMA_BASE_URL=http://localhost:11434
uvicorn app.main:app --reload
# Open http://localhost:8000
```

### Run — Docker Compose (Ollama + App)
```bash
docker compose up --build
# Open http://localhost:8000
```
> **Offline note:** If you’ll be offline, ensure the `ollama` volume already contains the models. Pull them once while online.

### CLI Mode (optional)
You can also run a terminal debate and save transcripts:
```python
# quick script
from agentic_duet import Agent, debate
import os

base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
a = Agent(name="A (Proposer)", role="proposer", model="phi3:mini", base_url=base)
b = Agent(name="B (Challenger)", role="challenger", model="qwen2:0.5b", base_url=base)

debate("Is infinity discovered or invented?", a, b, max_turns=12, transcript=True)
```

### Customization
- Change default models in the web UI fields at the top.
- Adjust `MAX_TURNS` via env var (for both Docker & local).
- Tune sampling: edit `Agent.temperature` / `top_p` in `agentic_duet.py`.

### Troubleshooting
- **Models not found** → Pull them in Ollama: `ollama pull qwen2:0.5b`.
- **Connection refused** → Ensure Ollama is running and `OLLAMA_BASE_URL` is correct.
- **Repetitive dialogue** → Try different model pairs or tweak temperature/top_p.

---

Happy debating 🔁🧠