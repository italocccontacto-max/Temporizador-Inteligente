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
path.write_text(s, encoding="utf-8")
print("PASS: disambiguated EXIT_OFFSET_DP and infinite canvas gap without changing dp helper APIs.")
