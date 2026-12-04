# LLMs Arena (Debate & Games)

**LLMs Arena** es una aplicación interactiva construida en Python que permite enfrentar a dos Modelos de Lenguaje Grande (LLMs) locales (vía Ollama) en debates intelectuales o juegos competitivos.

La interfaz está construida con [Streamlit](https://streamlit.io/) y ofrece un entorno sencillo para experimentar con diferentes modelos locales.

## Características Principales

### 1. 🗣️ Debate Argumentativo
Enfrenta a dos modelos en una discusión estructurada.
*   **Tema Personalizado:** Define cualquier tópico para el debate (ej. "Linux vs Windows", "El futuro de la IA").
*   **Control Total:**
    *   Avance manual turno por turno.
    *   Modo "Auto-reproducción" para ver varios intercambios seguidos.
    *   **Intervención Humana:** Escribe en el chat para moderar, desviar el tema o aportar nuevos datos.
*   **Exportación:** Guarda la transcripción completa del debate en formato `.txt`.

### 2. 🎮 Piedra, Papel o Tijera
¡Pon a prueba la capacidad de estrategia y aleatoriedad de tus modelos!
*   **Lógica de Juego:** Los modelos analizan el historial de partidas para intentar predecir y vencer al oponente.
*   **Modos:**
    *   Partida individual (con animación).
    *   Simulación rápida de múltiples rondas (ej. 100 partidas seguidas).
*   **Estadísticas:** Marcador en tiempo real y descarga de resultados en `.csv` para análisis.

## Tecnologías Utilizadas

*   **Lenguaje:** Python 3.12
*   **Frontend:** Streamlit
*   **Backend IA:** Ollama (librería `ollama` para Python) e/ou llama.cpp (`llama-server`, API compatible con OpenAI)

## Instalación y Uso

### Requisitos Previos

1.  **Ollama** y/o **llama.cpp**: Debes tener [Ollama](https://ollama.com/) o `llama-server` ejecutándose. Los modelos de llama.cpp aparecen con el prefijo `llama.cpp/` (URL por defecto `http://127.0.0.1:8080`, configurable con la variable `LLAMACPP_URL`; en modo router se listan todos los modelos del servidor).
2.  **Modelos**: Descarga al menos dos modelos. Ejemplos recomendados:
    ```bash
    ollama pull llama3
    ollama pull mistral
    ollama pull gemma
    ```

### Instalación

Clona el repositorio y prepara el entorno:

```bash
git clone https://github.com/tonetxo/LLMsArena.git
cd LLMsArena

# Crear y activar entorno virtual (recomendado)
python3 -m venv venv
source venv/bin/activate  # En Windows: venv\Scripts\activate

# Instalar dependencias
pip install -r requirements.txt
```

### Ejecutar la Aplicación

```bash
streamlit run app.py
```

La aplicación estará disponible en `http://localhost:8501`.

## Configuración

Desde la barra lateral puedes ajustar:
*   **Modelos:** Selecciona el Modelo A y el Modelo B de tu lista local.
*   **Temperatura:** Controla la creatividad/aleatoriedad de las respuestas.
*   **Tokens:** Límite de longitud para las respuestas en el modo debate.
