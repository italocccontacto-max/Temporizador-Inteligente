#!/usr/bin/env python3
"""Support notification RemoteInput data attachments with MIME enforcement and tests."""
from pathlib import Path
import os

ROOT = Path(os.environ.get("NEXTEP_SOURCE_DIR", "nextep-source"))
PKG = ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity"
TEST = ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity"

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact anchor, found {count} in {path}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

activity = PKG / "NotificationCenterActivity.kt"
replace_once(activity, 'import android.os.Bundle\n', 'import android.os.Bundle\nimport android.net.Uri\n', "URI import")
replace_once(activity, '''    private lateinit var modeButton: Button

''', '''    private lateinit var modeButton: Button

    private data class ReplySession(
        val action: Notification.Action,
        val textInputs: List<RemoteInput>,
        val dataInputs: List<RemoteInput>,
        val textFields: Map<String, View>,
        val attachmentButtons: Map<String, Button>,
        val attachments: MutableMap<String, Uri>,
        val dialog: AlertDialog,
    )
    private var replySession: ReplySession? = null
    private var attachmentResultKey: String? = null

''', "pending RemoteInput session")
replace_once(activity,
    'root.addView(TextView(this).apply { text = "El historial es opcional, permanece local y guarda título, texto y fechas durante un máximo de 30 días / 500 registros. No almacena acciones ni PendingIntents."; textSize = 12f })',
    'root.addView(TextView(this).apply { text = "Historial opcional y local: título, texto, hora de publicación y retirada durante un máximo de 90 días / 2.000 eventos. No conserva PendingIntents ni acciones ejecutables."; textSize = 12f })',
    "history retention disclosure")

source = activity.read_text(encoding="utf-8")
start = "    private fun invokeAction(action: Notification.Action, sbn: StatusBarNotification) {"
end = "    private fun showError(message: String?)"
if source.count(start) != 1 or source.count(end) != 1:
    raise SystemExit("NotificationCenterActivity action-method boundaries changed")
