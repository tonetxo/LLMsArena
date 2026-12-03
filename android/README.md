# LLMs Arena para Android

App nativa (Kotlin + Jetpack Compose) de LLMs Arena: enfrenta a dos modelos de Ollama
en debates o en partidas de Piedra, Papel o Tijera desde el móvil.

## Servidores compatibles

La app usa la API HTTP de Ollama (`/api/tags`, `/api/chat` en streaming), así que funciona con:

- **Ollama Cloud** (`https://ollama.com`): crea una API key en ollama.com (Settings → Keys)
  y pégala en *Axustes*. Se guarda cifrada con el Android Keystore. No hace falta un PC.
- **Ollama local** en tu red: arranca el servidor escuchando en todas las interfaces y pon
  su URL en *Axustes* (por ejemplo `http://192.168.1.10:11434`):

  ```bash
  OLLAMA_HOST=0.0.0.0 ollama serve
  ```

## Funciones

- **Debate**: modelo y personalidad para cada lado, turno a turno o en autorreproducción,
  respuestas en streaming (también el razonamiento de los modelos con *thinking*),
  intervenciones del usuario, documento de referencia (.txt/.md), imágenes para modelos
  con visión y exportación del debate como texto.
- **PPT**: rondas sueltas o en serie, marcador, historial y exportación CSV. Los modelos ven
  las últimas 10 rondas; si un modelo no da una jugada válida se juega al azar (🎲).
- **Personalidades**: las cinco integradas y las tuyas (crear, editar, borrar).
- **Guardados**: guarda y carga sesiones con nombre; la sesión actual se restaura sola.

## Estructura

```
android/
├── core/   # Lógica en Kotlin puro (cliente Ollama, debate, PPT, personalidades) + tests
└── app/    # App Android: Compose, ViewModel, DataStore, Keystore
```

`core` no depende de Android, así que sus tests corren en cualquier JVM.

## Compilar

Necesitas JDK 17+ y el Android SDK (o abrir la carpeta `android/` en Android Studio).

```bash
cd android
./gradlew :core:test          # tests de la lógica
./gradlew :app:assembleDebug  # APK en app/build/outputs/apk/debug/
```

GitHub Actions (`.github/workflows/android.yml`) ejecuta los tests y compila los APK de
debug y release en cada push que toque `android/`; descárgalos desde la pestaña *Actions*
(artefacto `llmsarena-apk`). El APK de release se firma con la clave de debug para poder
instalarlo directamente; para publicarlo en una tienda configura tu propia clave.
