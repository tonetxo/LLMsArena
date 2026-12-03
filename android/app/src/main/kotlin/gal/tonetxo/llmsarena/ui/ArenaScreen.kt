package gal.tonetxo.llmsarena.ui

import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.consumeWindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.padding
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Forum
import androidx.compose.material.icons.filled.Psychology
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.SportsEsports
import androidx.compose.material3.Icon
import androidx.compose.material3.NavigationBar
import androidx.compose.material3.NavigationBarItem
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.lifecycle.viewmodel.compose.viewModel
import gal.tonetxo.llmsarena.ArenaViewModel

private enum class Separador(val titulo: String, val icona: ImageVector) {
    DEBATE("Debate", Icons.Default.Forum),
    RPS("PPT", Icons.Default.SportsEsports),
    PERSONALIDADES("Personalidades", Icons.Default.Psychology),
    AXUSTES("Axustes", Icons.Default.Settings),
}

/** Pantalla raíz: barra de navegación inferior cos catro separadores. */
@Composable
fun ArenaScreen(vm: ArenaViewModel = viewModel()) {
    var seleccionado by rememberSaveable { mutableIntStateOf(0) }
    val snackbar = remember { SnackbarHostState() }

    LaunchedEffect(Unit) {
        vm.avisos.collect { snackbar.showSnackbar(it) }
    }

    Scaffold(
        contentWindowInsets = WindowInsets(0),
        snackbarHost = { SnackbarHost(snackbar) },
        bottomBar = {
            NavigationBar {
                Separador.entries.forEachIndexed { i, s ->
                    NavigationBarItem(
                        selected = seleccionado == i,
                        onClick = { seleccionado = i },
                        icon = { Icon(s.icona, contentDescription = s.titulo) },
                        label = { Text(s.titulo) },
                    )
                }
            }
        },
    ) { padding ->
        val modifier = Modifier
            .fillMaxSize()
            .padding(padding)
            .consumeWindowInsets(padding)
            .imePadding()
        when (Separador.entries[seleccionado]) {
            Separador.DEBATE -> DebateScreen(vm, modifier)
            Separador.RPS -> RpsScreen(vm, modifier)
            Separador.PERSONALIDADES -> PersonalidadesScreen(vm, modifier)
            Separador.AXUSTES -> AxustesScreen(vm, modifier)
        }
    }
}
