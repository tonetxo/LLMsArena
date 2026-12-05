package gal.tonetxo.llmsarena.core

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

class DebateTest {

    @Test
    fun `o primeiro turno e do lado A`() {
        assertEquals(Lado.A, Debate.proximoLado(listOf(Debate.mensaxeInicial("tema"))))
        assertEquals(Lado.A, Debate.proximoLado(emptyList()))
    }

    @Test
    fun `os lados alternan ainda que o modelo sexa o mesmo e intervida o usuario`() {
        val msx = mutableListOf(
            Debate.mensaxeInicial("tema"),
            MensaxeDebate("gemma3", "Ola.", Lado.A),
        )
        assertEquals(Lado.B, Debate.proximoLado(msx))
        msx += MensaxeDebate("gemma3", "Adeus.", Lado.B)
        msx += Debate.mensaxeUsuario("Centrádevos!")
        assertEquals(Lado.A, Debate.proximoLado(msx))
    }

    @Test
    fun `o prompt inclue documento, historial e palabras obxectivo`() {
        val prompt = Debate.construirPrompt(
            modelo = "qwen3",
            mensaxes = listOf(Debate.mensaxeInicial("Linux")),
            tokens = 100,
            template = Personalidades.INTEGRADAS.getValue(Personalidades.POR_DEFECTO),
            documento = "Datos importantes",
        )
        assertTrue(prompt.startsWith("Eres qwen3 en un debate."))
        assertTrue(prompt.contains("[DOCUMENTO DE REFERENCIA]\nDatos importantes\n[FIN DO DOCUMENTO]"))
        assertTrue(prompt.contains("Usuario: Inicia un debate breve sobre: Linux"))
        assertTrue(prompt.contains("máx 60 palabras"))
        assertFalse(prompt.contains("__"))
    }

    @Test
    fun `o texto final usa o razoamento se non hai contido e marca os cortes`() {
        assertEquals("Ben.", Debate.textoFinal(ChatResult(" Ben. ", "")))
        assertEquals("Cortado...", Debate.textoFinal(ChatResult("Cortado", "")))
        assertEquals("", Debate.textoFinal(ChatResult("", "")))
    }

    @Test
    fun `o texto final nunca usa o razoamento`() {
        assertEquals("", Debate.textoFinal(ChatResult("", "Penso isto.")))
        assertEquals("", Debate.textoFinal(ChatResult("  ", "Penso isto.")))
    }

    @Test
    fun `quita os bloques think do contido`() {
        assertEquals("Resposta.", Debate.quitarRazoamento("<think>\nhmm\n</think>\n\nResposta."))
        assertEquals("Antes", Debate.quitarRazoamento("Antes <think>a medias"))
        assertEquals("", Debate.quitarRazoamento("<think>só penso"))
        assertEquals("Ben.", Debate.textoFinal(ChatResult("<think>x</think>Ben.", "")))
    }

    @Test
    fun `desactiva o razoamento por defecto`() {
        assertEquals(false, Debate.construirPeticion("m", "p", 0.7, 400, 4096).think)
        assertNull(Debate.construirPeticion("m", "p", 0.7, 400, 4096, razoamento = true).think)
        assertEquals(false, Rps.construirPeticion("m", Lado.A, emptyList()).think)
    }

    @Test
    fun `a peticion leva opcions e imaxes so se as hai`() {
        val sen = Debate.construirPeticion("m", "p", 0.7, 400, 4096)
        assertNull(sen.messages.single().images)
        assertEquals(400, sen.options?.numPredict)
        val con = Debate.construirPeticion("m", "p", 0.7, 400, 4096, listOf("b64"))
        assertEquals(listOf("b64"), con.messages.single().images)
    }
}

class PersonalidadesTest {

    @Test
    fun `formatar e render substituen todos os marcadores`() {
        val t = Personalidades.formatar("un pirata con {chaves}")
        val r = Personalidades.render(t, "llama3", "H", 30)
        assertTrue(r.startsWith("Eres llama3, un pirata con {chaves}."))
        assertTrue(r.contains("máx 30 palabras"))
        assertFalse(r.contains("__"))
    }

    @Test
    fun `valida os nomes`() {
        assertEquals("Hacker ético", Personalidades.validarNome("  Hacker ético "))
        assertThrows(IllegalArgumentException::class.java) { Personalidades.validarNome(" ") }
        assertThrows(IllegalArgumentException::class.java) { Personalidades.validarNome("../x") }
    }

    @Test
    fun `template volve a personalidade por defecto se non existe`() {
        val custom = mapOf("Pirata" to "T")
        assertEquals("T", Personalidades.template("Pirata", custom))
        assertEquals(
            Personalidades.INTEGRADAS[Personalidades.POR_DEFECTO],
            Personalidades.template("Non existe", custom),
        )
    }
}

class RpsTest {

