"""Model client. Provider is chosen by STEPTRACE_PROVIDER: openai (default), ollama, anthropic, or mock.

openai:    any OpenAI-compatible chat-completions endpoint. Default is OpenAI's gpt-6-luna ($0.10 / $0.50 per 1M tokens).
           STEPTRACE_API_KEY (or the endpoint's own variable: OPENAI_API_KEY, ZAI_API_KEY, ...), STEPTRACE_MODEL (default gpt-6-luna),
           STEPTRACE_BASE_URL (default https://api.openai.com/v1),
           STEPTRACE_EXTRA_BODY: JSON merged into every request. When unset, a per-endpoint default
           turns thinking off at temperature 0 (Z.AI, DashScope) or sets low reasoning effort (api.openai.com), and
           complete(..., think=True) turns it on instead; the parts pass of attribution needs that.
ollama:    STEPTRACE_MODEL (default qwen3.5:4b), OLLAMA_URL (default http://localhost:11434)
anthropic: ANTHROPIC_API_KEY, STEPTRACE_MODEL (default claude-haiku-5-5)
mock:      no model. Returns the task's reference solution so the UI can be exercised offline.
"""
import json
import os
import re
import time

import httpx


def _load_dotenv(path):
    """Read KEY=value lines from app/.env into os.environ, without overriding variables already set."""
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip("'\""))


_load_dotenv(__import__("pathlib").Path(__file__).resolve().parents[1] / ".env")

PROVIDER = os.environ.get("STEPTRACE_PROVIDER", "openai")
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
BASE_URL = os.environ.get("STEPTRACE_BASE_URL", "https://api.openai.com/v1").rstrip("/")
DEFAULT_MODELS = {"openai": "gpt-6-luna", "ollama": "qwen3.5:4b", "anthropic": "claude-haiku-5-5"}
MODEL = os.environ.get("STEPTRACE_MODEL") or DEFAULT_MODELS.get(PROVIDER, "mock")
TIMEOUT = float(os.environ.get("STEPTRACE_TIMEOUT", "180"))  # free tiers with thinking on can take over a minute


EXTRA_BODY = json.loads(os.environ["STEPTRACE_EXTRA_BODY"]) if os.environ.get("STEPTRACE_EXTRA_BODY") else None


def _extra_body(think: bool) -> dict:
    """Per-endpoint switches. Thinking off keeps translation fast; the parts pass turns it on for judgement."""
    if EXTRA_BODY is not None:
        return EXTRA_BODY
    # temperature 0 makes the attribution verdicts repeatable; OpenAI's reasoning models reject it.
    if "z.ai" in BASE_URL:
        return {"thinking": {"type": "enabled" if think else "disabled"}, "temperature": 0}
    if "aliyuncs.com" in BASE_URL:
        return {"enable_thinking": think, "temperature": 0}
    if "api.openai.com" in BASE_URL:
        return {"reasoning_effort": "medium" if think else "low"}
    return {}


class ModelError(RuntimeError):
    pass


def complete(system: str, user: str, json_mode: bool = False, think: bool = False) -> str:
    """One chat completion. `think` asks for the endpoint's reasoning mode (slower, better judgement)."""
    if PROVIDER == "openai":
        return _openai(system, user, json_mode, think)
    if PROVIDER == "ollama":
        return _ollama(system, user, json_mode)
    if PROVIDER == "anthropic":
        return _anthropic(system, user)
    raise ModelError(f"provider {PROVIDER!r} has no live completion")


# Each endpoint's usual key variable, so several keys can sit in app/.env and the base URL picks one.
KEY_VARS = {"api.openai.com": "OPENAI_API_KEY", "z.ai": "ZAI_API_KEY", "aliyuncs.com": "DASHSCOPE_API_KEY",
            "deepseek.com": "DEEPSEEK_API_KEY", "groq.com": "GROQ_API_KEY", "googleapis.com": "GEMINI_API_KEY"}


def _api_key():
    for host, var in KEY_VARS.items():
        if host in BASE_URL and os.environ.get(var):
            return os.environ[var]
    return os.environ.get("STEPTRACE_API_KEY")


def _openai(system, user, json_mode, think):
    key = _api_key()
    if not key:
        raise ModelError("no API key for this endpoint: set STEPTRACE_API_KEY in app/.env")
    body = {
        "model": MODEL,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        **_extra_body(think),
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    headers = {"Authorization": f"Bearer {key}", "content-type": "application/json"}
    try:
        r = httpx.post(f"{BASE_URL}/chat/completions", json=body, timeout=TIMEOUT, headers=headers)
        if r.status_code == 400 and json_mode:
            # Some compatible endpoints reject response_format; the prompt already asks for JSON only.
            body.pop("response_format")
            r = httpx.post(f"{BASE_URL}/chat/completions", json=body, timeout=TIMEOUT, headers=headers)
        for wait in (3, 8):  # free tiers rate-limit bursts; one check is a few calls in a row
            if r.status_code != 429:
                break
            time.sleep(wait)
            r = httpx.post(f"{BASE_URL}/chat/completions", json=body, timeout=TIMEOUT, headers=headers)
        r.raise_for_status()
    except httpx.HTTPStatusError as e:
        raise ModelError(f"{PROVIDER} request failed: {e.response.status_code} {e.response.text[:300]}") from e
    except httpx.HTTPError as e:
        raise ModelError(f"{PROVIDER} request failed: {e}") from e
    choice = r.json()["choices"][0]
    content = choice["message"].get("content") or ""
    if not content.strip():
        raise ModelError(f"model returned no text (finish_reason={choice.get('finish_reason')!r})")
    return content


def _ollama(system, user, json_mode):
    body = {
        "model": MODEL,
        "stream": False,
        "options": {"temperature": 0},
        "think": False,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
    }
    if json_mode:
        body["format"] = "json"
    try:
        r = httpx.post(f"{OLLAMA_URL}/api/chat", json=body, timeout=TIMEOUT)
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise ModelError(f"Ollama request failed: {e}") from e
    return r.json()["message"]["content"]


def _anthropic(system, user):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise ModelError("ANTHROPIC_API_KEY is not set")
    body = {"model": MODEL, "max_tokens": 2048, "system": system,
            "messages": [{"role": "user", "content": user}]}
    try:
        r = httpx.post("https://api.anthropic.com/v1/messages", json=body, timeout=TIMEOUT,
                       headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
        r.raise_for_status()
    except httpx.HTTPError as e:
        raise ModelError(f"Anthropic request failed: {e}") from e
    return "".join(block.get("text", "") for block in r.json()["content"])


def strip_code_fence(text: str) -> str:
    m = re.search(r"```(?:python)?\s*\n(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip() + "\n"


def extract_json(text: str):
    text = text.strip()
    m = re.search(r"```(?:json)?\s*\n(.*?)```", text, re.S)
    if m:
        text = m.group(1)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0:
        raise ModelError(f"no JSON object in model output: {text[:200]!r}")
    return json.loads(text[start:end + 1])
