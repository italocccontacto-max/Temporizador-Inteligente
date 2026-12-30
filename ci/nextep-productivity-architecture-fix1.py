#!/usr/bin/env python3
"""Exact compile corrections for the second-pass NeXtep architecture patch."""
from pathlib import Path

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one source anchor, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

def main() -> None:
    root = Path("nextep-source")
    home = root / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt"
    replace_once(
        home,
        "addView(widgetCanvas, ScrollView.LayoutParams(-1, -2))",
        "addView(widgetCanvas, FrameLayout.LayoutParams(-1, -2))",
        "Use valid FrameLayout layout params for widget canvas",
    )
    source = home.read_text(encoding="utf-8")
    marker = "    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()\n}\n"
    companion = (
        "    private fun dp(v: Int) = (v * resources.displayMetrics.density).toInt()\n"
        "\n"
        "    companion object {\n"
        '        const val EXTRA_OPEN_WIDGETS = "io.github.lujinxin.nextep.extra.OPEN_WIDGETS"\n'
        "    }\n"
        "}\n"
    )
    count = source.count(marker)
    if count != 1 or "const val EXTRA_OPEN_WIDGETS" in source:
        raise SystemExit("Declare widget-navigation intent constant: source anchor drift or duplicate constant.")
    home.write_text(source.replace(marker, companion, 1), encoding="utf-8")

    mcp = root / "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpServerService.kt"
    replace_once(
        mcp,
        "live.sortedBy { it.value as Long }",
        "live.entries.sortedBy { it.value as Long }",
        "Sort MRTR replay entries, not Map",
    )
    print("PASS: FrameLayout params, widget intent contract and MRTR Map-entry sorting fixed.")

if __name__ == "__main__":
    main()
