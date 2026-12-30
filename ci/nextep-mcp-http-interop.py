#!/usr/bin/env python3
"""Make the NeXtep HTTP endpoint conform to MCP 2026-07-28 stateless HTTP headers."""
from pathlib import Path

ROOT = Path("nextep-source")

POLICY = '''package io.github.lujinxin.nextep.productivity

import java.nio.charset.StandardCharsets
import java.util.Base64

/** Strict MCP 2026-07-28 HTTP request validation. */
internal object McpProtocolPolicy {
    const val VERSION = "2026-07-28"
    const val HEADER_MISMATCH = -32020
    const val UNSUPPORTED_VERSION = -32022
    const val INVALID_PARAMS = -32602

    data class Violation(val httpStatus: Int, val code: Int, val message: String)

    fun validate(
        method: String,
        headers: Map<String, String>,
        bodyProtocolVersion: String,
        bodyName: String?,
        hasClientCapabilities: Boolean,
    ): Violation? {
        if (bodyProtocolVersion.isBlank() || !hasClientCapabilities) {
            return Violation(400, INVALID_PARAMS,
                "Request params._meta must include io.modelcontextprotocol/protocolVersion and io.modelcontextprotocol/clientCapabilities.")
        }

        val headerVersion = headers["mcp-protocol-version"]
            ?: return mismatch("Missing required MCP-Protocol-Version header.")
        if (headerVersion != bodyProtocolVersion) {
            return mismatch("MCP-Protocol-Version does not match params._meta.io.modelcontextprotocol/protocolVersion.")
        }

        val headerMethod = headers["mcp-method"]
            ?: return mismatch("Missing required Mcp-Method header.")
        if (headerMethod != method) {
            return mismatch("Mcp-Method header does not match the JSON-RPC method.")
        }

        val requiresName = method == "tools/call" || method == "resources/read" || method == "prompts/get"
        if (requiresName) {
            if (bodyName.isNullOrBlank()) {
                return Violation(400, INVALID_PARAMS,
                    "The request method '$method' requires params.name or params.uri.")
            }
            val rawName = headers["mcp-name"]
                ?: return mismatch("Missing required Mcp-Name header for '$method'.")
            val decodedName = decodeHeaderValue(rawName)
                ?: return mismatch("Mcp-Name contains an invalid or unsafe header value.")
            if (decodedName != bodyName) {
                return mismatch("Mcp-Name header does not match params.name or params.uri.")
            }
        }

        if (bodyProtocolVersion != VERSION) {
            return Violation(400, UNSUPPORTED_VERSION,
                "Unsupported protocol version '$bodyProtocolVersion'. Supported versions: [$VERSION].")
        }
        return null
    }

    private fun mismatch(message: String) = Violation(400, HEADER_MISMATCH, message)

    /** Decode the specification's =?base64?...?= sentinel; reject unsafe raw values. */
    private fun decodeHeaderValue(raw: String): String? {
        if (raw.startsWith("=?base64?") && raw.endsWith("?=")) {
            val encoded = raw.substring(9, raw.length - 2)
            return runCatching {
                String(Base64.getDecoder().decode(encoded), StandardCharsets.UTF_8)
            }.getOrNull()
        }
        if (raw.any { it.code < 0x20 || it.code > 0x7e }) return null
        return raw
    }

    fun originAllowed(origin: String?): Boolean {
        if (origin.isNullOrBlank()) return true
        val parsed = runCatching { java.net.URI(origin) }.getOrNull() ?: return false
        val host = parsed.host?.lowercase() ?: return false
        return parsed.scheme.equals("http", ignoreCase = true) &&
            host in setOf("127.0.0.1", "localhost") &&
            parsed.port == 8765 &&
            parsed.rawUserInfo == null
    }
}
'''

