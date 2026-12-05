package gal.tonetxo.llmsarena.core

import kotlinx.serialization.Serializable

/** Lado do debate ou da partida: modelo A ou modelo B. */
enum class Lado {
    A, B;

    val oposto: Lado
        get() = if (this == A) B else A
}

/** Unha mensaxe do debate. [lado] é null para as intervencións do usuario. */
@Serializable
data class MensaxeDebate(
    val role: String,
    val content: String,
    val lado: Lado? = null,
    val personalidad: String? = null,
) {
    val eUsuario: Boolean
        get() = lado == null
}

/** Lóxica do debate independente da UI. */
object Debate {

    const val ROL_USUARIO = "Usuario"

    /** Proporción de palabras obxectivo respecto ao límite de tokens. */
    private const val PALABRAS_POR_TOKEN = 0.6

    fun mensaxeInicial(tema: String): MensaxeDebate =
        MensaxeDebate(ROL_USUARIO, "Inicia un debate breve sobre: ${tema.trim()}")

    fun mensaxeUsuario(texto: String): MensaxeDebate = MensaxeDebate(ROL_USUARIO, texto.trim())

    /**
     * Determina que lado fala a continuación: alterna co último modelo que falou.
     * Tras unha intervención do usuario segue o lado contrario ao último modelo.
     */
    fun proximoLado(mensaxes: List<MensaxeDebate>): Lado {
        val ultimoLado = mensaxes.lastOrNull { it.lado != null }?.lado ?: return Lado.A
        return ultimoLado.oposto
    }

    /** Constrúe o historial en texto, co documento de referencia ao inicio se o hai. */
    fun construirHistorial(mensaxes: List<MensaxeDebate>, documento: String = ""): String {
        val sb = StringBuilder()
        if (documento.isNotBlank()) {
            sb.append("[DOCUMENTO DE REFERENCIA]\n")
                .append(documento.trim())
                .append("\n[FIN DO DOCUMENTO]\n\n")
        }
        for (m in mensaxes) {
            sb.append(m.role).append(": ").append(m.content).append("\n\n")
        }
        return sb.toString()
    }

    /** Constrúe o prompt final para o modelo que ten a quenda. */
    fun construirPrompt(
        modelo: String,
        mensaxes: List<MensaxeDebate>,
        tokens: Int,
        template: String,
        documento: String = "",
    ): String = Personalidades.render(
        template = template,
        modelo = modelo,
        historial = construirHistorial(mensaxes, documento),
        targetWords = (tokens * PALABRAS_POR_TOKEN).toInt(),
    )

    /** Constrúe a petición de chat para unha quenda do debate. */
    fun construirPeticion(
        modelo: String,
        prompt: String,
        temperatura: Double,
        tokens: Int,
        numCtx: Int,
        imaxes: List<String> = emptyList(),
        razoamento: Boolean = false,
    ): ChatRequest = ChatRequest(
        model = modelo,
        messages = listOf(ChatMessage("user", prompt, imaxes.ifEmpty { null })),
        options = ChatOptions(temperature = temperatura, numPredict = tokens, numCtx = numCtx),
        think = if (razoamento) null else false,
    )

    /**
     * Texto final da resposta: só o contido, nunca o razoamento. Se o contido
     * queda baleiro (o modelo gastou os tokens razoando) devolve "". Engade
     * puntos suspensivos se a resposta quedou cortada.
     */
    fun textoFinal(resultado: ChatResult): String {
        var texto = quitarRazoamento(resultado.content)
        if (texto.isNotEmpty() && texto.last() !in FINAIS_FRASE) texto += "..."
        return texto
    }

    /**
     * Quita os bloques <think>...</think> que algúns modelos deixan dentro do
     * contido. Un bloque aberto sen pechar (streaming en curso) quítase ata o final.
     */
    fun quitarRazoamento(contido: String): String =
        contido.replace(BLOQUE_THINK, "")
            .substringBefore("<think>")
            .trim()

    private val BLOQUE_THINK = Regex("<think>.*?</think>", RegexOption.DOT_MATCHES_ALL)

    /** Exporta o debate a texto plano. */
    fun exportarTexto(mensaxes: List<MensaxeDebate>): String =
        mensaxes.joinToString("\n\n") { m ->
            val cabeceira = if (m.personalidad != null && !m.eUsuario) {
                "${m.role} (${m.personalidad})"
            } else {
                m.role
            }
            "$cabeceira: ${m.content}"
        }

    private val FINAIS_FRASE = setOf('.', '!', '?', '"', '\'', '»', ')')
}
