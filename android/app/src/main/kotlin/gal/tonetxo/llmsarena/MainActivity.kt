package gal.tonetxo.llmsarena

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import gal.tonetxo.llmsarena.ui.ArenaScreen
import gal.tonetxo.llmsarena.ui.theme.ArenaTheme

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            ArenaTheme {
                ArenaScreen()
            }
        }
    }
}
