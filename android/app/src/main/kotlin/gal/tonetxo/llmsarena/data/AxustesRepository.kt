package gal.tonetxo.llmsarena.data

import android.content.Context
import androidx.datastore.preferences.core.Preferences
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.core.floatPreferencesKey
import androidx.datastore.preferences.core.intPreferencesKey
import androidx.datastore.preferences.core.stringPreferencesKey
import androidx.datastore.preferences.preferencesDataStore
import gal.tonetxo.llmsarena.core.Lado
import gal.tonetxo.llmsarena.core.OllamaException
import gal.tonetxo.llmsarena.core.Personalidades
import gal.tonetxo.llmsarena.core.ServerConfig
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map

private val Context.dataStore by preferencesDataStore(name = "axustes")

enum class TipoServidor { CLOUD, LOCAL }

/** Axustes da app. A API key non se expón: só se indica se hai unha gardada. */
data class Axustes(
    val tipoServidor: TipoServidor = TipoServidor.CLOUD,
    val urlLocal: String = URL_LOCAL_POR_DEFECTO,
    val temApiKey: Boolean = false,
    val modeloA: String = "",
    val modeloB: String = "",
    val personalidadeA: String = Personalidades.POR_DEFECTO,
    val personalidadeB: String = Personalidades.POR_DEFECTO,
    val temperatura: Float = 0.7f,
    val tokens: Int = 400,
    val numCtx: Int = 4096,
    val maxTokensDocumento: Int = 2000,
    val atrasoRps: Float = 0.5f,
    /** Se é false, pídese aos modelos que non razoen ("think": false). */
    val razoamento: Boolean = false,
) {
    fun modelo(lado: Lado): String = if (lado == Lado.A) modeloA else modeloB
    fun personalidade(lado: Lado): String = if (lado == Lado.A) personalidadeA else personalidadeB

    companion object {
        const val URL_LOCAL_POR_DEFECTO = "http://192.168.1.10:11434"
    }
}

/** Persistencia dos axustes en DataStore; a API key gárdase cifrada co Keystore. */
class AxustesRepository(context: Context, private val cipher: KeyCipher) {

    private val store = context.applicationContext.dataStore

    val axustes: Flow<Axustes> = store.data.map { p ->
        Axustes(
            tipoServidor = p[TIPO]?.let { runCatching { TipoServidor.valueOf(it) }.getOrNull() }
                ?: TipoServidor.CLOUD,
            urlLocal = p[URL_LOCAL] ?: Axustes.URL_LOCAL_POR_DEFECTO,
            temApiKey = !p[API_KEY].isNullOrBlank(),
            modeloA = p[MODELO_A].orEmpty(),
            modeloB = p[MODELO_B].orEmpty(),
            personalidadeA = p[PERS_A] ?: Personalidades.POR_DEFECTO,
            personalidadeB = p[PERS_B] ?: Personalidades.POR_DEFECTO,
            temperatura = p[TEMPERATURA] ?: 0.7f,
            tokens = p[TOKENS] ?: 400,
            numCtx = p[NUM_CTX] ?: 4096,
            maxTokensDocumento = p[MAX_TOKENS_DOC] ?: 2000,
            atrasoRps = p[ATRASO_RPS] ?: 0.5f,
            razoamento = p[RAZOAMENTO] ?: false,
        )
    }

    /** Configuración do servidor activo. Lanza [OllamaException] se falta a API key. */
    suspend fun serverConfig(): ServerConfig {
        val p = store.data.first()
        val tipo = p[TIPO]?.let { runCatching { TipoServidor.valueOf(it) }.getOrNull() }
            ?: TipoServidor.CLOUD
        return when (tipo) {
            TipoServidor.LOCAL -> ServerConfig.local(p[URL_LOCAL] ?: Axustes.URL_LOCAL_POR_DEFECTO)
            TipoServidor.CLOUD -> {
                val key = p[API_KEY]?.let { cipher.descifrar(it) }
                if (key.isNullOrBlank()) {
                    throw OllamaException("Falta a API key de Ollama Cloud: engádea en Axustes.")
                }
                ServerConfig.cloud(key)
            }
        }
    }

    suspend fun setTipoServidor(tipo: TipoServidor) = set(TIPO, tipo.name)
    suspend fun setUrlLocal(url: String) = set(URL_LOCAL, url.trim())
    suspend fun setModelo(lado: Lado, modelo: String) =
        set(if (lado == Lado.A) MODELO_A else MODELO_B, modelo.trim())

    suspend fun setPersonalidade(lado: Lado, nome: String) =
        set(if (lado == Lado.A) PERS_A else PERS_B, nome)

    suspend fun setTemperatura(v: Float) = set(TEMPERATURA, v)
    suspend fun setTokens(v: Int) = set(TOKENS, v)
    suspend fun setNumCtx(v: Int) = set(NUM_CTX, v)
    suspend fun setMaxTokensDocumento(v: Int) = set(MAX_TOKENS_DOC, v)
    suspend fun setAtrasoRps(v: Float) = set(ATRASO_RPS, v)
    suspend fun setRazoamento(v: Boolean) = set(RAZOAMENTO, v)

    /** Garda a API key cifrada; unha key baleira bórraa. */
    suspend fun setApiKey(key: String) {
        store.edit { p ->
            if (key.isBlank()) p.remove(API_KEY) else p[API_KEY] = cipher.cifrar(key.trim())
        }
    }

    private suspend fun <T> set(clave: Preferences.Key<T>, valor: T) {
        store.edit { it[clave] = valor }
    }

    private companion object {
        val TIPO = stringPreferencesKey("tipo_servidor")
        val URL_LOCAL = stringPreferencesKey("url_local")
        val API_KEY = stringPreferencesKey("api_key_cifrada")
        val MODELO_A = stringPreferencesKey("modelo_a")
        val MODELO_B = stringPreferencesKey("modelo_b")
        val PERS_A = stringPreferencesKey("personalidade_a")
        val PERS_B = stringPreferencesKey("personalidade_b")
        val TEMPERATURA = floatPreferencesKey("temperatura")
        val TOKENS = intPreferencesKey("tokens")
        val NUM_CTX = intPreferencesKey("num_ctx")
        val MAX_TOKENS_DOC = intPreferencesKey("max_tokens_documento")
        val ATRASO_RPS = floatPreferencesKey("atraso_rps")
        val RAZOAMENTO = booleanPreferencesKey("razoamento")
    }
}
