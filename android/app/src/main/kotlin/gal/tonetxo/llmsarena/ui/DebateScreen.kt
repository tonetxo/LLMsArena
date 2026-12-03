package gal.tonetxo.llmsarena.ui

import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.PickVisualMediaRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.selection.SelectionContainer
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Send
import androidx.compose.material.icons.filled.AttachFile
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.DeleteSweep
import androidx.compose.material.icons.filled.ExpandLess
import androidx.compose.material.icons.filled.ExpandMore
import androidx.compose.material.icons.filled.FolderOpen
import androidx.compose.material.icons.filled.Image
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Repeat
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.Stop
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.FilledTonalButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.InputChip
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import gal.tonetxo.llmsarena.ArenaViewModel
import gal.tonetxo.llmsarena.EstadoDebate
import gal.tonetxo.llmsarena.core.Lado
import gal.tonetxo.llmsarena.core.MensaxeDebate
import gal.tonetxo.llmsarena.core.Personalidades

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun DebateScreen(vm: ArenaViewModel, modifier: Modifier = Modifier) {
    val estado by vm.debate.collectAsStateWithLifecycle()
    val context = LocalContext.current
    var mostrarGardados by rememberSaveable { mutableStateOf(false) }

    Column(modifier) {
        TopAppBar(
            title = { Text("Debate") },
            actions = {
                IconButton(onClick = { mostrarGardados = true }) {
                    Icon(Icons.Default.FolderOpen, contentDescription = "Gardados")
                }
                IconButton(
                    onClick = { compartirTexto(context, "Debate LLMs Arena", vm.textoDebate()) },
                    enabled = estado.mensaxes.isNotEmpty(),
                ) {
                    Icon(Icons.Default.Share, contentDescription = "Compartir debate")
                }
                IconButton(onClick = vm::reiniciarDebate, enabled = estado.mensaxes.isNotEmpty()) {
                    Icon(Icons.Default.DeleteSweep, contentDescription = "Reiniciar debate")
                }
            },
        )
        ConfiguracionContendentes(vm, enabled = !estado.enCurso)
        Adxuntos(vm, estado)
        if (estado.mensaxes.isEmpty()) {
            InicioDebate(vm, estado, Modifier.weight(1f))
        } else {
            ListaMensaxes(estado, Modifier.weight(1f))
            ControisDebate(vm, estado)
        }
    }

    if (mostrarGardados) {
        GardadosDialog(vm, onPechar = { mostrarGardados = false })
    }
}

