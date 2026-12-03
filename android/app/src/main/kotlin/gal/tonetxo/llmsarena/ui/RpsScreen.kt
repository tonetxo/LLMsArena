package gal.tonetxo.llmsarena.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.DeleteSweep
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Repeat
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import gal.tonetxo.llmsarena.ArenaViewModel
import gal.tonetxo.llmsarena.EstadoRps
import gal.tonetxo.llmsarena.core.Resultado
import gal.tonetxo.llmsarena.core.RoldaRps
import gal.tonetxo.llmsarena.core.Xogada
import kotlinx.coroutines.delay

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun RpsScreen(vm: ArenaViewModel, modifier: Modifier = Modifier) {
    val estado by vm.rps.collectAsStateWithLifecycle()
    val ax by vm.axustes.collectAsStateWithLifecycle()
    val context = LocalContext.current

    Column(modifier) {
        TopAppBar(
            title = { Text("Pedra, Papel ou Tijera") },
            actions = {
                IconButton(
                    onClick = { compartirTexto(context, "Resultados PPT", vm.csvRps()) },
                    enabled = estado.historial.isNotEmpty(),
                ) {
                    Icon(Icons.Default.Share, contentDescription = "Compartir CSV")
                }
                IconButton(onClick = vm::reiniciarRps, enabled = estado.historial.isNotEmpty()) {
                    Icon(Icons.Default.DeleteSweep, contentDescription = "Reiniciar partidas")
                }
            },
        )
        Marcador(estado, ax.modeloA, ax.modeloB)
        Mesa(estado, ax.modeloA, ax.modeloB)
        ControisRps(vm, estado)
        HorizontalDivider(Modifier.padding(top = 8.dp))
        Historial(estado.historial, Modifier.weight(1f))
    }
}

@Composable
private fun Marcador(estado: EstadoRps, modeloA: String, modeloB: String) {
    val m = estado.marcador
    Row(Modifier.fillMaxWidth().padding(horizontal = 12.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Puntuacion("A: ${modeloA.ifBlank { "?" }}", m.a, Modifier.weight(1f))
        Puntuacion("Empates", m.empates, Modifier.weight(1f))
        Puntuacion("B: ${modeloB.ifBlank { "?" }}", m.b, Modifier.weight(1f))
    }
}

@Composable
private fun Puntuacion(etiqueta: String, valor: Int, modifier: Modifier) {
    Card(modifier) {
        Column(Modifier.fillMaxWidth().padding(8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            Text(
                etiqueta,
                style = MaterialTheme.typography.labelMedium,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text("$valor", style = MaterialTheme.typography.headlineMedium, fontWeight = FontWeight.Bold)
        }
    }
}

/** As dúas mans: animadas mentres os modelos pensan, fixas ao revelar a xogada. */
@Composable
private fun Mesa(estado: EstadoRps, modeloA: String, modeloB: String) {
    var fotograma by remember { mutableIntStateOf(0) }
    LaunchedEffect(estado.animando) {
        while (estado.animando) {
            delay(120)
            fotograma++
        }
    }
    val emojis = Xogada.entries.map { it.emoji }
    fun mostrar(xogada: Xogada?, desfase: Int): String = when {
        estado.animando -> emojis[(fotograma + desfase) % emojis.size]
        xogada != null -> xogada.emoji
        else -> Xogada.PIEDRA.emoji
    }
    val ultima = estado.historial.lastOrNull()
    Row(Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
        Man(modeloA, mostrar(estado.xogadaA, 0), Modifier.weight(1f))
        Text(
            when {
                estado.animando -> "..."
                ultima == null -> "VS"
                ultima.resultado == Resultado.EMPATE -> "Empate"
                else -> "🏆 ${ultima.nomeGanador}"
            },
            style = MaterialTheme.typography.titleMedium,
            textAlign = TextAlign.Center,
            modifier = Modifier.weight(1f),
        )
        Man(modeloB, mostrar(estado.xogadaB, 1), Modifier.weight(1f))
    }
}

@Composable
private fun Man(modelo: String, emoji: String, modifier: Modifier) {
    Column(modifier, horizontalAlignment = Alignment.CenterHorizontally) {
        Text(emoji, fontSize = 64.sp)
        Text(
            modelo.ifBlank { "?" },
            style = MaterialTheme.typography.labelLarge,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
private fun ControisRps(vm: ArenaViewModel, estado: EstadoRps) {
    var roldas by rememberSaveable { mutableIntStateOf(5) }
    Row(
        Modifier.fillMaxWidth().padding(horizontal = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        if (estado.xogando) {
            OutlinedButton(onClick = vm::deterRps, modifier = Modifier.weight(1f)) {
                Icon(Icons.Default.Stop, null)
                Spacer(Modifier.width(4.dp))
                Text("Deter")
            }
        } else {
            FilledTonalButton(onClick = { vm.xogarRps(1) }, modifier = Modifier.weight(1f)) {
                Icon(Icons.Default.PlayArrow, null)
                Spacer(Modifier.width(4.dp))
                Text("1 rolda")
            }
            Button(onClick = { vm.xogarRps(roldas) }, modifier = Modifier.weight(1f)) {
                Icon(Icons.Default.Repeat, null)
                Spacer(Modifier.width(4.dp))
                Text("$roldas roldas")
            }
        }
        Contador(roldas, 1..50, { roldas = it }, enabled = !estado.xogando)
    }
}

@Composable
private fun Historial(historial: List<RoldaRps>, modifier: Modifier) {
    if (historial.isEmpty()) {
        Text(
            "Aínda non hai partidas. Os modelos analizan o historial para tentar gañar.",
            style = MaterialTheme.typography.bodyMedium,
            modifier = modifier.padding(16.dp),
        )
        return
    }
    LazyColumn(modifier.fillMaxWidth(), contentPadding = PaddingValues(12.dp)) {
        items(historial.reversed(), key = { it.ronda }) { r ->
            val aleA = if (r.aleatoriaA) "🎲" else ""
            val aleB = if (r.aleatoriaB) "🎲" else ""
            Row(Modifier.fillMaxWidth().padding(vertical = 4.dp)) {
                Text("#${r.ronda}", Modifier.width(40.dp), style = MaterialTheme.typography.labelMedium)
                Text(
                    "${r.xogadaA.emoji}$aleA vs ${r.xogadaB.emoji}$aleB",
                    Modifier.width(110.dp),
                )
                Text(
                    r.nomeGanador,
                    style = MaterialTheme.typography.bodyMedium,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f),
                )
            }
        }
        item {
            Text(
                "🎲 = o modelo non deu unha xogada válida e xogouse ao chou.",
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.padding(top = 8.dp),
            )
        }
    }
}
