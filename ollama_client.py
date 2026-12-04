"""Interacción cos modelos (Ollama e llama.cpp): listado, chat, liberación de VRAM."""

import logging
import random
import re
import subprocess
from typing import Any

import ollama
import streamlit as st

import llamacpp_client
from personalidades import PERSONALIDADES, render_personalidad
from rps import OPCIONES, construir_historial_rps

logger = logging.getLogger(__name__)

MODELOS_FALLBACK = [
    "deepseek-r1:1.5b",
    "gemma3:1b",
    "qwen3:1.7b",
    "chatmusician:latest",
]

_MODELO_VALIDO_RE = re.compile(r"^[A-Za-z0-9._\-:/]+$")


def _validar_modelo(modelo: str) -> None:
    """Valida que o nome de modelo non contén caracteres de inxección de comandos."""
    if not modelo or not _MODELO_VALIDO_RE.fullmatch(modelo):
        raise ValueError(f"Nome de modelo non válido: {modelo!r}")


def _listar_modelos_ollama() -> list[str]:
    """Devolve os modelos de Ollama, ou [] se non responde."""
    try:
        respuesta = ollama.list()
        return [m.model for m in respuesta.models if m.model]
    except Exception as e:
        logger.info("Ollama non dispoñible: %s", e)
        return []


@st.cache_data(ttl=60)
def obtener_modelos() -> list[str]:
    """Obtén os modelos de Ollama e llama.cpp; usa o fallback se ningún responde."""
    modelos = _listar_modelos_ollama() + llamacpp_client.listar_modelos()
    return modelos or MODELOS_FALLBACK.copy()


def get_model_index(modelos: list[str], modelo_preferido: str) -> int:
    """Devolve o índice dun modelo na lista, ou 0 se non existe."""
    try:
        return modelos.index(modelo_preferido)
    except ValueError:
        return 0


def liberar_modelo(modelo: str) -> None:
    """Libera un modelo da memoria (Ollama ou llama.cpp) de forma asíncrona."""
    if llamacpp_client.es_modelo_llamacpp(modelo):
        llamacpp_client.liberar_modelo(modelo)
        return
    try:
        _validar_modelo(modelo)
        subprocess.Popen(
            ["ollama", "stop", modelo],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            start_new_session=True,
        )
    except ValueError as e:
        logger.warning("Modelo non válido, non se libera: %s", e)
    except Exception as e:
        logger.warning("Error ao liberar modelo %s: %s", modelo, e)


def _chat(
    modelo: str,
    prompt: str,
    temp: float,
    tokens: int,
    imaxes: list[str] | None = None,
    num_ctx: int | None = None,
) -> tuple[str, str]:
    """Envía un prompt ao backend do modelo e devolve (content, thinking).

    En llama.cpp o tamaño de contexto fíxase ao arrincar o servidor, polo que
    num_ctx só se aplica a Ollama.
    """
    if llamacpp_client.es_modelo_llamacpp(modelo):
        return llamacpp_client.chat(modelo, prompt, temp, tokens, imaxes)

    mensaxe_ollama: dict[str, Any] = {"role": "user", "content": prompt}
    if imaxes:
        mensaxe_ollama["images"] = imaxes
    opcions: dict[str, Any] = {"temperature": temp, "num_predict": tokens}
    if num_ctx:
        opcions["num_ctx"] = num_ctx
    response = ollama.chat(model=modelo, messages=[mensaxe_ollama], options=opcions)
    mensaje = response.get("message", {})
    return mensaje.get("content", "") or "", mensaje.get("thinking", "") or ""


def _liberar_tras_quenda(modelo: str) -> None:
    """Descarga o modelo tras usalo, salvo que se pedise mantelos cargados."""
    if not st.session_state.get("manter_cargados", False):
        liberar_modelo(modelo)


def liberar_toda_vram() -> list[str]:
    """Descarga todos os modelos cargados en Ollama e llama.cpp. Devolve os descargados."""
    try:
        cargados = [m.model for m in ollama.ps().models if m.model]
    except Exception as e:
        logger.info("Non se puido consultar Ollama: %s", e)
        cargados = []
    for modelo in cargados:
        liberar_modelo(modelo)
    return cargados + llamacpp_client.liberar_cargados()


def generar_respuesta(
    modelo: str,
    mensajes_contexto: list[dict[str, Any]],
    temp: float,
    tokens: int,
    personalidad: str = "Por defecto",
    documento: str = "",
    imaxes: list[str] | None = None,
    num_ctx: int = 4096,
    nome: str | None = None,
) -> str:
    """Xera unha resposta do modelo de debate coa personalidade indicada.

    `nome` é como se chama ao participante no prompt (por defecto o modelo);
    distíngueos cando A e B usan o mesmo modelo.

    Se se fornece un documento de referencia, insírese ao inicio do historial
    como contexto para o debate. Se se fornecen imaxes (base64), pásanse ao
    modelo; só os modelos con visión poden procesalas.
    """
    historial_texto = ""
    if documento.strip():
        historial_texto += (
            "[DOCUMENTO DE REFERENCIA]\n"
            f"{documento.strip()}\n"
            "[FIN DO DOCUMENTO]\n\n"
        )
    for m in mensajes_contexto:
        historial_texto += f"{m['role']}: {m['content']}\n\n"

    target_words = int(tokens * 0.6)

    template = PERSONALIDADES.get(personalidad)
    if not template:
        custom = st.session_state.get("custom_personalities", {})
        template = custom.get(personalidad, PERSONALIDADES["Por defecto"])
    prompt_final = render_personalidad(
        template, modelo=nome or modelo, historial=historial_texto, target_words=target_words,
    )

    try:
        texto, thinking = _chat(modelo, prompt_final, temp, tokens, imaxes, num_ctx)

        if not texto.strip() and thinking:
            texto = thinking.strip()

        if texto and texto[-1] not in [".", "!", "?", '"', "'"]:
            texto += "..."

        return texto
    except Exception as e:
        logger.error("Error en generar_respuesta para %s: %s", modelo, e)
        raise  # ejecutar_turno_debate mostra o erro concreto na UI
    finally:
        _liberar_tras_quenda(modelo)


