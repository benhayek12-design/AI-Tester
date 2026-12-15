"""Model providers: one `chat()` call per turn, streamed, timed, and abortable.

  anthropic          Claude models through the official Anthropic SDK (pip install anthropic)
  openai             OpenAI chat completions
  openai_compatible  anything that speaks the OpenAI API: LM Studio, llama.cpp server, vLLM, OpenRouter...
  gemini             Google Gemini REST API
  ollama             Ollama's native API (lets us set num_ctx and read exact tokens/s)
  mock               canned answers for dry runs and selftest (no network)

Local HTTP providers stream on a worker thread so the GPU guard can cut a generation off
mid-answer: shutting the socket down makes the server stop generating.
"""
from __future__ import annotations

import http.client
import json
import os
import queue
import socket
import ssl
import threading
import time
import urllib.parse
from dataclasses import dataclass, field


class ProviderError(Exception):
    pass


class ThermalAbort(Exception):
    pass


class GenerationTimeout(Exception):
    pass


@dataclass
class ChatResult:
    text: str = ""
    ttft_s: float | None = None          # time to first token
    seconds: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None
    tokens_per_s: float | None = None
    finish_reason: str = ""
    refused: bool = False
    extra: dict = field(default_factory=dict)


def is_local(spec: dict) -> bool:
    if "local" in spec:
        return bool(spec["local"])
    if spec.get("provider") == "ollama":
        return True
    host = urllib.parse.urlparse(spec.get("base_url", "")).hostname or ""
    return host in ("localhost", "127.0.0.1", "0.0.0.0", "::1") or host.endswith(".local")


# ---------------------------------------------------------------- raw streaming HTTP

def _connect(url: str, timeout: float):
    u = urllib.parse.urlparse(url)
    port = u.port or (443 if u.scheme == "https" else 80)
    proxy = None
    if u.hostname not in ("localhost", "127.0.0.1", "::1"):
        no_proxy = os.environ.get("NO_PROXY", os.environ.get("no_proxy", ""))
        if not any(u.hostname.endswith(h.strip().lstrip(".")) for h in no_proxy.split(",") if h.strip()):
            proxy = os.environ.get("HTTPS_PROXY" if u.scheme == "https" else "HTTP_PROXY") or \
                os.environ.get("https_proxy" if u.scheme == "https" else "http_proxy")
    if u.scheme == "https":
        ctx = ssl.create_default_context(cafile=os.environ.get("SSL_CERT_FILE") or None)
        if proxy:
            p = urllib.parse.urlparse(proxy)
            conn = http.client.HTTPSConnection(p.hostname, p.port or 80, timeout=timeout, context=ctx)
            conn.set_tunnel(u.hostname, port)
        else:
            conn = http.client.HTTPSConnection(u.hostname, port, timeout=timeout, context=ctx)
    else:
        conn = http.client.HTTPConnection(u.hostname, port, timeout=timeout)
    path = u.path + (f"?{u.query}" if u.query else "")
    return conn, path


def stream_lines(url: str, headers: dict, body: dict, on_line, *, timeout_s: float,
                 abort_check=None, read_timeout_s: float = 900) -> None:
    """POST `body`, feed each response line to on_line(bytes). Abortable from this thread."""
    q: queue.Queue = queue.Queue(maxsize=10000)
    holder: dict = {}

    def worker():
        try:
            conn, path = _connect(url, read_timeout_s)
            holder["conn"] = conn
            conn.connect()
            data = json.dumps(body).encode()
            conn.request("POST", path, body=data, headers={"Content-Type": "application/json", **headers})
            resp = conn.getresponse()
            if resp.status >= 400:
                raise ProviderError(f"HTTP {resp.status}: {resp.read(4000).decode(errors='replace')}")
            for raw in resp:
                q.put(("line", raw))
            q.put(("done", None))
        except Exception as e:  # noqa: BLE001 - passed to the caller's thread
            q.put(("error", e))

    def kill():
        conn = holder.get("conn")
        if conn is not None:
            try:
                if conn.sock:
                    conn.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            conn.close()

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    start = last_check = time.monotonic()
    while True:
        try:
            kind, val = q.get(timeout=0.5)
        except queue.Empty:
            kind, val = None, None
        now = time.monotonic()
        if kind is None or now - last_check >= 0.5:
            last_check = now
            reason = abort_check() if abort_check else None
            if reason:
                kill()
                raise ThermalAbort(reason)
            if now - start > timeout_s:
                kill()
                raise GenerationTimeout(f"no complete answer after {timeout_s:.0f}s")
        if kind == "line":
            on_line(val)
        elif kind == "done":
            kill()
            return
        elif kind == "error":
            kill()
            raise val if isinstance(val, ProviderError) else ProviderError(f"{type(val).__name__}: {val}")


