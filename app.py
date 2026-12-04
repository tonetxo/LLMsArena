"""LLMs Arena — aplicación Streamlit principal.

Orquestra a UI e delega a lóxica nos módulos:
- saves: gardado/carga de estado
- personalidades: templates de personalidades
- rps: lóxica de Pedra, Papel ou Tijera
- ollama_client: interacción cos modelos (Ollama e llama.cpp)
- llamacpp_client: cliente HTTP para llama-server
- styles: CSS da interface
"""

import logging
import random
import time

import streamlit as st

import llamacpp_client

from documents import EXTENSIONS_ACEPTADAS, EXTENSIONS_IMAXES, estimar_tokens, procesar_documento, procesar_imagen
from ollama_client import (
    determinar_proximo_lado,
    ejecutar_turno_debate,
    generar_jugada_ppt,
    get_model_index,
    get_personalidad_index,
    nome_participante,
    liberar_toda_vram,
    obtener_modelos,
)
from personalidades import (
    PERSONALIDADES,
    format_personalidad,
    get_custom_personalidades,
    get_todas_personalidades,
    gardar_custom_personalidades,
    _validar_nome_pers,
)
from rps import ICONS_ANIM, determinar_ganador, generar_csv_rps, render_icon
from saves import borrar_estado, cargar_estado, gardar_estado, listar_gardados
from styles import CUSTOM_CSS

logger = logging.getLogger(__name__)


def inicializar_estado(force: bool = False) -> None:
    """Inicializa ou reinicia o estado da sesión."""
    if force or "messages" not in st.session_state:
        st.session_state.messages = []

    if "debate_tema" not in st.session_state:
        st.session_state.debate_tema = ""

    if "documento_debate" not in st.session_state:
        st.session_state.documento_debate = ""

    if "imaxes_debate" not in st.session_state:
        st.session_state.imaxes_debate = []

    if force or "rps_history" not in st.session_state:
        st.session_state.rps_history = []
        st.session_state.rps_scores = {"A": 0, "B": 0, "Empate": 0}