/** Selección de modelos e personalidades dos dous lados, pregable. */
@Composable
private fun ConfiguracionContendentes(vm: ArenaViewModel, enabled: Boolean) {
    val ax by vm.axustes.collectAsStateWithLifecycle()
    val modelos by vm.modelos.collectAsStateWithLifecycle()
    val personalizadas by vm.personalizadas.collectAsStateWithLifecycle()
    val personalidades = Personalidades.INTEGRADAS.keys.toList() + personalizadas.keys
    var aberto by rememberSaveable { mutableStateOf(ax.modeloA.isBlank()) }

    Card(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)) {
        Row(
            Modifier.fillMaxWidth().clickable { aberto = !aberto }.padding(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                "${ax.modeloA.ifBlank { "?" }}  vs  ${ax.modeloB.ifBlank { "?" }}",
                style = MaterialTheme.typography.titleSmall,
                modifier = Modifier.weight(1f),
            )
            if (modelos.cargando) CircularProgressIndicator(Modifier.size(16.dp), strokeWidth = 2.dp)
            Icon(if (aberto) Icons.Default.ExpandLess else Icons.Default.ExpandMore, null)
        }
        AnimatedVisibility(aberto) {
            Column(Modifier.padding(horizontal = 12.dp).padding(bottom = 12.dp)) {
                modelos.erro?.let {
                    Text(it, color = MaterialTheme.colorScheme.error, style = MaterialTheme.typography.bodySmall)
                }
                for (lado in Lado.entries) {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                        SelectorModelo(
                            etiqueta = "Modelo ${lado.name}",
                            valor = ax.modelo(lado),
                            opcions = modelos.lista,
                            onCambio = { vm.setModelo(lado, it) },
                            enabled = enabled,
                            modifier = Modifier.weight(1f),
                        )
                        SelectorLista(
                            etiqueta = "Personalidade ${lado.name}",
                            valor = ax.personalidade(lado),
                            opcions = personalidades,
                            onCambio = { vm.setPersonalidade(lado, it) },
                            enabled = enabled,
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }
        }
    }
}

/** Documento e imaxes de referencia opcionais. */
@Composable
private fun Adxuntos(vm: ArenaViewModel, estado: EstadoDebate) {
    val escollerDocumento = rememberLauncherForActivityResult(
        ActivityResultContracts.OpenDocument(),
    ) { uri -> uri?.let(vm::cargarDocumento) }
    val escollerImaxes = rememberLauncherForActivityResult(
        ActivityResultContracts.PickMultipleVisualMedia(MAX_IMAXES),
    ) { uris -> vm.cargarImaxes(uris) }

    Row(
        Modifier.fillMaxWidth().padding(horizontal = 12.dp),
        horizontalArrangement = Arrangement.spacedBy(8.dp),
    ) {
        val doc = estado.documento
        InputChip(
            selected = doc != null,
            onClick = {
                if (doc == null) escollerDocumento.launch(arrayOf("text/plain", "text/markdown", "text/*"))
            },
            label = { Text(doc?.let { "${it.nome} (${it.tokensEstimados} t)" } ?: "Documento") },
            leadingIcon = { Icon(Icons.Default.AttachFile, null, Modifier.size(18.dp)) },
            trailingIcon = if (doc != null) {
                { Icon(Icons.Default.Close, "Quitar documento", Modifier.size(18.dp).clickable { vm.quitarDocumento() }) }
            } else {
                null
            },
            enabled = !estado.enCurso,
            modifier = Modifier.weight(1f, fill = false),
        )
        val numImaxes = estado.imaxes.size
        InputChip(
            selected = numImaxes > 0,
            onClick = {
                if (numImaxes == 0) {
                    escollerImaxes.launch(
                        PickVisualMediaRequest(ActivityResultContracts.PickVisualMedia.ImageOnly),
                    )
                }
            },
            label = { Text(if (numImaxes > 0) "$numImaxes imaxe(s)" else "Imaxes") },
            leadingIcon = { Icon(Icons.Default.Image, null, Modifier.size(18.dp)) },
            trailingIcon = if (numImaxes > 0) {
                { Icon(Icons.Default.Close, "Quitar imaxes", Modifier.size(18.dp).clickable { vm.quitarImaxes() }) }
            } else {
                null
            },
            enabled = !estado.enCurso,
        )
    }
}

@Composable
private fun InicioDebate(vm: ArenaViewModel, estado: EstadoDebate, modifier: Modifier) {
    Column(
        modifier.fillMaxWidth().verticalScroll(rememberScrollState()).padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Sobre que queres que debatan?", style = MaterialTheme.typography.titleMedium)
        OutlinedTextField(
            value = estado.tema,
            onValueChange = vm::setTema,
            placeholder = { Text("Ex: As vantaxes de Linux sobre Windows") },
            modifier = Modifier.fillMaxWidth(),
            minLines = 2,
        )
        Button(
            onClick = vm::comezarDebate,
            enabled = estado.tema.isNotBlank() && !estado.enCurso,
            modifier = Modifier.fillMaxWidth(),
        ) {
            Icon(Icons.Default.PlayArrow, null)
            Spacer(Modifier.width(8.dp))
            Text("Comezar debate")
        }
    }
}

@Composable
private fun ListaMensaxes(estado: EstadoDebate, modifier: Modifier) {
    val lista = rememberLazyListState()
    val total = estado.mensaxes.size + if (estado.ladoActual != null) 1 else 0
    LaunchedEffect(total, estado.textoParcial.length / 200) {
        if (total > 0) lista.animateScrollToItem(total - 1)
    }
    LazyColumn(
        modifier.fillMaxWidth(),
        state = lista,
        verticalArrangement = Arrangement.spacedBy(8.dp),
        contentPadding = PaddingValues(12.dp),
    ) {
        items(estado.mensaxes) { BurbullaMensaxe(it) }
        estado.ladoActual?.let { lado ->
            item {
                val texto = estado.textoParcial.ifBlank { "está escribindo..." }
                BurbullaMensaxe(
                    MensaxeDebate(estado.modeloActual, texto, lado),
                    enCurso = true,
                    pensando = estado.pensando,
                )
            }
        }
    }
}

@Composable
private fun BurbullaMensaxe(m: MensaxeDebate, enCurso: Boolean = false, pensando: Boolean = false) {
    val cores = MaterialTheme.colorScheme
    val (fondo, alineacion) = when (m.lado) {
        Lado.A -> cores.primaryContainer to Alignment.Start
        Lado.B -> cores.tertiaryContainer to Alignment.End
        null -> cores.surfaceVariant to Alignment.CenterHorizontally
    }
    Column(Modifier.fillMaxWidth(), horizontalAlignment = alineacion) {
        Card(
            colors = CardDefaults.cardColors(containerColor = fondo),
            modifier = Modifier.fillMaxWidth(if (m.eUsuario) 0.9f else 0.88f),
        ) {
            Column(Modifier.padding(12.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    val cabeceira = if (m.eUsuario) m.role else "${m.lado?.name} · ${m.role}"
                    Text(cabeceira, style = MaterialTheme.typography.labelLarge, modifier = Modifier.weight(1f, false))
                    m.personalidad?.let {
                        Text(" ($it)", style = MaterialTheme.typography.labelSmall, color = Color.Gray)
                    }
                    if (enCurso) {
                        Spacer(Modifier.width(8.dp))
                        CircularProgressIndicator(Modifier.size(14.dp), strokeWidth = 2.dp)
                    }
                }
                Spacer(Modifier.size(4.dp))
                SelectionContainer {
                    Text(
                        if (pensando) "💭 ${m.content}" else m.content,
                        style = MaterialTheme.typography.bodyMedium,
                        fontStyle = if (pensando) FontStyle.Italic else FontStyle.Normal,
                    )
                }
            }
        }
    }
}

@Composable
private fun ControisDebate(vm: ArenaViewModel, estado: EstadoDebate) {
    var turnos by rememberSaveable { mutableIntStateOf(3) }
    var intervencion by rememberSaveable { mutableStateOf("") }
    Column(Modifier.fillMaxWidth().padding(horizontal = 12.dp, vertical = 4.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            if (estado.enCurso) {
                OutlinedButton(onClick = vm::deterDebate, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Default.Stop, null)
                    Spacer(Modifier.width(4.dp))
                    Text("Deter")
                }
            } else {
                FilledTonalButton(onClick = vm::seguinteTurno, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Default.PlayArrow, null)
                    Spacer(Modifier.width(4.dp))
                    Text("Seguinte")
                }
                Button(onClick = { vm.autorreproducir(turnos) }, modifier = Modifier.weight(1f)) {
                    Icon(Icons.Default.Repeat, null)
                    Spacer(Modifier.width(4.dp))
                    Text("Auto ×$turnos")
                }
            }
            Contador(turnos, 1..10, { turnos = it }, enabled = !estado.enCurso)
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            OutlinedTextField(
                value = intervencion,
                onValueChange = { intervencion = it },
                placeholder = { Text("Intervén para reconducir o debate...") },
                modifier = Modifier.weight(1f),
                maxLines = 3,
                enabled = !estado.enCurso,
            )
            IconButton(
                onClick = {
                    vm.engadirIntervencion(intervencion)
                    intervencion = ""
                },
                enabled = intervencion.isNotBlank() && !estado.enCurso,
            ) {
                Icon(Icons.AutoMirrored.Filled.Send, contentDescription = "Enviar")
            }
        }
    }
}

private const val MAX_IMAXES = 4
