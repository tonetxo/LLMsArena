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


def construir_historial_rps(lado: str, historial: list[dict[str, Any]]) -> str:
    """Constrúe o historial de partidas para o prompt do xogador do lado indicado.

    Vai por lado (A/B) e non por nome de modelo, para que funcione cando os
    dous xogadores usan o mesmo modelo. O texto vai en español para o LLM.
    """
    propia, rival = ("Move_A", "Move_B") if lado == "A" else ("Move_B", "Move_A")
    lineas = [
        f"- Ronda: Tú sacaste {h.get(propia, '?')}, Oponente sacó {h.get(rival, '?')}"
        for h in historial[-10:]
    ]
    return "\n".join(lineas) + "\n" if lineas else ""