# ---------------------------------------------------------------- providers

class Provider:
    def __init__(self, spec: dict, defaults: dict):
        self.spec = spec
        self.model = spec.get("model", "")
        self.temperature = spec.get("temperature", defaults.get("temperature"))
        self.max_tokens = int(spec.get("max_tokens", defaults.get("max_tokens", 16000)))

    def api_key(self, default_env: str) -> str | None:
        env = self.spec.get("api_key_env", default_env)
        return os.environ.get(env) if env else None

    def chat(self, messages: list[dict], system: str, *, max_tokens: int | None = None,
             timeout_s: float = 600, abort_check=None, json_schema: dict | None = None) -> ChatResult:
        raise NotImplementedError

    def unload(self) -> None:
        """Free GPU memory after a local model's turn (where the server supports it)."""


class AnthropicProvider(Provider):
    """Claude via the official SDK. No temperature: current Claude models reject sampling params."""

    def __init__(self, spec, defaults):
        super().__init__(spec, defaults)
        try:
            import anthropic
        except ImportError as e:
            raise ProviderError("the anthropic package is missing: pip install -r requirements.txt") from e
        self.sdk = anthropic
        key = self.api_key("ANTHROPIC_API_KEY")
        kwargs = {"max_retries": 3}
        if key:
            kwargs["api_key"] = key
        if spec.get("base_url"):
            kwargs["base_url"] = spec["base_url"]
        # Zero-arg credentials also work: ANTHROPIC_API_KEY or an `ant auth login` profile.
        self.client = anthropic.Anthropic(**kwargs)
        self.effort = spec.get("effort")
        self.fallbacks = spec.get("fallbacks")  # judge only; contestants never fall back to another model

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        a = self.sdk
        params = dict(model=self.model, max_tokens=max_tokens or self.max_tokens, messages=messages)
        if system:
            params["system"] = system
        out_cfg = {}
        if self.effort:
            out_cfg["effort"] = self.effort
        if json_schema:
            out_cfg["format"] = {"type": "json_schema", "schema": json_schema}
        if out_cfg:
            params["output_config"] = out_cfg
        api = self.client.with_options(timeout=timeout_s).messages
        if self.fallbacks:
            api = self.client.with_options(timeout=timeout_s).beta.messages
            params["betas"] = ["server-side-fallback-2026-07-01"]
            params["fallbacks"] = self.fallbacks
        t0 = time.monotonic()
        ttft = None
        parts = []
        try:
            with api.stream(**params) as stream:
                for text in stream.text_stream:
                    if ttft is None:
                        ttft = time.monotonic() - t0
                    parts.append(text)
                    if time.monotonic() - t0 > timeout_s:
                        raise GenerationTimeout(f"no complete answer after {timeout_s:.0f}s")
                msg = stream.get_final_message()
        except a.APITimeoutError as e:
            raise GenerationTimeout(str(e)) from e
        except a.AuthenticationError as e:
            raise ProviderError(f"authentication failed: {e.message}") from e
        except a.NotFoundError as e:
            raise ProviderError(f"model not found: {e.message}") from e
        except a.RateLimitError as e:
            raise ProviderError(f"rate limited after retries: {e.message}") from e
        except a.APIStatusError as e:
            raise ProviderError(f"API error {e.status_code}: {e.message}") from e
        except a.APIConnectionError as e:
            raise ProviderError(f"network error: {e}") from e
        secs = time.monotonic() - t0
        text = "".join(b.text for b in msg.content if b.type == "text")
        out_tok = msg.usage.output_tokens
        gen_secs = secs - (ttft or 0)
        return ChatResult(text=text, ttft_s=ttft, seconds=secs, input_tokens=msg.usage.input_tokens,
                          output_tokens=out_tok, tokens_per_s=(out_tok / gen_secs) if out_tok and gen_secs > 0.05 else None,
                          finish_reason=msg.stop_reason or "", refused=msg.stop_reason == "refusal",
                          extra={"served_by": msg.model})


