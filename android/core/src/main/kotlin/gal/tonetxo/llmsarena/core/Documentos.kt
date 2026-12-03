package gal.tonetxo.llmsarena.core

/** Procesamento de documentos de referencia de texto para o debate. */
object Documentos {

    /** Estimación conservadora para español/galego. */
    private const val TOKENS_POR_PALABRA = 1.3

    val EXTENSIONS_ACEPTADAS = setOf("txt", "md")

    data class Documento(
        val nome: String,
        val texto: String,
        val tokensEstimados: Int,
        val foiTruncado: Boolean,
    )

    fun estimarTokens(texto: String): Int {
        val palabras = texto.split(Regex("\\s+")).count { it.isNotEmpty() }
        return (palabras * TOKENS_POR_PALABRA).toInt()
    }

    /** Colapsa espazos e saltos de liña excesivos. */
    fun limpar(texto: String): String =
        texto.replace(Regex("[ \\t]+"), " ")
            .replace(Regex("\\n{3,}"), "\n\n")
            .trim()

    /** Trunca o texto a un máximo aproximado de tokens. Devolve (texto, foiTruncado). */
    fun truncar(texto: String, maxTokens: Int): Pair<String, Boolean> {
        if (estimarTokens(texto) <= maxTokens) return texto to false
        val maxPalabras = (maxTokens / TOKENS_POR_PALABRA).toInt()
        val truncado = texto.split(Regex("\\s+")).filter { it.isNotEmpty() }
            .take(maxPalabras)
            .joinToString(" ")
        return "$truncado\n\n[... documento truncado ...]" to true
    }

    fun procesar(nome: String, contido: String, maxTokens: Int): Documento {
        val (texto, truncado) = truncar(limpar(contido), maxTokens)
        return Documento(nome, texto, estimarTokens(texto), truncado)
    }
}
