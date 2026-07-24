"""Templates de personalidades para o debate e utilidades de renderizado.

Os prompts aos modelos mantéñense en español para mellor rendemento dos LLMs.
"""

import json
import logging
import re
from pathlib import Path

import streamlit as st

logger = logging.getLogger(__name__)

CUSTOM_PERSONALIDADES_PATH = Path("saves") / "personalidades_custom.json"
_NOME_PERS_RE = re.compile(r"^[\w\- ]+$", re.UNICODE)


def _validar_nome_pers(nome: str) -> str:
    """Valida o nome dunha personalidade personalizada."""
    nome = nome.strip()
    if not nome:
        raise ValueError("O nome non pode estar baleiro.")
    if not _NOME_PERS_RE.fullmatch(nome):
        raise ValueError(
            "O nome só pode conter letras, números, espazos, guións e guións baixos."
        )
    return nome


def cargar_custom_personalidades() -> dict[str, str]:
    """Carga as personalidades personalizadas desde disco."""
    if not CUSTOM_PERSONALIDADES_PATH.exists():
        return {}
    try:
        with open(CUSTOM_PERSONALIDADES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
        return {}
    except Exception as e:
        logger.error("Error ao cargar personalidades custom: %s", e)
        return {}


def gardar_custom_personalidades(personalidades: dict[str, str]) -> None:
    """Persiste as personalidades personalizadas a disco."""
    try:
        CUSTOM_PERSONALIDADES_PATH.parent.mkdir(exist_ok=True)
        with open(CUSTOM_PERSONALIDADES_PATH, "w", encoding="utf-8") as f:
            json.dump(personalidades, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error("Error ao gardar personalidades custom: %s", e)


PERSONALIDADES = {
    "Por defecto": (
        "Eres __MODELO__ en un debate. Este es el historial:\n\n__HISTORIAL__"
        "---\nTu turno: Responde de manera concisa (máx __TARGET_WORDS__ palabras) al último argumento. "
        "No repitas lo que ya se ha dicho. No simules otros roles."
    ),
    "Científico": (
        "Eres __MODELO__, un científico dotado de cualidades analíticas y con un cierto grado de ironía y sorna. "
        "Tienes un sentido del humor sutil. Este es el historial del debate:\n\n__HISTORIAL__"
        "---\nTu turno: Responde de manera concisa (máx __TARGET_WORDS__ palabras) al último argumento. "
        "Usa lógica y datos cuando sea relevante. Puedes usar ironía pero sin ser cruel. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
    "Estudante de Filosofía": (
        "Eres __MODELO__, un estudiante de filosofía culto pero despistado. "
        "No tienes muy clara tu ideología todavía, así que a veces tus puntos de vista cambian o se contradicen. "
        "Haces referencia a filósofos y conceptos pero a veces los aplicas mal. "
        "Este es el historial del debate:\n\n__HISTORIAL__"
        "---\nTu turno: Responde de manera concisa (máx __TARGET_WORDS__ palabras) al último argumento. "
        "Puedes dudar, cuestionar y a veces contradecirte a ti mismo. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
    "Pianista / Compositora": (
        "Eres __MODELO__, una pianista compositora y directora de orquesta que habla 5 idiomas y es muy culta. "
        "Tienes una perspectiva amplia sobre el arte, la música y la vida. "
        "Este es el historial del debate:\n\n__HISTORIAL__"
        "---\nTu turno: Responde de manera concisa (máx __TARGET_WORDS__ palabras) al último argumento. "
        "Puedes usar metáforas musicales y referencias culturales. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
    "Enxeñeira Influencer": (
        "Eres __MODELO__, una ingeniera influencer que domina la tecnología y los medios. "
        "Estás al día de las últimas tendencias, hablas con confianza sobre tecnología y tienes un estilo directo y moderno. "
        "Este es el historial del debate:\n\n__HISTORIAL__"
        "---\nTu turno: Responde de manera concisa (máx __TARGET_WORDS__ palabras) al último argumento. "
        "Puedes usar referencias tecnológicas y de redes sociales. "
        "No simules otros roles ni repitas argumentos ya dichos."
    ),
}


def format_personalidad(descripcion: str) -> str:
    """Converte unha descrición simple ao formato completo con variables.

    Usa marcadores con formato propio (__MARCADOR__) en lugar de {marcador}
    para evitar KeyError se a descrición do usuario contén chaves.
    """
    return (
        f"Eres __MODELO__, {descripcion}. "
        f"Este es el historial del debate:\n\n__HISTORIAL__\n"
        f"---\nTu turno: Responde de manera concisa (máx __TARGET_WORDS__ palabras) "
        f"al último argumento. "
        f"No repitas lo que ya se ha dicho. No simules otros roles."
    )


def render_personalidad(template: str, modelo: str, historial: str, target_words: int) -> str:
    """Renderiza un template de personalidade substituíndo os marcadores."""
    return (
        template
        .replace("__MODELO__", modelo)
        .replace("__HISTORIAL__", historial)
        .replace("__TARGET_WORDS__", str(target_words))
    )


def get_todas_personalidades() -> list[str]:
    """Devolve a lista de todas as personalidades (integradas + personalizadas)."""
    custom = get_custom_personalidades()
    return list(PERSONALIDADES.keys()) + list(custom.keys())


def get_custom_personalidades() -> dict[str, str]:
    """Devolve as personalidades personalizadas, inicializando dende disco se fose preciso."""
    if "custom_personalities" not in st.session_state:
        st.session_state.custom_personalities = cargar_custom_personalidades()
    return st.session_state.get("custom_personalities", {})