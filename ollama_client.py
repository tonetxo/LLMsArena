"""Interacción con modelos Ollama: listado, chat, liberación de VRAM."""

import logging
import random
import re
import subprocess
from typing import Any

import ollama
import streamlit as st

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


@st.cache_data(ttl=60)
def obtener_modelos() -> list[str]:
    """Obtén a lista de modelos dispoñibles desde Ollama."""
    try:
        respuesta = ollama.list()
        return [m.model for m in respuesta.models if m.model]
    except Exception:
        return MODELOS_FALLBACK.copy()


def get_model_index(modelos: list[str], modelo_preferido: str) -> int:
    """Devolve o índice dun modelo na lista, ou 0 se non existe."""
    try:
        return modelos.index(modelo_preferido)
    except ValueError:
        return 0


def liberar_modelo(modelo: str) -> None:
    """Libera un modelo da memoria de Ollama para liberar VRAM de forma asíncrona."""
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


def generar_respuesta(
    modelo: str,
    mensajes_contexto: list[dict[str, Any]],
    temp: float,
    tokens: int,
    personalidad: str = "Por defecto",
    documento: str = "",
    imaxes: list[str] | None = None,
    num_ctx: int = 4096,
) -> str:
    """Xera unha resposta do modelo de debate coa personalidade indicada.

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
        template, modelo=modelo, historial=historial_texto, target_words=target_words,
    )

    mensaxe_ollama = {"role": "user", "content": prompt_final}
    if imaxes:
        mensaxe_ollama["images"] = imaxes

    try:
        response = ollama.chat(
            model=modelo,
            messages=[mensaxe_ollama],
            options={"temperature": temp, "num_predict": tokens, "num_ctx": num_ctx},
        )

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
        logger.error("Error en generar_respuesta para %s: %s", modelo, e)
        return ""
    finally:
        liberar_modelo(modelo)


def generar_jugada_ppt(
    modelo: str,
    historial: list[dict[str, Any]],
    rol_oponente: str,
) -> str:
    """Pídelle ao modelo unha xogada de Pedra, Papel ou Tijera analizando o historial.

    O prompt ao modelo manténse en español para mellor rendemento do LLM.
    """
    historial_texto = construir_historial_rps(modelo, rol_oponente, historial)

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
            },
        )
        jugada = response["message"]["content"].strip().upper()

        for op in OPCIONES:
            if op in jugada:
                return op

        return random.choice(OPCIONES)
    except Exception as e:
        logger.warning("Fallback a xogada aleatoria para %s: %s", modelo, e)
        return random.choice(OPCIONES)
    finally:
        liberar_modelo(modelo)


def ejecutar_turno_debate(
    modelo: str,
    mensajes: list[dict[str, Any]],
    temp: float,
    tokens: int,
    personalidad: str = "Por defecto",
    documento: str = "",
    imaxes: list[str] | None = None,
    num_ctx: int = 4096,
) -> tuple[str, str] | None:
    """Executa un turno de debate e devolve (modelo, resposta) ou None se hai erro."""
    try:
        with st.spinner(f"{modelo} está escribindo..."):
            res = generar_respuesta(modelo, mensajes, temp, tokens, personalidad, documento, imaxes, num_ctx)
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
        elif "exceed_context_size_error" in error_msg or "exceeds the available context size" in error_msg:
            st.error(
                f"📏 O contexto do debate superou o límite de tokens do modelo {modelo}. "
                f"Aumenta o tamaño de contexto (num_ctx) no sidebar ou reduce o historial."
            )
        else:
            st.error(f"Erro co modelo {modelo}: {e}")
        logger.error("Erro co modelo %s: %s", modelo, e, exc_info=True)
        return None


def determinar_proximo_modelo(ultimo_rol: str, mod_a: str, mod_b: str) -> str:
    """Determina que modelo debe falar a continuación no debate."""
    if ultimo_rol == "Usuario" or ultimo_rol == mod_b:
        return mod_a
    elif ultimo_rol == mod_a:
        return mod_b
    return mod_a


def get_personalidad_index(lista: list[str], pers: str) -> int:
    """Devolve o índice dunha personalidade na lista, ou 0 se non existe."""
    try:
        return lista.index(pers)
    except ValueError:
        return 0