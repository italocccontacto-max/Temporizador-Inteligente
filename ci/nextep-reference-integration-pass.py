#!/usr/bin/env python3
"""Verify and apply the complete reference-integration patch to the pinned NeXtep tree."""
from __future__ import annotations

import base64
import hashlib
import lzma
import os
import subprocess
from pathlib import Path

RECIPE = Path(__file__).resolve().parent
PARTS = RECIPE / "nextep-reference-integration.parts"
ROOT = Path(os.environ.get("NEXTEP_SOURCE_DIR", "nextep-source")).resolve()
EXPECTED_PATCH_SHA256 = "64ff2afbceef60564467ec260620a38df2ce6b3cc7972b10ddaf8d6895010cfb"
EXPECTED_PARTS = 5


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def run_git(*args: str) -> None:
    subprocess.run(["git", "-C", str(ROOT), *args], check=True)


part_files = sorted(PARTS.glob("part*.xz.b64"))
require(len(part_files) == EXPECTED_PARTS,
        f"Expected {EXPECTED_PARTS} patch payload parts, found {len(part_files)}")

encoded_parts = [path.read_text(encoding="ascii").strip() for path in part_files]
require(all(part and all(c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/=" for c in part)
            for part in encoded_parts), "A patch payload part is empty or contains invalid base64 characters")
encoded = "".join(encoded_parts)
require(len(encoded) == 51080, f"Encoded patch length mismatch: {len(encoded)}")

try:
    compressed = base64.b64decode(encoded, validate=True)
    patch = lzma.decompress(compressed)
except Exception as error:
    raise SystemExit(f"Unable to decode/decompress integration patch: {error}") from error

actual_sha = hashlib.sha256(patch).hexdigest()
require(actual_sha == EXPECTED_PATCH_SHA256,
        f"Patch SHA-256 mismatch: expected {EXPECTED_PATCH_SHA256}, got {actual_sha}")
require(patch.startswith(b"diff --git "), "Decoded payload is not a Git patch")

gradle = ROOT / "app/build.gradle.kts"
manifest = ROOT / "app/src/main/AndroidManifest.xml"
module_prop = ROOT / "app/src/main/resources/META-INF/xposed/module.prop"
require(gradle.is_file() and manifest.is_file() and module_prop.is_file(),
        "Pinned NeXtep source tree is incomplete")
require("versionCode = 40" in gradle.read_text(encoding="utf-8"),
        "Unexpected base version; refusing to apply a patch against a different NeXtep tree")

patch_file = Path("/tmp/nextep-reference-integration-2.5.0.patch")
patch_file.write_bytes(patch)
run_git("apply", "--check", str(patch_file))
run_git("apply", "--whitespace=error", str(patch_file))

# Kotlin 2.x rejects a bound extension/member reference when both symbols have
# the same name. Use an explicit lambda at this Cursor call site.
plugin_file = ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/ExternalSearchPluginRegistry.kt"
plugin_text = plugin_file.read_text(encoding="utf-8")
bad_cursor_ref = "?.let(cursor::getStringOrNull).orEmpty()"
good_cursor_ref = "?.let { index -> cursor.getStringOrNull(index) }.orEmpty()"
require(plugin_text.count(bad_cursor_ref) == 1, "Expected ambiguous Cursor extension reference was not found exactly once")
plugin_file.write_text(plugin_text.replace(bad_cursor_ref, good_cursor_ref), encoding="utf-8")

# JSONObject supports nullable values; reflect that accurately in the return
# type rather than forcing a nullable pagination cursor into Map<String, Any>.
accessibility_file = ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/NeXtepProductivityAccessibilityService.kt"
accessibility_text = accessibility_file.read_text(encoding="utf-8")
bad_map_signature = "fun readSnapshotText(snapshotId: String, elementHandle: String, offset: Int = 0, maxChars: Int = 500): Map<String, Any> {"
good_map_signature = "fun readSnapshotText(snapshotId: String, elementHandle: String, offset: Int = 0, maxChars: Int = 500): Map<String, Any?> {"
require(accessibility_text.count(bad_map_signature) == 1, "Expected snapshot text signature was not found exactly once")
accessibility_file.write_text(accessibility_text.replace(bad_map_signature, good_map_signature), encoding="utf-8")

run_git("diff", "--check")

# Keep the audit report outside the Git patch because the NeXtep upstream
# .gitignore intentionally excludes docs/*.md from patch generation.
report_source = RECIPE / "nextep-reference-integration.md"
report_destination = ROOT / "docs/REFERENCE_PROJECT_INTEGRATION.md"
require(report_source.is_file(), "Reference integration report source is missing")
report_destination.parent.mkdir(parents=True, exist_ok=True)
report_destination.write_text(report_source.read_text(encoding="utf-8"), encoding="utf-8")

gradle_text = gradle.read_text(encoding="utf-8")
module_text = module_prop.read_text(encoding="utf-8")
manifest_text = manifest.read_text(encoding="utf-8")
require('versionName = "2.5.0-moto-g06-reference-integration"' in gradle_text,
        "Version 2.5.0 name was not applied")
require("versionCode = 41" in gradle_text and "versionCode=41" in module_text,
        "Version 2.5.0 code was not applied to Gradle and Xposed metadata")
require("android.intent.category.HOME" in manifest_text,
        "Desktop HOME launcher category was not registered")
require("AppLaunchProfileRepository" in "\n".join(
    p.read_text(encoding="utf-8") for p in (ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity").glob("*.kt")),
        "Per-app launch profile repository was not installed")
require((ROOT / "docs/REFERENCE_PROJECT_INTEGRATION.md").is_file(),
        "Reference integration report is missing")
print(f"PASS: {len(part_files)} source-controlled payload parts decoded.")
print(f"PASS: patch SHA-256 {actual_sha}")
print("PASS: patch apply --check and git diff --check.")
print("PASS: NeXtep 2.5.0 / code 41 / HOME launcher / integration report verified.")
