#!/usr/bin/env python3
"""Resolve remaining ambiguous dp() overloads exposed by the SystemUI dock pass."""
from pathlib import Path

path = Path("nextep-source/app/src/main/kotlin/io/github/lujinxin/nextep/systemui/NeXtepWindowController.kt")
s = path.read_text(encoding="utf-8")
replacements = [
    (
        '                    if (record.title == "NeXtepTopBar") -dp(EXIT_OFFSET_DP)\n'
        '                    else dp(EXIT_OFFSET_DP),',
        '                    if (record.title == "NeXtepTopBar") -EXIT_OFFSET_DP * context.resources.displayMetrics.density\n'
        '                    else EXIT_OFFSET_DP * context.resources.displayMetrics.density,',
        "exit animation offsets",
    ),
    (
        '        infiniteGapPx.takeIf { it > 0 } ?: dp(10).toInt(),',
        '        infiniteGapPx.takeIf { it > 0 } ?: (10 * context.resources.displayMetrics.density).toInt(),',
        "infinite canvas gap",
    ),
]
for old, new, label in replacements:
    count = s.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor, found {count}")
    s = s.replace(old, new, 1)

# NeXtepWindowController already has a Float-returning dp(Int) helper used by
# animations and view properties. The SystemUI dock pass introduced a second
# dp(Int) helper returning Int, which Kotlin cannot overload by return type.
# Keep the original Float helper and make integer pixel boundaries explicit.
const duplicateHelper = "    private fun dp(value: Int) = (value * context.resources.displayMetrics.density).toInt()\\n";
const duplicateCount = s.split(duplicateHelper).length - 1;
if (duplicateCount !== 1) {
    throw new Error(`duplicate SystemUI dock dp(Int): expected exactly one, found ${duplicateCount}`);
}
s = s.replace(duplicateHelper, "");

for (const [before, after, label] of [
    ("context.resources.displayMetrics.widthPixels, dp(24), dp(280),",
     "context.resources.displayMetrics.widthPixels, dp(24).toInt(), dp(280).toInt(),", "display resize width"),
    ("GlobalSystemDockPolicy.widthForDisplay(displayWidth, dp(24), dp(280)),",
     "GlobalSystemDockPolicy.widthForDisplay(displayWidth, dp(24).toInt(), dp(280).toInt()),", "initial dock width"),
    ("            dp(70),",
     "            dp(70).toInt(),", "dock window height"),
    ("            y = dp(14)",
     "            y = dp(14).toInt()", "dock vertical offset"),
]) {
    const count = s.split(before).length - 1;
    if (count !== 1) throw new Error(`${label}: expected one source anchor, found ${count}`);
    s = s.replace(before, after);
}
if ((s.match(/private fun dp\\(value: Int\\)/g) || []).length !== 1) {
    throw new Error("NeXtepWindowController must expose exactly one dp(Int) helper");
}
path.write_text(s, encoding="utf-8")
print("PASS: disambiguated EXIT_OFFSET_DP and infinite canvas gap without changing dp helper APIs.")