class OpenAICompatibleProvider(Provider):
    default_base = "http://localhost:1234/v1"
    default_key_env = ""
    token_param = "max_tokens"

    def __init__(self, spec, defaults):
        super().__init__(spec, defaults)
        self.base = spec.get("base_url", self.default_base).rstrip("/")
        self.token_param = spec.get("token_param", self.token_param)

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        msgs = ([{"role": "system", "content": system}] if system else []) + messages
        body = {"model": self.model, "messages": msgs, "stream": True,
                self.token_param: max_tokens or self.max_tokens, "stream_options": {"include_usage": True}}
        if self.temperature is not None:
            body["temperature"] = self.temperature
        if self.spec.get("reasoning_effort"):
            body["reasoning_effort"] = self.spec["reasoning_effort"]
        body.update(self.spec.get("extra_body", {}))
        headers = {}
        key = self.api_key(self.default_key_env)
        if key:
            headers["Authorization"] = f"Bearer {key}"
        r = ChatResult()
        parts: list[str] = []
        t0 = time.monotonic()

        def on_line(raw: bytes):
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                return
            data = line[5:].strip()
            if data == "[DONE]":
                return
            try:
                ev = json.loads(data)
            except json.JSONDecodeError:
                return
            if ev.get("error"):
                raise ProviderError(str(ev["error"]))
            for ch in ev.get("choices") or []:
                piece = (ch.get("delta") or {}).get("content")
                if piece:
                    if r.ttft_s is None:
                        r.ttft_s = time.monotonic() - t0
                    parts.append(piece)
                if ch.get("finish_reason"):
                    r.finish_reason = ch["finish_reason"]
            if ev.get("usage"):
                r.input_tokens = ev["usage"].get("prompt_tokens")
                r.output_tokens = ev["usage"].get("completion_tokens")

        stream_lines(f"{self.base}/chat/completions", headers, body, on_line,
                     timeout_s=timeout_s, abort_check=abort_check)
        r.seconds = time.monotonic() - t0
        r.text = "".join(parts)
        gen = r.seconds - (r.ttft_s or 0)
        if r.output_tokens and gen > 0.05:
            r.tokens_per_s = r.output_tokens / gen
        r.refused = r.finish_reason == "content_filter"
        return r


class OpenAIProvider(OpenAICompatibleProvider):
    default_base = "https://api.openai.com/v1"
    default_key_env = "OPENAI_API_KEY"
    token_param = "max_completion_tokens"


class GeminiProvider(Provider):
    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        key = self.api_key("GEMINI_API_KEY")
        if not key:
            raise ProviderError("GEMINI_API_KEY is not set")
        base = self.spec.get("base_url", "https://generativelanguage.googleapis.com/v1beta").rstrip("/")
        contents = [{"role": "model" if m["role"] == "assistant" else "user", "parts": [{"text": m["content"]}]}
                    for m in messages]
        gen_cfg = {"maxOutputTokens": max_tokens or self.max_tokens}
        if self.temperature is not None:
            gen_cfg["temperature"] = self.temperature
        body = {"contents": contents, "generationConfig": gen_cfg}
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        r = ChatResult()
        parts: list[str] = []
        t0 = time.monotonic()

        def on_line(raw: bytes):
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                return
            ev = json.loads(line[5:])
            for cand in ev.get("candidates") or []:
                for p in (cand.get("content") or {}).get("parts") or []:
                    if p.get("text") and not p.get("thought"):
                        if r.ttft_s is None:
                            r.ttft_s = time.monotonic() - t0
                        parts.append(p["text"])
                if cand.get("finishReason"):
                    r.finish_reason = cand["finishReason"]
            um = ev.get("usageMetadata") or {}
            if um:
                r.input_tokens = um.get("promptTokenCount", r.input_tokens)
                r.output_tokens = um.get("candidatesTokenCount", r.output_tokens)

        url = f"{base}/models/{self.model}:streamGenerateContent?alt=sse"
        stream_lines(url, {"x-goog-api-key": key}, body, on_line, timeout_s=timeout_s, abort_check=abort_check)
        r.seconds = time.monotonic() - t0
        r.text = "".join(parts)
        gen = r.seconds - (r.ttft_s or 0)
        if r.output_tokens and gen > 0.05:
            r.tokens_per_s = r.output_tokens / gen
        r.refused = r.finish_reason in ("SAFETY", "PROHIBITED_CONTENT", "BLOCKLIST")
        return r