def generar_jugada_ppt(
    modelo: str,
    historial: list[dict[str, Any]],
    lado: str,
) -> str:
    """Pídelle ao modelo unha xogada de Pedra, Papel ou Tijera analizando o historial.

    O prompt ao modelo manténse en español para mellor rendemento do LLM.
    """
    historial_texto = construir_historial_rps(lado, historial)

    prompt_sistema = (
        f"Estás jugando a Piedra, Papel o Tijera. Tu objetivo es GANAR. "
        f"Analiza los patrones del oponente en este historial:\n{historial_texto}\n"
        "Reglas: Piedra gana a Tijera, Tijera gana a Papel, Papel gana a Piedra. "
        "Responde SOLAMENTE con una de estas tres palabras: PIEDRA, PAPEL, TIJERA. "
        "No des explicaciones."
    )

    try:
        texto, _ = _chat(modelo, prompt_sistema, temp=0.5, tokens=10)
        jugada = texto.strip().upper()

        for op in OPCIONES:
            if op in jugada:
                return op

        return random.choice(OPCIONES)
    except Exception as e:
        logger.warning("Fallback a xogada aleatoria para %s: %s", modelo, e)
        return random.choice(OPCIONES)
    finally:
        _liberar_tras_quenda(modelo)


def ejecutar_turno_debate(
    modelo: str,
    mensajes: list[dict[str, Any]],
    temp: float,
    tokens: int,
    personalidad: str = "Por defecto",
    documento: str = "",
    imaxes: list[str] | None = None,
    num_ctx: int = 4096,
    nome: str | None = None,
) -> tuple[str, str] | None:
    """Executa un turno de debate e devolve (modelo, resposta) ou None se hai erro."""
    try:
        with st.spinner(f"{modelo} está escribindo..."):
            res = generar_respuesta(
                modelo, mensajes, temp, tokens, personalidad, documento, imaxes, num_ctx, nome
            )
            if not res or not res.strip():
                st.warning(f"O modelo {modelo} devolveu unha resposta baleira")
                logger.warning("O modelo %s devolveu unha resposta baleira", modelo)
                return None
            return (modelo, res)
    except Exception as e:
        error_msg = str(e)
        if "llama runner process has terminated" in error_msg:
            st.error(
                f"❌ Erro crítico: O modelo {modelo} é demasiado grande para os recursos "
                f"actuais ou Ollama fallou. Proba cun modelo máis pequeno (ex. 7B ou 8B)."
            )
        elif "failed to load" in error_msg:
            st.error(
                f"❌ llama-server non puido cargar {modelo}. Adoita ser falta de VRAM: "
                f"pecha outros procesos que usen a GPU (ComfyUI, Ollama...) ou baixa "
                f"n-gpu-layers no preset."
            )
        elif "exceed_context_size_error" in error_msg or "exceeds the available context size" in error_msg:
            st.error(
                f"📏 O contexto do debate superou o límite de tokens do modelo {modelo}. "
                f"Aumenta o tamaño de contexto (num_ctx) no sidebar ou reduce o historial."
            )
        else:
            st.error(f"Erro co modelo {modelo}: {e}")
        logger.error("Erro co modelo %s: %s", modelo, e, exc_info=True)
        return None


def nome_participante(lado: str, mod_a: str, mod_b: str) -> str:
    """Nome co que aparece un lado no debate: o modelo, co lado se A e B coinciden."""
    modelo = mod_a if lado == "A" else mod_b
    return f"{modelo} ({lado})" if mod_a == mod_b else modelo


def _lado_mensaxe(msg: dict[str, Any], mod_a: str, mod_b: str) -> str | None:
    """Lado (A/B) dunha mensaxe; infíreo do rol nas mensaxes antigas sen 'lado'."""
    if msg.get("lado"):
        return msg["lado"]
    if msg["role"] == mod_a:
        return "A"
    if msg["role"] == mod_b:
        return "B"
    return None


def determinar_proximo_lado(mensaxes: list[dict[str, Any]], mod_a: str, mod_b: str) -> str:
    """Determina que lado (A ou B) fala a continuación: alterna, e A tras o usuario."""
    if not mensaxes or mensaxes[-1]["role"] == "Usuario":
        return "A"
    return "B" if _lado_mensaxe(mensaxes[-1], mod_a, mod_b) == "A" else "A"


def get_personalidad_index(lista: list[str], pers: str) -> int:
    """Devolve o índice dunha personalidade na lista, ou 0 se non existe."""
    try:
        return lista.index(pers)
    except ValueError:
        return 0