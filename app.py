import streamlit as st
import ollama
import time
import random

st.set_page_config(page_title="Debate LLM Local", layout="wide")

# --- Lógica de Modelos ---
def obtener_modelos():
    try:
        # Intentamos obtener la lista real de tu Ollama
        respuesta = ollama.list()
        return [m.model for m in respuesta.models]
    except:
        # Fallback basado en tu captura de pantalla
        return ["deepseek-r1:1.5b", "gemma3:1b", "qwen3:1.7b", "chatmusician:latest"]

def generar_respuesta(modelo, mensajes_contexto, temp, tokens):
    # Calculamos un objetivo de palabras seguro (aprox 0.6 veces los tokens para dar margen)
    target_words = int(tokens * 0.6)
    
    # Prompt del sistema para definir identidad y contexto
    formato_ollama = [{
        'role': 'system',
        'content': (
            f"Estás en un debate. Tu nombre es {modelo}. "
            f"Responde al oponente de manera lógica, concisa y completa. "
            f"Tienes un límite estricto: NO excedas las {target_words} palabras. "
            "Debes cerrar tu argumento y terminar la frase antes de alcanzar el límite. "
            "No simules ser el oponente."
        )
    }]

    for m in mensajes_contexto:
        if m['role'] == 'Usuario':
            role = 'user'
        elif m['role'] == modelo:
            role = 'assistant'
        else:
            role = 'user'
            
        formato_ollama.append({'role': role, 'content': m['content']})

    try:
        response = ollama.chat(
            model=modelo,
            messages=formato_ollama,
            options={'temperature': temp, 'num_predict': tokens}
        )
        texto = response['message']['content']
        
        # Post-procesado simple por si se corta
        if texto and texto[-1] not in ['.', '!', '?', '"', '\'']:
            texto += "..."
            
        return texto
    except Exception as e:
        return f"Error con el modelo {modelo}: {str(e)}"

def generar_jugada_ppt(modelo, historial, rol_oponente):
    opciones = ["PIEDRA", "PAPEL", "TIJERA"]
    
    # Convertimos historial a texto para el prompt
    historial_texto = ""
    for h in historial[-10:]: # Solo los últimos 10 para no saturar
        # Intentamos recuperar la jugada del modelo y del oponente
        # Soportamos estructura nueva (Model_A/Move_A)
        jugada_propia = "?"
        jugada_oponente = "?"
        
        if "Model_A" in h:
            if h["Model_A"] == modelo:
                jugada_propia = h["Move_A"]
            elif h["Model_B"] == modelo:
                jugada_propia = h["Move_B"]
            
            if h["Model_A"] == rol_oponente:
                jugada_oponente = h["Move_A"]
            elif h["Model_B"] == rol_oponente:
                jugada_oponente = h["Move_B"]
        else:
            # Fallback para estructura antigua (si existe en memoria)
            jugada_propia = h.get(modelo, '?')
            jugada_oponente = h.get(rol_oponente, '?')

        historial_texto += f"- Ronda: {modelo} sacó {jugada_propia}, Oponente sacó {jugada_oponente}\n"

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
            messages=[{'role': 'user', 'content': prompt_sistema}],
            options={'temperature': 0.5, 'num_predict': 10} # Temp baja para ser preciso
        )
        jugada = response['message']['content'].strip().upper()
        
        # Limpieza básica por si el modelo es verboso
        for op in opciones:
            if op in jugada:
                return op
        
        return random.choice(opciones)
    except:
        return random.choice(opciones)

def determinar_ganador(jugada_a, jugada_b):
    if jugada_a == jugada_b:
        return "Empate"
    
    reglas = {"PIEDRA": "TIJERA", "PAPEL": "PIEDRA", "TIJERA": "PAPEL"}
    if reglas[jugada_a] == jugada_b:
        return "A"
    return "B"

# --- Estado de la Sesión ---
if "messages" not in st.session_state:
    st.session_state.messages = []

if "rps_history" not in st.session_state:
    st.session_state.rps_history = []
    st.session_state.rps_scores = {"A": 0, "B": 0, "Empate": 0}