st.set_page_config(
    page_title="Debate LLM Local",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# --- Inicialización do Estado ---
inicializar_estado()

# --- Interface Lateral ---
modelos_disponibles = obtener_modelos()

if "pers_a" not in st.session_state:
    st.session_state.pers_a = "Por defecto"
if "pers_b" not in st.session_state:
    st.session_state.pers_b = "Por defecto"

with st.sidebar:
    st.header("⚙️ Configuración")

    n_llamacpp = sum(llamacpp_client.es_modelo_llamacpp(m) for m in modelos_disponibles)
    n_ollama = len(modelos_disponibles) - n_llamacpp
    if not n_ollama and not n_llamacpp:
        st.error("⚠️ Non se atopou ningún modelo. Están Ollama ou llama-server funcionando?")
    else:
        st.caption(f"Ollama: {n_ollama} modelos · llama.cpp: {n_llamacpp} modelos")

    mod_a = st.selectbox(
        "Modelo A",
        modelos_disponibles,
        index=get_model_index(modelos_disponibles, st.session_state.get("mod_a", "deepseek-r1:1.5b")),
        key="mod_a",
    )
    pers_a = st.selectbox(
        "Personalidade A",
        get_todas_personalidades(),
        index=get_personalidad_index(get_todas_personalidades(), st.session_state.get("pers_a", "Por defecto")),
        key="pers_a",
    )
    mod_b = st.selectbox(
        "Modelo B",
        modelos_disponibles,
        index=get_model_index(modelos_disponibles, st.session_state.get("mod_b", "gemma3:1b")),
        key="mod_b",
    )
    pers_b = st.selectbox(
        "Personalidade B",
        get_todas_personalidades(),
        index=get_personalidad_index(get_todas_personalidades(), st.session_state.get("pers_b", "Por defecto")),
        key="pers_b",
    )

    st.divider()
    st.subheader("✨ Personalidades Personalizadas")

    # Asegurar que as custom_personalities están cargadas dende disco
    get_custom_personalidades()

    with st.expander("Crear nova personalidade"):
        nombre_pers = st.text_input("Nome da personalidade", key="input_nova_pers_nome")
        desc_simple = st.text_area(
            "Descrición da personalidade (formato libre)",
            placeholder="Exemplo: un hacker ético tranquilo pero con moito coñecemento técnico. Gústache explicar as cousas con exemplos de seguridade informática.",
            height=80,
            key="input_nova_pers_desc",
        )
        preview = format_personalidad(desc_simple) if desc_simple else ""
        if preview:
            with st.expander("Ver vista previa do prompt"):
                st.text(preview)

        def _on_gardar_nova():
            nome = st.session_state.input_nova_pers_nome
            desc = st.session_state.input_nova_pers_desc
            if not nome or not desc:
                return
            try:
                nome = _validar_nome_pers(nome)
            except ValueError as e:
                st.session_state._pers_error = str(e)
                return
            if nome in PERSONALIDADES or nome in st.session_state.custom_personalities:
                st.session_state._pers_error = "Xa existe unha personalidade con ese nome."
                return
            st.session_state.custom_personalities[nome] = format_personalidad(desc)
            gardar_custom_personalidades(st.session_state.custom_personalities)
            st.session_state.input_nova_pers_nome = ""
            st.session_state.input_nova_pers_desc = ""
            st.session_state._pers_ok = f"Personalidade '{nome}' gardada!"

        if st.session_state.get("_pers_error"):
            st.warning(st.session_state._pers_error)
            del st.session_state["_pers_error"]
        if st.session_state.get("_pers_ok"):
            st.success(st.session_state._pers_ok)
            del st.session_state["_pers_ok"]

        st.button(
            "Gardar Personalidade",
            disabled=not nombre_pers or not desc_simple,
            on_click=_on_gardar_nova,
        )

    if st.session_state.custom_personalities:
        st.write("**Personalidades gardadas:**")
        for nome in list(st.session_state.custom_personalities.keys()):
            col1, col2 = st.columns([4, 1])
            with col1:

                def _on_edit(n=nome):
                    st.session_state.edit_pers_nome = n
                    st.session_state.edit_pers_desc = st.session_state.custom_personalities[n]
                    st.session_state.edit_nome_input = n
                    st.session_state.edit_desc_area = st.session_state.custom_personalities[n]

                st.button(f"✏️ {nome}", key=f"edit_{nome}", on_click=_on_edit)
            with col2:

                def _on_del(n=nome):
                    del st.session_state.custom_personalities[n]
                    gardar_custom_personalidades(st.session_state.custom_personalities)
                    if st.session_state.get("edit_pers_nome") == n:
                        st.session_state.pop("edit_pers_nome", None)
                        st.session_state.pop("edit_pers_desc", None)
                        st.session_state.pop("edit_nome_input", None)
                        st.session_state.pop("edit_desc_area", None)

                st.button("🗑️", key=f"del_{nome}", on_click=_on_del)

    if st.session_state.get("edit_pers_nome"):
        st.divider()
        st.write(f"**Editando: {st.session_state.edit_pers_nome}**")
        edit_nome = st.text_input("Nome", key="edit_nome_input")
        edit_desc = st.text_area("Descrición completa", key="edit_desc_area", height=150)
        col1, col2 = st.columns(2)
        with col1:

            def _on_gardar_cambios():
                old_nome = st.session_state.edit_pers_nome
                new_nome = st.session_state.edit_nome_input
                desc = st.session_state.edit_desc_area
                try:
                    new_nome = _validar_nome_pers(new_nome)
                except ValueError as e:
                    st.session_state._edit_error = str(e)
                    return
                if new_nome == old_nome:
                    st.session_state.custom_personalities[new_nome] = desc
                    gardar_custom_personalidades(st.session_state.custom_personalities)
                    st.session_state.pop("edit_pers_nome", None)
                    st.session_state.pop("edit_pers_desc", None)
                    st.session_state.pop("edit_nome_input", None)
                    st.session_state.pop("edit_desc_area", None)
                    st.session_state._edit_ok = "Gardado!"
                elif new_nome in PERSONALIDADES or new_nome in st.session_state.custom_personalities:
                    st.session_state._edit_error = "Xa existe unha personalidade con ese nome."
                else:
                    del st.session_state.custom_personalities[old_nome]
                    st.session_state.custom_personalities[new_nome] = desc
                    gardar_custom_personalidades(st.session_state.custom_personalities)
                    st.session_state.pop("edit_pers_nome", None)
                    st.session_state.pop("edit_pers_desc", None)
                    st.session_state.pop("edit_nome_input", None)
                    st.session_state.pop("edit_desc_area", None)
                    st.session_state._edit_ok = "Gardado!"

            if st.session_state.get("_edit_error"):
                st.warning(st.session_state["_edit_error"])
                del st.session_state["_edit_error"]
            if st.session_state.get("_edit_ok"):
                st.success(st.session_state["_edit_ok"])
                del st.session_state["_edit_ok"]

            st.button("Gardar cambios", on_click=_on_gardar_cambios)
        with col2:

            def _on_cancelar():
                st.session_state.pop("edit_pers_nome", None)
                st.session_state.pop("edit_pers_desc", None)
                st.session_state.pop("edit_nome_input", None)
                st.session_state.pop("edit_desc_area", None)

            st.button("Cancelar", on_click=_on_cancelar)

    st.divider()
    st.subheader("💾 Estado")

    gardados = listar_gardados()
    if gardados:
        st.selectbox("Selecciona un gardado", gardados, key="load_select")

        def do_load():
            cargar_estado(st.session_state.load_select)
            st.session_state._msg_cargado = st.session_state.load_select

        st.button("📂 Cargar seleccionado", key="btn_load1", on_click=do_load)

        if "_msg_cargado" in st.session_state:
            st.success(f"'{st.session_state._msg_cargado}' cargado!")
            del st.session_state["_msg_cargado"]
    else:
        st.info("Sen gardados aínda.")

    nome_guardar = st.text_input("Nome do novo gardado", value="debate_1", key="save_name_input")
    if st.button("💾 Gardar novo", key="btn_save1"):
        if nome_guardar.strip():
            gardar_estado(nome_guardar.strip())
            st.success(f"'{nome_guardar}' gardado!")
            st.rerun()
        else:
            st.warning("Indica un nome.")

    if gardados:
        nome_borrar = st.selectbox("Selecciona para borrar", gardados, key="delete_select")
        if st.button("🗑️ Borrar seleccionado", key="btn_del1"):
            borrar_estado(nome_borrar)
            st.success(f"'{nome_borrar}' borrado!")
            st.rerun()

    st.divider()
    temp = st.slider("Temperatura (Debate)", 0.0, 1.0, st.session_state.get("temp", 0.7), key="temp")
    tokens = st.slider("Límite de tokens (Debate)", 50, 2048, st.session_state.get("tokens", 400), key="tokens")
    num_ctx = st.slider(
        "Tamaño de contexto (num_ctx)", 2048, 32768, st.session_state.get("num_ctx", 4096),
        step=2048, key="num_ctx",
        help=(
            "Tokens que o modelo pode ver (só Ollama; en llama.cpp fíxase no preset do "
            "servidor). Aumenta se o debate supera o límite."
        ),
    )

    st.divider()
    st.toggle(
        "Manter modelos cargados entre quendas",
        value=st.session_state.get("manter_cargados", False),
        key="manter_cargados",
        help=(
            "Máis rápido (non recarga o modelo e reutiliza o documento xa procesado), "
            "sobre todo co mesmo modelo nos dous lados. Desactivado, cada modelo "
            "descárgase tras falar para deixar a VRAM libre."
        ),
    )

    def _on_liberar_vram() -> None:
        descargados = liberar_toda_vram()
        st.session_state._vram_msg = (
            f"Descargados: {', '.join(descargados)}" if descargados
            else "Non había modelos cargados."
        )

    st.button(
        "🧹 Liberar VRAM agora",
        on_click=_on_liberar_vram,
        help="Descarga todos os modelos de Ollama e llama.cpp, tamén os doutras aplicacións.",
    )
    if msg := st.session_state.pop("_vram_msg", None):
        st.caption(msg)

    st.divider()
    rps_delay = st.slider("Atraso animación RPS (segundos)", 0.0, 2.0, st.session_state.get("rps_delay", 0.5), 0.1, key="rps_delay")

    st.divider()
    if st.button("🗑️ Reiniciar todo", key="btn_reset_sidebar"):
        inicializar_estado(force=True)
        st.rerun()


st.markdown("# ⚔️ Debate con Modelos Locais ⚔️")

def executar_seguinte_turno() -> bool:
    """Fai falar ao seguinte lado do debate e garda a resposta. Devolve se tivo éxito.

    As quendas van por lado (A/B), non por nome de modelo, para que funcione
    cando os dous lados usan o mesmo modelo.
    """
    mensaxes = st.session_state.messages
    lado = determinar_proximo_lado(mensaxes, mod_a, mod_b)
    modelo = mod_a if lado == "A" else mod_b
    pers = pers_a if lado == "A" else pers_b
    nome = nome_participante(lado, mod_a, mod_b)
    resultado = ejecutar_turno_debate(
        modelo, mensaxes, temp, tokens, pers,
        st.session_state.get("documento_debate", ""),
        st.session_state.get("imaxes_debate", []),
        num_ctx, nome,
    )
    if not resultado:
        return False
    mensaxes.append({"role": nome, "lado": lado, "content": resultado[1], "personalidad": pers})
    gardar_estado()
    return True


def avisar_contexto_documento(tokens_doc: int) -> None:
    """Avisa se o documento máis o historial non caben no contexto de Ollama (num_ctx)."""
    num_ctx = st.session_state.get("num_ctx", 4096)
    marxe = st.session_state.get("tokens", 400) + 1000  # resposta + prompt + historial
    if tokens_doc + marxe > num_ctx:
        st.warning(
            f"📏 O documento ({tokens_doc} tokens) non cabe no contexto de Ollama "
            f"(num_ctx = {num_ctx}). Sobe o tamaño de contexto no sidebar a polo menos "
            f"{tokens_doc + marxe}. Nos modelos llama.cpp o contexto vén do preset do servidor."
        )


tab1, tab2 = st.tabs(["🗣️ Debate", "🎮 Pedra Papel Tijera"])

# ==========================================
# TAB 1: DEBATE
# ==========================================
with tab1:
    st.subheader("Debate argumentativo")

    turnos_auto = st.number_input(
        "Turnos de autorreprodución", 1, 10, 3, key="debate_turnos"
    )

    # --- Documento de referencia ---
    with st.expander("📎 Documento de referencia (opcional)", expanded=False):
        st.caption(
            "Sube un documento (.txt, .md, .pdf) que os modelos poderán consultar durante o debate. "
            "O documento envíase enteiro aos modelos en cada quenda: ten que caber no "
            "contexto do modelo xunto co historial do debate."
        )
        max_tokens_doc = st.slider(
            "Límite de tokens do documento", 500, 32000, 2000, step=500,
            key="max_tokens_doc",
        )
        archivo_subido = st.file_uploader(
            "Subir documento",
            type=EXTENSIONS_ACEPTADAS,
            key="file_uploader_doc",
        )

        if archivo_subido is not None:
            try:
                info = procesar_documento(archivo_subido, max_tokens_doc)
                st.session_state.documento_debate = info["texto"]
                st.success(
                    f"✅ '{info['nome']}' cargado — "
                    f"{info['tokens_estimados']} tokens estimados"
                )
                if info["foi_truncado"]:
                    porcentaxe = 100 * info["tokens_estimados"] // info["tokens_orixinais"]
                    st.warning(
                        f"⚠️ Só se usa o {porcentaxe}% do documento: ten uns "
                        f"{info['tokens_orixinais']} tokens e o límite é {max_tokens_doc}. "
                        f"Sube o límite para usalo enteiro."
                    )
                avisar_contexto_documento(info["tokens_estimados"])
                with st.expander("Ver texto extraído (o que reciben os modelos)"):
                    with st.container(height=400):
                        st.text(info["texto"])
            except Exception as e:
                st.error(f"Erro ao procesar o documento: {e}")
                st.session_state.documento_debate = ""
        elif st.session_state.get("documento_debate"):
            st.info(
                f"📄 Documento cargado: {estimar_tokens(st.session_state.documento_debate)} tokens. "
                "Sube outro ficheiro para substituílo."
            )
            if st.button("🗑️ Quitar documento"):
                st.session_state.documento_debate = ""
                st.rerun()

    documento = st.session_state.get("documento_debate", "")

    # --- Imaxes de referencia ---
    with st.expander("🖼️ Imaxes de referencia (opcional)", expanded=False):
        st.caption(
            "Sube imaxes (.png, .jpg, .jpeg, .webp, .gif) que os modelos con visión "
            "poderán consultar durante o debate. Os modelos sen visión ignorarán as imaxes "
            "ou devolverán erro."
        )
        imaxes_subidas = st.file_uploader(
            "Subir imaxes",
            type=EXTENSIONS_IMAXES,
            accept_multiple_files=True,
            key="file_uploader_imaxes",
        )

        if imaxes_subidas:
            novas_imaxes = []
            for img in imaxes_subidas:
                try:
                    info_img = procesar_imagen(img)
                    novas_imaxes.append(info_img["base64"])
                    st.success(
                        f"✅ '{info_img['nome']}' cargado — "
                        f"{info_img['tamanho_bytes'] // 1024} KB"
                    )
                except Exception as e:
                    st.error(f"Erro ao procesar '{getattr(img, 'name', '?')}': {e}")
            st.session_state.imaxes_debate = novas_imaxes
        elif st.session_state.get("imaxes_debate"):
            st.info(
                f"🖼️ {len(st.session_state.imaxes_debate)} imaxe(s) cargada(s). "
                "Sube outra para substituír."
            )
            if st.button("🗑️ Quitar imaxes"):
                st.session_state.imaxes_debate = []
                st.rerun()

    imaxes = st.session_state.get("imaxes_debate", []) or None

    if not st.session_state.messages:
        tema = st.text_input(
            "¿Sobre que queres que debatan?",
            placeholder="Ex: As vantaxes de Linux sobre Windows",
            value=st.session_state.debate_tema,
            key="input_tema"
        )
        st.session_state.debate_tema = tema

        if st.button("🚀 Comezar debate"):
            if tema.strip():
                st.session_state.messages.append(
                    {"role": "Usuario", "content": f"Inicia un debate breve sobre: {tema}"}
                )
                gardar_estado()
                st.rerun()
            else:
                st.warning("⚠️ Por favor, introduce un tema antes de comezar.")
    else:
        for msg in st.session_state.messages:
            with st.chat_message("user" if msg["role"] == "Usuario" else "assistant"):
                if msg["role"] == "Usuario":
                    st.write(f"**{msg['role']}**")
                else:
                    pers = msg.get("personalidad", "Por defecto")
                    st.write(f"**{msg['role']}** ({pers})")
                st.write(msg["content"])

        col1, col2 = st.columns(2)

        with col1:
            if st.button("▶️ Seguinte turno"):
                if not st.session_state.messages:
                    st.warning("⚠️ Non hai mensaxes para continuar o debate.")
                else:
                    if executar_seguinte_turno():
                        st.rerun()

        with col2:
            if st.button(f"🔁 Autorreproducir {turnos_auto} veces"):
                for _ in range(turnos_auto):
                    if not st.session_state.messages:
                        logger.warning("Autorreproducir detido: mensaxes baleiras")
                        break
                    if not executar_seguinte_turno():
                        break
                st.rerun()

        user_input = st.chat_input(
            "Escribe o teu comentario para pausar ou reconducir o debate..."
        )
        if user_input:
            st.session_state.messages.append({"role": "Usuario", "content": user_input})
            gardar_estado()
            st.rerun()

        log = "\n".join(
            [f"{m['role']}: {m['content']}" for m in st.session_state.messages]
        )
        st.download_button(
            "💾 Gardar debate (.txt)", log, file_name="debate_ollama.txt", key="download_debate"
        )


# ==========================================
# TAB 2: PEDRA PAPEL TIJERA
# ==========================================
with tab2:
    st.subheader("Pedra, Papel ou Tijera")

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
        st.write("")
        st.write("")
        boton_play = st.button("🎮 Xogar 1 rolda", width="stretch")
        rondas_auto = st.number_input("Rodas auto", 1, 20, 5, key="rps_rondas")
        boton_auto = st.button(f"🔁 Xogar {rondas_auto} roldas", width="stretch")

    if boton_play or boton_auto:
        num_rondas = rondas_auto if boton_auto else 1

        for i in range(num_rondas):
            for _ in range(15):
                rand_a = random.choice(ICONS_ANIM)
                rand_b = random.choice(ICONS_ANIM)
                placeholder_a.markdown(render_icon(rand_a, "animating"), unsafe_allow_html=True)
                placeholder_b.markdown(render_icon(rand_b, "animating"), unsafe_allow_html=True)
                time.sleep(0.05)

            try:
                jugada_a = generar_jugada_ppt(mod_a, st.session_state.rps_history, "A")
                for _ in range(8):
                    placeholder_a.markdown(render_icon(jugada_a, "animating"), unsafe_allow_html=True)
                    rand_b = random.choice(ICONS_ANIM)
                    placeholder_b.markdown(render_icon(rand_b, "animating"), unsafe_allow_html=True)
                    time.sleep(0.05)

                jugada_b = generar_jugada_ppt(mod_b, st.session_state.rps_history, "B")
            except Exception as e:
                st.error(f"Erro ao xerar xogadas: {e}")
                st.rerun()

            placeholder_a.markdown(render_icon(jugada_a), unsafe_allow_html=True)
            placeholder_b.markdown(render_icon(jugada_b), unsafe_allow_html=True)
            time.sleep(rps_delay)

            ganador = determinar_ganador(jugada_a, jugada_b)

            st.session_state.rps_scores[ganador] += 1

            winner_name = "Empate"
            if ganador != "Empate":
                winner_name = mod_a if ganador == "A" else mod_b
                st.toast(f"🎉 {winner_name} GANA A ROLDA! 🎉", icon="🏆")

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

            actualizar_marcador_visual()

            time.sleep(rps_delay)

        st.rerun()

    if st.session_state.rps_history:
        st.divider()
        st.subheader("📜 Historial de partidas")
        st.dataframe(st.session_state.rps_history, width="stretch")

        csv = generar_csv_rps(st.session_state.rps_history)

        st.download_button(
            "💾 Descargar resultados RPS (.csv)", csv, "resultados_ppt.csv", "text/csv",
            key="download_rps"
        )

    st.divider()
    if st.button("🗑️ Reiniciar todo", key="btn_reset_rps"):
        inicializar_estado(force=True)
        st.rerun()