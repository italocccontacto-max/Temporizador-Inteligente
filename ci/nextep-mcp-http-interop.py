#!/usr/bin/env python3
"""Make the NeXtep HTTP endpoint accept standard stateless MCP 2026-07-28 requests."""
from pathlib import Path

ROOT = Path("nextep-source")

POLICY = '''package io.github.lujinxin.nextep.productivity

/** Pure HTTP/MCP 2026-07-28 validation rules, independent of Android services. */
internal object McpProtocolPolicy {
    const val VERSION = "2026-07-28"
    const val HEADER_MISMATCH = -32020
    const val UNSUPPORTED_VERSION = -32022
    const val INVALID_REQUEST = -32600
    const val INVALID_PARAMS = -32602

    data class Violation(val httpStatus: Int, val code: Int, val message: String)

    /**
     * The protocol version and client capabilities are carried in request params._meta.
     * MCP does not define Mcp-Method or Mcp-Name HTTP headers; the JSON-RPC body is
     * authoritative. A version header, when a gateway adds one, is only cross-checked.
     */
    fun validate(
        headers: Map<String, String>,
        bodyProtocolVersion: String,
        hasClientCapabilities: Boolean,
    ): Violation? {
        if (bodyProtocolVersion.isBlank() || !hasClientCapabilities) {
            return Violation(400, INVALID_PARAMS,
                "Request params._meta must include io.modelcontextprotocol/protocolVersion and io.modelcontextprotocol/clientCapabilities.")
        }
        val headerVersion = headers["mcp-protocol-version"]
        if (headerVersion != null && headerVersion != bodyProtocolVersion) {
            return Violation(400, HEADER_MISMATCH,
                "MCP-Protocol-Version does not match params._meta.io.modelcontextprotocol/protocolVersion.")
        }
        if (bodyProtocolVersion != VERSION) {
            return Violation(400, UNSUPPORTED_VERSION,
                "Unsupported protocol version '$bodyProtocolVersion'. Supported versions: [$VERSION].")
        }
        return null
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

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class McpProtocolPolicyTest {
    @Test fun acceptsOfficialStatelessRequestWithoutPrivateHttpHeaders() {
        assertNull(McpProtocolPolicy.validate(
            emptyMap(), McpProtocolPolicy.VERSION, true,
        ))
    }

    @Test fun acceptsAnOptionalMatchingVersionHeader() {
        assertNull(McpProtocolPolicy.validate(
            mapOf("mcp-protocol-version" to McpProtocolPolicy.VERSION),
            McpProtocolPolicy.VERSION, true,
        ))
    }

    @Test fun rejectsAnOptionalVersionHeaderThatConflictsWithRequestMeta() {
        val error = McpProtocolPolicy.validate(
            mapOf("mcp-protocol-version" to "2025-11-25"),
            McpProtocolPolicy.VERSION, true,
        )
        assertEquals(McpProtocolPolicy.HEADER_MISMATCH, error?.code)
    }

    @Test fun rejectsTheRemovedInitializationHandshakeVersion() {
        val error = McpProtocolPolicy.validate(emptyMap(), "2025-11-25", true)
        assertEquals(McpProtocolPolicy.UNSUPPORTED_VERSION, error?.code)
        assertEquals(400, error?.httpStatus)
    }

    @Test fun rejectsMissingClientCapabilitiesOrProtocolVersion() {
        assertEquals(McpProtocolPolicy.INVALID_PARAMS,
            McpProtocolPolicy.validate(emptyMap(), McpProtocolPolicy.VERSION, false)?.code)
        assertEquals(McpProtocolPolicy.INVALID_PARAMS,
            McpProtocolPolicy.validate(emptyMap(), "", true)?.code)
    }

    @Test fun rejectsUntrustedOriginsAndAcceptsLocalOrigins() {
        assertEquals(false, McpProtocolPolicy.originAllowed("https://evil.example"))
        assertEquals(false, McpProtocolPolicy.originAllowed("http://localhost:9000"))
        assertEquals(true, McpProtocolPolicy.originAllowed("http://127.0.0.1:8765"))
        assertEquals(false, McpProtocolPolicy.originAllowed("http://localhost"))
        assertEquals(true, McpProtocolPolicy.originAllowed(null))
    }
}
'''

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text(encoding="utf-8")
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one anchor, found {count}")
    path.write_text(text.replace(old, new, 1), encoding="utf-8")

def main() -> None:
    service = ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpServerService.kt"
    old = '''            val expectedName = when (method) {
                "tools/call", "prompts/get" -> params.optString("name").takeIf { it.isNotBlank() }
                "resources/read" -> params.optString("uri").takeIf { it.isNotBlank() }
                else -> null
            }
            val violation = McpProtocolPolicy.validate(method, headers, protocolVersion, expectedName, capabilitiesPresent)
'''
    new = '''            val violation = McpProtocolPolicy.validate(headers, protocolVersion, capabilitiesPresent)
'''
    replace_once(service, old, new, "Remove non-standard Mcp-Method/Mcp-Name request gate")
    (ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpProtocolPolicy.kt").write_text(POLICY, encoding="utf-8")
    (ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity/McpProtocolPolicyTest.kt").write_text(TESTS, encoding="utf-8")
    print("PASS: MCP now validates per-request _meta, accepts standard JSON-RPC clients without private headers, and rejects only conflicting optional protocol-version headers.")

if __name__ == "__main__":
    main()
