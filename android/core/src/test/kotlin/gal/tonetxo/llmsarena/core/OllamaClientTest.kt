package gal.tonetxo.llmsarena.core

import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.test.runTest
import okhttp3.mockwebserver.MockResponse
import okhttp3.mockwebserver.MockWebServer
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Assert.fail
import org.junit.Before
import org.junit.Test

class OllamaClientTest {

    private lateinit var server: MockWebServer
    private val client = OllamaClient()

    @Before
    fun setUp() {
        server = MockWebServer()
        server.start()
    }

    @After
    fun tearDown() {
        server.shutdown()
    }

    private fun config(apiKey: String? = null) =
        ServerConfig(server.url("/").toString(), apiKey)

    @Test
    fun `lista modelos e envia a API key`() = runTest {
        server.enqueue(
            MockResponse().setBody(
                """{"models":[{"name":"qwen3:8b","model":"qwen3:8b","size":1},""" +
                    """{"name":"gpt-oss:120b","model":"gpt-oss:120b"}]}""",
            ),
        )
        val modelos = client.listarModelos(config("chave"))
        assertEquals(listOf("gpt-oss:120b", "qwen3:8b"), modelos)
        val req = server.takeRequest()
        assertEquals("/api/tags", req.path)
        assertEquals("Bearer chave", req.getHeader("Authorization"))
    }

    @Test
    fun `sen API key non envia cabeceira Authorization`() = runTest {
        server.enqueue(MockResponse().setBody("""{"models":[]}"""))
        client.listarModelos(config())
        assertNull(server.takeRequest().getHeader("Authorization"))
    }

    @Test
    fun `chat en streaming acumula contido e razoamento`() = runTest {
        val ndjson = listOf(
            """{"model":"m","message":{"role":"assistant","content":"","thinking":"Hmm"},"done":false}""",
            """{"model":"m","message":{"role":"assistant","content":"Ola"},"done":false}""",
            "",
            """{"model":"m","message":{"role":"assistant","content":" mundo."},"done":false}""",
            """{"model":"m","message":{"role":"assistant","content":""},"done":true,"eval_count":3}""",
        ).joinToString("\n")
        server.enqueue(MockResponse().setBody(ndjson))

        val parciais = mutableListOf<String>()
        val peticion = Debate.construirPeticion("m", "prompt", 0.7, 100, 4096)
        val res = client.chat(config(), peticion) { parciais += it.content }

        assertEquals("Ola mundo.", res.content)
        assertEquals("Hmm", res.thinking)
        assertEquals("Ola mundo.", parciais.last())

        val corpo = server.takeRequest().body.readUtf8()
        assertTrue(corpo.contains("\"stream\":true"))
        assertTrue(corpo.contains("\"num_predict\":100"))
        assertTrue(corpo.contains("\"num_ctx\":4096"))
        assertTrue(!corpo.contains("\"images\""))
        assertTrue(corpo.contains("\"think\":false"))
    }

    @Test
    fun `sen razoamento explicito non envia think`() = runTest {
        server.enqueue(MockResponse().setBody("""{"message":{"content":"Ola."},"done":true}"""))
        client.chat(config(), Debate.construirPeticion("m", "p", 0.7, 100, 4096, razoamento = true))
        assertTrue(!server.takeRequest().body.readUtf8().contains("think"))
    }

    @Test
    fun `se o modelo rexeita think repite sen el e lembrao`() = runTest {
        server.enqueue(
            MockResponse().setResponseCode(400)
                .setBody("""{"error":"\"m\" does not support thinking"}"""),
        )
        server.enqueue(MockResponse().setBody("""{"message":{"content":"Ola."},"done":true}"""))
        server.enqueue(MockResponse().setBody("""{"message":{"content":"Outra."},"done":true}"""))
        val peticion = Debate.construirPeticion("m", "p", 0.7, 100, 4096)

        assertEquals("Ola.", client.chat(config(), peticion).content)
        assertTrue(server.takeRequest().body.readUtf8().contains("\"think\":false"))
        assertTrue(!server.takeRequest().body.readUtf8().contains("think"))

        assertEquals("Outra.", client.chat(config(), peticion).content)
        assertTrue(!server.takeRequest().body.readUtf8().contains("think"))
    }

    @Test
    fun `outros erros 400 non se repiten`() = runTest {
        server.enqueue(MockResponse().setResponseCode(400).setBody("""{"error":"bad request"}"""))
        try {
            client.chat(config(), Debate.construirPeticion("m", "p", 0.7, 100, 4096))
            fail("Debería lanzar OllamaException")
        } catch (e: OllamaException) {
            assertEquals(400, e.code)
            assertEquals(1, server.requestCount)
        }
    }

    @Test
    fun `erro 401 da unha mensaxe sobre a API key`() = runTest {
        server.enqueue(MockResponse().setResponseCode(401).setBody("""{"error":"unauthorized"}"""))
        try {
            client.listarModelos(config("mala"))
            fail("Debería lanzar OllamaException")
        } catch (e: OllamaException) {
            assertEquals(401, e.code)
            assertTrue(e.message!!.contains("API key"))
        }
    }

    @Test
    fun `erro 404 inclue o detalle do servidor`() = runTest {
        server.enqueue(
            MockResponse().setResponseCode(404).setBody("""{"error":"model 'x' not found"}"""),
        )
        try {
            client.chatStream(config(), Debate.construirPeticion("x", "p", 0.5, 10, 2048)).toList()
            fail("Debería lanzar OllamaException")
        } catch (e: OllamaException) {
            assertTrue(e.message!!.contains("model 'x' not found"))
        }
    }

    @Test
    fun `erro dentro do streaming`() = runTest {
        server.enqueue(MockResponse().setBody("""{"error":"out of memory"}"""))
        try {
            client.chat(config(), Debate.construirPeticion("m", "p", 0.5, 10, 2048))
            fail("Debería lanzar OllamaException")
        } catch (e: OllamaException) {
            assertEquals("out of memory", e.message)
        }
    }

    @Test
    fun `servidor inaccesible`() = runTest {
        val url = server.url("/").toString()
        server.shutdown()
        try {
            client.listarModelos(ServerConfig(url))
            fail("Debería lanzar OllamaException")
        } catch (e: OllamaException) {
            assertTrue(e.message!!.startsWith("Non se puido conectar"))
        }
    }

    @Test
    fun `normaliza a URL base`() {
        assertEquals("http://10.0.0.2:11434", ServerConfig(" http://10.0.0.2:11434/ ").urlNormalizada)
        assertEquals(OLLAMA_CLOUD_URL, ServerConfig.cloud("k").urlNormalizada)
    }
}
