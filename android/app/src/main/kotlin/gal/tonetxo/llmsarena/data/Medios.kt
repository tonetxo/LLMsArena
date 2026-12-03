package gal.tonetxo.llmsarena.data

import android.content.ContentResolver
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.net.Uri
import android.provider.OpenableColumns
import android.util.Base64
import java.io.ByteArrayOutputStream
import java.io.IOException
import kotlin.math.max
import kotlin.math.roundToInt

/** Lectura de documentos e imaxes escollidos pola persoa usuaria. */
object Medios {

    /** Lado máximo das imaxes enviadas ao modelo, para non saturar a rede nin o contexto. */
    private const val LADO_MAX_IMAXE = 1024
    private const val CALIDADE_JPEG = 85
    private const val MAX_BYTES_DOCUMENTO = 2 * 1024 * 1024

    fun nomeFicheiro(resolver: ContentResolver, uri: Uri): String {
        resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use { c ->
            if (c.moveToFirst()) {
                val nome = c.getString(0)
                if (!nome.isNullOrBlank()) return nome
            }
        }
        return uri.lastPathSegment ?: "documento"
    }

    /** Le un documento de texto (UTF-8). */
    fun lerTexto(resolver: ContentResolver, uri: Uri): String {
        val bytes = resolver.openInputStream(uri)?.use { it.readBytes() }
            ?: throw IOException("Non se puido abrir o ficheiro.")
        if (bytes.size > MAX_BYTES_DOCUMENTO) {
            throw IOException("O documento é demasiado grande (máx. 2 MB).")
        }
        return String(bytes, Charsets.UTF_8)
    }

    /** Le unha imaxe, redúcea a [LADO_MAX_IMAXE] px e devólvea en base64 (JPEG). */
    fun imaxeBase64(resolver: ContentResolver, uri: Uri): String {
        val limites = BitmapFactory.Options().apply { inJustDecodeBounds = true }
        resolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, limites) }
        if (limites.outWidth <= 0 || limites.outHeight <= 0) {
            throw IOException("O ficheiro non é unha imaxe válida.")
        }
        var mostraxe = 1
        while (max(limites.outWidth, limites.outHeight) / (mostraxe * 2) >= LADO_MAX_IMAXE) {
            mostraxe *= 2
        }
        val opcions = BitmapFactory.Options().apply { inSampleSize = mostraxe }
        val bitmap = resolver.openInputStream(uri)?.use { BitmapFactory.decodeStream(it, null, opcions) }
            ?: throw IOException("Non se puido decodificar a imaxe.")
        val escalada = escalar(bitmap)
        val saida = ByteArrayOutputStream()
        escalada.compress(Bitmap.CompressFormat.JPEG, CALIDADE_JPEG, saida)
        if (escalada !== bitmap) escalada.recycle()
        bitmap.recycle()
        return Base64.encodeToString(saida.toByteArray(), Base64.NO_WRAP)
    }

    private fun escalar(bitmap: Bitmap): Bitmap {
        val lado = max(bitmap.width, bitmap.height)
        if (lado <= LADO_MAX_IMAXE) return bitmap
        val factor = LADO_MAX_IMAXE.toFloat() / lado
        return Bitmap.createScaledBitmap(
            bitmap,
            (bitmap.width * factor).roundToInt(),
            (bitmap.height * factor).roundToInt(),
            true,
        )
    }
}