# --- Interfaz Lateral ---
modelos_disponibles = obtener_modelos()

with st.sidebar:
    st.header("⚙️ Configuración")
    mod_a = st.selectbox("Modelo A", modelos_disponibles, index=modelos_disponibles.index("deepseek-r1:1.5b") if "deepseek-r1:1.5b" in modelos_disponibles else 0)
    mod_b = st.selectbox("Modelo B", modelos_disponibles, index=modelos_disponibles.index("gemma3:1b") if "gemma3:1b" in modelos_disponibles else 0)
    
    st.divider()
    temp = st.slider("Temperatura (Debate)", 0.0, 1.0, 0.7)
    tokens = st.slider("Límite Tokens (Debate)", 50, 600, 200)
    
    st.divider()
    if st.button("🗑️ Reiniciar Todo"):
        st.session_state.messages = []
        st.session_state.rps_history = []
        st.session_state.rps_scores = {"A": 0, "B": 0, "Empate": 0}
        st.rerun()

st.title("🤖 Arena de Modelos Locales")

tab1, tab2 = st.tabs(["🗣️ Debate", "🎮 Piedra Papel Tijera"])

# ==========================================
# TAB 1: DEBATE (Lógica Original)
# ==========================================
with tab1:
    st.subheader("Debate Argumentativo")
    
    turnos_auto = st.number_input("Turnos Autoreproducción", 1, 10, 3, key="debate_turnos")

    # --- Flujo de Conversación ---
    if not st.session_state.messages:
        tema = st.text_input("¿Sobre qué quieres que debatan?", placeholder="Ej: Las ventajas de Linux sobre Windows")
        if st.button("🚀 Comenzar Debate"):
            st.session_state.messages.append({"role": "Usuario", "content": f"Inicia un debate breve sobre: {tema}"})
            st.rerun()
    else:
        # Botones de acción
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("▶️ Siguiente Turno"):
                ultimo_rol = st.session_state.messages[-1]['role']
                proximo = mod_a if (ultimo_rol == "Usuario" or ultimo_rol == mod_b) else mod_b
                
                with st.spinner(f"{proximo} escribiendo..."):
                    res = generar_respuesta(proximo, st.session_state.messages, temp, tokens)
                    st.session_state.messages.append({"role": proximo, "content": res})
                    st.rerun()

        with col2:
            if st.button(f"🔁 Auto-reproducir {turnos_auto} veces"):
                for _ in range(turnos_auto):
                    ultimo_rol = st.session_state.messages[-1]['role']
                    proximo = mod_a if (ultimo_rol == "Usuario" or ultimo_rol == mod_b) else mod_b
                    
                    res = generar_respuesta(proximo, st.session_state.messages, temp, tokens)
                    st.session_state.messages.append({"role": proximo, "content": res})
                st.rerun()

        # --- Chat UI ---
        for msg in st.session_state.messages:
            with st.chat_message("user" if msg["role"] == "Usuario" else "assistant"):
                st.write(f"**{msg['role']}**")
                st.write(msg["content"])

        # --- Intervención del Usuario ---
        user_input = st.chat_input("Escribe tu comentario para pausar o reconducir el debate...")
        if user_input:
            st.session_state.messages.append({"role": "Usuario", "content": user_input})
            st.rerun()

        # --- Exportar ---
        log = "\n".join([f"{m['role']}: {m['content']}" for m in st.session_state.messages])
        st.download_button("💾 Guardar Debate (.txt)", log, file_name="debate_ollama.txt")


