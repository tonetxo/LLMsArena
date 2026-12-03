package gal.tonetxo.llmsarena.data

import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import android.util.Log
import java.security.GeneralSecurityException
import java.security.KeyStore
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/** Cifra a API key cunha clave AES do Android Keystore (non sae nunca do dispositivo). */
class KeyCipher {

    fun cifrar(texto: String): String {
        val cipher = Cipher.getInstance(TRANSFORMACION)
        cipher.init(Cipher.ENCRYPT_MODE, clave())
        val cifrado = cipher.doFinal(texto.toByteArray(Charsets.UTF_8))
        return b64(cipher.iv) + SEPARADOR + b64(cifrado)
    }

    /** Devolve o texto descifrado, ou null se os datos non son válidos. */
    fun descifrar(datos: String): String? {
        val partes = datos.split(SEPARADOR)
        if (partes.size != 2) return null
        return try {
            val cipher = Cipher.getInstance(TRANSFORMACION)
            val iv = Base64.decode(partes[0], Base64.NO_WRAP)
            cipher.init(Cipher.DECRYPT_MODE, clave(), GCMParameterSpec(TAG_BITS, iv))
            String(cipher.doFinal(Base64.decode(partes[1], Base64.NO_WRAP)), Charsets.UTF_8)
        } catch (e: GeneralSecurityException) {
            Log.w(TAG, "Non se puido descifrar a API key", e)
            null
        } catch (e: IllegalArgumentException) {
            Log.w(TAG, "API key gardada con formato non válido", e)
            null
        }
    }

    private fun clave(): SecretKey {
        val ks = KeyStore.getInstance(KEYSTORE).apply { load(null) }
        (ks.getKey(ALIAS, null) as? SecretKey)?.let { return it }
        val spec = KeyGenParameterSpec.Builder(
            ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .build()
        return KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, KEYSTORE)
            .apply { init(spec) }
            .generateKey()
    }

    private fun b64(bytes: ByteArray): String = Base64.encodeToString(bytes, Base64.NO_WRAP)

    private companion object {
        const val TAG = "KeyCipher"
        const val KEYSTORE = "AndroidKeyStore"
        const val ALIAS = "llmsarena_api_key"
        const val TRANSFORMACION = "AES/GCM/NoPadding"
        const val TAG_BITS = 128
        const val SEPARADOR = ":"
    }
}
