"""Xestión de gardados/carga de estado da sesión en ficheiros JSON."""

import json
import logging
import re
from pathlib import Path

import streamlit as st

logger = logging.getLogger(__name__)

SAVES_DIR = Path("saves")
_NOME_VALIDO_RE = re.compile(r"^[\w\- ]+$", re.UNICODE)

# Claves de session_state que se persisten
ESTADO_KEYS = [
    "messages",
    "debate_tema",
    "rps_history",
    "rps_scores",
    "custom_personalities",
    "pers_a",
    "pers_b",
    "mod_a",
    "mod_b",
    "temp",
    "tokens",
    "rps_delay",
    "documento_debate",
    "imaxes_debate",
    "num_ctx",
    "manter_cargados",
]

_ESTADO_DEFAULTS = {
    "messages": list,
    "debate_tema": str,
    "rps_history": list,
    "rps_scores": lambda: {"A": 0, "B": 0, "Empate": 0},
    "custom_personalities": dict,
    "pers_a": lambda: "Por defecto",
    "pers_b": lambda: "Por defecto",
    "mod_a": lambda: "deepseek-r1:1.5b",
    "mod_b": lambda: "gemma3:1b",
    "temp": lambda: 0.7,
    "tokens": lambda: 400,
    "rps_delay": lambda: 0.5,
    "documento_debate": str,
    "imaxes_debate": list,
    "num_ctx": lambda: 4096,
    "manter_cargados": lambda: False,
}


def _validar_nome_gardado(nome: str) -> str:
    """Valida que o nome de gardado non conten rutas nin caracteres perigosos."""
    nome = nome.strip()
    if not nome:
        raise ValueError("O nome de gardado non pode estar baleiro.")
    if not _NOME_VALIDO_RE.fullmatch(nome):
        raise ValueError(
            "O nome de gardado só pode conter letras, números, espazos, "
            "guións e guións baixos."
        )
    ruta = (SAVES_DIR / f"{nome}.json").resolve()
    if not ruta.is_relative_to(SAVES_DIR.resolve()):
        raise ValueError("Ruta de gardado fóra do directorio permitido.")
    return nome


def _ensure_saves_dir() -> None:
    """Crea a carpeta de gardados se non existe."""
    SAVES_DIR.mkdir(exist_ok=True)


def listar_gardados() -> list[str]:
    """Devolve a lista de nomes de gardados (sen extensión .json)."""
    _ensure_saves_dir()
    return sorted([p.stem for p in SAVES_DIR.glob("*.json")])


def gardar_estado(nome: str | None = None) -> None:
    """Garda todo o estado nun ficheiro JSON nomeado."""
    _ensure_saves_dir()
    if nome is None:
        nome = st.session_state.get("save_name_input", "debate").strip() or "debate"
    try:
        nome = _validar_nome_gardado(nome)
    except ValueError as e:
        logger.error("Nome de gardado non válido: %s", e)
        return
    ruta = SAVES_DIR / f"{nome}.json"
    estado = {key: st.session_state.get(key, _ESTADO_DEFAULTS[key]()) for key in ESTADO_KEYS}
    try:
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(estado, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error("Error ao gardar estado: %s", e)


def cargar_estado(nome: str) -> None:
    """Carga o estado desde un ficheiro JSON nomeado."""
    try:
        nome = _validar_nome_gardado(nome)
    except ValueError as e:
        logger.error("Nome de gardado non válido: %s", e)
        return
    ruta = SAVES_DIR / f"{nome}.json"
    if not ruta.exists():
        return
    try:
        with open(ruta, "r", encoding="utf-8") as f:
            estado = json.load(f)
        for key in ESTADO_KEYS:
            if key in estado:
                st.session_state[key] = estado[key]
    except Exception as e:
        logger.error("Error ao cargar estado: %s", e)


def borrar_estado(nome: str) -> None:
    """Borra un ficheiro de estado."""
    try:
        nome = _validar_nome_gardado(nome)
    except ValueError as e:
        logger.error("Nome de gardado non válido: %s", e)
        return
    ruta = SAVES_DIR / f"{nome}.json"
    if ruta.exists():
        ruta.unlink()