# ==========================================
# TAB 2: PIEDRA PAPEL TIJERA
# ==========================================
with tab2:
    st.subheader("Piedra, Papel o Tijera")
    
    iconos = {"PIEDRA": "✊", "PAPEL": "✋", "TIJERA": "✌️", "?": "⏳"}
    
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
        st.markdown(f"<h3 style='text-align: center;'>{mod_a}</h3>", unsafe_allow_html=True)
        placeholder_a = st.empty()
        placeholder_a.markdown(f"<div style='font-size: 80px; text-align: center;'>{iconos['?']}</div>", unsafe_allow_html=True)

    with col_juego_b:
        st.markdown(f"<h3 style='text-align: center;'>{mod_b}</h3>", unsafe_allow_html=True)
        placeholder_b = st.empty()
        placeholder_b.markdown(f"<div style='font-size: 80px; text-align: center;'>{iconos['?']}</div>", unsafe_allow_html=True)

    with col_anim:
        st.write("") # Spacer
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
                iconos_anim = ["✊", "✋", "✌️"]
                for _ in range(8): # 8 frames de animación aleatoria
                    rand_a = random.choice(iconos_anim)
                    rand_b = random.choice(iconos_anim)
                    placeholder_a.markdown(f"<div style='font-size: 80px; text-align: center;'>{rand_a}</div>", unsafe_allow_html=True)
                    placeholder_b.markdown(f"<div style='font-size: 80px; text-align: center;'>{rand_b}</div>", unsafe_allow_html=True)
                    time.sleep(0.1)
            
            # Estado de "Pensando" (Reloj de arena) para evitar que se quede congelado el último frame de la animación
            placeholder_a.markdown(f"<div style='font-size: 80px; text-align: center;'>{iconos['?']}</div>", unsafe_allow_html=True)
            placeholder_b.markdown(f"<div style='font-size: 80px; text-align: center;'>{iconos['?']}</div>", unsafe_allow_html=True)
            
            # Generar Jugadas Reales
            jugada_a = generar_jugada_ppt(mod_a, st.session_state.rps_history, mod_b)
            jugada_b = generar_jugada_ppt(mod_b, st.session_state.rps_history, mod_a)
            
            # Mostrar Resultado Final de la Ronda
            placeholder_a.markdown(f"<div style='font-size: 80px; text-align: center;'>{iconos.get(jugada_a, '❓')}</div>", unsafe_allow_html=True)
            placeholder_b.markdown(f"<div style='font-size: 80px; text-align: center;'>{iconos.get(jugada_b, '❓')}</div>", unsafe_allow_html=True)
            
            # Calcular Ganador
            ganador = determinar_ganador(jugada_a, jugada_b)
            
            # Actualizar Estado
            st.session_state.rps_scores[ganador if ganador == "Empate" else ganador] += 1
            st.session_state.rps_history.append({
                "Ronda": len(st.session_state.rps_history) + 1,
                "Model_A": mod_a,
                "Move_A": jugada_a,
                "Model_B": mod_b,
                "Move_B": jugada_b,
                "Ganador": ganador if ganador == "Empate" else (mod_a if ganador == "A" else mod_b)
            })
            
            # Actualizamos marcador en tiempo real
            actualizar_marcador_visual()
            
            # Pausa para ver el resultado
            time.sleep(2.0)
        
        # Al finalizar el bucle, forzamos rerun una sola vez para actualizar métricas y tabla
        st.rerun()

    # Historial
    if st.session_state.rps_history:
        st.divider()
        st.subheader("📜 Historial de Partidas")
        # Use width="stretch" as per deprecation warning
        st.dataframe(st.session_state.rps_history, width="stretch")
        
        # CSV Export
        csv = "Ronda,Modelo_A,Jugada_A,Modelo_B,Jugada_B,Ganador\n"
        for row in st.session_state.rps_history:
            # Soporte híbrido para estructura nueva y antigua
            if "Model_A" in row:
                m_a = row["Model_A"]
                mv_a = row["Move_A"]
                m_b = row["Model_B"]
                mv_b = row["Move_B"]
            else:
                # Intento de rescate para estructura antigua
                keys = [k for k in row.keys() if k not in ["Ronda", "Ganador"]]
                m_a = keys[0] if len(keys) > 0 else "Unknown"
                mv_a = row[m_a] if m_a in row else "?"
                m_b = keys[1] if len(keys) > 1 else "Unknown"
                mv_b = row[m_b] if m_b in row else "?"

            csv += f"{row['Ronda']},{m_a},{mv_a},{m_b},{mv_b},{row['Ganador']}\n"
            
        st.download_button("💾 Descargar Resultados (.csv)", csv, "resultados_ppt.csv", "text/csv")

