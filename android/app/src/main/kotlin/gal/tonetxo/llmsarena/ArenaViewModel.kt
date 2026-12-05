package gal.tonetxo.llmsarena

import android.app.Application
import android.net.Uri
import android.util.Log
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import gal.tonetxo.llmsarena.core.Debate
import gal.tonetxo.llmsarena.core.Documentos
import gal.tonetxo.llmsarena.core.EstadoArena
import gal.tonetxo.llmsarena.core.Lado
import gal.tonetxo.llmsarena.core.Marcador
import gal.tonetxo.llmsarena.core.MensaxeDebate
import gal.tonetxo.llmsarena.core.OllamaException
import gal.tonetxo.llmsarena.core.Personalidades
import gal.tonetxo.llmsarena.core.RoldaRps
import gal.tonetxo.llmsarena.core.Rps
import gal.tonetxo.llmsarena.core.ServerConfig
import gal.tonetxo.llmsarena.core.Xogada
import gal.tonetxo.llmsarena.data.Axustes
import gal.tonetxo.llmsarena.data.Medios
import gal.tonetxo.llmsarena.data.TipoServidor
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.receiveAsFlow
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.IOException

data class EstadoModelos(
    val lista: List<String> = emptyList(),
    val cargando: Boolean = false,
    val erro: String? = null,
)

data class EstadoDebate(
    val tema: String = "",
    val mensaxes: List<MensaxeDebate> = emptyList(),
    val enCurso: Boolean = false,
    val ladoActual: Lado? = null,
    val modeloActual: String = "",
    val textoParcial: String = "",
    val pensando: Boolean = false,
    val documento: Documentos.Documento? = null,
    val imaxes: List<String> = emptyList(),
)

data class EstadoRps(
    val historial: List<RoldaRps> = emptyList(),
    val xogando: Boolean = false,
    val animando: Boolean = false,
    val xogadaA: Xogada? = null,
    val xogadaB: Xogada? = null,
) {
    val marcador: Marcador
        get() = Marcador.de(historial)
}

/** ViewModel principal: estado do debate, das partidas, dos modelos e das personalidades. */
class ArenaViewModel(application: Application) : AndroidViewModel(application) {

    private val app = application as ArenaApp
    private val repo = app.axustes
    private val ollama = app.ollama

    val axustes: StateFlow<Axustes> =
        repo.axustes.stateIn(viewModelScope, SharingStarted.Eagerly, Axustes())

    private val _modelos = MutableStateFlow(EstadoModelos())
    val modelos: StateFlow<EstadoModelos> = _modelos.asStateFlow()

    private val _personalizadas = MutableStateFlow<Map<String, String>>(emptyMap())
    val personalizadas: StateFlow<Map<String, String>> = _personalizadas.asStateFlow()

    private val _debate = MutableStateFlow(EstadoDebate())
    val debate: StateFlow<EstadoDebate> = _debate.asStateFlow()

    private val _rps = MutableStateFlow(EstadoRps())
    val rps: StateFlow<EstadoRps> = _rps.asStateFlow()

    private val _gardados = MutableStateFlow<List<String>>(emptyList())
    val gardados: StateFlow<List<String>> = _gardados.asStateFlow()

    private val _avisos = Channel<String>(Channel.BUFFERED)
    /** Mensaxes curtas para mostrar nun Snackbar. */
    val avisos = _avisos.receiveAsFlow()

    private var traballoDebate: Job? = null
    private var traballoRps: Job? = null

    init {
        viewModelScope.launch {
            _personalizadas.value = withContext(Dispatchers.IO) { app.personalidades.cargar() }
            restaurarSesion()
            refrescarGardados()
            cargarModelos()
        }
    }

    // ---------- Modelos e servidor ----------

    fun cargarModelos() {
        viewModelScope.launch {
            _modelos.update { it.copy(cargando = true, erro = null) }
            try {
                val lista = ollama.listarModelos(repo.serverConfig())
                _modelos.value = EstadoModelos(lista = lista)
                autoescollerModelos(lista)
            } catch (e: OllamaException) {
                _modelos.update { it.copy(cargando = false, erro = e.message) }
            }
        }
    }

