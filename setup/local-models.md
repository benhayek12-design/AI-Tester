# Local models - LM Studio or Ollama on your own GPU

**LM Studio is enough; you do not need Ollama.** Both work, and both get an automatic context window.

- **LM Studio (0.4 or newer):** start the server in LM Studio's Developer tab (port 1234). In the control panel,
  Models → *Add local models* lists everything you have downloaded. AI-Tester loads each model itself through
  LM Studio's REST API, with the context window each test needs, and unloads it when that model is done.
- **Ollama:** install it, `ollama pull <model>`, and the panel lists it the same way.
- **llama.cpp's server** cannot be resized from outside: start it with a large `-c`.

Local models run in [stage 02.2](../stages/02_run/02_local/CONTEXT.md), after every cloud model, one model and one
test at a time, under the GPU heat guard. That contract says how the window is sized and how the guard keeps your
GPU cool. A useful pattern: cloud first (`--models cloud`), then local overnight (`--models local`).

## Settings per model, in `_shared/models.yaml`

| Field | Effect |
|---|---|
| `context: auto` | the default: the window is sized for each test |
| `context: 32768` | a fixed window for every test |
| `max_context: 65536` | a cap, if large windows run out of VRAM on your GPU |

Global sizing settings (room kept for the answer, characters per token) are under `auto_context:` in
`_shared/competition.yaml`.
