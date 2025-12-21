import streamlit as st
import ollama
import time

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

# --- Estado de la Sesión ---
if "messages" not in st.session_state:
    st.session_state.messages = []

# --- Interfaz Lateral ---
modelos_disponibles = obtener_modelos()

with st.sidebar:
    st.header("⚙️ Configuración")
    mod_a = st.selectbox("Modelo A (Iniciador)", modelos_disponibles, index=modelos_disponibles.index("deepseek-r1:1.5b") if "deepseek-r1:1.5b" in modelos_disponibles else 0)
    mod_b = st.selectbox("Modelo B (Réplica)", modelos_disponibles, index=modelos_disponibles.index("gemma3:1b") if "gemma3:1b" in modelos_disponibles else 0)
    
    st.divider()
    temp = st.slider("Temperatura", 0.0, 1.0, 0.7)
    tokens = st.slider("Límite Palabras/Tokens", 50, 600, 200)
    
    st.divider()
    turnos_auto = st.number_input("Turnos Autoreproducción", 1, 10, 3)
    
    if st.button("🗑️ Reiniciar Chat"):
        st.session_state.messages = []
        st.rerun()

st.title("🤝 Debate entre LLMs Locales")

# --- Flujo de Conversación ---
if not st.session_state.messages:
    tema = st.text_input("¿Sobre qué quieres que debatan?", placeholder="Ej: Las ventajas de Linux sobre Windows")
    if st.button("🚀 Comenzar Debate"):
        # Mensaje invisible de sistema para arrancar
        st.session_state.messages.append({"role": "Usuario", "content": f"Inicia un debate breve sobre: {tema}"})
        st.rerun()
else:
    # Botones de acción
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("▶️ Siguiente Turno"):
            ultimo_rol = st.session_state.messages[-1]['role']
            # Si el último fue el Usuario o el Modelo B, le toca al A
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
                # No hacemos rerun aquí para que el bucle termine, pero Streamlit mostrará todo al final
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