    /** Se non hai modelos escollidos, escolle os primeiros da lista. */
    private suspend fun autoescollerModelos(lista: List<String>) {
        if (lista.isEmpty()) return
        val ax = repo.axustes.first()
        if (ax.modeloA.isBlank()) repo.setModelo(Lado.A, lista[0])
        if (ax.modeloB.isBlank()) repo.setModelo(Lado.B, lista.getOrElse(1) { lista[0] })
    }

    fun setTipoServidor(tipo: TipoServidor) = gardarAxuste {
        repo.setTipoServidor(tipo)
        cargarModelos()
    }

    fun setUrlLocal(url: String) = gardarAxuste {
        repo.setUrlLocal(url)
        cargarModelos()
    }

    fun setApiKey(key: String) = gardarAxuste {
        repo.setApiKey(key)
        avisar(if (key.isBlank()) "API key borrada" else "API key gardada")
        cargarModelos()
    }

    fun setModelo(lado: Lado, modelo: String) = gardarAxuste { repo.setModelo(lado, modelo) }
    fun setPersonalidade(lado: Lado, nome: String) = gardarAxuste { repo.setPersonalidade(lado, nome) }
    fun setTemperatura(v: Float) = gardarAxuste { repo.setTemperatura(v) }
    fun setTokens(v: Int) = gardarAxuste { repo.setTokens(v) }
    fun setNumCtx(v: Int) = gardarAxuste { repo.setNumCtx(v) }
    fun setMaxTokensDocumento(v: Int) = gardarAxuste { repo.setMaxTokensDocumento(v) }
    fun setAtrasoRps(v: Float) = gardarAxuste { repo.setAtrasoRps(v) }
    fun setRazoamento(v: Boolean) = gardarAxuste { repo.setRazoamento(v) }

    private fun gardarAxuste(accion: suspend () -> Unit) {
        viewModelScope.launch { accion() }
    }

    // ---------- Debate ----------

    fun setTema(tema: String) = _debate.update { it.copy(tema = tema) }

    fun comezarDebate() {
        val tema = _debate.value.tema
        if (tema.isBlank()) {
            avisar("Introduce un tema antes de comezar.")
            return
        }
        _debate.update { it.copy(mensaxes = listOf(Debate.mensaxeInicial(tema))) }
        autorreproducir(1)
    }

    fun seguinteTurno() = autorreproducir(1)

    fun autorreproducir(turnos: Int) {
        if (traballoDebate?.isActive == true) return
        traballoDebate = viewModelScope.launch {
            _debate.update { it.copy(enCurso = true) }
            try {
                val config = obterConfig() ?: return@launch
                repeat(turnos) {
                    if (!executarTurno(config)) return@launch
                }
            } finally {
                _debate.update {
                    it.copy(enCurso = false, ladoActual = null, textoParcial = "", pensando = false)
                }
            }
        }
    }

    fun deterDebate() {
        traballoDebate?.cancel()
    }

    /** Executa unha quenda do debate. Devolve false se houbo un erro. */
    private suspend fun executarTurno(config: ServerConfig): Boolean {
        val ax = axustes.value
        val estado = _debate.value
        val lado = Debate.proximoLado(estado.mensaxes)
        val modelo = ax.modelo(lado)
        if (modelo.isBlank()) {
            avisar("Escolle o modelo ${lado.name} antes de debater.")
            return false
        }
        val pers = ax.personalidade(lado)
        val prompt = Debate.construirPrompt(
            modelo = modelo,
            mensaxes = estado.mensaxes,
            tokens = ax.tokens,
            template = Personalidades.template(pers, _personalizadas.value),
            documento = estado.documento?.texto.orEmpty(),
        )
        val peticion = Debate.construirPeticion(
            modelo, prompt, ax.temperatura.toDouble(), ax.tokens, ax.numCtx, estado.imaxes,
            razoamento = ax.razoamento,
        )
        _debate.update { it.copy(ladoActual = lado, modeloActual = modelo, textoParcial = "") }
        val resultado = try {
            ollama.chat(config, peticion) { parcial ->
                val contido = Debate.quitarRazoamento(parcial.content)
                val pensando = contido.isBlank() && parcial.thinking.isNotBlank()
                val visible = if (pensando) parcial.thinking.takeLast(MAX_PENSAMENTO) else contido
                _debate.update {
                    it.copy(
                        textoParcial = visible,
                        pensando = pensando,
                    )
                }
            }
        } catch (e: OllamaException) {
            avisar("Erro con $modelo: ${e.message}")
            return false
        }
        val texto = Debate.textoFinal(resultado)
        if (texto.isBlank()) {
            val razoou = resultado.thinking.isNotBlank() || resultado.content.contains("<think>")
            avisar(
                if (razoou) {
                    "$modelo gastou os tokens razoando sen responder. " +
                        "Sube o límite de tokens ou desactiva o razoamento en Axustes."
                } else {
                    "O modelo $modelo devolveu unha resposta baleira."
                },
            )
            return false
        }
        _debate.update {
            it.copy(
                mensaxes = it.mensaxes + MensaxeDebate(modelo, texto, lado, pers),
                textoParcial = "",
                pensando = false,
            )
        }
        gardarSesion()
        return true
    }

