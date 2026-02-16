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

MODELOS_FALLBACK = [
    "deepseek-r1:1.5b",
    "gemma3:1b",
    "qwen3:1.7b",
    "chatmusician:latest",
]

st.set_page_config(page_title="Debate LLM Local", layout="wide")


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


def render_icon(icon: str) -> str:
    """Genera HTML para mostrar un icono de RPS."""
    return f"<div style='font-size: 80px; text-align: center;'>{ICONS.get(icon, '❓')}</div>"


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
) -> str:
    # Construir un prompt plano con el historial
    historial_texto = ""
    for m in mensajes_contexto:
        historial_texto += f"{m['role']}: {m['content']}\n\n"

    target_words = int(tokens * 0.6)
    
    prompt_final = (
        f"Eres {modelo} en un debate. Este es el historial:\n\n"
        f"{historial_texto}"
        f"--- \n"
        f"Tu turno: Responde de manera concisa (máx {target_words} palabras) al último argumento. "
        f"No repitas lo que ya se ha dicho. No simules otros roles."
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
        
        # Extraer contenido. Algunos modelos (como Qwen3) usan un campo 'thinking'
        # Si 'content' está vacío pero 'thinking' tiene texto, usamos 'thinking'.
        mensaje = response.get("message", {})
        texto = mensaje.get("content", "")
        pensamiento = getattr(mensaje, "thinking", None) or mensaje.get("thinking", "")
        
        if not texto.strip() and pensamiento:
            texto = f"*(Pensamiento)*: {pensamiento}"
        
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
    modelo: str, mensajes: list[dict[str, Any]], temp: float, tokens: int
) -> tuple[str, str] | None:
    """Ejecuta un turno de debate y devuelve (modelo, respuesta) o None si hay error."""
    try:
        with st.spinner(f"{modelo} está escribiendo..."):
            res = generar_respuesta(modelo, mensajes, temp, tokens)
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
    mod_b = st.selectbox(
        "Modelo B",
        modelos_disponibles,
        index=get_model_index(modelos_disponibles, "gemma3:1b"),
    )

    st.divider()
    temp = st.slider("Temperatura (Debate)", 0.0, 1.0, 0.7)
    tokens = st.slider("Límite Tokens (Debate)", 50, 2048, 400)

    st.divider()
    rps_delay = st.slider("Retraso Animación RPS (segundos)", 0.0, 2.0, 0.5, 0.1)

    st.divider()
    if st.button("🗑️ Reiniciar Todo"):
        inicializar_estado(force=True)
        st.rerun()

st.title("🤖 Arena de Modelos Locales")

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
        # Botones de acción
        col1, col2 = st.columns(2)

        with col1:
            if st.button("▶️ Siguiente Turno"):
                ultimo_rol = st.session_state.messages[-1]["role"]
                proximo = determinar_proximo_modelo(ultimo_rol, mod_a, mod_b)

                resultado = ejecutar_turno_debate(
                    proximo, st.session_state.messages, temp, tokens
                )
                if resultado:
                    modelo, res = resultado
                    st.session_state.messages.append(
                        {"role": modelo, "content": res}
                    )
                    st.rerun()

        with col2:
            if st.button(f"🔁 Auto-reproducir {turnos_auto} veces"):
                for _ in range(turnos_auto):
                    ultimo_rol = st.session_state.messages[-1]["role"]
                    proximo = determinar_proximo_modelo(ultimo_rol, mod_a, mod_b)

                    resultado = ejecutar_turno_debate(
                        proximo, st.session_state.messages, temp, tokens
                    )
                    if resultado:
                        modelo, res = resultado
                        st.session_state.messages.append(
                            {"role": modelo, "content": res}
                        )
                    else:
                        break
                st.rerun()

        # --- Chat UI ---
        for msg in st.session_state.messages:
            with st.chat_message("user" if msg["role"] == "Usuario" else "assistant"):
                st.write(f"**{msg['role']}**")
                st.write(msg["content"])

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
        placeholder_a.markdown(render_icon("?"), unsafe_allow_html=True)

    with col_juego_b:
        st.markdown(
            f"<h3 style='text-align: center;'>{mod_b}</h3>", unsafe_allow_html=True
        )
        placeholder_b = st.empty()
        placeholder_b.markdown(render_icon("?"), unsafe_allow_html=True)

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
            # Animación mejorada: Ciclos aleatorios
            if num_rondas == 1 or i < 3:
                for _ in range(8):  # 8 frames de animación aleatoria
                    rand_a = random.choice(ICONS_ANIM)
                    rand_b = random.choice(ICONS_ANIM)
                    placeholder_a.markdown(render_icon(rand_a), unsafe_allow_html=True)
                    placeholder_b.markdown(render_icon(rand_b), unsafe_allow_html=True)
                    time.sleep(rps_delay / 4)  # Frames más rápidos

            # Estado de "Pensando"
            placeholder_a.markdown(render_icon("?"), unsafe_allow_html=True)
            placeholder_b.markdown(render_icon("?"), unsafe_allow_html=True)

            # Generar Jugadas Reales
            try:
                jugada_a = generar_jugada_ppt(
                    mod_a, st.session_state.rps_history, mod_b
                )
                jugada_b = generar_jugada_ppt(
                    mod_b, st.session_state.rps_history, mod_a
                )
            except Exception as e:
                st.error(f"Error al generar jugadas: {e}")
                st.rerun()

            # Mostrar Resultado Final de la Ronda
            placeholder_a.markdown(render_icon(jugada_a), unsafe_allow_html=True)
            placeholder_b.markdown(render_icon(jugada_b), unsafe_allow_html=True)

            # Calcular Ganador
            ganador = determinar_ganador(jugada_a, jugada_b)

            # Actualizar Estado
            st.session_state.rps_scores[ganador] += 1
            st.session_state.rps_history.append(
                {
                    "Ronda": len(st.session_state.rps_history) + 1,
                    "Model_A": mod_a,
                    "Move_A": jugada_a,
                    "Model_B": mod_b,
                    "Move_B": jugada_b,
                    "Ganador": ganador
                    if ganador == "Empate"
                    else (mod_a if ganador == "A" else mod_b),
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
            "💾 Descargar Resultados (.csv)", csv, "resultados_ppt.csv", "text/csv"
        )
