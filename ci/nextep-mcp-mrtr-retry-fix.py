#!/usr/bin/env python3
"""Make MRTR requestState survive the fresh JSON-RPC ID required on retries."""
# Applied after the desktop/search and RemoteInput passes in the NeXtep 2.4.x build recipe.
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

state_file = PKG / "McpMrtrState.kt"
old_state = '''    fun issue(secret: String, requestId: String, toolName: String, canonicalArguments: String,
        nowMs: Long, nonce: String): String {
        val expires = nowMs + TTL_MS
        val payload = payload(expires, nonce, requestId, toolName, digest(canonicalArguments))
        return "v1.$expires.$nonce.${encode(mac(secret, payload))}"
    }

    fun verify(secret: String, state: String, requestId: String, toolName: String,
        canonicalArguments: String, nowMs: Long): Boolean {
        val parts = state.split('.')
        if (parts.size != 4 || parts[0] != "v1") return false
        val expiry = parts[1].toLongOrNull() ?: return false
        if (expiry <= nowMs || expiry > nowMs + TTL_MS) return false
        val expected = runCatching {
            mac(secret, payload(expiry, parts[2], requestId, toolName, digest(canonicalArguments)))
        }.getOrNull() ?: return false
        val supplied = runCatching { Base64.getUrlDecoder().decode(parts[3]) }.getOrNull() ?: return false
        return MessageDigest.isEqual(expected, supplied)
    }
'''
new_state = '''    fun issue(secret: String, toolName: String, canonicalArguments: String,
        nowMs: Long, nonce: String): String {
        val expires = nowMs + TTL_MS
        // JSON-RPC IDs identify one transport request. MRTR retries use a fresh ID,
        // so requestState is bound to the logical operation, not that ephemeral ID.
        val payload = payload(expires, nonce, toolName, digest(canonicalArguments))
        return "v1.$expires.$nonce.${encode(mac(secret, payload))}"
    }

    fun verify(secret: String, state: String, toolName: String,
        canonicalArguments: String, nowMs: Long): Boolean {
        val parts = state.split('.')
        if (parts.size != 4 || parts[0] != "v1") return false
        val expiry = parts[1].toLongOrNull() ?: return false
        if (expiry <= nowMs || expiry > nowMs + TTL_MS) return false
        val expected = runCatching {
            mac(secret, payload(expiry, parts[2], toolName, digest(canonicalArguments)))
        }.getOrNull() ?: return false
        val supplied = runCatching { Base64.getUrlDecoder().decode(parts[3]) }.getOrNull() ?: return false
        return MessageDigest.isEqual(expected, supplied)
    }
'''
replace_once(state_file, old_state, new_state, "MRTR state token must not bind a transient JSON-RPC request ID")
replace_once(state_file,
'''    private fun payload(expiry: Long, nonce: String, requestId: String, toolName: String, argsDigest: String) =
        listOf(expiry.toString(), nonce, requestId, toolName, argsDigest).joinToString("\\\\u0000")
''',
'''    private fun payload(expiry: Long, nonce: String, toolName: String, argsDigest: String) =
        listOf(expiry.toString(), nonce, toolName, argsDigest).joinToString("\\\\u0000")
''', "MRTR signed payload fields")

