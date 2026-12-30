#!/usr/bin/env python3
"""Resolve the SystemUI dock dp overload and integer pixel boundaries."""
from pathlib import Path

path = Path("nextep-source/app/src/main/kotlin/io/github/lujinxin/nextep/systemui/NeXtepWindowController.kt")
source = path.read_text(encoding="utf-8")

def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    source = source.replace(old, new, 1)

replace_once(
    '                    if (record.title == "NeXtepTopBar") -dp(EXIT_OFFSET_DP)\n'
    '                    else dp(EXIT_OFFSET_DP),',
    '                    if (record.title == "NeXtepTopBar") -EXIT_OFFSET_DP * context.resources.displayMetrics.density\n'
    '                    else EXIT_OFFSET_DP * context.resources.displayMetrics.density,',
    "exit animation offsets",
)
replace_once(
    '        infiniteGapPx.takeIf { it > 0 } ?: dp(10).toInt(),',
    '        infiniteGapPx.takeIf { it > 0 } ?: (10 * context.resources.displayMetrics.density).toInt(),',
    "infinite canvas gap",
)

# The dock pass introduced an Int-returning dp(Int) method, but the existing
# controller already has a Float-returning dp(Int). Kotlin cannot overload on
# return type; retain the original Float helper and cast only Int API inputs.
duplicate_helper = "    private fun dp(value: Int) = (value * context.resources.displayMetrics.density).toInt()\n"
if source.count(duplicate_helper) != 1:
    raise SystemExit("SystemUI dock duplicate dp(Int) helper anchor is missing or ambiguous")
source = source.replace(duplicate_helper, "", 1)

replace_once(
    "context.resources.displayMetrics.widthPixels, dp(24), dp(280),",
    "context.resources.displayMetrics.widthPixels, dp(24).toInt(), dp(280).toInt(),",
    "display resize width",
)
replace_once(
    "GlobalSystemDockPolicy.widthForDisplay(displayWidth, dp(24), dp(280)),",
    "GlobalSystemDockPolicy.widthForDisplay(displayWidth, dp(24).toInt(), dp(280).toInt()),",
    "initial dock width",
)
replace_once("            dp(70),", "            dp(70).toInt(),", "dock window height")
replace_once("            y = dp(14)", "            y = dp(14).toInt()", "dock vertical offset")

if source.count("private fun dp(value: Int)") != 1:
    raise SystemExit("NeXtepWindowController must contain exactly one dp(Int) helper")
path.write_text(source, encoding="utf-8")
print("PASS: single dp(Int) helper and explicit integer SystemUI window dimensions.")
