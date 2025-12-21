# Debate LLM Local

## Project Overview
**Debate LLM Local** is a Python-based interactive application that facilitates debates between two local Large Language Models (LLMs) running via Ollama. The interface is built with [Streamlit](https://streamlit.io/), allowing users to orchestrate conversations, intervene, and export the dialogue.

**Note:** The user interface and code comments are primarily in Spanish ("Debate entre LLMs Locales").

## Key Features
*   **Dual Model Selection:** Choose two distinct models (Model A and Model B) from your local Ollama instance.
*   **Debate Orchestration:**
    *   Define a starting topic.
    *   Control the flow manually ("Next Turn") or automatically ("Auto-play X turns").
    *   User intervention/steering via chat input.
*   **Customization:** Adjust temperature and token limits.
*   **Export:** Save the debate transcript as a `.txt` file.

## Technical Stack
*   **Language:** Python 3.12
*   **Frontend/Framework:** Streamlit
*   **LLM Backend:** Ollama (via `ollama` Python library)

## Setup & Usage

### Prerequisites
1.  **Ollama**: Ensure [Ollama](https://ollama.com/) is installed and running locally.
2.  **Models**: You need at least one (ideally two) models pulled in Ollama (e.g., `ollama pull llama3`, `ollama pull mistral`).

### Installation
The project uses a virtual environment located in `venv/`.

```bash
# Activate the virtual environment
source venv/bin/activate
```

### Running the Application
To start the web interface:

```bash
streamlit run app.py
```

The application will typically open at `http://localhost:8501`.

## File Structure
*   `app.py`: The main application logic, including UI rendering, model interaction, and session state management.
*   `venv/`: Python virtual environment containing dependencies (Streamlit, Ollama, etc.).

## Code Conventions
*   **Style:** Standard Python PEP 8.
*   **Language:** UI strings and code comments are in Spanish.
*   **State Management:** Uses `st.session_state` to persist the chat history and model selections across re-runs.
