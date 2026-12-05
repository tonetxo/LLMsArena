package gal.tonetxo.llmsarena.core

import kotlinx.serialization.SerialName
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** URL base da API de Ollama Cloud. */
const val OLLAMA_CLOUD_URL = "https://ollama.com"

/** Servidor Ollama ao que se conecta a app: Ollama Cloud ou un Ollama local na rede. */
data class ServerConfig(
    val baseUrl: String,
    val apiKey: String? = null,
) {
    /** URL base normalizada, sen barra final. */
    val urlNormalizada: String
        get() = baseUrl.trim().trimEnd('/')

    companion object {
        fun cloud(apiKey: String): ServerConfig = ServerConfig(OLLAMA_CLOUD_URL, apiKey)
        fun local(url: String): ServerConfig = ServerConfig(url, null)
    }
}

@Serializable
data class ChatMessage(
    val role: String,
    val content: String,
    val images: List<String>? = null,
)

@Serializable
data class ChatOptions(
    val temperature: Double? = null,
    @SerialName("num_predict") val numPredict: Int? = null,
    @SerialName("num_ctx") val numCtx: Int? = null,
)

@Serializable
data class ChatRequest(
    val model: String,
    val messages: List<ChatMessage>,
    val stream: Boolean = true,
    val options: ChatOptions? = null,
    /** false desactiva o razoamento nos modelos que o permiten; null usa o do modelo. */
    val think: Boolean? = null,
)

@Serializable
data class ChunkMessage(
    val role: String? = null,
    val content: String = "",
    val thinking: String = "",
)

/** Un fragmento da resposta en streaming de /api/chat (unha liña NDJSON). */
@Serializable
data class ChatChunk(
    val model: String? = null,
    val message: ChunkMessage? = null,
    val done: Boolean = false,
    val error: String? = null,
)

@Serializable
data class ModelInfo(
    val name: String = "",
    val model: String = "",
)

@Serializable
data class TagsResponse(
    val models: List<ModelInfo> = emptyList(),
)

/** Resposta completa dun chat: contido e razoamento (modelos con "thinking"). */
data class ChatResult(
    val content: String,
    val thinking: String,
)

/** Erro da API de Ollama cunha mensaxe lexible para a persoa usuaria. */
class OllamaException(message: String, val code: Int? = null) : Exception(message)

internal val ollamaJson = Json {
    ignoreUnknownKeys = true
    explicitNulls = false
    encodeDefaults = true
}
