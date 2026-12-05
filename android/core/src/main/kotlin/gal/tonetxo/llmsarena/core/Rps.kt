package gal.tonetxo.llmsarena.core

import kotlinx.serialization.Serializable

/**
 * Xogadas de Pedra, Papel ou Tijera. Os tokens PIEDRA/PAPEL/TIJERA mantéñense
 * como identificadores do protocolo co LLM.
 */
enum class Xogada(val emoji: String) {
    PIEDRA("✊"),
    PAPEL("✋"),
    TIJERA("✌️");

    /** A xogada á que lle gana esta. */
    val ganaA: Xogada
        get() = when (this) {
            PIEDRA -> TIJERA
            PAPEL -> PIEDRA
            TIJERA -> PAPEL
        }
}

enum class Resultado { A, B, EMPATE }

/** Unha rolda xogada. [aleatoriaA]/[aleatoriaB] indican se o modelo non deu unha xogada válida. */
@Serializable
data class RoldaRps(
    val ronda: Int,
    val modeloA: String,
    val xogadaA: Xogada,
    val modeloB: String,
    val xogadaB: Xogada,
    val resultado: Resultado,
    val aleatoriaA: Boolean = false,
    val aleatoriaB: Boolean = false,
) {
    val nomeGanador: String
        get() = when (resultado) {
            Resultado.A -> modeloA
            Resultado.B -> modeloB
            Resultado.EMPATE -> "Empate"
        }
}

@Serializable
data class Marcador(val a: Int = 0, val b: Int = 0, val empates: Int = 0) {
    fun con(resultado: Resultado): Marcador = when (resultado) {
        Resultado.A -> copy(a = a + 1)
        Resultado.B -> copy(b = b + 1)
        Resultado.EMPATE -> copy(empates = empates + 1)
    }

    companion object {
        fun de(historial: List<RoldaRps>): Marcador =
            historial.fold(Marcador()) { acc, r -> acc.con(r.resultado) }
    }
}

/** Lóxica de Pedra, Papel ou Tijera independente da UI. */
object Rps {

    /** Roldas do historial que se lle mostran ao modelo. */
    private const val ROLDAS_HISTORIAL = 10

    /** Tokens máximos: folgados para que os modelos con razoamento poidan responder. */
    private const val TOKENS_XOGADA = 512

    fun determinarGanador(a: Xogada, b: Xogada): Resultado = when {
        a == b -> Resultado.EMPATE
        a.ganaA == b -> Resultado.A
        else -> Resultado.B
    }

    /** Historial desde o punto de vista do [lado]. O texto vai en español para o LLM. */
    fun construirHistorial(lado: Lado, historial: List<RoldaRps>): String {
        if (historial.isEmpty()) return ""
        return historial.takeLast(ROLDAS_HISTORIAL).joinToString("\n", postfix = "\n") { r ->
            val propia = if (lado == Lado.A) r.xogadaA else r.xogadaB
            val oponente = if (lado == Lado.A) r.xogadaB else r.xogadaA
            "- Ronda ${r.ronda}: Tú sacaste $propia, el oponente sacó $oponente"
        }
    }

    fun construirPrompt(lado: Lado, historial: List<RoldaRps>): String {
        val texto = construirHistorial(lado, historial).ifEmpty { "(sin partidas previas)\n" }
        return "Estás jugando a Piedra, Papel o Tijera. Tu objetivo es GANAR. " +
            "Analiza los patrones del oponente en este historial:\n$texto" +
            "Reglas: Piedra gana a Tijera, Tijera gana a Papel, Papel gana a Piedra. " +
            "Responde SOLAMENTE con una de estas tres palabras: PIEDRA, PAPEL, TIJERA. " +
            "No des explicaciones."
    }

    fun construirPeticion(
        modelo: String,
        lado: Lado,
        historial: List<RoldaRps>,
        razoamento: Boolean = false,
    ): ChatRequest = ChatRequest(
        model = modelo,
        messages = listOf(ChatMessage("user", construirPrompt(lado, historial))),
        options = ChatOptions(temperature = 0.5, numPredict = TOKENS_XOGADA),
        think = if (razoamento) null else false,
    )

    /**
     * Extrae a xogada do texto do modelo. Busca a primeira aparición no contido;
     * se non hai, a última no razoamento (a conclusión adoita ir ao final).
     */
    fun parsearXogada(resultado: ChatResult): Xogada? =
        primeiraXogada(Debate.quitarRazoamento(resultado.content))
            ?: ultimaXogada(resultado.thinking)

    private fun primeiraXogada(texto: String): Xogada? {
        val maius = texto.uppercase()
        return Xogada.entries
            .map { it to maius.indexOf(it.name) }
            .filter { it.second >= 0 }
            .minByOrNull { it.second }
            ?.first
    }

    private fun ultimaXogada(texto: String): Xogada? {
        val maius = texto.uppercase()
        return Xogada.entries
            .map { it to maius.lastIndexOf(it.name) }
            .filter { it.second >= 0 }
            .maxByOrNull { it.second }
            ?.first
    }

    fun xerarCsv(historial: List<RoldaRps>): String = buildString {
        append("Ronda,Modelo_A,Xogada_A,Modelo_B,Xogada_B,Gañador")
        for (r in historial) {
            append('\n')
            append("${r.ronda},${r.modeloA},${r.xogadaA},${r.modeloB},${r.xogadaB},${r.nomeGanador}")
        }
    }
}
