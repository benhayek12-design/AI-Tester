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
import shutil
import socket
import ssl
import subprocess
import tempfile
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
    reasoning: str = ""                  # the model's visible thinking, where the provider sends it


def is_local(spec: dict) -> bool:
    if "local" in spec:
        return bool(spec["local"])
    if spec.get("provider") in ("ollama", "lmstudio"):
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


def request_json(method: str, url: str, body: dict | None = None, headers: dict | None = None,
                 timeout: float = 60):
    """One plain (non-streaming) JSON request. Raises ProviderError on HTTP errors."""
    conn, path = _connect(url, timeout)
    try:
        data = json.dumps(body).encode() if body is not None else None
        hdrs = {"Content-Type": "application/json", **(headers or {})}
        conn.request(method, path, body=data, headers=hdrs)
        resp = conn.getresponse()
        raw = resp.read()
        if resp.status >= 400:
            raise ProviderError(f"HTTP {resp.status} from {url}: {raw[:500].decode(errors='replace')}")
        return json.loads(raw or b"null")
    except (OSError, http.client.HTTPException) as e:
        raise ProviderError(f"cannot reach {url}: {e}") from e
    finally:
        conn.close()


# ---------------------------------------------------------------- providers

def flatten_messages(messages: list[dict]) -> str:
    """CLI tools take one prompt: a multi-turn tool-use conversation is written out as a transcript."""
    if len(messages) == 1:
        return messages[0]["content"]
    parts = ["The conversation so far is below. Write only your next message.\n"]
    for m in messages:
        parts.append(f"<{m['role']}>\n{m['content']}\n</{m['role']}>")
    return "\n\n".join(parts)


SUBSCRIPTION_PROVIDERS = ("claude_code", "codex")


