"""Cliente para llama-server (llama.cpp) mediante a súa API compatible con OpenAI.

Os modelos de llama.cpp móstranse na UI co prefixo PREFIXO para distinguilos
dos de Ollama. Funciona tanto cun servidor dun só modelo como en modo router
(--models-dir / --models-preset), onde se poden descargar con /models/unload.
"""

import logging
import os
import time
from typing import Any

import httpx

logger = logging.getLogger(__name__)

LLAMACPP_URL = os.environ.get("LLAMACPP_URL", "http://127.0.0.1:8080").rstrip("/")
PREFIXO = "llama.cpp/"

_TIMEOUT_LISTADO = httpx.Timeout(3.0)
# Cargar un modelo grande desde disco pode levar minutos
_TIMEOUT_CHAT = httpx.Timeout(600.0, connect=5.0)
# Tempo máximo esperando a que o router remate de descargar un modelo
_ESPERA_DESCARGA_MAX = 20.0


def es_modelo_llamacpp(modelo: str) -> bool:
    """Indica se o nome de modelo da UI corresponde a llama.cpp."""
    return modelo.startswith(PREFIXO)


def nome_real(modelo: str) -> str:
    """Quita o prefixo da UI e devolve o id que espera llama-server."""
    return modelo.removeprefix(PREFIXO)


def listar_modelos() -> list[str]:
    """Devolve os modelos de llama-server co prefixo da UI, ou [] se non responde."""
    try:
        resposta = httpx.get(f"{LLAMACPP_URL}/v1/models", timeout=_TIMEOUT_LISTADO)
        resposta.raise_for_status()
        datos = resposta.json().get("data", [])
        return [f"{PREFIXO}{m['id']}" for m in datos if m.get("id")]
    except (httpx.HTTPError, ValueError) as e:
        logger.info("llama.cpp non dispoñible en %s: %s", LLAMACPP_URL, e)
        return []


def _construir_contido(texto: str, imaxes: list[str] | None) -> str | list[dict[str, Any]]:
    """Constrúe o contido da mensaxe en formato OpenAI (texto ou texto + imaxes)."""
    if not imaxes:
        return texto
    partes: list[dict[str, Any]] = [{"type": "text", "text": texto}]
    for b64 in imaxes:
        # llama.cpp detecta o formato real polos bytes; o MIME é só informativo
        partes.append(
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
        )
    return partes


def _mensaxe_erro(resposta: httpx.Response) -> str:
    """Extrae a mensaxe de erro do corpo JSON de llama-server, se a hai."""
    try:
        return resposta.json()["error"]["message"]
    except (ValueError, KeyError, TypeError):
        return resposta.text[:300]


def chat(
    modelo: str,
    prompt: str,
    temp: float,
    max_tokens: int,
    imaxes: list[str] | None = None,
) -> tuple[str, str]:
    """Envía un prompt a llama-server e devolve (content, reasoning).

    Lanza RuntimeError coa mensaxe do servidor se responde cun erro (p. ex.
    "failed to load" por falta de VRAM), ou httpx.HTTPError se non responde.
    """
    payload = {
        "model": nome_real(modelo),
        "messages": [{"role": "user", "content": _construir_contido(prompt, imaxes)}],
        "temperature": temp,
        "max_tokens": max_tokens,
        "stream": False,
    }
    resposta = httpx.post(
        f"{LLAMACPP_URL}/v1/chat/completions", json=payload, timeout=_TIMEOUT_CHAT
    )
    if resposta.is_error:
        raise RuntimeError(f"llama-server ({resposta.status_code}): {_mensaxe_erro(resposta)}")
    mensaxe = resposta.json()["choices"][0]["message"]
    return mensaxe.get("content") or "", mensaxe.get("reasoning_content") or ""


def _estado_modelo(id_modelo: str) -> str | None:
    """Devolve o estado do modelo no router (loaded, unloaded, sleeping...) ou None."""
    resposta = httpx.get(f"{LLAMACPP_URL}/v1/models", timeout=_TIMEOUT_LISTADO)
    for m in resposta.json().get("data", []):
        if m.get("id") == id_modelo:
            return (m.get("status") or {}).get("value")
    return None


def liberar_modelo(modelo: str) -> None:
    """Descarga o modelo de llama-server e espera a que remate, para liberar VRAM.

    É síncrono a propósito: se a seguinte petición chega mentres a instancia
    se está pechando, o router devolve 503/500. En servidores sen modo router
    /models/unload non existe e simplemente non se fai nada.
    """
    id_modelo = nome_real(modelo)
    try:
        resposta = httpx.post(
            f"{LLAMACPP_URL}/models/unload", json={"model": id_modelo}, timeout=_TIMEOUT_LISTADO
        )
        if resposta.is_error:
            return
        limite = time.monotonic() + _ESPERA_DESCARGA_MAX
        while time.monotonic() < limite:
            if _estado_modelo(id_modelo) in ("unloaded", None):
                return
            time.sleep(0.25)
        logger.warning("llama.cpp tardou demasiado en descargar %s", id_modelo)
    except (httpx.HTTPError, ValueError) as e:
        logger.debug("Non se puido descargar %s de llama.cpp: %s", id_modelo, e)


def liberar_cargados() -> list[str]:
    """Descarga todos os modelos que o router teña en memoria. Devolve os descargados."""
    try:
        resposta = httpx.get(f"{LLAMACPP_URL}/v1/models", timeout=_TIMEOUT_LISTADO)
        datos = resposta.json().get("data", [])
    except (httpx.HTTPError, ValueError) as e:
        logger.info("llama.cpp non dispoñible: %s", e)
        return []
    # "sleeping" xa liberou a VRAM; "loading" descárgase igual para cortar a carga
    cargados = [
        f"{PREFIXO}{m['id']}" for m in datos
        if (m.get("status") or {}).get("value") in ("loaded", "loading")
    ]
    for modelo in cargados:
        liberar_modelo(modelo)
    return cargados
