package gal.tonetxo.llmsarena.core

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.coroutines.withContext
import kotlinx.serialization.SerializationException
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import okhttp3.Response
import java.io.IOException
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.TimeUnit

/** Cliente da API HTTP de Ollama, válido tanto para Ollama Cloud como para un servidor local. */
class OllamaClient(
    private val http: OkHttpClient = clienteHttpPorDefecto(),
) {

    /** Modelos que rexeitaron o parámetro "think". */
    private val modelosSenThink: MutableSet<String> = ConcurrentHashMap.newKeySet()

    /** Devolve os nomes dos modelos dispoñibles no servidor (/api/tags). */
    suspend fun listarModelos(config: ServerConfig): List<String> = withContext(Dispatchers.IO) {
        val request = construirPeticion(config, "/api/tags").get().build()
        executar(request).use { resp ->
            val corpo = resp.body?.string().orEmpty()
            val tags = try {
                ollamaJson.decodeFromString<TagsResponse>(corpo)
            } catch (e: SerializationException) {
                throw OllamaException("Resposta inesperada do servidor: ${e.message}")
            }
            tags.models.map { it.model.ifBlank { it.name } }.filter { it.isNotBlank() }.sorted()
        }
    }

    /**
     * Chat en streaming (/api/chat). Emite cada fragmento NDJSON segundo chega.
     * Ao cancelar a corrutina que recolle o fluxo, cancélase tamén a petición HTTP.
     */
    fun chatStream(config: ServerConfig, peticion: ChatRequest): Flow<ChatChunk> = flow {
        val corpo = ollamaJson.encodeToString(ChatRequest.serializer(), peticion.copy(stream = true))
        val request = construirPeticion(config, "/api/chat")
            .post(corpo.toRequestBody(JSON_MEDIA_TYPE))
            .build()
        val call = http.newCall(request)
        val handle = currentCoroutineContext()[Job]?.invokeOnCompletion { call.cancel() }
        try {
            val resp = try {
                call.execute()
            } catch (e: IOException) {
                throw OllamaException("Non se puido conectar con ${config.urlNormalizada}: ${e.message}")
            }
            resp.use {
                comprobarResposta(it)
                val source = it.body?.source() ?: throw OllamaException("Resposta baleira do servidor")
                while (true) {
                    val linha = source.readUtf8Line() ?: break
                    if (linha.isBlank()) continue
                    val chunk = decodificarChunk(linha)
                    if (chunk.error != null) throw OllamaException(chunk.error)
                    emit(chunk)
                    if (chunk.done) break
                }
            }
        } finally {
            handle?.dispose()
        }
    }.flowOn(Dispatchers.IO)

    /**
     * Chat completo: recolle todo o streaming e chama a [onParcial] co texto acumulado.
     * Se o modelo rexeita o parámetro "think", repite a petición sen el e lémbrao
     * para as seguintes peticións a ese modelo.
     */
    suspend fun chat(
        config: ServerConfig,
        peticion: ChatRequest,
        onParcial: (ChatResult) -> Unit = {},
    ): ChatResult {
        val efectiva = if (peticion.model in modelosSenThink) peticion.copy(think = null) else peticion
        return try {
            recoller(config, efectiva, onParcial)
        } catch (e: OllamaException) {
            if (efectiva.think == null || !rexeitaThink(e)) throw e
            modelosSenThink += peticion.model
            recoller(config, efectiva.copy(think = null), onParcial)
        }
    }

    private suspend fun recoller(
        config: ServerConfig,
        peticion: ChatRequest,
        onParcial: (ChatResult) -> Unit,
    ): ChatResult {
        val contido = StringBuilder()
        val razoamento = StringBuilder()
        chatStream(config, peticion).collect { chunk ->
            val msx = chunk.message ?: return@collect
            contido.append(msx.content)
            razoamento.append(msx.thinking)
            onParcial(ChatResult(contido.toString(), razoamento.toString()))
        }
        return ChatResult(contido.toString(), razoamento.toString())
    }

    private fun construirPeticion(config: ServerConfig, ruta: String): Request.Builder {
        val builder = Request.Builder().url(config.urlNormalizada + ruta)
        config.apiKey?.takeIf { it.isNotBlank() }?.let {
            builder.header("Authorization", "Bearer ${it.trim()}")
        }
        return builder
    }

    private fun executar(request: Request): Response {
        val resp = try {
            http.newCall(request).execute()
        } catch (e: IOException) {
            throw OllamaException("Non se puido conectar con ${request.url.host}: ${e.message}")
        } catch (e: IllegalArgumentException) {
            throw OllamaException("URL do servidor non válida: ${e.message}")
        }
        comprobarResposta(resp)
        return resp
    }

    private fun comprobarResposta(resp: Response) {
        if (resp.isSuccessful) return
        val detalle = extraerErro(resp.body?.string().orEmpty())
        resp.close()
        val mensaxe = when (resp.code) {
            401, 403 -> "Acceso denegado (${resp.code}): revisa a API key de Ollama Cloud."
            404 -> "Non atopado (404): $detalle"
            429 -> "Límite de uso superado (429): agarda un pouco ou revisa o teu plan."
            else -> "Erro do servidor (${resp.code}): $detalle"
        }
        throw OllamaException(mensaxe, resp.code)
    }

    private fun decodificarChunk(linha: String): ChatChunk = try {
        ollamaJson.decodeFromString(ChatChunk.serializer(), linha)
    } catch (e: SerializationException) {
        throw OllamaException("Fragmento de resposta non válido: ${e.message}")
    }

    companion object {
        private val JSON_MEDIA_TYPE = "application/json; charset=utf-8".toMediaType()

        fun clienteHttpPorDefecto(): OkHttpClient = OkHttpClient.Builder()
            .connectTimeout(15, TimeUnit.SECONDS)
            .readTimeout(5, TimeUnit.MINUTES)
            .writeTimeout(60, TimeUnit.SECONDS)
            .build()

        /** Indica se o erro do servidor se debe a que o modelo non admite o parámetro "think". */
        internal fun rexeitaThink(e: OllamaException): Boolean =
            e.code == 400 && e.message.orEmpty().contains("think", ignoreCase = true)

        /** Extrae o campo "error" dun corpo JSON de erro de Ollama, se existe. */
        internal fun extraerErro(corpo: String): String {
            if (corpo.isBlank()) return "sen detalles"
            return try {
                ollamaJson.parseToJsonElement(corpo).jsonObject["error"]?.jsonPrimitive?.content
                    ?: corpo.take(200)
            } catch (e: IllegalArgumentException) {
                corpo.take(200)
            }
        }
    }
}
