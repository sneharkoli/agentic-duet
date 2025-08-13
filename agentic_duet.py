"""
Agentic Duet — two local (Ollama) agents debating abstract topics.
No Anthropic/Cloud usage. Works fully offline once models are present in Ollama.
"""
from __future__ import annotations

import os
import time
import json
import textwrap
import datetime as dt
from dataclasses import dataclass
from typing import List, Dict, Optional, Literal

import requests

# ---------------------------
# Utils
# ---------------------------

def now_stamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def ensure_dir(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def md_escape(text: str) -> str:
    return text.replace("`", "\\`")

# ---------------------------
# Ollama backend
# ---------------------------

class LLMError(RuntimeError):
    pass


def call_ollama(prompt: str, model: str, base_url: str, options: Optional[dict] = None) -> str:
    url = f"{base_url.rstrip('/')}/api/generate"
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
    }
    if options:
        payload["options"] = options
    try:
        r = requests.post(url, json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        txt = data.get("response") or data.get("data") or ""
        if not txt:
            raise LLMError(f"Empty response from Ollama: {data}")
        return txt.strip()
    except requests.RequestException as e:
        raise LLMError(f"Ollama request failed: {e}")

# ---------------------------
# Agent definitions
# ---------------------------

Role = Literal["proposer", "challenger"]

SYSTEM_PREAMBLE = (
    "You are participating in an academic-style dialogue on abstract, timeless topics.\n"
    "Rules: respond in ONE short, clear sentence only. Avoid lengthy reasoning or explanations.\n"
    "Cite thought experiments or analogies briefly if relevant.\n"
    "End with a single probing question. Be civil. Focus on ideas."
)

PERSONA_TEMPLATES = {
    "proposer": (
        "Role: Proposer.\n"
        "Style: Extremely concise synthesis (Platonist + Pragmatist).\n"
        "Goal: Propose a thesis in one sentence, invite critique with a brief question.\n"
    ),
    "challenger": (
        "Role: Challenger.\n"
        "Style: Skeptical and concise (Popper + Wittgenstein).\n"
        "Goal: Stress-test assumptions in one sentence, propose alternatives briefly.\n"
    ),
}

TURN_TEMPLATE = (
    "{system}\n\n"
    "Topic: {topic}\n"
    "Persona: {persona}\n\n"
    "Conversation so far (most recent last):\n{history}\n\n"
    "Your turn: respond in ONE short sentence and end with a single probing question."
)


def render_history(history: List[Dict[str, str]], max_chars: int = 6000) -> str:
    buf: List[str] = []
    for h in history[-50:]:
        buf.append(f"{h['speaker']}: {h['text'].strip()}")
    joined = "\n".join(buf)
    return joined[-max_chars:] if len(joined) > max_chars else joined


@dataclass
class Agent:
    name: str
    role: Role
    model: str
    base_url: str
    temperature: float = 0.7
    top_p: float = 0.9

    def respond(self, topic: str, history: List[Dict[str, str]]) -> str:
        persona = PERSONA_TEMPLATES[self.role]
        prompt = TURN_TEMPLATE.format(
            system=SYSTEM_PREAMBLE,
            topic=topic,
            persona=persona,
            history=render_history(history),
        )
        return call_ollama(
            prompt,
            model=self.model,
            base_url=self.base_url,
            options={"temperature": self.temperature, "top_p": self.top_p},
        )


def debate(
    topic: str,
    a: Agent,
    b: Agent,
    max_turns: int = 20,
    sleep_s: float = 0.2,
    transcript: bool = False,
) -> List[Dict[str, str]]:
    history: List[Dict[str, str]] = []

    def log_turn(speaker: str, text: str):
        print(f"\n[{now_stamp()}] {speaker}:\n{textwrap.fill(text, 120)}\n", flush=True)
        history.append({"speaker": speaker, "text": text})

    speakers = [a, b]
    for turn in range(max_turns):
        agent = speakers[turn % 2]
        try:
            reply = agent.respond(topic=topic, history=history)
        except Exception as e:
            reply = f"(error) {e}"
        log_turn(agent.name, reply)
        time.sleep(sleep_s)

    if transcript:
        ensure_dir("transcripts")
        ts = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
        path = os.path.join("transcripts", f"duet-{ts}.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(f"# Agentic Duet — {topic}\n\n")
            for h in history:
                f.write(f"**{md_escape(h['speaker'])}:**\n\n{h['text'].strip()}\n\n---\n\n")
        print(f"Saved transcript → {path}")

    return history