    fun engadirIntervencion(texto: String) {
        if (texto.isBlank()) return
        _debate.update { it.copy(mensaxes = it.mensaxes + Debate.mensaxeUsuario(texto)) }
        gardarSesion()
    }

    fun reiniciarDebate() {
        deterDebate()
        _debate.update { EstadoDebate(documento = it.documento, imaxes = it.imaxes) }
        gardarSesion()
    }

    fun textoDebate(): String = Debate.exportarTexto(_debate.value.mensaxes)

    fun cargarDocumento(uri: Uri) {
        viewModelScope.launch {
            try {
                val resolver = app.contentResolver
                val doc = withContext(Dispatchers.IO) {
                    val nome = Medios.nomeFicheiro(resolver, uri)
                    val ext = nome.substringAfterLast('.', "").lowercase()
                    if (ext !in Documentos.EXTENSIONS_ACEPTADAS) {
                        throw IOException("Formato non soportado (.$ext). Usa .txt ou .md.")
                    }
                    Documentos.procesar(nome, Medios.lerTexto(resolver, uri), axustes.value.maxTokensDocumento)
                }
                _debate.update { it.copy(documento = doc) }
                val truncado = if (doc.foiTruncado) " (truncado)" else ""
                avisar("'${doc.nome}' cargado: ${doc.tokensEstimados} tokens$truncado")
            } catch (e: IOException) {
                avisar("Erro ao ler o documento: ${e.message}")
            } catch (e: SecurityException) {
                avisar("Sen permiso para ler o documento.")
            }
        }
    }

    fun quitarDocumento() = _debate.update { it.copy(documento = null) }

    fun cargarImaxes(uris: List<Uri>) {
        if (uris.isEmpty()) return
        viewModelScope.launch {
            val resolver = app.contentResolver
            val imaxes = withContext(Dispatchers.IO) {
                uris.mapNotNull { uri ->
                    try {
                        Medios.imaxeBase64(resolver, uri)
                    } catch (e: IOException) {
                        Log.w(TAG, "Imaxe non válida: $uri", e)
                        null
                    }
                }
            }
            _debate.update { it.copy(imaxes = imaxes) }
            avisar("${imaxes.size} imaxe(s) cargada(s). Só os modelos con visión as entenden.")
        }
    }

    fun quitarImaxes() = _debate.update { it.copy(imaxes = emptyList()) }

    // ---------- Pedra, Papel ou Tijera ----------

    fun xogarRps(roldas: Int) {
        if (traballoRps?.isActive == true) return
        traballoRps = viewModelScope.launch {
            _rps.update { it.copy(xogando = true) }
            try {
                val config = obterConfig() ?: return@launch
                repeat(roldas) {
                    if (!xogarRolda(config)) return@launch
                    delay((axustes.value.atrasoRps * 1000).toLong())
                }
            } finally {
                _rps.update { it.copy(xogando = false, animando = false) }
            }
        }
    }

    fun deterRps() {
        traballoRps?.cancel()
    }