class OllamaProvider(Provider):
    def __init__(self, spec, defaults):
        super().__init__(spec, defaults)
        self.base = spec.get("base_url", "http://localhost:11434").rstrip("/")

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        msgs = ([{"role": "system", "content": system}] if system else []) + messages
        options = {"num_predict": max_tokens or self.max_tokens}
        if self.temperature is not None:
            options["temperature"] = self.temperature
        options.update(self.spec.get("options", {}))
        body = {"model": self.model, "messages": msgs, "stream": True, "options": options,
                "keep_alive": self.spec.get("keep_alive", "10m")}
        if "think" in self.spec:
            body["think"] = self.spec["think"]
        r = ChatResult()
        parts: list[str] = []
        t0 = time.monotonic()

        def on_line(raw: bytes):
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                return
            ev = json.loads(line)
            if ev.get("error"):
                raise ProviderError(ev["error"])
            piece = (ev.get("message") or {}).get("content")
            if piece:
                if r.ttft_s is None:
                    r.ttft_s = time.monotonic() - t0
                parts.append(piece)
            if ev.get("done"):
                r.finish_reason = ev.get("done_reason", "stop")
                r.input_tokens = ev.get("prompt_eval_count")
                r.output_tokens = ev.get("eval_count")
                if ev.get("eval_count") and ev.get("eval_duration"):
                    r.tokens_per_s = ev["eval_count"] / (ev["eval_duration"] / 1e9)
                if ev.get("prompt_eval_count") and ev.get("prompt_eval_duration"):
                    r.extra["prompt_tokens_per_s"] = round(ev["prompt_eval_count"] / (ev["prompt_eval_duration"] / 1e9), 1)

        stream_lines(f"{self.base}/api/chat", {}, body, on_line, timeout_s=timeout_s, abort_check=abort_check)
        r.seconds = time.monotonic() - t0
        r.text = "".join(parts)
        num_ctx = options.get("num_ctx")
        if num_ctx and r.input_tokens and r.input_tokens >= int(num_ctx) - 8:
            r.extra["warning"] = f"prompt filled the whole context window (num_ctx={num_ctx}); Ollama cut the start of it off"
        return r

    def unload(self):
        try:
            stream_lines(f"{self.base}/api/generate", {}, {"model": self.model, "keep_alive": 0}, lambda _l: None,
                         timeout_s=60)
        except Exception:
            pass


class MockProvider(Provider):
    """Answers with the test's reference answer (perfect contestant) or a fixed text. No network."""

    def __init__(self, spec, defaults):
        super().__init__(spec, defaults)
        self.behaviour = spec.get("behaviour", "reference")   # reference | dunno | echo
        self.delay = float(spec.get("delay_s", 0.05))
        self.reference: str = ""
        self.tool_script: list[str] = []

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        t0 = time.monotonic()
        end = t0 + self.delay
        while time.monotonic() < end:
            reason = abort_check() if abort_check else None
            if reason:
                raise ThermalAbort(reason)
            time.sleep(min(0.02, self.delay))
        if json_schema:  # used as a judge
            text = json.dumps({"criteria": [{"name": "overall", "score": 7, "reason": "mock judge"}],
                               "summary": "mock judge", "confidence": "high", "flag_for_human": False})
        elif self.behaviour == "dunno":
            text = "I am not sure.\n\nFINAL ANSWER: UNKNOWN"
        elif self.behaviour == "echo":
            text = messages[-1]["content"][:200]
        elif self.tool_script:
            turn = sum(1 for m in messages if m["role"] == "assistant")
            text = self.tool_script[min(turn, len(self.tool_script) - 1)]
        else:
            text = self.reference or "FINAL ANSWER: UNKNOWN"
        secs = max(time.monotonic() - t0, 1e-3)
        toks = max(1, len(text) // 4)
        return ChatResult(text=text, ttft_s=secs / 2, seconds=secs, input_tokens=sum(len(m["content"]) for m in messages) // 4,
                          output_tokens=toks, tokens_per_s=toks / secs, finish_reason="stop")


PROVIDERS = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "openai_compatible": OpenAICompatibleProvider,
    "lmstudio": OpenAICompatibleProvider,
    "llamacpp": OpenAICompatibleProvider,
    "gemini": GeminiProvider,
    "ollama": OllamaProvider,
    "mock": MockProvider,
}


def make_provider(spec: dict, defaults: dict | None = None) -> Provider:
    name = spec.get("provider", "")
    if name not in PROVIDERS:
        raise ProviderError(f"unknown provider '{name}' (choose one of: {', '.join(PROVIDERS)})")
    return PROVIDERS[name](spec, defaults or {})
