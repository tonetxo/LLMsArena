package gal.tonetxo.llmsarena.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.FileOpen
import androidx.compose.material.icons.filled.Save
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import gal.tonetxo.llmsarena.ArenaViewModel

/** Diálogo para gardar a sesión cun nome e cargar ou borrar gardados anteriores. */
@Composable
fun GardadosDialog(vm: ArenaViewModel, onPechar: () -> Unit) {
    val gardados by vm.gardados.collectAsStateWithLifecycle()
    var nome by remember { mutableStateOf("debate_1") }

    AlertDialog(
        onDismissRequest = onPechar,
        title = { Text("Gardados") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    OutlinedTextField(
                        value = nome,
                        onValueChange = { nome = it },
                        label = { Text("Nome do novo gardado") },
                        singleLine = true,
                        modifier = Modifier.weight(1f),
                    )
                    IconButton(onClick = { vm.gardar(nome) }, enabled = nome.isNotBlank()) {
                        Icon(Icons.Default.Save, contentDescription = "Gardar")
                    }
                }
                HorizontalDivider()
                if (gardados.isEmpty()) {
                    Text("Sen gardados aínda.", style = MaterialTheme.typography.bodyMedium)
                }
                LazyColumn(Modifier.heightIn(max = 280.dp)) {
                    items(gardados) { g ->
                        Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                            Text(g, Modifier.weight(1f))
                            IconButton(onClick = {
                                vm.cargar(g)
                                onPechar()
                            }) {
                                Icon(Icons.Default.FileOpen, contentDescription = "Cargar $g")
                            }
                            IconButton(onClick = { vm.borrarGardado(g) }) {
                                Icon(Icons.Default.Delete, contentDescription = "Borrar $g")
                            }
                        }
                    }
                }
            }
        },
        confirmButton = { TextButton(onClick = onPechar) { Text("Pechar") } },
    )
}