    private suspend fun xogarRolda(config: ServerConfig): Boolean {
        val ax = axustes.value
        if (ax.modeloA.isBlank() || ax.modeloB.isBlank()) {
            avisar("Escolle os dous modelos antes de xogar.")
            return false
        }
        _rps.update { it.copy(animando = true, xogadaA = null, xogadaB = null) }
        val historial = _rps.value.historial
        val (xa, aleatoriaA) = pedirXogada(config, ax.modeloA, Lado.A, historial) ?: return false
        val (xb, aleatoriaB) = pedirXogada(config, ax.modeloB, Lado.B, historial) ?: return false
        val rolda = RoldaRps(
            ronda = historial.size + 1,
            modeloA = ax.modeloA,
            xogadaA = xa,
            modeloB = ax.modeloB,
            xogadaB = xb,
            resultado = Rps.determinarGanador(xa, xb),
            aleatoriaA = aleatoriaA,
            aleatoriaB = aleatoriaB,
        )
        _rps.update {
            it.copy(historial = it.historial + rolda, animando = false, xogadaA = xa, xogadaB = xb)
        }
        gardarSesion()
        return true
    }

    /** Pide unha xogada ao modelo. Se non dá unha válida, xógase ao chou (marcado como aleatoria). */
    private suspend fun pedirXogada(
        config: ServerConfig,
        modelo: String,
        lado: Lado,
        historial: List<RoldaRps>,
    ): Pair<Xogada, Boolean>? = try {
        val razoamento = axustes.value.razoamento
        val res = ollama.chat(config, Rps.construirPeticion(modelo, lado, historial, razoamento))
        Rps.parsearXogada(res)?.let { it to false } ?: (Xogada.entries.random() to true)
    } catch (e: OllamaException) {
        avisar("Erro con $modelo: ${e.message}")
        null
    }

    fun reiniciarRps() {
        deterRps()
        _rps.value = EstadoRps()
        gardarSesion()
    }

    fun csvRps(): String = Rps.xerarCsv(_rps.value.historial)

    // ---------- Personalidades ----------

    fun crearPersonalidade(nome: String, descricion: String): Boolean =
        gardarPersonalidade(nomeVello = null, nome = nome, template = Personalidades.formatar(descricion))

    /** Crea ou edita unha personalidade personalizada. Devolve false se o nome non é válido. */
    fun gardarPersonalidade(nomeVello: String?, nome: String, template: String): Boolean {
        val limpo = try {
            Personalidades.validarNome(nome)
        } catch (e: IllegalArgumentException) {
            avisar(e.message ?: "Nome non válido.")
            return false
        }
        if (template.isBlank()) {
            avisar("A descrición non pode estar baleira.")
            return false
        }
        val actuais = _personalizadas.value
        val existe = limpo in Personalidades.INTEGRADAS || (limpo in actuais && limpo != nomeVello)
        if (existe) {
            avisar("Xa existe unha personalidade con ese nome.")
            return false
        }
        val novas = LinkedHashMap(actuais)
        if (nomeVello != null) novas.remove(nomeVello)
        novas[limpo] = template
        persistirPersonalidades(novas)
        if (nomeVello != null && nomeVello != limpo) renomearEnAxustes(nomeVello, limpo)
        avisar("Personalidade '$limpo' gardada")
        return true
    }

    fun borrarPersonalidade(nome: String) {
        persistirPersonalidades(_personalizadas.value - nome)
        renomearEnAxustes(nome, Personalidades.POR_DEFECTO)
    }

    private fun renomearEnAxustes(vello: String, novo: String) = gardarAxuste {
        val ax = repo.axustes.first()
        if (ax.personalidadeA == vello) repo.setPersonalidade(Lado.A, novo)
        if (ax.personalidadeB == vello) repo.setPersonalidade(Lado.B, novo)
    }

    private fun persistirPersonalidades(mapa: Map<String, String>) {
        _personalizadas.value = mapa
        viewModelScope.launch(Dispatchers.IO) {
            try {
                app.personalidades.gardar(mapa)
            } catch (e: IOException) {
                avisar("Erro ao gardar as personalidades: ${e.message}")
            }
        }
    }

