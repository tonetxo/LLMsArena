package gal.tonetxo.llmsarena.ui.theme

import android.os.Build
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.dynamicDarkColorScheme
import androidx.compose.material3.dynamicLightColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext

private val Ambar = Color(0xFFF2A541)
private val Ceo = Color(0xFF5FC9F8)
private val Noite = Color(0xFF1B1F3B)

private val EsquemaEscuro = darkColorScheme(
    primary = Ambar,
    onPrimary = Noite,
    tertiary = Ceo,
    onTertiary = Noite,
)

private val EsquemaClaro = lightColorScheme(
    primary = Color(0xFF8A5100),
    tertiary = Color(0xFF00658E),
)

/** Tema da app: cores dinámicas en Android 12+ e paleta propia (ámbar/ceo) no resto. */
@Composable
fun ArenaTheme(escuro: Boolean = isSystemInDarkTheme(), content: @Composable () -> Unit) {
    val esquema = when {
        Build.VERSION.SDK_INT >= Build.VERSION_CODES.S -> {
            val ctx = LocalContext.current
            if (escuro) dynamicDarkColorScheme(ctx) else dynamicLightColorScheme(ctx)
        }
        escuro -> EsquemaEscuro
        else -> EsquemaClaro
    }
    MaterialTheme(colorScheme = esquema, content = content)
}