class Provider:
    def __init__(self, spec: dict, defaults: dict):
        self.spec = spec
        self.listener = None   # optional callable(kind, piece): kind "thinking" or "answer", as text streams in
        self.model = spec.get("model", "")
        self.temperature = spec.get("temperature", defaults.get("temperature"))
        self.max_tokens = int(spec.get("max_tokens", defaults.get("max_tokens", 16000)))

    def _emit(self, kind: str, piece: str) -> None:
        """Pass a streamed piece to the listener (the control panel's Office view). Never breaks a run."""
        if self.listener and piece:
            try:
                self.listener(kind, piece)
            except Exception:  # noqa: BLE001
                pass

    def api_key(self, default_env: str) -> str | None:
        env = self.spec.get("api_key_env", default_env)
        return os.environ.get(env) if env else None

    def chat(self, messages: list[dict], system: str, *, max_tokens: int | None = None,
             timeout_s: float = 600, abort_check=None, json_schema: dict | None = None) -> ChatResult:
        raise NotImplementedError

    def ensure_context(self, need: int, cfg: dict) -> dict:
        """Make sure the context window holds `need` tokens. Returns facts for the answer file."""
        return {}

    def unload(self) -> None:
        """Free GPU memory after a local model's turn (where the server supports it)."""

    def _context_setting(self):
        """(fixed size or None for auto, user cap or None)."""
        c = self.spec.get("context", "auto")
        fixed = None if str(c).lower() == "auto" else int(c)
        return fixed, (int(self.spec["max_context"]) if self.spec.get("max_context") else None)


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
                    self._emit("answer", text)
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
        thinking = "\n\n".join(getattr(b, "thinking", "") or "" for b in msg.content if b.type == "thinking").strip()
        return ChatResult(text=text, ttft_s=ttft, seconds=secs, input_tokens=msg.usage.input_tokens,
                          output_tokens=out_tok, tokens_per_s=(out_tok / gen_secs) if out_tok and gen_secs > 0.05 else None,
                          finish_reason=msg.stop_reason or "", refused=msg.stop_reason == "refusal",
                          extra={"served_by": msg.model}, reasoning=thinking)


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
        thinking: list[str] = []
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
                delta = ch.get("delta") or {}
                thought = delta.get("reasoning_content") or delta.get("reasoning")
                if isinstance(thought, str) and thought:
                    thinking.append(thought)
                    self._emit("thinking", thought)
                piece = delta.get("content")
                if piece:
                    if r.ttft_s is None:
                        r.ttft_s = time.monotonic() - t0
                    parts.append(piece)
                    self._emit("answer", piece)
                if ch.get("finish_reason"):
                    r.finish_reason = ch["finish_reason"]
            if ev.get("usage"):
                r.input_tokens = ev["usage"].get("prompt_tokens")
                r.output_tokens = ev["usage"].get("completion_tokens")

        stream_lines(f"{self.base}/chat/completions", headers, body, on_line,
                     timeout_s=timeout_s, abort_check=abort_check)
        r.seconds = time.monotonic() - t0
        r.text = "".join(parts)
        r.reasoning = "".join(thinking)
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
        self.num_ctx: int | None = None        # chosen per test by ensure_context
        self._model_max: int | None = None

    def model_max_context(self) -> int | None:
        if self._model_max is None:
            try:
                info = request_json("POST", f"{self.base}/api/show", {"model": self.model}, timeout=60)
                vals = [v for k, v in (info.get("model_info") or {}).items() if k.endswith(".context_length")]
                self._model_max = int(vals[0]) if vals else 0
            except (ProviderError, ValueError):
                self._model_max = 0
        return self._model_max or None

    def ensure_context(self, need, cfg):
        from context_window import choose
        if "num_ctx" in (self.spec.get("options") or {}):      # set by hand: leave it alone
            fixed = int(self.spec["options"]["num_ctx"])
            return {"context_window": fixed, **({"context_warning": f"test needs ~{need} tokens, num_ctx is {fixed}"}
                                                if need > fixed else {})}
        fixed, cap = self._context_setting()
        cap = cap or (cfg.get("auto_context") or {}).get("max_context")
        if fixed:
            self.num_ctx = fixed
            return {"context_window": fixed}
        size, warning = choose(need, self.model_max_context(), cap)
        self.num_ctx = size
        return {"context_window": size, **({"context_warning": warning} if warning else {})}

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        msgs = ([{"role": "system", "content": system}] if system else []) + messages
        options = {"num_predict": max_tokens or self.max_tokens}
        if self.temperature is not None:
            options["temperature"] = self.temperature
        if self.num_ctx:
            options["num_ctx"] = self.num_ctx
        options.update(self.spec.get("options", {}))
        body = {"model": self.model, "messages": msgs, "stream": True, "options": options,
                "keep_alive": self.spec.get("keep_alive", "10m")}
        if "think" in self.spec:
            body["think"] = self.spec["think"]
        r = ChatResult()
        parts: list[str] = []
        thinking: list[str] = []
        t0 = time.monotonic()

        def on_line(raw: bytes):
            line = raw.decode("utf-8", "replace").strip()
            if not line:
                return
            ev = json.loads(line)
            if ev.get("error"):
                raise ProviderError(ev["error"])
            thought = (ev.get("message") or {}).get("thinking")
            if thought:
                thinking.append(thought)
                self._emit("thinking", thought)
            piece = (ev.get("message") or {}).get("content")
            if piece:
                if r.ttft_s is None:
                    r.ttft_s = time.monotonic() - t0
                parts.append(piece)
                self._emit("answer", piece)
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
        r.reasoning = "".join(thinking)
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


class NotEnoughMemory(ProviderError):
    """A local model was refused before loading: it would not fit in free memory. Not retried."""