    @Test
    fun `regras do xogo`() {
        assertEquals(Resultado.A, Rps.determinarGanador(Xogada.PIEDRA, Xogada.TIJERA))
        assertEquals(Resultado.A, Rps.determinarGanador(Xogada.TIJERA, Xogada.PAPEL))
        assertEquals(Resultado.A, Rps.determinarGanador(Xogada.PAPEL, Xogada.PIEDRA))
        assertEquals(Resultado.B, Rps.determinarGanador(Xogada.PIEDRA, Xogada.PAPEL))
        assertEquals(Resultado.EMPATE, Rps.determinarGanador(Xogada.PAPEL, Xogada.PAPEL))
    }

    @Test
    fun `parsea a xogada do contido ou do razoamento`() {
        assertEquals(Xogada.PAPEL, Rps.parsearXogada(ChatResult("papel.", "")))
        assertEquals(Xogada.TIJERA, Rps.parsearXogada(ChatResult("TIJERA, non PIEDRA", "")))
        assertEquals(
            Xogada.PIEDRA,
            Rps.parsearXogada(ChatResult("", "Saca PAPEL moito, así que TIJERA... mellor PIEDRA")),
        )
        assertNull(Rps.parsearXogada(ChatResult("Non sei", "")))
        assertEquals(Xogada.PAPEL, Rps.parsearXogada(ChatResult("<think>PIEDRA?</think>PAPEL", "")))
    }

    @Test
    fun `historial desde o punto de vista de cada lado`() {
        val h = listOf(
            RoldaRps(1, "m", Xogada.PIEDRA, "m", Xogada.PAPEL, Resultado.B),
        )
        assertEquals(
            "- Ronda 1: Tú sacaste PIEDRA, el oponente sacó PAPEL\n",
            Rps.construirHistorial(Lado.A, h),
        )
        assertEquals(
            "- Ronda 1: Tú sacaste PAPEL, el oponente sacó PIEDRA\n",
            Rps.construirHistorial(Lado.B, h),
        )
        assertTrue(Rps.construirPrompt(Lado.A, emptyList()).contains("(sin partidas previas)"))
    }

    @Test
    fun `marcador e csv`() {
        val h = listOf(
            RoldaRps(1, "a", Xogada.PIEDRA, "b", Xogada.TIJERA, Resultado.A),
            RoldaRps(2, "a", Xogada.PIEDRA, "b", Xogada.PIEDRA, Resultado.EMPATE),
        )
        assertEquals(Marcador(a = 1, b = 0, empates = 1), Marcador.de(h))
        assertEquals(
            "Ronda,Modelo_A,Xogada_A,Modelo_B,Xogada_B,Gañador\n" +
                "1,a,PIEDRA,b,TIJERA,a\n2,a,PIEDRA,b,PIEDRA,Empate",
            Rps.xerarCsv(h),
        )
    }
}

class DocumentosTest {

    @Test
    fun `limpa e trunca`() {
        assertEquals("a b\n\nc", Documentos.limpar("  a   b\n\n\n\nc  "))
        val (curto, t1) = Documentos.truncar("un dous tres", 100)
        assertEquals("un dous tres", curto)
        assertFalse(t1)
        val longo = (1..100).joinToString(" ") { "p$it" }
        val (truncado, t2) = Documentos.truncar(longo, 13)
        assertTrue(t2)
        assertTrue(truncado.startsWith("p1 p2 p3 p4 p5 p6 p7 p8 p9 p10\n\n[..."))
    }
}

class GardadosTest {

    @get:Rule
    val tmp = TemporaryFolder()

    @Test
    fun `garda, lista, carga e borra`() {
        val g = Gardados(tmp.newFolder("saves"))
        val estado = EstadoArena(
            tema = "IA",
            mensaxes = listOf(Debate.mensaxeInicial("IA"), MensaxeDebate("m", "Si.", Lado.A, "Científico")),
            rpsHistorial = listOf(RoldaRps(1, "a", Xogada.PAPEL, "b", Xogada.PIEDRA, Resultado.A)),
        )
        g.gardar("debate 1", estado)
        assertEquals(listOf("debate 1"), g.listar())
        assertEquals(estado, g.cargar("debate 1"))
        assertTrue(g.borrar("debate 1"))
        assertTrue(g.listar().isEmpty())
    }

    @Test
    fun `rexeita nomes con rutas`() {
        val g = Gardados(tmp.newFolder("saves"))
        assertThrows(IllegalArgumentException::class.java) { g.gardar("../fora", EstadoArena()) }
        assertThrows(IllegalArgumentException::class.java) { g.gardar("", EstadoArena()) }
    }

    @Test
    fun `personalidades gardadas`() {
        val p = PersonalidadesGardadas(tmp.root.resolve("p/custom.json"))
        assertTrue(p.cargar().isEmpty())
        p.gardar(mapOf("Pirata" to "T"))
        assertEquals(mapOf("Pirata" to "T"), p.cargar())
    }
}
