# LLMs Arena - Agent Guidelines

## Project Overview
**LLMs Arena** is a Python-based Streamlit application that allows users to pit two local LLMs (via Ollama) against each other in debates or Rock-Paper-Scissors games.

- **Tech Stack:** Python 3.12, Streamlit, Ollama
- **Language:** Galician (UI strings, docstrings and code comments). Prompts to LLMs remain in Spanish for better model performance.
- **Runtime Requirement:** Ollama must be running locally

---

## Commands

### Running the Application
```bash
# Activate virtual environment
source venv/bin/activate

# Run the Streamlit app
streamlit run app.py
```

The app runs at `http://localhost:8501`.

### Development
```bash
# Create/update virtual environment
python3 -m venv venv
source venv/bin/activate
pip install streamlit ollama

# Run in debug mode (auto-reload)
streamlit run app.py --server.runOnSave true
```

### Testing
**No formal test suite exists yet.** When adding tests:
- Use `pytest` as the test framework
- Place tests in a `tests/` directory
- Run all tests: `pytest`
- Run a single test: `pytest tests/test_file.py::test_function_name`

---

## Code Style

### General
- Follow **PEP 8** style guide
- Use 4 spaces for indentation
- Maximum line length: 100 characters

### Naming Conventions
| Element | Convention | Example |
|---------|------------|---------|
| Functions | `snake_case` | `obtener_modelos()` |
| Variables | `snake_case` | `modelos_disponibles` |
| Classes | `PascalCase` | `DebateManager` |
| Constants | `UPPER_SNAKE_CASE` | `MAX_TOKENS` |

### Imports
```python
# Standard library first
import time
import random

# Third-party libraries
import streamlit as st
import ollama

# Local imports last (if any)
# from . import utils
```

### Functions
- Use type hints for parameters and return values
- Keep functions under 50 lines
- Single responsibility principle

```python
# Good
def generar_respuesta(modelo: str, mensajes: list[dict], temp: float, tokens: int) -> str:
    """Genera una respuesta del modelo con los parámetros dados."""
    # implementation
    pass

# Avoid
def generar_respuesta(modelo, mensajes, temp, tokens):
    # implementation
```

### Error Handling
- Use try/except blocks sparingly and specifically
- Provide meaningful error messages
- Log errors for debugging

```python
# Good
try:
    respuesta = ollama.list()
    return [m.model for m in respuesta.models]
except Exception as e:
    st.error(f"Error al conectar con Ollama: {e}")
    return ["deepseek-r1:1.5b"]  # Fallback

# Avoid bare except
# except:
```

### Streamlit Patterns
- Use `st.session_state` for persisting state across reruns
- Call `st.rerun()` after modifying session state
- Use `st.spinner()` for async operations
- Use empty placeholders for real-time updates

```python
# State initialization
if "messages" not in st.session_state:
    st.session_state.messages = []

# Real-time updates
placeholder = st.empty()
placeholder.markdown("nuevo contenido")

# User input
user_input = st.chat_input("Escribe tu mensaje...")
if user_input:
    # process input
    st.rerun()
```

### UI Components
- Use Streamlit's native components when possible
- Use columns (`st.columns`) for layouts
- Use tabs (`st.tabs`) for organizing content
- Keep the sidebar clean and organized

---

## File Structure
```
LLMsArena/
├── app.py              # Main application
├── venv/               # Virtual environment
├── .gitignore
├── README.md
├── GEMINI.md           # Project documentation
└── skills/             # Agent skills (separate repo)
```

---

## Adding New Features

1. **Debate Features:** Add to the "Debate" tab in `app.py`
2. **Game Features:** Add to the "Piedra Papel Tijera" tab
3. **Configuration:** Add sidebar controls in the sidebar section
4. **Model Interaction:** Use `ollama.chat()` for LLM calls

### Adding a New Tab
```python
tab1, tab2, tab3 = st.tabs(["Tab 1", "Tab 2", "Tab 3"])

with tab3:
    st.subheader("New Feature")
    # implementation
```

---

## Common Issues

- **Ollama not running:** Ensure `ollama serve` is running before starting the app
- **Model not found:** Pull models with `ollama pull <model-name>`
- **Session state not updating:** Call `st.rerun()` after modifying session state
- **Slow responses:** Reduce `tokens` parameter or increase `temperature`

---

## Future Improvements (When Adding Tests)
- Unit test utility functions (model parsing, game logic)
- Integration tests for Ollama connectivity
- Mock responses for testing without Ollama