first = source.index(start)
last = source.index(end, first)
newMethods = '''    private fun invokeAction(action: Notification.Action, sbn: StatusBarNotification) {
        val remoteInputs: Array<RemoteInput> = action.remoteInputs ?: emptyArray()
        if (remoteInputs.isEmpty()) {
            runCatching { action.actionIntent.send() }.onFailure { showError(it.message) }
            return
        }
        val textInputs = remoteInputs.filter { it.allowFreeFormInput || !it.choices.isNullOrEmpty() }
        val dataInputs = if (android.os.Build.VERSION.SDK_INT >= 26) {
            remoteInputs.filter { !it.allowedDataTypes.isNullOrEmpty() }
        } else emptyList()
        if (textInputs.isEmpty() && dataInputs.isEmpty()) {
            showError("La aplicación declaró campos RemoteInput que Android no permite completar desde NeXtep.")
            return
        }

        val form = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(18), dp(8), dp(18), 0)
        }
        val textFields = LinkedHashMap<String, View>()
        textInputs.forEach { remoteInput ->
            form.addView(TextView(this).apply {
                text = remoteInput.label?.toString()?.ifBlank { remoteInput.resultKey } ?: remoteInput.resultKey
                textSize = 12f
            })
            val field: View = if (!remoteInput.allowFreeFormInput && !remoteInput.choices.isNullOrEmpty()) {
                android.widget.Spinner(this).apply {
                    adapter = android.widget.ArrayAdapter(this@NotificationCenterActivity,
                        android.R.layout.simple_spinner_dropdown_item, remoteInput.choices.map { it.toString() })
                }
            } else {
                EditText(this).apply {
                    hint = remoteInput.label ?: "Responder"
                    setSingleLine(false)
                    minLines = 1
                    maxLines = 4
                }
            }
            textFields[remoteInput.resultKey] = field
            form.addView(field, LinearLayout.LayoutParams(-1, -2).apply { bottomMargin = dp(10) })
        }

        val attachmentButtons = LinkedHashMap<String, Button>()
        dataInputs.forEach { remoteInput ->
            form.addView(TextView(this).apply {
                text = remoteInput.label?.toString()?.ifBlank { remoteInput.resultKey } ?: remoteInput.resultKey
                textSize = 12f
            })
            val button = Button(this).apply {
                isAllCaps = false
                text = "Elegir adjunto…"
            }
            attachmentButtons[remoteInput.resultKey] = button
            form.addView(button, LinearLayout.LayoutParams(-1, dp(44)).apply { bottomMargin = dp(8) })
        }

        val unsupportedCount = remoteInputs.count { it !in textInputs && it !in dataInputs }
        if (unsupportedCount > 0) form.addView(TextView(this).apply {
            text = "$unsupportedCount campo(s) no son compatibles con las capacidades declaradas por Android."
            textSize = 11f
        })

        val dialog = AlertDialog.Builder(this)
            .setTitle("Responder a " + sbn.packageName)
            .setView(form)
            .setPositiveButton("Enviar", null)
            .setNegativeButton("Cancelar", null)
            .create()
        val session = ReplySession(action, textInputs, dataInputs, textFields, attachmentButtons, LinkedHashMap(), dialog)
        replySession = session
        dataInputs.forEach { remoteInput ->
            attachmentButtons[remoteInput.resultKey]?.setOnClickListener {
                chooseAttachment(session, remoteInput)
            }
        }
        dialog.setOnShowListener {
            dialog.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener { submitReply(session) }
        }
        dialog.setOnDismissListener {
            if (replySession === session) {
                replySession = null
                attachmentResultKey = null
            }
        }
        dialog.show()
    }

    private fun chooseAttachment(session: ReplySession, remoteInput: RemoteInput) {
        if (android.os.Build.VERSION.SDK_INT < 26) {
            showError("Los adjuntos RemoteInput requieren Android 8.0 o posterior.")
            return
        }
        val allowed = remoteInput.allowedDataTypes.orEmpty()
        if (allowed.isEmpty()) {
            showError("La aplicación no declaró tipos MIME admitidos para este campo.")
            return
        }
        val types = allowed.filter { it.contains('/') && it.length <= 128 }.toTypedArray()
        if (types.isEmpty()) {
            showError("La aplicación declaró tipos MIME no válidos para este adjunto.")
            return
        }
        val picker = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
            addCategory(Intent.CATEGORY_OPENABLE)
            type = if (types.size == 1) types[0] else "*/*"
            if (types.size > 1) putExtra(Intent.EXTRA_MIME_TYPES, types)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        attachmentResultKey = remoteInput.resultKey
        runCatching { startActivityForResult(picker, REQUEST_REMOTE_INPUT_ATTACHMENT) }
            .onFailure {
                attachmentResultKey = null
                showError(it.message)
            }
    }

    @Deprecated("RemoteInput attachment selection is returned by the system document picker")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode != REQUEST_REMOTE_INPUT_ATTACHMENT) return
        val session = replySession ?: return
        val resultKey = attachmentResultKey ?: return
        attachmentResultKey = null
        if (resultCode != android.app.Activity.RESULT_OK) return
        val uri = data?.data ?: return
        if (uri.scheme != "content") {
            showError("El selector devolvió una URI que no es de tipo content://.")
            return
        }
        val remoteInput = session.dataInputs.firstOrNull { it.resultKey == resultKey } ?: return
        val mime = runCatching { contentResolver.getType(uri) }.getOrNull()
        if (!NotificationAttachmentPolicy.isAllowed(mime, remoteInput.allowedDataTypes.orEmpty())) {
            showError("El tipo MIME del archivo no está permitido por la aplicación destinataria.")
            return
        }
        session.attachments[resultKey] = uri
        session.attachmentButtons[resultKey]?.text = "Adjunto: " + (uri.lastPathSegment ?: mime)
        val flags = data.flags
        if (flags and Intent.FLAG_GRANT_PERSISTABLE_URI_PERMISSION != 0) {
            runCatching {
                contentResolver.takePersistableUriPermission(uri, flags and Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
        }
    }

    private fun submitReply(session: ReplySession) {
        runCatching {
            val fillInIntent = Intent()
            val textResults = Bundle()
            session.textInputs.forEach { remoteInput ->
                val field = session.textFields[remoteInput.resultKey] ?: return@forEach
                val value = when (field) {
                    is EditText -> field.text.toString()
                    is android.widget.Spinner -> field.selectedItem?.toString().orEmpty()
                    else -> ""
                }
                textResults.putCharSequence(remoteInput.resultKey, value)
            }
            if (session.textInputs.isNotEmpty()) {
                RemoteInput.addResultsToIntent(session.textInputs.toTypedArray(), fillInIntent, textResults)
            }

            var clipData: ClipData? = null
            session.dataInputs.forEach { remoteInput ->
                val uri = session.attachments[remoteInput.resultKey] ?: return@forEach
                val mime = contentResolver.getType(uri)
                    ?: throw IllegalArgumentException("Android no pudo identificar el tipo MIME del adjunto.")
                if (!NotificationAttachmentPolicy.isAllowed(mime, remoteInput.allowedDataTypes.orEmpty())) {
                    throw IllegalArgumentException("El archivo dejó de cumplir los tipos MIME declarados por la aplicación.")
                }
                RemoteInput.addDataResultToIntent(remoteInput, fillInIntent, mapOf(mime to uri))
                if (clipData == null) {
                    clipData = ClipData.newUri(contentResolver, "Adjunto de notificación NeXtep", uri)
                } else {
                    clipData?.addItem(ClipData.Item(uri))
                }
            }
            clipData?.let {
                fillInIntent.clipData = it
                fillInIntent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            }
            session.action.actionIntent.send(this, 0, fillInIntent)
            session.dialog.dismiss()
        }.onFailure { showError(it.message) }
    }

'''
activity.write_text(source[:first] + newMethods + source[last:], encoding="utf-8")
replace_once(activity,
'''    private fun showError(message: String?) { AlertDialog.Builder(this).setMessage(message ?: "Android no pudo ejecutar la acción.").setPositiveButton("Aceptar", null).show() }
    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
}
''',
'''    private fun showError(message: String?) { AlertDialog.Builder(this).setMessage(message ?: "Android no pudo ejecutar la acción.").setPositiveButton("Aceptar", null).show() }

    private companion object {
        const val REQUEST_REMOTE_INPUT_ATTACHMENT = 7917
    }

    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()
}
''', "attachment picker request code")