    // ---------- Gardados ----------

    fun gardar(nome: String) {
        viewModelScope.launch {
            try {
                withContext(Dispatchers.IO) { app.gardados.gardar(nome, estadoActual()) }
                avisar("'${nome.trim()}' gardado")
                refrescarGardados()
            } catch (e: IllegalArgumentException) {
                avisar(e.message ?: "Nome non válido.")
            } catch (e: IOException) {
                avisar("Erro ao gardar: ${e.message}")
            }
        }
    }

    fun cargar(nome: String) {
        viewModelScope.launch {
            try {
                val estado = withContext(Dispatchers.IO) { app.gardados.cargar(nome) }
                aplicarEstado(estado)
                gardarSesion()
                avisar("'$nome' cargado")
            } catch (e: IOException) {
                avisar(e.message ?: "Erro ao cargar.")
            }
        }
    }

    fun borrarGardado(nome: String) {
        viewModelScope.launch {
            withContext(Dispatchers.IO) { app.gardados.borrar(nome) }
            refrescarGardados()
        }
    }

    private suspend fun refrescarGardados() {
        _gardados.value = withContext(Dispatchers.IO) { app.gardados.listar() }
    }

    private fun estadoActual(): EstadoArena {
        val d = _debate.value
        val ax = axustes.value
        return EstadoArena(
            tema = d.tema,
            mensaxes = d.mensaxes,
            rpsHistorial = _rps.value.historial,
            documento = d.documento?.texto.orEmpty(),
            modeloA = ax.modeloA,
            modeloB = ax.modeloB,
            personalidadeA = ax.personalidadeA,
            personalidadeB = ax.personalidadeB,
        )
    }

    private suspend fun aplicarEstado(estado: EstadoArena) {
        deterDebate()
        deterRps()
        _debate.value = EstadoDebate(
            tema = estado.tema,
            mensaxes = estado.mensaxes,
            documento = documentoGardado(estado.documento),
        )
        _rps.value = EstadoRps(historial = estado.rpsHistorial)
        if (estado.modeloA.isNotBlank()) repo.setModelo(Lado.A, estado.modeloA)
        if (estado.modeloB.isNotBlank()) repo.setModelo(Lado.B, estado.modeloB)
        repo.setPersonalidade(Lado.A, estado.personalidadeA)
        repo.setPersonalidade(Lado.B, estado.personalidadeB)
    }

    /** Garda a sesión actual para restaurala se o sistema pecha a app. */
    private fun gardarSesion() {
        val estado = estadoActual()
        viewModelScope.launch(Dispatchers.IO) {
            try {
                app.sesion.gardar(SESION, estado)
            } catch (e: IOException) {
                Log.w(TAG, "Non se puido gardar a sesión", e)
            }
        }
    }

    private suspend fun restaurarSesion() {
        val estado = withContext(Dispatchers.IO) {
            try {
                if (SESION in app.sesion.listar()) app.sesion.cargar(SESION) else null
            } catch (e: IOException) {
                Log.w(TAG, "Sesión gardada non válida", e)
                null
            }
        } ?: return
        _debate.value = EstadoDebate(
            tema = estado.tema,
            mensaxes = estado.mensaxes,
            documento = documentoGardado(estado.documento),
        )
        _rps.value = EstadoRps(historial = estado.rpsHistorial)
    }

    // ---------- Utilidades ----------

    private fun documentoGardado(texto: String): Documentos.Documento? =
        texto.takeIf { it.isNotBlank() }?.let {
            Documentos.Documento("documento gardado", it, Documentos.estimarTokens(it), false)
        }

    private suspend fun obterConfig(): ServerConfig? = try {
        repo.serverConfig()
    } catch (e: OllamaException) {
        avisar(e.message ?: "Servidor non configurado.")
        null
    }

    private fun avisar(mensaxe: String) {
        _avisos.trySend(mensaxe)
    }

    private companion object {
        const val TAG = "ArenaViewModel"
        const val SESION = "actual"
        /** Caracteres do razoamento que se mostran mentres o modelo pensa. */
        const val MAX_PENSAMENTO = 600
    }
}
