package gal.tonetxo.llmsarena.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.Edit
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.layout.Box
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import gal.tonetxo.llmsarena.ArenaViewModel
import gal.tonetxo.llmsarena.core.Personalidades

/** Que diálogo está aberto na pantalla de personalidades. */
private sealed interface Dialogo {
    data object Nova : Dialogo
    data class Editar(val nome: String, val template: String) : Dialogo
    data class Ver(val nome: String, val template: String) : Dialogo
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun PersonalidadesScreen(vm: ArenaViewModel, modifier: Modifier = Modifier) {
    val personalizadas by vm.personalizadas.collectAsStateWithLifecycle()
    var dialogo by remember { mutableStateOf<Dialogo?>(null) }

    Box(modifier) {
        Column {
            TopAppBar(title = { Text("Personalidades") })
            LazyColumn(
                contentPadding = PaddingValues(start = 12.dp, end = 12.dp, bottom = 88.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                item { Seccion("Integradas") }
                items(Personalidades.INTEGRADAS.entries.toList(), key = { "i_${it.key}" }) { (nome, t) ->
                    FilaPersonalidade(nome) {
                        IconButton(onClick = { dialogo = Dialogo.Ver(nome, t) }) {
                            Icon(Icons.Default.Visibility, contentDescription = "Ver prompt")
                        }
                    }
                }
                item { Seccion("Personalizadas") }
                if (personalizadas.isEmpty()) {
                    item {
                        Text(
                            "Crea a túa: describe a personaxe en linguaxe natural e a app xera o prompt.",
                            style = MaterialTheme.typography.bodyMedium,
                        )
                    }
                }
                items(personalizadas.entries.toList(), key = { "c_${it.key}" }) { (nome, t) ->
                    FilaPersonalidade(nome) {
                        IconButton(onClick = { dialogo = Dialogo.Editar(nome, t) }) {
                            Icon(Icons.Default.Edit, contentDescription = "Editar")
                        }
                        IconButton(onClick = { vm.borrarPersonalidade(nome) }) {
                            Icon(Icons.Default.Delete, contentDescription = "Borrar")
                        }
                    }
                }
            }
        }
        ExtendedFloatingActionButton(
            onClick = { dialogo = Dialogo.Nova },
            icon = { Icon(Icons.Default.Add, null) },
            text = { Text("Nova") },
            modifier = Modifier.align(Alignment.BottomEnd).padding(16.dp),
        )
    }

    when (val d = dialogo) {
        Dialogo.Nova -> NovaPersonalidadeDialog(
            onGardar = { nome, desc -> if (vm.crearPersonalidade(nome, desc)) dialogo = null },
            onPechar = { dialogo = null },
        )
        is Dialogo.Editar -> EditarPersonalidadeDialog(
            nomeInicial = d.nome,
            templateInicial = d.template,
            onGardar = { nome, t -> if (vm.gardarPersonalidade(d.nome, nome, t)) dialogo = null },
            onPechar = { dialogo = null },
        )
        is Dialogo.Ver -> AlertDialog(
            onDismissRequest = { dialogo = null },
            confirmButton = { TextButton(onClick = { dialogo = null }) { Text("Pechar") } },
            title = { Text(d.nome) },
            text = { Text(d.template, Modifier.verticalScroll(rememberScrollState())) },
        )
        null -> Unit
    }
}

@Composable
private fun Seccion(titulo: String) {
    Text(
        titulo,
        style = MaterialTheme.typography.titleSmall,
        color = MaterialTheme.colorScheme.primary,
        modifier = Modifier.padding(top = 8.dp),
    )
}

@Composable
private fun FilaPersonalidade(nome: String, accions: @Composable () -> Unit) {
    Card(Modifier.fillMaxWidth()) {
        Row(Modifier.padding(start = 16.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(nome, style = MaterialTheme.typography.bodyLarge, modifier = Modifier.weight(1f))
            accions()
        }
    }
}

@Composable
private fun NovaPersonalidadeDialog(onGardar: (String, String) -> Unit, onPechar: () -> Unit) {
    var nome by remember { mutableStateOf("") }
    var desc by remember { mutableStateOf("") }
    AlertDialog(
        onDismissRequest = onPechar,
        title = { Text("Nova personalidade") },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                OutlinedTextField(nome, { nome = it }, label = { Text("Nome") }, singleLine = true)
                OutlinedTextField(
                    desc,
                    { desc = it },
                    label = { Text("Descrición") },
                    placeholder = {
                        Text("Ex: un hacker ético tranquilo que explica todo con exemplos de seguridade")
                    },
                    minLines = 3,
                )
                if (desc.isNotBlank()) {
                    Text("Vista previa do prompt:", style = MaterialTheme.typography.labelMedium)
                    Text(Personalidades.formatar(desc), style = MaterialTheme.typography.bodySmall)
                }
            }
        },
        confirmButton = {
            TextButton(onClick = { onGardar(nome, desc) }, enabled = nome.isNotBlank() && desc.isNotBlank()) {
                Text("Gardar")
            }
        },
        dismissButton = { TextButton(onClick = onPechar) { Text("Cancelar") } },
    )
}

@Composable
private fun EditarPersonalidadeDialog(
    nomeInicial: String,
    templateInicial: String,
    onGardar: (String, String) -> Unit,
    onPechar: () -> Unit,
) {
    var nome by remember { mutableStateOf(nomeInicial) }
    var template by remember { mutableStateOf(templateInicial) }
    AlertDialog(
        onDismissRequest = onPechar,
        title = { Text("Editar personalidade") },
        text = {
            Column(
                Modifier.verticalScroll(rememberScrollState()),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                OutlinedTextField(nome, { nome = it }, label = { Text("Nome") }, singleLine = true)
                OutlinedTextField(
                    template,
                    { template = it },
                    label = { Text("Prompt completo") },
                    supportingText = { Text("Marcadores: __MODELO__, __HISTORIAL__, __TARGET_WORDS__") },
                    modifier = Modifier.heightIn(min = 160.dp),
                )
            }
        },
        confirmButton = {
            TextButton(onClick = { onGardar(nome, template) }, enabled = nome.isNotBlank()) {
                Text("Gardar")
            }
        },
        dismissButton = { TextButton(onClick = onPechar) { Text("Cancelar") } },
    )
}
