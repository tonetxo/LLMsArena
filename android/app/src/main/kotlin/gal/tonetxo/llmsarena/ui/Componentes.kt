package gal.tonetxo.llmsarena.ui

import android.content.Context
import android.content.Intent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Remove
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExposedDropdownMenuBox
import androidx.compose.material3.ExposedDropdownMenuDefaults
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.MenuAnchorType
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Slider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import kotlin.math.roundToInt

/**
 * Selector de modelo: campo editable con suxestións da lista do servidor.
 * Permite escribir un nome a man se a lista non está dispoñible.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SelectorModelo(
    etiqueta: String,
    valor: String,
    opcions: List<String>,
    onCambio: (String) -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    var aberto by remember { mutableStateOf(false) }
    var texto by remember(valor) { mutableStateOf(valor) }
    val filtradas = remember(texto, opcions) {
        if (texto == valor) opcions else opcions.filter { it.contains(texto, ignoreCase = true) }
    }
    ExposedDropdownMenuBox(
        expanded = aberto && enabled,
        onExpandedChange = { aberto = it },
        modifier = modifier,
    ) {
        OutlinedTextField(
            value = texto,
            onValueChange = {
                texto = it
                aberto = true
            },
            label = { Text(etiqueta) },
            singleLine = true,
            enabled = enabled,
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = aberto) },
            modifier = Modifier
                .fillMaxWidth()
                .menuAnchor(MenuAnchorType.PrimaryEditable, enabled),
        )
        ExposedDropdownMenu(
            expanded = aberto && enabled,
            onDismissRequest = {
                aberto = false
                if (texto.isNotBlank() && texto != valor) onCambio(texto)
            },
        ) {
            filtradas.forEach { opcion ->
                DropdownMenuItem(
                    text = { Text(opcion) },
                    onClick = {
                        texto = opcion
                        aberto = false
                        onCambio(opcion)
                    },
                )
            }
        }
    }
}

/** Selector de só lectura dunha lista de opcións. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SelectorLista(
    etiqueta: String,
    valor: String,
    opcions: List<String>,
    onCambio: (String) -> Unit,
    modifier: Modifier = Modifier,
    enabled: Boolean = true,
) {
    var aberto by remember { mutableStateOf(false) }
    ExposedDropdownMenuBox(
        expanded = aberto && enabled,
        onExpandedChange = { aberto = it },
        modifier = modifier,
    ) {
        OutlinedTextField(
            value = valor,
            onValueChange = {},
            readOnly = true,
            label = { Text(etiqueta) },
            singleLine = true,
            enabled = enabled,
            trailingIcon = { ExposedDropdownMenuDefaults.TrailingIcon(expanded = aberto) },
            modifier = Modifier
                .fillMaxWidth()
                .menuAnchor(MenuAnchorType.PrimaryNotEditable, enabled),
        )
        ExposedDropdownMenu(expanded = aberto && enabled, onDismissRequest = { aberto = false }) {
            opcions.forEach { opcion ->
                DropdownMenuItem(
                    text = { Text(opcion) },
                    onClick = {
                        aberto = false
                        onCambio(opcion)
                    },
                )
            }
        }
    }
}

/** Slider que só persiste o valor ao soltalo, para non gardar en cada movemento. */
@Composable
fun SliderAxuste(
    etiqueta: String,
    valor: Float,
    rango: ClosedFloatingPointRange<Float>,
    onCambio: (Float) -> Unit,
    formato: (Float) -> String,
    modifier: Modifier = Modifier,
    pasos: Int = 0,
) {
    var local by remember(valor) { mutableFloatStateOf(valor) }
    Column(modifier) {
        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
            Text(etiqueta, style = MaterialTheme.typography.bodyMedium)
            Text(formato(local), style = MaterialTheme.typography.labelLarge)
        }
        Slider(
            value = local,
            onValueChange = { local = it },
            onValueChangeFinished = { onCambio(local) },
            valueRange = rango,
            steps = pasos,
        )
    }
}

/** Slider de enteiros arredondados a múltiplos de [paso]. */
@Composable
fun SliderEnteiro(
    etiqueta: String,
    valor: Int,
    rango: IntRange,
    paso: Int,
    onCambio: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    fun arredondar(v: Float): Int = ((v / paso).roundToInt() * paso).coerceIn(rango)
    SliderAxuste(
        etiqueta = etiqueta,
        valor = valor.toFloat(),
        rango = rango.first.toFloat()..rango.last.toFloat(),
        onCambio = { onCambio(arredondar(it)) },
        formato = { arredondar(it).toString() },
        modifier = modifier,
    )
}

/** Contador cun botón para restar e outro para sumar. */
@Composable
fun Contador(
    valor: Int,
    rango: IntRange,
    onCambio: (Int) -> Unit,
    enabled: Boolean = true,
) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        IconButton(onClick = { onCambio(valor - 1) }, enabled = enabled && valor > rango.first) {
            Icon(Icons.Default.Remove, contentDescription = "Menos")
        }
        Text("$valor", style = MaterialTheme.typography.titleMedium)
        IconButton(onClick = { onCambio(valor + 1) }, enabled = enabled && valor < rango.last) {
            Icon(Icons.Default.Add, contentDescription = "Máis")
        }
    }
}

/** Comparte texto con outra app (correo, mensaxería, notas...). */
fun compartirTexto(context: Context, asunto: String, texto: String) {
    val intent = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_SUBJECT, asunto)
        putExtra(Intent.EXTRA_TEXT, texto)
    }
    context.startActivity(Intent.createChooser(intent, asunto))
}