policy = PKG / "NotificationAttachmentPolicy.kt"
policy.write_text('''package io.github.lujinxin.nextep.productivity

import java.util.Locale

/** Enforces the MIME allow-list published by each Android RemoteInput data result field. */
internal object NotificationAttachmentPolicy {
    fun isAllowed(actualMimeType: String?, allowedTypes: Set<String>): Boolean {
        val actual = actualMimeType?.trim()?.lowercase(Locale.ROOT) ?: return false
        if (!actual.contains('/') || actual.startsWith("/") || actual.endsWith("/")) return false
        return allowedTypes.any { declared ->
            val pattern = declared.trim().lowercase(Locale.ROOT)
            pattern == "*/*" || pattern == actual ||
                (pattern.endsWith("/*") && actual.substringBefore('/') == pattern.substringBefore('/'))
        }
    }
}
''', encoding="utf-8")

tests = TEST / "NotificationAttachmentPolicyTest.kt"
tests.write_text('''package io.github.lujinxin.nextep.productivity

import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class NotificationAttachmentPolicyTest {
    @Test fun acceptsExactMimeTypesAndWildcards() {
        assertTrue(NotificationAttachmentPolicy.isAllowed("image/jpeg", setOf("image/jpeg")))
        assertTrue(NotificationAttachmentPolicy.isAllowed("image/png", setOf("image/*")))
        assertTrue(NotificationAttachmentPolicy.isAllowed("application/pdf", setOf("*/*")))
    }

    @Test fun rejectsMismatchedAndMissingMimeTypes() {
        assertFalse(NotificationAttachmentPolicy.isAllowed("application/pdf", setOf("image/*")))
        assertFalse(NotificationAttachmentPolicy.isAllowed(null, setOf("image/*")))
        assertFalse(NotificationAttachmentPolicy.isAllowed("image/", setOf("image/*")))
        assertFalse(NotificationAttachmentPolicy.isAllowed("image/png", emptySet()))
    }

    @Test fun mimeMatchingIsCaseInsensitiveAndWhitespaceTolerant() {
        assertTrue(NotificationAttachmentPolicy.isAllowed("Image/JPEG", setOf(" image/* ")))
    }
}
''', encoding="utf-8")

build = ROOT / "app/build.gradle.kts"
replace_once(build, "        versionCode = 37", "        versionCode = 38", "NeXtep version code 38")
replace_once(build,
    '        versionName = "2.3.9-moto-g06-es-glass-panes43-productivity"',
    '        versionName = "2.4.0-moto-g06-es-glass-panes43-productivity"',
    "NeXtep version name 2.4.0")
module = ROOT / "app/src/main/resources/META-INF/xposed/module.prop"
replace_once(module, "version=2.3.9-moto-g06-es-glass-panes43-productivity", "version=2.4.0-moto-g06-es-glass-panes43-productivity", "Xposed module version")
replace_once(module, "versionCode=37", "versionCode=38", "Xposed module version code")
mcp = PKG / "McpServerService.kt"
replace_once(mcp, '.put("version", "2.3.9")', '.put("version", "2.4.0")', "MCP server version")
print("PASS: notification RemoteInput text/data forms, MIME allow-lists, picker grants, ClipData and tests.")
