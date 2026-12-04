"""Carga e procesamento de documentos de referencia para o debate.

Soporta .txt, .md, .pdf (texto) e imaxes .png, .jpg, .jpeg, .webp, .gif.
O texto trúncase a un límite de tokens configurable para evitar saturar
o contexto dos modelos locais.
"""

import base64
import logging
import math
import re
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

EXTENSIONS_ACEPTADAS = ["txt", "md", "pdf"]
EXTENSIONS_IMAXES = ["png", "jpg", "jpeg", "webp", "gif"]
# Medido cos tokenizadores de Qwen e Gemma: 3,55-4,3 caracteres/token en español
# e galego. Por caracteres é moito máis estable que por palabras (1,35-2,1
# tokens/palabra segundo o texto). 3,5 é conservador: sobreestima lixeiramente.
CHARS_POR_TOKEN = 3.5


def estimar_tokens(texto: str) -> int:
    """Estima o número de tokens dun texto (conservador, por número de caracteres)."""
    return math.ceil(len(texto) / CHARS_POR_TOKEN)


def _extraer_texto_pdf(contenido: bytes) -> str:
    """Extrae o texto dun PDF usando pypdf."""
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError(
            "pypdf non está instalado. Executa: pip install pypdf"
        )
    try:
        from io import BytesIO

        lector = PdfReader(BytesIO(contenido))
        lineas = []
        for pagina in lector.pages:
            texto = pagina.extract_text()
            if texto:
                lineas.append(texto.strip())
        return "\n\n".join(lineas)
    except Exception as e:
        logger.error("Error ao extraer texto do PDF: %s", e)
        raise RuntimeError(f"Non se puido ler o PDF: {e}")


def _limpiar_texto(texto: str) -> str:
    """Limpa o texto: colapsa espazos e saltos de liña excesivos."""
    texto = re.sub(r"[ \t]+", " ", texto)
    texto = re.sub(r"\n{3,}", "\n\n", texto)
    return texto.strip()


def truncar_texto(texto: str, max_tokens: int) -> tuple[str, bool]:
    """Trunca o texto a un máximo de tokens aproximado.

    Devolve (texto_truncado, foi_truncado).
    """
    if estimar_tokens(texto) <= max_tokens:
        return texto, False
    corte = texto[: int(max_tokens * CHARS_POR_TOKEN)]
    # Non cortar a metade dunha palabra
    if " " in corte:
        corte = corte.rsplit(" ", 1)[0]
    return corte + "\n\n[... documento truncado ...]", True


def procesar_documento(archivo: Any, max_tokens: int = 2000) -> dict[str, Any]:
    """Procesa un ficheiro subido e devolve metadatos + texto.

    Devolve un dict con: nome, extension, tamanho_bytes, tokens_estimados,
    tokens_orixinais, foi_truncado, texto.
    """
    if archivo is None:
        return {}

    nome = getattr(archivo, "name", "descoñecido")
    extension = Path(nome).suffix.lower().lstrip(".")
    if extension not in EXTENSIONS_ACEPTADAS:
        raise ValueError(
            f"Extensión non soportada: .{extension}. "
            f"Aceptadas: {', '.join(EXTENSIONS_ACEPTADAS)}"
        )

    contenido = archivo.read() if hasattr(archivo, "read") else bytes(archivo)
    tamanho = len(contenido)

    if extension == "pdf":
        texto_crudo = _extraer_texto_pdf(contenido)
    else:
        texto_crudo = contenido.decode("utf-8", errors="replace")

    texto_limpio = _limpiar_texto(texto_crudo)
    texto_truncado, foi_truncado = truncar_texto(texto_limpio, max_tokens)
    tokens = estimar_tokens(texto_truncado)

    return {
        "nome": nome,
        "extension": extension,
        "tamanho_bytes": tamanho,
        "tokens_estimados": tokens,
        "tokens_orixinais": estimar_tokens(texto_limpio),
        "foi_truncado": foi_truncado,
        "texto": texto_truncado,
    }


def procesar_imagen(archivo: Any) -> dict[str, Any]:
    """Procesa un ficheiro de imaxe e devolve metadatos + base64.

    Devolve un dict con: nome, extension, tamanho_bytes, base64 (str).
    O base64 é o formato que espera ollama.chat no campo 'images'.
    """
    if archivo is None:
        return {}

    nome = getattr(archivo, "name", "descoñecido")
    extension = Path(nome).suffix.lower().lstrip(".")
    if extension not in EXTENSIONS_IMAXES:
        raise ValueError(
            f"Extensión de imaxe non soportada: .{extension}. "
            f"Aceptadas: {', '.join(EXTENSIONS_IMAXES)}"
        )

    contenido = archivo.read() if hasattr(archivo, "read") else bytes(archivo)
    tamanho = len(contenido)

    b64 = base64.b64encode(contenido).decode("ascii")

    return {
        "nome": nome,
        "extension": extension,
        "tamanho_bytes": tamanho,
        "base64": b64,
    }