server = PKG / "McpServerService.kt"
replace_once(server,
'''                    val id = requestId?.toString() ?: return toolResult("A request ID is required for confirmation.", true)
                    val state = McpMrtrState.issue(
                        getOrCreateToken(this@McpServerService), id, name, canonicalJson(args),
                        System.currentTimeMillis(), java.util.UUID.randomUUID().toString(),
                    )
''',
'''                    if (requestId == null) return toolResult("A request ID is required for confirmation.", true)
                    val state = McpMrtrState.issue(
                        getOrCreateToken(this@McpServerService), name, canonicalJson(args),
                        System.currentTimeMillis(), java.util.UUID.randomUUID().toString(),
                    )
''', "MRTR state issue binding")
replace_once(server,
'''                val id = requestId?.toString() ?: return toolResult("A request ID is required for confirmation.", true)
                val state = requestParams.optString("requestState").takeIf { it.isNotBlank() }
                    ?: return toolResult("MRTR retry is missing requestState.", true)
                if (!McpMrtrState.verify(getOrCreateToken(this@McpServerService), state, id, name, canonicalJson(args), System.currentTimeMillis())) {
                    return toolResult("MRTR state is invalid, expired or not bound to this request.", true)
                }
                val nonce = McpMrtrState.nonce(state) ?: return toolResult("MRTR state is malformed.", true)
                if (!consumeMrtrNonce(nonce, state)) return toolResult("MRTR state has already been consumed.", true)
                val response = responses.optJSONObject(requestKey)
                    ?: return toolResult("The confirmation response is missing.", true)
                if (response.optString("action") != "accept" || response.optJSONObject("content")?.optBoolean("confirmed", false) != true) {
                    return toolResult("The user did not approve this global action.", true)
                }
''',
'''                if (requestId == null) return toolResult("A request ID is required for confirmation.", true)
                val state = requestParams.optString("requestState").takeIf { it.isNotBlank() }
                    ?: return toolResult("MRTR retry is missing requestState.", true)
                if (!McpMrtrState.verify(getOrCreateToken(this@McpServerService), state, name, canonicalJson(args), System.currentTimeMillis())) {
                    return toolResult("MRTR state is invalid, expired or not bound to this operation.", true)
                }
                val nonce = McpMrtrState.nonce(state) ?: return toolResult("MRTR state is malformed.", true)
                val response = responses.optJSONObject(requestKey)
                    ?: return toolResult("The confirmation response is missing.", true)
                val accepted = response.optString("action") == "accept" &&
                    response.optJSONObject("content")?.optBoolean("confirmed", false) == true
                if (!consumeMrtrNonce(nonce, state)) return toolResult("MRTR state has already been consumed.", true)
                if (!accepted) return toolResult("The user did not approve this global action.", true)
''', "MRTR retry validation and one-time nonce ordering")

test_file = TEST / "McpMrtrStateTest.kt"
test_file.write_text('''package io.github.lujinxin.nextep.productivity

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class McpMrtrStateTest {
    private val secret = "test-secret-that-is-not-a-production-token"
    private val now = 1_800_000_000_000L
    private val canonicalArgs = """{"action":"home"}"""
    private val state = McpMrtrState.issue(secret, "ui.perform", canonicalArgs, now, "nonce-123")

    @Test fun acceptsRetryWithANewJsonRpcRequestId() {
        // JSON-RPC IDs are transport request identifiers and are not bound to MRTR state.
        assertTrue(McpMrtrState.verify(secret, state, "ui.perform", canonicalArgs, now + 1))
    }

    @Test fun bindsStateToPrincipalToolAndArguments() {
        assertFalse(McpMrtrState.verify("different-secret", state, "ui.perform", canonicalArgs, now + 1))
        assertFalse(McpMrtrState.verify(secret, state, "other-tool", canonicalArgs, now + 1))
        assertFalse(McpMrtrState.verify(secret, state, "ui.perform", """{"action":"back"}""", now + 1))
    }

    @Test fun rejectsExpiredTamperedAndMalformedState() {
        assertFalse(McpMrtrState.verify(secret, state, "ui.perform", canonicalArgs, now + McpMrtrState.TTL_MS + 1))
        assertFalse(McpMrtrState.verify(secret, state + "x", "ui.perform", canonicalArgs, now + 1))
        assertFalse(McpMrtrState.verify(secret, "not-a-state", "ui.perform", "{}", now + 1))
    }

    @Test fun extractsOpaqueNonceForOneTimeReplayGuard() {
        assertEquals("nonce-123", McpMrtrState.nonce(state))
        assertEquals(null, McpMrtrState.nonce("garbage"))
    }
}
''', encoding="utf-8")

build = ROOT / "app/build.gradle.kts"
replace_once(build, "        versionCode = 38", "        versionCode = 39", "NeXtep version code 39")
replace_once(build,
    '        versionName = "2.4.0-moto-g06-es-glass-panes43-productivity"',
    '        versionName = "2.4.1-moto-g06-es-glass-panes43-productivity"',
    "NeXtep version name 2.4.1")
module = ROOT / "app/src/main/resources/META-INF/xposed/module.prop"
replace_once(module, "version=2.4.0-moto-g06-es-glass-panes43-productivity", "version=2.4.1-moto-g06-es-glass-panes43-productivity", "Xposed module version")
replace_once(module, "versionCode=38", "versionCode=39", "Xposed module version code")
replace_once(server, '.put("version", "2.4.0")', '.put("version", "2.4.1")', "MCP server version")
print("PASS: MRTR requestState is retry-ID independent, HMAC-bound to operation, expiring and single-use.")
