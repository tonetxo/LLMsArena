package gal.tonetxo.llmsarena.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.selection.selectable
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.CheckCircle
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Visibility
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.RadioButton
import androidx.compose.material3.Switch
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.unit.dp
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import gal.tonetxo.llmsarena.ArenaViewModel
import gal.tonetxo.llmsarena.data.Axustes
import gal.tonetxo.llmsarena.data.TipoServidor
import java.util.Locale

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun AxustesScreen(vm: ArenaViewModel, modifier: Modifier = Modifier) {
    val ax by vm.axustes.collectAsStateWithLifecycle()
    Column(modifier) {
        TopAppBar(title = { Text("Axustes") })
        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(horizontal = 12.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            TarxetaServidor(vm, ax)
            TarxetaParametros(vm, ax)
            Text(
                "Ollama Cloud: crea unha API key en ollama.com (Settings → Keys). " +
                    "Ollama local: arrinca o servidor con OLLAMA_HOST=0.0.0.0 para que " +
                    "o móbil poida conectar pola rede da casa.",
                style = MaterialTheme.typography.bodySmall,
                modifier = Modifier.padding(bottom = 16.dp),
            )
        }
    }
}

@Composable
private fun TarxetaServidor(vm: ArenaViewModel, ax: Axustes) {
    val modelos by vm.modelos.collectAsStateWithLifecycle()
    Card {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            Text("Servidor", style = MaterialTheme.typography.titleMedium)
            OpcionServidor("Ollama Cloud", ax.tipoServidor == TipoServidor.CLOUD) {
                vm.setTipoServidor(TipoServidor.CLOUD)
            }
            OpcionServidor("Ollama local (rede)", ax.tipoServidor == TipoServidor.LOCAL) {
                vm.setTipoServidor(TipoServidor.LOCAL)
            }
            when (ax.tipoServidor) {
                TipoServidor.CLOUD -> CampoApiKey(ax.temApiKey, vm::setApiKey)
                TipoServidor.LOCAL -> CampoUrl(ax.urlLocal, vm::setUrlLocal)
            }
            Row(verticalAlignment = Alignment.CenterVertically) {
                OutlinedButton(onClick = vm::cargarModelos, enabled = !modelos.cargando) {
                    Icon(Icons.Default.Refresh, null)
                    Text(" Probar conexión")
                }
                if (modelos.cargando) {
                    CircularProgressIndicator(Modifier.padding(start = 12.dp).size(20.dp), strokeWidth = 2.dp)
                }
            }
            when {
                modelos.erro != null -> Text(
                    modelos.erro.orEmpty(),
                    color = MaterialTheme.colorScheme.error,
                    style = MaterialTheme.typography.bodySmall,
                )
                !modelos.cargando && modelos.lista.isNotEmpty() -> Row(verticalAlignment = Alignment.CenterVertically) {
                    Icon(Icons.Default.CheckCircle, null, tint = MaterialTheme.colorScheme.primary)
                    Text(" ${modelos.lista.size} modelos dispoñibles", style = MaterialTheme.typography.bodyMedium)
                }
            }
        }
    }
}

@Composable
private fun OpcionServidor(texto: String, seleccionado: Boolean, onClick: () -> Unit) {
    Row(
        Modifier.fillMaxWidth().selectable(seleccionado, onClick = onClick, role = Role.RadioButton),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        RadioButton(selected = seleccionado, onClick = null)
        Text(texto, Modifier.padding(start = 8.dp))
    }
}

@Composable
private fun CampoApiKey(temApiKey: Boolean, onGardar: (String) -> Unit) {
    var key by remember { mutableStateOf("") }
    var visible by remember { mutableStateOf(false) }
    OutlinedTextField(
        value = key,
        onValueChange = { key = it },
        label = { Text("API key de Ollama Cloud") },
        placeholder = { Text(if (temApiKey) "•••••••• (gardada)" else "Pega aquí a túa key") },
        singleLine = true,
        visualTransformation = if (visible) VisualTransformation.None else PasswordVisualTransformation(),
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
        trailingIcon = {
            IconButton(onClick = { visible = !visible }) {
                Icon(
                    if (visible) Icons.Default.VisibilityOff else Icons.Default.Visibility,
                    contentDescription = if (visible) "Ocultar" else "Mostrar",
                )
            }
        },
        supportingText = { Text("Gárdase cifrada no dispositivo (Android Keystore).") },
        modifier = Modifier.fillMaxWidth(),
    )
    Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        Button(onClick = { onGardar(key); key = "" }, enabled = key.isNotBlank()) { Text("Gardar key") }
        if (temApiKey) OutlinedButton(onClick = { onGardar("") }) { Text("Borrar key") }
    }
}

@Composable
private fun CampoUrl(url: String, onGardar: (String) -> Unit) {
    var texto by remember(url) { mutableStateOf(url) }
    OutlinedTextField(
        value = texto,
        onValueChange = { texto = it },
        label = { Text("URL do servidor Ollama") },
        placeholder = { Text(Axustes.URL_LOCAL_POR_DEFECTO) },
        singleLine = true,
        keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Uri),
        modifier = Modifier.fillMaxWidth(),
    )
    Button(onClick = { onGardar(texto) }, enabled = texto.isNotBlank() && texto != url) {
        Text("Gardar URL")
    }
}

@Composable
private fun TarxetaParametros(vm: ArenaViewModel, ax: Axustes) {
    Card {
        Column(Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            Text("Parámetros do debate", style = MaterialTheme.typography.titleMedium)
            SliderAxuste(
                etiqueta = "Temperatura",
                valor = ax.temperatura,
                rango = 0f..1.5f,
                onCambio = vm::setTemperatura,
                formato = { String.format(Locale.ROOT, "%.2f", it) },
            )
            SliderEnteiro("Límite de tokens por resposta", ax.tokens, 50..2048, 10, vm::setTokens)
            SliderEnteiro("Tamaño de contexto (num_ctx)", ax.numCtx, 2048..32768, 2048, vm::setNumCtx)
            SliderEnteiro(
                "Límite de tokens do documento",
                ax.maxTokensDocumento,
                500..8000,
                500,
                vm::setMaxTokensDocumento,
            )
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text("Razoamento (thinking)", style = MaterialTheme.typography.bodyMedium)
                    Text(
                        "Desactivado, os modelos responden directamente. Activado, pensan antes " +
                            "e gastan parte do límite de tokens.",
                        style = MaterialTheme.typography.bodySmall,
                    )
                }
                Switch(checked = ax.razoamento, onCheckedChange = vm::setRazoamento)
            }
            Text("Pedra, Papel ou Tijera", style = MaterialTheme.typography.titleMedium)
            SliderAxuste(
                etiqueta = "Pausa entre roldas",
                valor = ax.atrasoRps,
                rango = 0f..2f,
                onCambio = vm::setAtrasoRps,
                formato = { String.format(Locale.ROOT, "%.1f s", it) },
                pasos = 19,
            )
        }
    }
}
