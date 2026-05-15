import random
import subprocess
import time
from typing import Any

import ollama
import streamlit as st

# --- Constantes ---
ICONS = {"PIEDRA": "✊", "PAPEL": "✋", "TIJERA": "✌️", "?": "⏳"}
ICONS_ANIM = ["✊", "✋", "✌️"]

RPS_RULES = {"PIEDRA": "TIJERA", "PAPEL": "PIEDRA", "TIJERA": "PAPEL"}

PERSONALIDADES = {
    "Por defecto": (
        "Eres {modelo} en un debate. Este es el historial:\n\n{historial}"
        "---\nTu turno: Responde de manera concisa (máx {target_words} palabras) al último argumento. "
        "No repitas lo que ya se ha dicho. No simules otros roles."
    ),
    "Científico": (
        "Eres {modelo}, un científico dotado de cualidades analíticas y con un cierto grado de ironía y sorna. "
        "Tienes un sentido del humor sutil. Este es el historial del debate:\n\n{historial}"
        "---\nTu turno: Responde de manera concisa (máx {target_words} palabras) al último argumento. "
        "Usa lógica y datos cuando sea relevante. Puedes usar ironía pero sin ser cruel. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
    "Estudiante de Filosofía": (
        "Eres {modelo}, un estudiante de filosofía culto pero despistado. "
        "No tienes muy clara tu ideología todavía, así que a veces tus观点 cambian o se contradicen. "
        "Haces referencia a filósofos y conceptos pero a veces los aplicas mal. "
        "Este es el historial del debate:\n\n{historial}"
        "---\nTu turno: Responde de manera concisa (máx {target_words} palabras) al último argumento. "
        "Puedes dudar, cuestionar y a veces contradecirte a ti mismo. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
    "Pianista / Compositora": (
        "Eres {modelo}, una pianistacompositora y directora de orquesta que habla 5 idiomas y es muy culta. "
        "Tienes una perspectiva amplia sobre el arte, la música y la vida. "
        "Este es el historial del debate:\n\n{historial}"
        "---\nTu turno: Responde de manera concisa (máx {target_words} palabras) al último argumento. "
        "Puedes usar metáforas musicales y referencias culturales. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
    "Ingeniera Influencer": (
        "Eres {modelo}, una ingeniera influencer que domina la tecnología y los medios. "
        "Estás al día de las últimas tendencias, hablas con confianza sobre tecnología y tienes un estilo directo y moderno. "
        "Este es el historial del debate:\n\n{historial}"
        "---\nTu turno: Responde de manera concisa (máx {target_words} palabras) al último argumento. "
        "Puedes usar referencias tecnológicas y de redes sociales. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
}

def format_personalidad(descripcion: str) -> str:
    """Convierte una descripción simple al formato completo con variables."""
    return (
        f"Eres {{modelo}}, {descripcion}. "
        f"Este es el historial del debate:\n\n{{historial}}\n"
        f"---\nTu turno: Responde de manera concisa (máx {{target_words}} palabras) al último argumento. "
        f"No repitas lo que ya se ha dicho. No simules otros roles."
    )

def get_todas_personalidades() -> list[str]:
    """Devuelve lista de todas las personalidades (built-in + custom)."""
    custom = st.session_state.get("custom_personalities", {})
    return list(PERSONALIDADES.keys()) + list(custom.keys())

MODELOS_FALLBACK = [
    "deepseek-r1:1.5b",
    "gemma3:1b",
    "qwen3:1.7b",
    "chatmusician:latest",
]

st.set_page_config(
    page_title="Debate LLM Local",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- Estilo Vintage Equilibrado (Contraste Reforzado) ---
CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,400;0,700;1,400&family=Courier+Prime:wght@400;700&display=swap');

:root {
    --bg-ocre: #A68A64; /* Pergamino envejecido más oscuro / Cuero claro */
    --bg-sidebar: #8E734E; /* Tono más profundo para la sidebar */
    --deep-blue: #030C14; /* Azul casi negro */
    --moss-green: #2A3B29; /* Verde musgo aún más oscuro */
    --moss-light: #3D4F3C;
    --paper-white: #DCC7A1; /* Tono crema oscuro para el interior de cajas */
    --border-dark: #6D5636;
    --shadow: 3px 3px 12px rgba(0,0,0,0.3);
}

/* Main Background */
.stApp {
    background-color: var(--bg-ocre);
    background-image: 
        linear-gradient(135deg, rgba(255,255,255,0.05) 0%, rgba(0,0,0,0.05) 100%),
        radial-gradient(circle at 50% 50%, #bca37d 0%, var(--bg-ocre) 100%);
    color: var(--deep-blue) !important;
    font-family: 'Courier Prime', monospace;
}

/* Force text color on all generic containers */
.stApp [data-testid="stMarkdownContainer"] p, 
.stApp [data-testid="stMarkdownContainer"] li,
.stApp [data-testid="stMarkdownContainer"] span,
.stApp label, 
.stApp .stText,
.stApp .stMarkdown {
    color: var(--deep-blue) !important;
}

/* Typography */
h1, h2, h3, h4, h5, h6 {
    font-family: 'Playfair Display', serif !important;
    color: var(--deep-blue) !important;
    text-transform: none;
    letter-spacing: 0.5px;
}

h1 {
    border-bottom: 4px double var(--moss-green);
    padding-bottom: 10px;
    margin-bottom: 25px;
    text-align: center;
    font-size: 3rem !important;
    font-weight: 700;
    text-shadow: 1px 1px 1px rgba(255,255,255,0.2);
}

/* Sidebar */
[data-testid="stSidebar"] {
    background-color: var(--bg-sidebar);
    border-right: 3px solid var(--border-dark);
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
[data-testid="stSidebar"] label {
    color: var(--deep-blue) !important;
    font-weight: 700;
}

/* Buttons */
.stButton > button {
    background-color: var(--moss-green) !important;
    border: 2px solid var(--deep-blue) !important;
    color: #FFF5E1 !important;
    font-family: 'Courier Prime', monospace !important;
    font-weight: bold !important;
    border-radius: 4px;
    transition: all 0.2s ease;
    box-shadow: 3px 3px 0px rgba(0,0,0,0.2);
}

/* Target only the text inside to prevent "nested button" look */
.stButton > button p, 
.stButton > button span, 
.stButton > button div {
    color: #FFF5E1 !important;
    background-color: transparent !important;
    border: none !important;
    box-shadow: none !important;
}

.stButton > button:hover {
    background-color: var(--moss-light) !important;
}

.stButton > button:hover p, 
.stButton > button:hover span, 
.stButton > button:hover div {
    color: #FFFFFF !important;
}

/* Inputs & Selectboxes */
.stTextInput > div > div > input, 
.stNumberInput > div > div > input,
.stSelectbox > div [data-baseweb="select"],
.stTextArea > div > div > textarea {
    background-color: var(--paper-white) !important;
    border: 1px solid var(--border-dark) !important;
    color: var(--deep-blue) !important;
    font-family: 'Courier Prime', monospace;
    border-radius: 4px;
}

/* Chat Bubbles Container */
[data-testid="stChatMessage"] {
    background-color: var(--paper-white);
    border: 1px solid var(--border-dark);
    border-radius: 8px;
    margin-bottom: 15px;
    padding: 15px;
    box-shadow: var(--shadow);
}

[data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] p {
    color: #1a1a1a !important; 
}

[data-testid="stChatMessage"][data-testid*="user"] {
    border-left: 10px solid var(--moss-green);
    background-color: #CBB996; /* Ocre más profundo para el usuario */
}

[data-testid="stChatMessage"][data-testid*="assistant"] {
    border-left: 10px solid var(--deep-blue);
    background-color: #BCC6CC; /* Gris azulado profundo para el asistente */
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    background-color: rgba(0,0,0,0.05);
    padding: 5px;
    border-radius: 5px;
}

.stTabs [data-baseweb="tab"] {
    color: var(--deep-blue) !important;
    opacity: 0.6;
}

.stTabs [aria-selected="true"] {
    opacity: 1 !important;
    border-bottom: 3px solid var(--moss-green) !important;
}

/* Metrics */
[data-testid="stMetricValue"] {
    font-family: 'Courier Prime', monospace;
    color: var(--deep-blue) !important;
    font-weight: 700;
}

/* Sliders */
div[data-baseweb="slider"] > div > div > div {
    background-color: var(--moss-green) !important;
}

div[role="slider"] {
    background-color: var(--paper-white) !important;
    border: 2px solid var(--deep-blue) !important;
}

/* Dataframe Overrides */
[data-testid="stDataFrame"] {
    border: 1px solid var(--border-dark);
}

/* RPS Animations */
.rps-icon {
    font-size: 4rem;
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 20px;
    min-height: 100px;
}

.rps-icon.animating {
    animation: rps-shake 0.3s infinite;
}

.rps-icon.thinking {
    animation: rps-pulse 1s ease-in-out infinite;
}

@keyframes rps-shake {
    0%, 100% { transform: rotate(0deg); }
    25% { transform: rotate(-15deg) scale(1.1); }
    50% { transform: rotate(0deg) scale(1); }
    75% { transform: rotate(15deg) scale(1.1); }
}

@keyframes rps-pulse {
    0%, 100% { opacity: 1; transform: scale(1); }
    50% { opacity: 0.5; transform: scale(1.1); }
}

.rps-hands-container {
    display: flex;
    justify-content: center;
    align-items: center;
    gap: 60px;
}

.versus-text {
    font-family: 'Playfair Display', serif;
    font-size: 2rem;
    font-weight: 700;
    color: var(--moss-green);
    text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
}

</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# --- Lógica de Modelos ---
@st.cache_data(ttl=60)
def obtener_modelos() -> list[str]:
    """Obtiene la lista de modelos disponibles desde Ollama."""
    try:
        respuesta = ollama.list()
        return [m.model for m in respuesta.models if m.model]
    except Exception:
        return MODELOS_FALLBACK.copy()


def get_model_index(modelos: list[str], modelo_preferido: str) -> int:
    """Devuelve el índice de un modelo en la lista, o 0 si no existe."""
    try:
        return modelos.index(modelo_preferido)
    except ValueError:
        return 0


def get_personalidad_index(lista: list[str], pers: str) -> int:
    """Devuelve el índice de una personalidad en la lista, o 0 si no existe."""
    try:
        return lista.index(pers)
    except ValueError:
        return 0


def normalizar_rol(role: str, modelo_actual: str) -> str:
    """Normaliza el rol de un mensaje para el formato de Ollama."""
    if role == "Usuario":
        return "user"
    elif role == modelo_actual:
        return "assistant"
    return "user"


def determinar_proximo_modelo(ultimo_rol: str, mod_a: str, mod_b: str) -> str:
    """Determina qué modelo debe hablar a continuación en el debate."""
    # Si el último fue Usuario o mod_b, le toca a mod_a
    if ultimo_rol == "Usuario" or ultimo_rol == mod_b:
        return mod_a
    # Si el último fue mod_a, le toca a mod_b
    elif ultimo_rol == mod_a:
        return mod_b
    # Caso por defecto: empezar con mod_a
    return mod_a


def render_icon(icon: str, anim_class: str = "") -> str:
    """Genera HTML para mostrar un icono de RPS con estilo Vintage."""
    emoji = ICONS.get(icon, '❓')
    cls = anim_class.strip()
    cls_attr = f" {cls}" if cls else ""
    return f"<div class='rps-icon{cls_attr}'>{emoji}</div>"


def generar_csv_rps(historial: list[dict[str, Any]]) -> str:
    """Genera un CSV con el historial de partidas RPS."""
    csv_lines = ["Ronda,Modelo_A,Jugada_A,Modelo_B,Jugada_B,Ganador"]
    for row in historial:
        csv_lines.append(
            f"{row['Ronda']},{row['Model_A']},{row['Move_A']},{row['Model_B']},{row['Move_B']},{row['Ganador']}"
        )
    return "\n".join(csv_lines)


def liberar_modelo(modelo: str) -> None:
    """Libera un modelo de la memoria de Ollama para liberar VRAM de forma asíncrona."""
    try:
        # Lanzar el comando y no esperar a que termine para no bloquear la UI
        subprocess.Popen(
            ["ollama", "stop", modelo],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True
        )
    except Exception:
        pass  # Ignorar errores silenciosamente


def generar_respuesta(
    modelo: str,
    mensajes_contexto: list[dict[str, Any]],
    temp: float,
    tokens: int,
    personalidad: str = "Por defecto",
) -> str:
    # Construir un prompt plano con el historial
    historial_texto = ""
    for m in mensajes_contexto:
        historial_texto += f"{m['role']}: {m['content']}\n\n"

    target_words = int(tokens * 0.6)

    template = PERSONALIDADES.get(personalidad)
    if not template:
        custom = st.session_state.get("custom_personalities", {})
        template = custom.get(personalidad, PERSONALIDADES["Por defecto"])
    prompt_final = template.format(
        modelo=modelo,
        historial=historial_texto,
        target_words=target_words,
    )

    try:
        # Debugging: Ver qué enviamos exactamente
        # print(f"--- DEBUG PROMPT PARA {modelo} ---\n{prompt_final}\n----------------")
        
        response = ollama.chat(
            model=modelo,
            messages=[{"role": "user", "content": prompt_final}],
            options={"temperature": temp, "num_predict": tokens},
        )
        
        # Debugging: Ver la respuesta completa en consola
        print(f"DEBUG RESPONSE {modelo}: {response}")
        
        # Extraer contenido
        mensaje = response.get("message", {})
        texto = mensaje.get("content", "")

        if not texto.strip():
            thinking = mensaje.get("thinking", "")
            if thinking:
                texto = thinking.strip()

        if texto and texto[-1] not in [".", "!", "?", '"', "'"]:
            texto += "..."

        return texto
    except Exception as e:
        print(f"ERROR en generar_respuesta para {modelo}: {e}")
        return ""
    finally:
        # Volvemos a activar la liberación asíncrona para no saturar la VRAM
        liberar_modelo(modelo)

def generar_jugada_ppt(
    modelo: str,
    historial: list[dict[str, Any]],
    rol_oponente: str,
) -> str:
    opciones = ["PIEDRA", "PAPEL", "TIJERA"]

    historial_texto = _construir_historial_rps(modelo, rol_oponente, historial)

    prompt_sistema = (
        f"Estás jugando a Piedra, Papel o Tijera. Tu objetivo es GANAR. "
        f"Analiza los patrones del oponente en este historial:\n{historial_texto}\n"
        "Reglas: Piedra gana a Tijera, Tijera gana a Papel, Papel gana a Piedra. "
        "Responde SOLAMENTE con una de estas tres palabras: PIEDRA, PAPEL, TIJERA. "
        "No des explicaciones."
    )

    try:
        response = ollama.chat(
            model=modelo,
            messages=[{"role": "user", "content": prompt_sistema}],
            options={
                "temperature": 0.5,
                "num_predict": 10,
            },  # Temp baja para ser preciso
        )
        jugada = response["message"]["content"].strip().upper()

        # Limpieza básica por si el modelo es verboso
        for op in opciones:
            if op in jugada:
                return op

        return random.choice(opciones)
    except Exception:
        return random.choice(opciones)
    finally:
        # Liberar el modelo después de usarlo para evitar acumulación en VRAM
        liberar_modelo(modelo)


def _construir_historial_rps(
    modelo: str, rol_oponente: str, historial: list[dict[str, Any]]
) -> str:
    """Construye el historial de partidas para el prompt del modelo."""
    lineas = []
    for h in historial[-10:]:
        if "Model_A" in h:
            jug_propia = (
                h["Move_A"]
                if h["Model_A"] == modelo
                else (h["Move_B"] if h["Model_B"] == modelo else "?")
            )
            jug_oponente = (
                h["Move_A"]
                if h["Model_A"] == rol_oponente
                else (h["Move_B"] if h["Model_B"] == rol_oponente else "?")
            )
        else:
            jug_propia = "?"
            jug_oponente = "?"

        lineas.append(
            f"- Ronda: {modelo} sacó {jug_propia}, Oponente sacó {jug_oponente}"
        )
    return "\n".join(lineas) + "\n" if lineas else ""


def ejecutar_turno_debate(
    modelo: str, mensajes: list[dict[str, Any]], temp: float, tokens: int,
    personalidad: str = "Por defecto",
) -> tuple[str, str] | None:
    """Ejecuta un turno de debate y devuelve (modelo, respuesta) o None si hay error."""
    try:
        with st.spinner(f"{modelo} está escribiendo..."):
            res = generar_respuesta(modelo, mensajes, temp, tokens, personalidad)
            if not res or not res.strip():
                st.warning(f"El modelo {modelo} devolvió una respuesta vacía")
                print(f"WARN: El modelo {modelo} devolvió una respuesta vacía")
                return None
            return (modelo, res)
    except Exception as e:
        error_msg = str(e)
        if "llama runner process has terminated" in error_msg:
            st.error(f"❌ Error Crítico: El modelo {modelo} es demasiado grande para los recursos actuales o Ollama ha fallado. Prueba con un modelo más pequeño (ej. 7B o 8B).")
        else:
            st.error(f"Error con el modelo {modelo}: {e}")
        print(f"ERROR: Error con el modelo {modelo}: {e}")
        import traceback
        traceback.print_exc()
        return None


def determinar_ganador(jugada_a: str, jugada_b: str) -> str:
    """Determina el ganador de una ronda de Piedra, Papel o Tijera."""
    if jugada_a == jugada_b:
        return "Empate"

    reglas = {"PIEDRA": "TIJERA", "PAPEL": "PIEDRA", "TIJERA": "PAPEL"}
    if reglas.get(jugada_a) == jugada_b:
        return "A"
    return "B"


def inicializar_estado(force: bool = False) -> None:
    """Inicializa o reinicia el estado de la sesión."""
    if force or "messages" not in st.session_state:
        st.session_state.messages = []

    if "debate_tema" not in st.session_state:
        st.session_state.debate_tema = ""

    if force or "rps_history" not in st.session_state:
        st.session_state.rps_history = []
        st.session_state.rps_scores = {"A": 0, "B": 0, "Empate": 0}


# --- Inicialización del Estado ---
inicializar_estado()

# --- Interfaz Lateral ---
modelos_disponibles = obtener_modelos()

# Inicializar selección de personalidades
if "pers_a" not in st.session_state:
    st.session_state.pers_a = "Por defecto"
if "pers_b" not in st.session_state:
    st.session_state.pers_b = "Por defecto"

with st.sidebar:
    st.header("⚙️ Configuración")
    
    # Verificar conexión con Ollama
    try:
        ollama.list()
    except Exception:
        st.error("⚠️ No se pudo conectar con Ollama. ¿Está el servidor corriendo?")

    mod_a = st.selectbox(
        "Modelo A",
        modelos_disponibles,
        index=get_model_index(modelos_disponibles, "deepseek-r1:1.5b"),
    )
    pers_a = st.selectbox(
        "Personalidade A",
        get_todas_personalidades(),
        index=get_personalidad_index(get_todas_personalidades(), st.session_state.pers_a),
    )
    st.session_state.pers_a = pers_a
    mod_b = st.selectbox(
        "Modelo B",
        modelos_disponibles,
        index=get_model_index(modelos_disponibles, "gemma3:1b"),
    )
    pers_b = st.selectbox(
        "Personalidade B",
        get_todas_personalidades(),
        index=get_personalidad_index(get_todas_personalidades(), st.session_state.pers_b),
    )
    st.session_state.pers_b = pers_b

    st.divider()
    st.subheader("✨ Personalidades Personalizadas")

    if "custom_personalities" not in st.session_state:
        st.session_state.custom_personalities = {}

    with st.expander("Crear nova personalidade"):
        nombre_pers = st.text_input("Nome da personalidade")
        desc_simple = st.text_area(
            "Descripción da personalidade (formato libre)",
            placeholder="Exemplo: un hacker ético tranquilo pero con mucho conocimiento técnico. Te gusta explicar las cosas con ejemplos de seguridad informática.",
            height=80,
        )
        preview = format_personalidad(desc_simple) if desc_simple else ""
        if preview:
            with st.expander("Ver preview do prompt"):
                st.text(preview)
        if st.button("Gardar Personalidade", disabled=not nombre_pers or not desc_simple):
            if nombre_pers not in PERSONALIDADES and nombre_pers not in st.session_state.custom_personalities:
                st.session_state.custom_personalities[nombre_pers] = format_personalidad(desc_simple)
                st.success(f"Personalidade '{nombre_pers}' gardada!")
                st.rerun()
            else:
                st.warning("Xa existe unha personalidade con ese nome.")

    if st.session_state.custom_personalities:
        st.write("**Personalidades gardadas:**")
        for nome in list(st.session_state.custom_personalities.keys()):
            col1, col2 = st.columns([4, 1])
            with col1:
                if st.button(f"✏️ {nome}", key=f"edit_{nome}"):
                    st.session_state.edit_pers_nome = nome
                    st.session_state.edit_pers_desc = st.session_state.custom_personalities[nome]
                    st.rerun()
            with col2:
                if st.button("🗑️", key=f"del_{nome}"):
                    del st.session_state.custom_personalities[nome]
                    if st.session_state.get("edit_pers_nome") == nome:
                        st.session_state.pop("edit_pers_nome", None)
                        st.session_state.pop("edit_pers_desc", None)
                    st.rerun()

    # Formulario de edición de personalidade seleccionada
    if st.session_state.get("edit_pers_nome"):
        st.divider()
        st.write(f"**Editando: {st.session_state.edit_pers_nome}**")
        edit_nome = st.text_input("Nome", key="edit_nome_input", value=st.session_state.edit_pers_nome)
        edit_desc = st.text_area("Descripción completa", key="edit_desc_area", value=st.session_state.edit_pers_desc, height=150)
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Gardar cambios"):
                old_nome = st.session_state.edit_pers_nome
                new_nome = edit_nome.strip()
                if not new_nome:
                    st.warning("O nome non pode estar baleiro.")
                else:
                    if new_nome == old_nome:
                        st.session_state.custom_personalities[new_nome] = edit_desc
                        st.success("Gardado!")
                        st.session_state.pop("edit_pers_nome", None)
                        st.session_state.pop("edit_pers_desc", None)
                        st.rerun()
                    else:
                        if new_nome in PERSONALIDADES or new_nome in st.session_state.custom_personalities:
                            st.warning("Xa existe unha personalidade con ese nome.")
                        else:
                            del st.session_state.custom_personalities[old_nome]
                            st.session_state.custom_personalities[new_nome] = edit_desc
                            st.success("Gardado!")
                            st.session_state.pop("edit_pers_nome", None)
                            st.session_state.pop("edit_pers_desc", None)
                            st.rerun()
        with col2:
            if st.button("Cancelar"):
                st.session_state.pop("edit_pers_nome", None)
                st.session_state.pop("edit_pers_desc", None)
                st.rerun()

    st.divider()
    temp = st.slider("Temperatura (Debate)", 0.0, 1.0, 0.7)
    tokens = st.slider("Límite Tokens (Debate)", 50, 2048, 400)

    st.divider()
    rps_delay = st.slider("Retraso Animación RPS (segundos)", 0.0, 2.0, 0.5, 0.1)

    st.divider()
    if st.button("🗑️ Reiniciar Todo"):
        inicializar_estado(force=True)
        st.rerun()

st.markdown("# ⚔️ Debate con Modelos Locales ⚔️")

tab1, tab2 = st.tabs(["🗣️ Debate", "🎮 Piedra Papel Tijera"])

# ==========================================
# TAB 1: DEBATE (Lógica Original)
# ==========================================
with tab1:
    st.subheader("Debate Argumentativo")

    turnos_auto = st.number_input(
        "Turnos Autoreproducción", 1, 10, 3, key="debate_turnos"
    )

    # --- Flujo de Conversación ---
    if not st.session_state.messages:
        tema = st.text_input(
            "¿Sobre qué quieres que debatan?",
            placeholder="Ej: Las ventajas de Linux sobre Windows",
            value=st.session_state.debate_tema,
            key="input_tema"
        )
        # Actualizar el tema en el estado al escribir
        st.session_state.debate_tema = tema
        
        if st.button("🚀 Comenzar Debate"):
            if tema.strip():
                st.session_state.messages.append(
                    {"role": "Usuario", "content": f"Inicia un debate breve sobre: {tema}"}
                )
                st.rerun()
            else:
                st.warning("⚠️ Por favor, introduce un tema antes de comenzar.")
    else:
        # --- Chat UI ---
        for msg in st.session_state.messages:
            with st.chat_message("user" if msg["role"] == "Usuario" else "assistant"):
                if msg["role"] == "Usuario":
                    st.write(f"**{msg['role']}**")
                else:
                    pers = msg.get("personalidad", "Por defecto")
                    st.write(f"**{msg['role']}** ({pers})")
                st.write(msg["content"])

        # Botones de acción tras el chat
        col1, col2 = st.columns(2)

        with col1:
            if st.button("▶️ Siguiente Turno"):
                ultimo_rol = st.session_state.messages[-1]["role"]
                proximo = determinar_proximo_modelo(ultimo_rol, mod_a, mod_b)
                pers = pers_a if proximo == mod_a else pers_b

                resultado = ejecutar_turno_debate(
                    proximo, st.session_state.messages, temp, tokens, pers
                )
                if resultado:
                    modelo, res = resultado
                    st.session_state.messages.append(
                        {"role": modelo, "content": res, "personalidad": pers}
                    )
                    st.rerun()

        with col2:
            if st.button(f"🔁 Auto-reproducir {turnos_auto} veces"):
                for _ in range(turnos_auto):
                    ultimo_rol = st.session_state.messages[-1]["role"]
                    proximo = determinar_proximo_modelo(ultimo_rol, mod_a, mod_b)
                    pers = pers_a if proximo == mod_a else pers_b

                    resultado = ejecutar_turno_debate(
                        proximo, st.session_state.messages, temp, tokens, pers
                    )
                    if resultado:
                        modelo, res = resultado
                        st.session_state.messages.append(
                            {"role": modelo, "content": res, "personalidad": pers}
                        )
                    else:
                        break
                st.rerun()

        # --- Intervención del Usuario ---
        user_input = st.chat_input(
            "Escribe tu comentario para pausar o reconducir el debate..."
        )
        if user_input:
            st.session_state.messages.append({"role": "Usuario", "content": user_input})
            st.rerun()

        # --- Exportar ---
        log = "\n".join(
            [f"{m['role']}: {m['content']}" for m in st.session_state.messages]
        )
        st.download_button(
            "💾 Guardar Debate (.txt)", log, file_name="debate_ollama.txt"
        )


# ==========================================
# TAB 2: PIEDRA PAPEL TIJERA
# ==========================================
with tab2:
    st.subheader("Piedra, Papel o Tijera")

    # Marcador (con placeholders para actualizar en tiempo real)
    m_col1, m_col2, m_col3 = st.columns(3)
    p_score_a = m_col1.empty()
    p_score_draw = m_col2.empty()
    p_score_b = m_col3.empty()

    def actualizar_marcador_visual():
        p_score_a.metric(f"A: {mod_a}", st.session_state.rps_scores["A"])
        p_score_draw.metric("Empates", st.session_state.rps_scores["Empate"])
        p_score_b.metric(f"B: {mod_b}", st.session_state.rps_scores["B"])

    actualizar_marcador_visual()

    st.divider()

    # Zona de Juego
    col_juego_a, col_anim, col_juego_b = st.columns([1, 2, 1])

    with col_juego_a:
        st.markdown(
            f"<h3 style='text-align: center;'>{mod_a}</h3>", unsafe_allow_html=True
        )
        placeholder_a = st.empty()
        placeholder_a.markdown(render_icon("PIEDRA"), unsafe_allow_html=True)

    with col_juego_b:
        st.markdown(
            f"<h3 style='text-align: center;'>{mod_b}</h3>", unsafe_allow_html=True
        )
        placeholder_b = st.empty()
        placeholder_b.markdown(render_icon("PIEDRA"), unsafe_allow_html=True)

    with col_anim:
        st.write("")  # Spacer
        st.write("")
        boton_play = st.button("🎮 Jugar 1 Ronda", width="stretch")
        rondas_auto = st.number_input("Rondas Auto", 1, 20, 5, key="rps_rondas")
        boton_auto = st.button(f"🔁 Jugar {rondas_auto} Rondas", width="stretch")

    # Lógica del Juego
    if boton_play or boton_auto:
        num_rondas = rondas_auto if boton_auto else 1

        for i in range(num_rondas):
            # Animación: Ciclos rápidos mientras se genera la jugada
            # Primero jugadas rápidas animadas
            for _ in range(15):
                rand_a = random.choice(ICONS_ANIM)
                rand_b = random.choice(ICONS_ANIM)
                placeholder_a.markdown(render_icon(rand_a, "animating"), unsafe_allow_html=True)
                placeholder_b.markdown(render_icon(rand_b, "animating"), unsafe_allow_html=True)
                time.sleep(0.05)

            # Generar Jugadas Reales (sin spinner, para que la animación continúe)
            try:
                jugada_a = generar_jugada_ppt(
                    mod_a, st.session_state.rps_history, mod_b
                )
                # Animación durante generación de B
                for _ in range(8):
                    placeholder_a.markdown(render_icon(jugada_a, "animating"), unsafe_allow_html=True)
                    rand_b = random.choice(ICONS_ANIM)
                    placeholder_b.markdown(render_icon(rand_b, "animating"), unsafe_allow_html=True)
                    time.sleep(0.05)

                jugada_b = generar_jugada_ppt(
                    mod_b, st.session_state.rps_history, mod_a
                )
            except Exception as e:
                st.error(f"Error al generar jugadas: {e}")
                st.rerun()

            # Mostrar Resultado Final - se queda visible un rato
            placeholder_a.markdown(render_icon(jugada_a), unsafe_allow_html=True)
            placeholder_b.markdown(render_icon(jugada_b), unsafe_allow_html=True)
            time.sleep(rps_delay)  # Pausa para ver el resultado

            # Calcular Ganador
            ganador = determinar_ganador(jugada_a, jugada_b)

            # Actualizar Estado
            st.session_state.rps_scores[ganador] += 1
            
            winner_name = "Empate"
            if ganador != "Empate":
                winner_name = mod_a if ganador == "A" else mod_b
                st.toast(f"🎉 {winner_name} GANA LA RONDA! 🎉", icon="🏆")

            st.session_state.rps_history.append(
                {
                    "Ronda": len(st.session_state.rps_history) + 1,
                    "Model_A": mod_a,
                    "Move_A": jugada_a,
                    "Model_B": mod_b,
                    "Move_B": jugada_b,
                    "Ganador": winner_name
                }
            )

            # Actualizamos marcador en tiempo real
            actualizar_marcador_visual()

            # Pausa para ver el resultado
            time.sleep(rps_delay)

        # Al finalizar el bucle, forzamos rerun una sola vez para actualizar métricas y tabla
        st.rerun()

    # Historial
    if st.session_state.rps_history:
        st.divider()
        st.subheader("📜 Historial de Partidas")
        # Use width="stretch" as per deprecation warning
        st.dataframe(st.session_state.rps_history, width="stretch")

        # CSV Export
        csv = generar_csv_rps(st.session_state.rps_history)

        st.download_button(
            "💾 Descargar Resultados (.csv)", csv, "resultados_ppt.csv", "text/csv",
            key="download_rps"
        )

        # CSV Export
        csv = generar_csv_rps(st.session_state.rps_history)

        st.download_button(
            "💾 Descargar Resultados (.csv)", csv, "resultados_ppt.csv", "text/csv",
            key="download_rps_duplicate"
        )
