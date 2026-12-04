# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

See `AGENTS.md` for the full code style (PEP 8, 100-char lines, type hints, naming table). This file
covers what you need to know beyond that.

## Commands

```bash
source venv/bin/activate
pip install -r requirements.txt           # streamlit, ollama, pypdf, httpx
streamlit run app.py                      # http://localhost:8501
streamlit run app.py --server.runOnSave true   # auto-reload while developing
```

Models come from two optional backends, merged into the same selectors: Ollama
(`ollama serve`) and llama.cpp's `llama-server` (default `http://127.0.0.1:8080`, override with
the `LLAMACPP_URL` env var). If neither responds, `obtener_modelos()` falls back to
`MODELOS_FALLBACK`. On this machine llama-server runs in router mode as the user service
`h3ps-llamacpp.service` (`--models-dir ~/gguf-models`, `--models-max 1`); its logs are in
`journalctl --user -u h3ps-llamacpp`.

There is no test suite yet. If you add one: `pytest` in `tests/`, single test with
`pytest tests/test_x.py::test_name`. The pure modules (`rps.py`, `documents.py`, the
validators in `saves.py`/`personalidades.py`/`ollama_client.py`) are testable without Ollama.

## Language conventions

- UI strings, docstrings, comments and log messages: **Galician**.
- Prompts sent to the LLMs: **Spanish** (better model performance). Don't translate them.
- Some identifiers are protocol tokens and must stay as-is: RPS moves `PIEDRA`/`PAPEL`/`TIJERA`,
  RPS history keys `Model_A`/`Move_A`/`Model_B`/`Move_B`/`Ganador`/`Ronda`.
- Function names are a Spanish/Galician mix (`generar_respuesta`, `gardar_estado`); keep the
  existing name when editing, use Galician for new code.

## Architecture

`app.py` is a single Streamlit script (re-executed top to bottom on every interaction) with a
sidebar plus two tabs (Debate, Pedra Papel Tijera). Logic lives in flat modules it imports:

- `ollama_client.py` — despite the name, the backend-agnostic layer: `_chat()` dispatches to
  Ollama or to `llamacpp_client` by model name. `generar_respuesta` builds one flat prompt (optional
  reference document + whole history as `role: content` lines) rendered through a personality
  template and sent as a single `user` message; images go in the `images` field. After each call
  `_liberar_tras_quenda` unloads the model (`ollama stop` / llama.cpp unload) to free VRAM, unless
  the sidebar toggle `manter_cargados` is on. `liberar_toda_vram()` (sidebar button) unloads
  everything loaded in both backends. Model names are regex-validated before
  reaching the subprocess. Empty `content` falls back to the `thinking` field (reasoning models).
  `generar_respuesta` re-raises errors so `ejecutar_turno_debate` can show a specific message.
- `llamacpp_client.py` — llama-server via its OpenAI-compatible HTTP API (`httpx`). Its models
  appear in the UI prefixed with `llama.cpp/` (that prefixed name is also the debate `role`).
  `num_ctx` is ignored there (context is fixed per preset). Unloading uses router-mode
  `POST /models/unload` and is **synchronous** (waits for status `unloaded`): an async unload
  races the next request and the router answers 503/500.
- `personalidades.py` — built-in templates in `PERSONALIDADES` plus user-defined ones persisted to
  `saves/personalidades_custom.json` and mirrored in `st.session_state.custom_personalities`.
  Templates use `__MODELO__`, `__HISTORIAL__`, `__TARGET_WORDS__` placeholders (plain `.replace`,
  not `str.format`, so user text with braces is safe). `__TARGET_WORDS__` = `tokens * 0.6`.
- `saves.py` — named snapshots of session state in `saves/<name>.json`. Only keys listed in
  `ESTADO_KEYS` are persisted; **a new piece of state that should survive save/load must be added
  to both `ESTADO_KEYS` and `_ESTADO_DEFAULTS`**. Names are validated against path traversal.
- `documents.py` — reference docs (.txt/.md/.pdf) truncated by a character-based token estimate
  (`CHARS_POR_TOKEN = 3.5`, measured with Qwen and Gemma tokenizers; words were too unstable);
  images converted to base64.
- `rps.py` — pure game logic, CSV export, and the Spanish history text fed to the RPS prompt
  (last 10 rounds).
- `styles.py` — one big `CUSTOM_CSS` string (vintage/parchment theme) injected via `st.markdown`.

### Debate state model

`st.session_state.messages` is a list of `{"role", "content", "lado"?, "personalidad"?}`.
`role` is `"Usuario"` or the participant name from `nome_participante()`: the model name, or
`"<model> (A)"`/`"<model> (B)"` when both sides use the same model. Turn order goes by `lado`
(`determinar_proximo_lado`), never by model name; messages from old saves without `lado` have it
inferred from `role`. The same rule applies to RPS: `construir_historial_rps` reads moves by side
(`Move_A`/`Move_B`), not by `Model_A`/`Model_B`.

### Streamlit gotchas in this codebase

- Widgets with `key=` own their session_state entry; mutate them only inside `on_click` callbacks
  (see the personality editor and load buttons in the sidebar), not after the widget is rendered —
  this was the cause of recent bugs.
- After mutating state outside a callback, call `st.rerun()`.

## Untracked runtime files

`saves/`, `llms_arena_state.json`, `REVISION.md`, `skills/` (separate repo) and `.nanocoder/` are
gitignored; don't commit them.
