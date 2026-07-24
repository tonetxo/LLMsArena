"""Lóxica de Pedra, Papel ou Tijera: constantes, regras, iconos e utilidades.

Os tokens PIEDRA/PAPEL/TIJERA e os nomes de columnas do CSV mantéñense como
identificadores do protocolo co LLM. O texto do historial vai en español
para mellor rendemento dos modelos.
"""

from typing import Any

ICONS = {"PIEDRA": "✊", "PAPEL": "✋", "TIJERA": "✌️", "?": "⏳"}
ICONS_ANIM = ["✊", "✋", "✌️"]

RPS_RULES = {"PIEDRA": "TIJERA", "PAPEL": "PIEDRA", "TIJERA": "PAPEL"}

OPCIONES = ["PIEDRA", "PAPEL", "TIJERA"]


def render_icon(icon: str, anim_class: str = "") -> str:
    """Xera HTML para mostrar un icono de RPS con estilo Vintage."""
    emoji = ICONS.get(icon, "❓")
    cls = anim_class.strip()
    cls_attr = f" {cls}" if cls else ""
    return f"<div class='rps-icon{cls_attr}'>{emoji}</div>"


def determinar_ganador(jugada_a: str, jugada_b: str) -> str:
    """Determina o gañador dunha rolda de Pedra, Papel ou Tijera."""
    if jugada_a == jugada_b:
        return "Empate"
    if RPS_RULES.get(jugada_a) == jugada_b:
        return "A"
    return "B"


def generar_csv_rps(historial: list[dict[str, Any]]) -> str:
    """Xera un CSV co historial de partidas RPS."""
    csv_lines = ["Ronda,Modelo_A,Xogada_A,Modelo_B,Xogada_B,Gañador"]
    for row in historial:
        csv_lines.append(
            f"{row['Ronda']},{row['Model_A']},{row['Move_A']},{row['Model_B']},{row['Move_B']},{row['Ganador']}"
        )
    return "\n".join(csv_lines)


def construir_historial_rps(
    modelo: str, rol_oponente: str, historial: list[dict[str, Any]]
) -> str:
    """Constrúe o historial de partidas para o prompt do modelo.

    O texto vai en español para manter a coherencia co prompt RPS do LLM.
    """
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