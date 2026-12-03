package gal.tonetxo.llmsarena

import android.app.Application
import gal.tonetxo.llmsarena.core.Gardados
import gal.tonetxo.llmsarena.core.OllamaClient
import gal.tonetxo.llmsarena.core.PersonalidadesGardadas
import gal.tonetxo.llmsarena.data.AxustesRepository
import gal.tonetxo.llmsarena.data.KeyCipher
import java.io.File

/** Aplicación: contén as dependencias compartidas (contedor manual, sen DI). */
class ArenaApp : Application() {

    val ollama: OllamaClient by lazy { OllamaClient() }
    val axustes: AxustesRepository by lazy { AxustesRepository(this, KeyCipher()) }
    val gardados: Gardados by lazy { Gardados(File(filesDir, "saves")) }
    val sesion: Gardados by lazy { Gardados(File(filesDir, "sesion")) }
    val personalidades: PersonalidadesGardadas by lazy {
        PersonalidadesGardadas(File(filesDir, "personalidades_custom.json"))
    }
}
