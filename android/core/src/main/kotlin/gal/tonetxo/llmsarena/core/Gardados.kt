package gal.tonetxo.llmsarena.core

import kotlinx.serialization.Serializable
import kotlinx.serialization.SerializationException
import kotlinx.serialization.encodeToString
import java.io.File
import java.io.IOException

/** Estado persistible dunha sesión da arena (debate + partidas). */
@Serializable
data class EstadoArena(
    val tema: String = "",
    val mensaxes: List<MensaxeDebate> = emptyList(),
    val rpsHistorial: List<RoldaRps> = emptyList(),
    val documento: String = "",
    val modeloA: String = "",
    val modeloB: String = "",
    val personalidadeA: String = Personalidades.POR_DEFECTO,
    val personalidadeB: String = Personalidades.POR_DEFECTO,
)

/** Gardados nomeados en ficheiros JSON dentro dun directorio. */
class Gardados(private val directorio: File) {

    fun listar(): List<String> =
        directorio.listFiles { f -> f.isFile && f.extension == "json" }
            ?.map { it.nameWithoutExtension }
            ?.sorted()
            .orEmpty()

    fun gardar(nome: String, estado: EstadoArena) {
        val ficheiro = ficheiro(nome)
        directorio.mkdirs()
        ficheiro.writeText(ollamaJson.encodeToString(EstadoArena.serializer(), estado))
    }

    fun cargar(nome: String): EstadoArena {
        val ficheiro = ficheiro(nome)
        if (!ficheiro.exists()) throw IOException("Non existe o gardado '$nome'.")
        return try {
            ollamaJson.decodeFromString(EstadoArena.serializer(), ficheiro.readText())
        } catch (e: SerializationException) {
            throw IOException("O gardado '$nome' está danado: ${e.message}")
        }
    }

    fun borrar(nome: String): Boolean = ficheiro(nome).delete()

    /** Valida o nome e devolve o ficheiro, asegurando que queda dentro do directorio. */
    private fun ficheiro(nome: String): File {
        val limpo = nome.trim()
        require(limpo.isNotEmpty()) { "O nome de gardado non pode estar baleiro." }
        require(NOME_VALIDO.matches(limpo)) {
            "O nome de gardado só pode conter letras, números, espazos, guións e guións baixos."
        }
        val f = File(directorio, "$limpo.json")
        require(f.canonicalFile.parentFile == directorio.canonicalFile) {
            "Ruta de gardado fóra do directorio permitido."
        }
        return f
    }

    companion object {
        private val NOME_VALIDO = Regex("^[\\p{L}\\p{N}_\\- ]+$")
    }
}

/** Personalidades personalizadas persistidas nun ficheiro JSON (nome → template). */
class PersonalidadesGardadas(private val ficheiro: File) {

    fun cargar(): Map<String, String> {
        if (!ficheiro.exists()) return emptyMap()
        return try {
            ollamaJson.decodeFromString<Map<String, String>>(ficheiro.readText())
        } catch (e: SerializationException) {
            emptyMap()
        } catch (e: IOException) {
            emptyMap()
        }
    }

    fun gardar(personalidades: Map<String, String>) {
        ficheiro.parentFile?.mkdirs()
        ficheiro.writeText(ollamaJson.encodeToString(personalidades))
    }
}