TESTS = '''package io.github.lujinxin.nextep.productivity

import java.util.Base64
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class McpProtocolPolicyTest {
    private fun headers(method: String, name: String? = null, version: String = McpProtocolPolicy.VERSION) =
        mutableMapOf(
            "mcp-protocol-version" to version,
            "mcp-method" to method,
        ).apply { if (name != null) put("mcp-name", name) }

    @Test fun acceptsAValidStatelessToolsListRequestWithRequiredHeaders() {
        assertNull(McpProtocolPolicy.validate(
            "tools/list", headers("tools/list"), McpProtocolPolicy.VERSION, null, true,
        ))
    }

    @Test fun acceptsAValidToolsCallWithMatchingNameHeader() {
        assertNull(McpProtocolPolicy.validate(
            "tools/call", headers("tools/call", "apps.list"), McpProtocolPolicy.VERSION, "apps.list", true,
        ))
    }

    @Test fun acceptsBase64EncodedMcpNameValues() {
        val encoded = "=?base64?" + Base64.getEncoder().encodeToString("nextep://ui/visible-text".toByteArray()) + "?="
        assertNull(McpProtocolPolicy.validate(
            "resources/read", headers("resources/read", encoded), McpProtocolPolicy.VERSION,
            "nextep://ui/visible-text", true,
        ))
    }

    @Test fun rejectsMissingProtocolVersionHeader() {
        val values = headers("tools/list").toMutableMap().apply { remove("mcp-protocol-version") }
        assertEquals(McpProtocolPolicy.HEADER_MISMATCH,
            McpProtocolPolicy.validate("tools/list", values, McpProtocolPolicy.VERSION, null, true)?.code)
    }

    @Test fun rejectsMissingOrMismatchedMethodHeader() {
        val missing = headers("tools/list").toMutableMap().apply { remove("mcp-method") }
        assertEquals(McpProtocolPolicy.HEADER_MISMATCH,
            McpProtocolPolicy.validate("tools/list", missing, McpProtocolPolicy.VERSION, null, true)?.code)
        assertEquals(McpProtocolPolicy.HEADER_MISMATCH,
            McpProtocolPolicy.validate("tools/list", headers("resources/list"), McpProtocolPolicy.VERSION, null, true)?.code)
    }

    @Test fun rejectsMissingOrMismatchedNameHeader() {
        assertEquals(McpProtocolPolicy.HEADER_MISMATCH,
            McpProtocolPolicy.validate("tools/call", headers("tools/call"), McpProtocolPolicy.VERSION, "apps.list", true)?.code)
        assertEquals(McpProtocolPolicy.HEADER_MISMATCH,
            McpProtocolPolicy.validate("tools/call", headers("tools/call", "windows.list"), McpProtocolPolicy.VERSION, "apps.list", true)?.code)
    }

    @Test fun rejectsUnsupportedProtocolVersions() {
        assertEquals(McpProtocolPolicy.UNSUPPORTED_VERSION,
            McpProtocolPolicy.validate("tools/list", headers("tools/list", version = "2025-11-25"),
                "2025-11-25", null, true)?.code)
    }

    @Test fun rejectsMissingPerRequestCapabilitiesAndVersion() {
        assertEquals(McpProtocolPolicy.INVALID_PARAMS,
            McpProtocolPolicy.validate("tools/list", headers("tools/list"), McpProtocolPolicy.VERSION, null, false)?.code)
        assertEquals(McpProtocolPolicy.INVALID_PARAMS,
            McpProtocolPolicy.validate("tools/list", headers("tools/list"), "", null, true)?.code)
    }

    @Test fun rejectsUntrustedOriginsAndAcceptsLoopbackOrigins() {
        assertEquals(false, McpProtocolPolicy.originAllowed("https://evil.example"))
        assertEquals(false, McpProtocolPolicy.originAllowed("http://localhost:9000"))
        assertEquals(true, McpProtocolPolicy.originAllowed("http://127.0.0.1:8765"))
        assertEquals(false, McpProtocolPolicy.originAllowed("http://localhost"))
        assertEquals(true, McpProtocolPolicy.originAllowed(null))
    }
}
'''

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact anchor, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

def main() -> None:
    service = ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpServerService.kt"
    source = service.read_text(encoding="utf-8")
    old = '            val violation = McpProtocolPolicy.validate(headers, protocolVersion, capabilitiesPresent)\\n'
    new = '''            val expectedName = when (method) {
                "tools/call", "prompts/get" -> params.optString("name").takeIf { it.isNotBlank() }
                "resources/read" -> params.optString("uri").takeIf { it.isNotBlank() }
                else -> null
            }
            val violation = McpProtocolPolicy.validate(method, headers, protocolVersion, expectedName, capabilitiesPresent)
'''
    if source.count(old) == 1:
        service.write_text(source.replace(old, new, 1), encoding="utf-8")
    elif source.count("val expectedName = when (method)") == 1 and source.count(
        "McpProtocolPolicy.validate(method, headers, protocolVersion, expectedName, capabilitiesPresent)"
    ) == 1:
        # Earlier CI recipes may already have applied this exact transformation.
        pass
    else:
        raise SystemExit("MCP service is neither in the legacy nor the expected stateless validation state.")
    (ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpProtocolPolicy.kt").write_text(POLICY, encoding="utf-8")
    (ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity/McpProtocolPolicyTest.kt").write_text(TESTS, encoding="utf-8")
    print("PASS: idempotent MCP 2026-07-28 validation with protocol, method and applicable name headers.")

if __name__ == "__main__":
    main()