def free_memory_bytes() -> int | None:
    """Memory a model can load into right now: free RAM, plus free VRAM on an NVIDIA card. None if unknown."""
    ram = None
    try:
        if os.name == "nt":
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                ram = int(st.ullAvailPhys)
        elif os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo", encoding="ascii") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        ram = int(line.split()[1]) * 1024
    except Exception:  # noqa: BLE001
        ram = None
    if ram is None:
        return None
    vram = 0
    smi = shutil.which("nvidia-smi")
    if smi:
        try:
            out = subprocess.run([smi, "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                                 capture_output=True, text=True, timeout=10).stdout
            vram = sum(int(x) for x in out.split() if x.strip().isdigit()) * 1024 * 1024
        except Exception:  # noqa: BLE001
            vram = 0
    return ram + vram


class LMStudioProvider(OpenAICompatibleProvider):
    """LM Studio. Answers through its OpenAI-compatible endpoint; loads the model with the right
    context length through LM Studio's REST API (LM Studio 0.4 or newer)."""

    default_key_env = "LM_API_TOKEN"

    def __init__(self, spec, defaults):
        spec = dict(spec)
        root = spec.get("base_url", "http://localhost:1234").rstrip("/")
        root = root[:-3] if root.endswith("/v1") else root
        spec["base_url"] = root + "/v1"
        super().__init__(spec, defaults)
        self.root = root
        self.instance: str | None = None
        self.loaded_ctx = 0
        self.rest_ok = True

    def _headers(self):
        key = self.api_key(self.default_key_env)
        return {"Authorization": f"Bearer {key}"} if key else {}

    def _info(self) -> dict | None:
        data = request_json("GET", f"{self.root}/api/v1/models", headers=self._headers(), timeout=30)
        for m in data.get("models", []):
            ids = {m.get("key")} | set(m.get("variants") or []) | {i.get("id") for i in m.get("loaded_instances") or []}
            if self.model in ids:
                return m
        raise ProviderError(f"LM Studio has no model '{self.model}'. Downloaded models: "
                            + ", ".join(m.get("key", "?") for m in data.get("models", [])))

    def ensure_context(self, need, cfg):
        from context_window import choose
        if not self.rest_ok:
            return {}
        try:
            info = self._info()
        except ProviderError as e:
            if "HTTP 404" in str(e):  # LM Studio older than 0.4: no REST API, use the model as loaded
                self.rest_ok = False
                return {"context_warning": "LM Studio is too old to set the context window (update to 0.4+); "
                                           "using the window it was loaded with"}
            raise
        fixed, cap = self._context_setting()
        cap = cap or (cfg.get("auto_context") or {}).get("max_context")
        size, warning = (fixed, "") if fixed else choose(need, info.get("max_context_length"), cap)
        facts = {"context_window": size, **({"context_warning": warning} if warning else {})}
        loaded = [(i.get("id"), (i.get("config") or {}).get("context_length") or 0) for i in info.get("loaded_instances") or []]
        big_enough = [i for i in loaded if i[1] >= size]
        if big_enough:  # already loaded with room to spare: no reload
            self.instance, self.loaded_ctx = big_enough[0]
            facts["context_window"] = self.loaded_ctx
            return facts
        for inst, _ in loaded:  # too small: unload, then load bigger
            request_json("POST", f"{self.root}/api/v1/models/unload", {"instance_id": inst}, self._headers(), timeout=120)
        self.unload_others()     # one model in memory at a time: a second one can freeze a laptop
        self._check_memory(info, size, cfg)
        res = request_json("POST", f"{self.root}/api/v1/models/load",
                           {"model": info.get("key", self.model), "context_length": size, "echo_load_config": True},
                           self._headers(), timeout=900)
        self.instance = res.get("instance_id") or self.model
        self.loaded_ctx = (res.get("load_config") or {}).get("context_length") or size
        facts["context_window"] = self.loaded_ctx
        facts["model_load_seconds"] = res.get("load_time_seconds")
        return facts

    def unload_others(self):
        """Unload every other chat model LM Studio holds, so only this one is in memory."""
        data = request_json("GET", f"{self.root}/api/v1/models", headers=self._headers(), timeout=30)
        for m in data.get("models", []):
            if m.get("type") != "llm":
                continue
            for i in m.get("loaded_instances") or []:
                if i.get("id") and i.get("id") != self.instance:
                    try:
                        request_json("POST", f"{self.root}/api/v1/models/unload", {"instance_id": i["id"]},
                                     self._headers(), timeout=120)
                    except ProviderError:
                        pass

    def _check_memory(self, info, context, cfg):
        """Refuse to load a model that will not fit in free memory: an overfull machine freezes, it does not fail."""
        safety = cfg.get("safety") or {}
        if not safety.get("memory_check", True):
            return
        free = free_memory_bytes()
        size = info.get("size_bytes") or 0
        if free is None or not size:
            return
        gb = 1024 ** 3
        need = size + context / 1000 * float(safety.get("kv_mb_per_1k_tokens", 64)) * 1024 ** 2 \
            + float(safety.get("ram_reserve_gb", 3)) * gb
        if need > free:
            raise NotEnoughMemory(f"not enough free memory to load {self.model} safely with a {context}-token window: "
                                f"needs about {need / gb:.1f} GB, {free / gb:.1f} GB is free. Close other apps, set a "
                                f"lower max_context for this model, or switch it off.")

    def chat(self, messages, system, **kw):
        saved = self.model
        self.model = self.instance or self.model
        try:
            return super().chat(messages, system, **kw)
        finally:
            self.model = saved

    def unload(self):
        if self.instance and self.rest_ok:
            try:
                request_json("POST", f"{self.root}/api/v1/models/unload", {"instance_id": self.instance},
                             self._headers(), timeout=120)
            except ProviderError:
                pass
        self.instance, self.loaded_ctx = None, 0


class ClaudeCodeProvider(Provider):
    """Claude through the Claude Code CLI (`claude -p`), signed in with a Claude subscription.

    No API key is used: any ANTHROPIC_API_KEY is hidden from the CLI so it runs on the
    subscription, within the plan's usage limits. Built-in tools are switched off and the
    competition's system prompt replaces Claude Code's own, so Claude answers like any contestant.
    """

    def __init__(self, spec, defaults):
        super().__init__(spec, defaults)
        self.cmd = shutil.which(spec.get("command", "claude"))
        if not self.cmd:
            raise ProviderError("the Claude Code CLI ('claude') is not installed or not on PATH. Install it, "
                                "run `claude` once and sign in with your Claude account")
        self.effort = spec.get("effort")

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        args = [self.cmd, "-p", "--output-format", "json", "--tools", "",
                "--strict-mcp-config", "--no-session-persistence"]
        if self.model and self.model != "default":   # `default`: whatever model the Claude plan uses by default
            args += ["--model", self.model]
        if system:
            args += ["--system-prompt", system]
        if self.effort:
            args += ["--effort", str(self.effort)]
        if json_schema:
            args += ["--json-schema", json.dumps(json_schema)]
        env = dict(os.environ)
        if self.spec.get("use_subscription", True):
            for k in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
                env.pop(k, None)
        t0 = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="aitester-cc-") as cwd:  # empty folder: no project files to read
            try:
                proc = subprocess.run(args, input=flatten_messages(messages), capture_output=True, text=True,
                                      encoding="utf-8", timeout=timeout_s, cwd=cwd, env=env)
            except subprocess.TimeoutExpired as e:
                raise GenerationTimeout(f"no complete answer after {timeout_s:.0f}s") from e
        secs = time.monotonic() - t0
        data = None
        for line in reversed(proc.stdout.strip().splitlines()):
            try:
                data = json.loads(line)
                break
            except json.JSONDecodeError:
                continue
        if not isinstance(data, dict):
            raise ProviderError(f"claude exited {proc.returncode}: {(proc.stderr or proc.stdout)[-600:]}")
        if data.get("is_error"):
            raise ProviderError(f"Claude Code: {str(data.get('result') or data.get('subtype'))[:600]}")
        text = data.get("result") or ""
        if json_schema and data.get("structured_output") is not None:
            text = json.dumps(data["structured_output"])
        usage = data.get("usage") or {}
        out_tok = usage.get("output_tokens")
        api_secs = (data.get("duration_api_ms") or data.get("duration_ms") or secs * 1000) / 1000
        stop = data.get("stop_reason") or data.get("subtype") or ""
        return ChatResult(text=text, seconds=secs, input_tokens=usage.get("input_tokens"), output_tokens=out_tok,
                          tokens_per_s=(out_tok / api_secs) if out_tok and api_secs > 0.05 else None,
                          finish_reason=str(stop), refused=stop == "refusal",
                          extra={"via": "claude-code-subscription"})


class CodexProvider(Provider):
    """ChatGPT models through OpenAI's Codex CLI (`codex exec`), signed in with a ChatGPT subscription.

    Any OPENAI_API_KEY is hidden from the CLI so it runs on the plan. The competition's system prompt
    replaces Codex's own instructions, web search is off, and it runs read-only in an empty folder.
    Codex cannot switch its shell tool off completely: commands it runs anyway are counted in
    the answer file (`commands_run`), so you can see if a model leaned on running code.
    """

    NO_TOOLS = ("\n\nAnswer directly in your reply. Do not run commands, read files or use any tools: "
                "they are not part of this test.")

    def __init__(self, spec, defaults):
        super().__init__(spec, defaults)
        self.cmd = shutil.which(spec.get("command", "codex"))
        if not self.cmd:
            raise ProviderError("the Codex CLI ('codex') is not installed or not on PATH. Install it "
                                "(npm install -g @openai/codex), then run `codex login` and sign in with ChatGPT")
        self.effort = spec.get("effort")

    def chat(self, messages, system, *, max_tokens=None, timeout_s=600, abort_check=None, json_schema=None):
        with tempfile.TemporaryDirectory(prefix="aitester-cx-") as work, \
                tempfile.TemporaryDirectory(prefix="aitester-cx-cfg-") as cfg:
            instr = os.path.join(cfg, "instructions.md")
            with open(instr, "w", encoding="utf-8") as f:
                f.write((system or "You are taking part in a test of AI models.") + self.NO_TOOLS)
            last = os.path.join(cfg, "last.txt")
            args = [self.cmd, "exec", "--json", "--color", "never", "--skip-git-repo-check", "--ephemeral",
                    "--ignore-user-config", "--sandbox", "read-only", "-C", work, "-o", last,
                    "-c", f"model_instructions_file={json.dumps(instr)}", "-c", 'web_search="disabled"',
                    "-c", 'approval_policy="never"', "-c", "include_environment_context=false",
                    "-c", "include_permissions_instructions=false"]
            if self.model and self.model != "default":
                args += ["-m", self.model]
            if self.effort:
                args += ["-c", f'model_reasoning_effort="{self.effort}"']
            if json_schema:
                schema = os.path.join(cfg, "schema.json")
                with open(schema, "w", encoding="utf-8") as f:
                    json.dump(json_schema, f)
                args += ["--output-schema", schema]
            args.append("-")  # prompt from stdin: long prompts are too big for a command line
            env = dict(os.environ)
            if self.spec.get("use_subscription", True):
                for k in ("OPENAI_API_KEY", "CODEX_API_KEY"):
                    env.pop(k, None)
            t0 = time.monotonic()
            try:
                proc = subprocess.run(args, input=flatten_messages(messages), capture_output=True, text=True,
                                      encoding="utf-8", timeout=timeout_s, env=env)
            except subprocess.TimeoutExpired as e:
                raise GenerationTimeout(f"no complete answer after {timeout_s:.0f}s") from e
            secs = time.monotonic() - t0
            usage, messages_out, commands, errors = {}, [], 0, []
            for line in proc.stdout.splitlines():
                try:
                    ev = json.loads(line)
                except json.JSONDecodeError:
                    continue
                kind = ev.get("type")
                item = ev.get("item") or {}
                if kind == "turn.completed":
                    usage = ev.get("usage") or {}
                elif kind in ("turn.failed", "error"):
                    errors.append(str((ev.get("error") or {}).get("message") or ev.get("message") or ev))
                elif kind == "item.completed" and item.get("type") == "agent_message":
                    messages_out.append(item.get("text", ""))
                elif kind == "item.completed" and item.get("type") == "command_execution":
                    commands += 1
            text = ""
            if os.path.exists(last):
                with open(last, encoding="utf-8") as f:
                    text = f.read().strip()
            text = text or (messages_out[-1] if messages_out else "")
        if not text and (errors or proc.returncode):
            err_lines = [l for l in proc.stderr.splitlines() if "error" in l.lower()]
            why = errors[-1] if errors else (err_lines[-1] if err_lines else proc.stderr.strip()[-600:])
            if "not logged in" in why.lower():
                why += " (run `codex login` and choose Sign in with ChatGPT)"
            raise ProviderError(f"Codex: {why or 'no answer'}")
        out_tok = usage.get("output_tokens")
        extra = {"via": "codex-chatgpt-subscription"}
        if commands:
            extra["commands_run"] = commands
        if usage.get("reasoning_output_tokens"):
            extra["reasoning_tokens"] = usage["reasoning_output_tokens"]
        return ChatResult(text=text, seconds=secs, input_tokens=usage.get("input_tokens"), output_tokens=out_tok,
                          tokens_per_s=(out_tok / secs) if out_tok and secs > 0.05 else None,
                          finish_reason="stop", extra=extra)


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
        thought = "" if json_schema else f"(mock) Reading the task: {messages[-1]['content'][:80]!r}..."
        self._emit("thinking", thought)
        for i in range(0, len(text), 200):
            self._emit("answer", text[i:i + 200])
        secs = max(time.monotonic() - t0, 1e-3)
        toks = max(1, len(text) // 4)
        return ChatResult(text=text, ttft_s=secs / 2, seconds=secs, input_tokens=sum(len(m["content"]) for m in messages) // 4,
                          output_tokens=toks, tokens_per_s=toks / secs, finish_reason="stop", reasoning=thought)


PROVIDERS = {
    "anthropic": AnthropicProvider,
    "openai": OpenAIProvider,
    "openai_compatible": OpenAICompatibleProvider,
    "lmstudio": LMStudioProvider,
    "claude_code": ClaudeCodeProvider,
    "codex": CodexProvider,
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
