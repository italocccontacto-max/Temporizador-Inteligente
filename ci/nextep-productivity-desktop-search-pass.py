#!/usr/bin/env python3
"""Integrate the widget canvas into HOME and expand scoped universal search/conversions."""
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

def replace_region(path: Path, begin: str, end: str, replacement: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    if source.count(begin) != 1 or source.count(end) != 1:
        raise SystemExit(f"{label}: region boundaries are missing or ambiguous")
    start = source.index(begin)
    finish = source.index(end, start)
    if finish <= start:
        raise SystemExit(f"{label}: invalid region bounds")
    path.write_text(source[:start] + replacement + source[finish:], encoding="utf-8")

def replace_in_region(path: Path, begin: str, end: str, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    if source.count(begin) != 1 or source.count(end) != 1:
        raise SystemExit(f"{label}: region boundaries are missing or ambiguous")
    start = source.index(begin)
    finish = source.index(end, start)
    chunk = source[start:finish]
    if chunk.count(old) != 1:
        raise SystemExit(f"{label}: expected one exact anchor inside its function, found {chunk.count(old)}")
    path.write_text(source[:start] + chunk.replace(old, new, 1) + source[finish:], encoding="utf-8")

# HOME desktop: the live AppWidgetHost canvas stays mounted as the actual HOME
# surface. The applications list becomes an overlay drawer, never a replacement
# activity/screen that hides and unmounts the desktop canvas.
desktop = PKG / "DesktopHomeActivity.kt"
replace_once(desktop,
    'root.addView(TextView(this).apply { text = "Aplicaciones"; textSize = 18f; setTextColor(0xFFFFFFFF.toInt()); setPadding(0, dp(18), 0, dp(8)) })',
    'root.addView(TextView(this).apply { text = "Escritorio integrado"; textSize = 18f; setTextColor(0xFFFFFFFF.toInt()); setPadding(0, dp(18), 0, dp(8)) })',
    "HOME desktop heading")
replace_once(desktop,
'''        widgetScroll.visibility = View.GONE
        contentHost = FrameLayout(this).apply {
            addView(appsScroll, FrameLayout.LayoutParams(-1, -1))
            addView(widgetScroll, FrameLayout.LayoutParams(-1, -1))
        }
''',
'''        widgetScroll.visibility = View.VISIBLE
        appsScroll.setBackgroundColor(0xFF101116.toInt())
        appsScroll.elevation = dp(14).toFloat()
        contentHost = FrameLayout(this).apply {
            addView(widgetScroll, FrameLayout.LayoutParams(-1, -1))
            addView(appsScroll, FrameLayout.LayoutParams(-1, -1))
        }
''', "HOME single persistent desktop canvas")
replace_region(desktop, "    private fun showWidgets() {", "    @Deprecated(\"AppWidgetHost picker/configuration returns Android activity results\")",
'''    private fun showWidgets() {
        appsScroll.visibility = View.GONE
        widgetScroll.visibility = View.VISIBLE
        widgetController.render()
    }

    /** Applications are an overlay drawer over the still-mounted widget desktop. */
    private fun showApps() {
        widgetScroll.visibility = View.VISIBLE
        appsScroll.visibility = View.VISIBLE
        appsScroll.bringToFront()
    }

    override fun onBackPressed() {
        if (::appsScroll.isInitialized && appsScroll.visibility == View.VISIBLE) {
            appsScroll.visibility = View.GONE
            return
        }
        super.onBackPressed()
    }

''', "HOME canvas/drawer navigation")
replace_once(desktop,
'''    private fun launch(app: LauncherAppRepository.AppEntry) {
        runCatching {
''',
'''    private fun launch(app: LauncherAppRepository.AppEntry) {
        appsScroll.visibility = View.GONE
        widgetScroll.visibility = View.VISIBLE
        runCatching {
''', "close app drawer before launching application")

# Search breadth is expanded without removing Android permission boundaries or
# SAF access controls. SAF traversal uses bounded BFS across every saved tree.
search = PKG / "UniversalSearchEngine.kt"
replace_once(search,
    'LauncherAppRepository(context).load().asSequence()',
    'LauncherAppRepository(context).load(includeProfiles = true).asSequence()',
    "include work and cloned application profiles")
replace_once(search, '.take(12).forEach { app ->', '.take(50).forEach { app ->', "app search result cap")
replace_in_region(search, "    private fun queryContacts(query: String, out: MutableList<Result>) {", "    private fun findContactPhone(contactId: Long): String?", 'while (c.moveToNext() && count++ < 8) {', 'while (c.moveToNext() && count++ < 50) {', "contact result cap")
replace_in_region(search, "    private fun queryCalendar(query: String, out: MutableList<Result>) {", "    private fun queryMedia(query: String, out: MutableList<Result>) {", 'while (c.moveToNext() && count++ < 8) {', 'while (c.moveToNext() && count++ < 40) {', "calendar result cap")
replace_in_region(search, "    private fun queryMedia(query: String, out: MutableList<Result>) {", "    private fun queryDocumentTree(query: String, out: MutableList<Result>) {", 'while (c.moveToNext() && count++ < 8) {', 'while (c.moveToNext() && count++ < 50) {', "media result cap")
replace_once(search, '.take(60)', '.take(200)', "universal result cap")
replace_region(search,
    "    private fun queryDocumentTree(query: String, out: MutableList<Result>) {",
    "    private fun actionSuggestion(query: String): Result? {",
'''    private fun queryDocumentTree(query: String, out: MutableList<Result>) {
        val prefs = context.getSharedPreferences("nextep_search_files", Context.MODE_PRIVATE)
        val trees = buildList {
            addAll(runCatching { prefs.getStringSet("tree_uris", emptySet()).orEmpty() }.getOrDefault(emptySet()))
            prefs.getString("tree_uri", null)?.let { add(it) }
        }.distinct()
        if (trees.isEmpty()) return
        val visited = HashSet<String>()
        var fileMatches = out.count { it.category == "file" }
        for (encodedTree in trees) {
            if (visited.size >= MAX_DOCUMENT_SCAN_NODES || fileMatches >= MAX_DOCUMENT_RESULTS) break
            runCatching {
                val tree = Uri.parse(encodedTree)
                val rootId = android.provider.DocumentsContract.getTreeDocumentId(tree)
                val queue = java.util.ArrayDeque<Pair<String, Int>>()
                queue.addLast(rootId to 0)
                while (queue.isNotEmpty() && visited.size < MAX_DOCUMENT_SCAN_NODES && fileMatches < MAX_DOCUMENT_RESULTS) {
                    val (parentId, depth) = queue.removeFirst()
                    if (depth > MAX_DOCUMENT_DEPTH) continue
                    val children = android.provider.DocumentsContract.buildChildDocumentsUriUsingTree(tree, parentId)
                    context.contentResolver.query(children,
                        arrayOf(
                            android.provider.DocumentsContract.Document.COLUMN_DOCUMENT_ID,
                            android.provider.DocumentsContract.Document.COLUMN_DISPLAY_NAME,
                            android.provider.DocumentsContract.Document.COLUMN_MIME_TYPE,
                        ), null, null,
                        android.provider.DocumentsContract.Document.COLUMN_DISPLAY_NAME + " COLLATE NOCASE")?.use { cursor ->
                        while (cursor.moveToNext() && visited.size < MAX_DOCUMENT_SCAN_NODES && fileMatches < MAX_DOCUMENT_RESULTS) {
                            val id = cursor.getString(0) ?: continue
                            if (!visited.add(encodedTree + "::" + id)) continue
                            val name = cursor.getString(1).orEmpty()
                            val mime = cursor.getString(2) ?: "application/octet-stream"
                            if (mime == android.provider.DocumentsContract.Document.MIME_TYPE_DIR) {
                                if (depth < MAX_DOCUMENT_DEPTH) queue.addLast(id to depth + 1)
                            } else if (name.contains(query, ignoreCase = true)) {
                                val item = android.provider.DocumentsContract.buildDocumentUriUsingTree(tree, id)
                                out += Result(name, mime, "file", Intent(Intent.ACTION_VIEW)
                                    .setDataAndType(item, mime)
                                    .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION))
                                fileMatches++
                            }
                        }
                    }
                }
            }
        }
    }

''', "multi-root bounded SAF breadth-first traversal")
replace_once(search,
'''    private object ContentUrisCompat { fun eventUri(id: Long) = Uri.withAppendedPath(CalendarContract.Events.CONTENT_URI, id.toString()) }
''',
'''    private object ContentUrisCompat { fun eventUri(id: Long) = Uri.withAppendedPath(CalendarContract.Events.CONTENT_URI, id.toString()) }

    private companion object {
        const val MAX_DOCUMENT_SCAN_NODES = 20_000
        const val MAX_DOCUMENT_DEPTH = 32
        const val MAX_DOCUMENT_RESULTS = 200
    }
''', "bounded SAF traversal constants")

# The picker accumulates persistable tree grants instead of replacing the one
# saved location. The search engine remains restricted to those user-selected roots.
searchActivity = PKG / "UniversalSearchActivity.kt"
replace_once(searchActivity,
    'addView(Button(this@UniversalSearchActivity).apply { text = "Carpeta"; setOnClickListener { chooseFolder() } }, LinearLayout.LayoutParams(0, dp(48), 1f))',
    'addView(Button(this@UniversalSearchActivity).apply { text = "Añadir carpeta"; setOnClickListener { chooseFolder() } }, LinearLayout.LayoutParams(0, dp(48), 1f))',
    "SAF picker label")
replace_once(searchActivity,
'''            contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            getSharedPreferences("nextep_search_files", MODE_PRIVATE).edit().putString("tree_uri", uri.toString()).apply()
            runSearch()
''',
'''            contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            val prefs = getSharedPreferences("nextep_search_files", MODE_PRIVATE)
            val savedTrees = prefs.getStringSet("tree_uris", emptySet()).orEmpty().toMutableSet()
            savedTrees.add(uri.toString())
            // Keep the former single-tree key readable for installations upgraded in place.
            prefs.edit().putStringSet("tree_uris", savedTrees).apply()
            runSearch()
''', "persist multiple explicitly selected SAF roots")

# Data-size conversions are case-sensitive by specification: b = bit and B = byte.
# Decimal SI prefixes and binary IEC prefixes are represented separately.
conversion = PKG / "UnitConversionEngine.kt"
replace_once(conversion,
'''        val fromKey = normalize(match.groupValues[2])
        val toKey = normalize(match.groupValues[3])
        val from = units[fromKey] ?: return null
        val to = units[toKey] ?: return null
''',
'''        val fromRaw = match.groupValues[2]
        val toRaw = match.groupValues[3]
        val fromKey = normalize(fromRaw)
        val toKey = normalize(toRaw)
        val from = resolveUnit(fromRaw) ?: return null
        val to = resolveUnit(toRaw) ?: return null
''', "case-aware unit resolution")
replace_once(conversion,
'''    private fun formatNumber(value: Double): String {
''',
'''    private fun resolveUnit(raw: String): UnitDef? {
        val token = raw.trim()
        val data = when (token) {
            "b", "bit", "bits" -> 0.125 to "b"
            "B", "byte", "bytes" -> 1.0 to "B"
            "kb", "kbit", "kilobit", "kilobits" -> 125.0 to "kb"
            "kB", "KB", "kbyte", "kilobyte", "kilobytes" -> 1_000.0 to "kB"
            "Mb", "mbit", "megabit", "megabits" -> 125_000.0 to "Mb"
            "MB", "Mbyte", "megabyte", "megabytes" -> 1_000_000.0 to "MB"
            "Gb", "gbit", "gigabit", "gigabits" -> 125_000_000.0 to "Gb"
            "GB", "Gbyte", "gigabyte", "gigabytes" -> 1_000_000_000.0 to "GB"
            "Tb", "tbit", "terabit", "terabits" -> 125_000_000_000.0 to "Tb"
            "TB", "Tbyte", "terabyte", "terabytes" -> 1_000_000_000_000.0 to "TB"
            "Kib" -> 128.0 to "Kib"
            "KiB" -> 1_024.0 to "KiB"
            "Mib" -> 131_072.0 to "Mib"
            "MiB" -> 1_048_576.0 to "MiB"
            "Gib" -> 134_217_728.0 to "Gib"
            "GiB" -> 1_073_741_824.0 to "GiB"
            "Tib" -> 137_438_953_472.0 to "Tib"
            "TiB" -> 1_099_511_627_776.0 to "TiB"
            else -> null
        }
        if (data != null) return UnitDef("data", data.first, label = data.second)
        return units[normalize(token)]
    }

    private fun formatNumber(value: Double): String {
''', "case-aware SI/IEC data units")
tests = TEST / "UnitConversionEngineTest.kt"
replace_once(tests,
'''    @Test fun supportsDataAndEnergy() {
        assertEquals("1.0 GB = 1000.0 MB", UnitConversionEngine.convert("1 GB a MB"))
        assertEquals("1.0 kWh = 3600.0 kJ", UnitConversionEngine.convert("1 kWh a kJ"))
    }
''',
'''    @Test fun supportsDataAndEnergy() {
        assertEquals("1.0 GB = 1000.0 MB", UnitConversionEngine.convert("1 GB a MB"))
        assertEquals("1.0 kWh = 3600.0 kJ", UnitConversionEngine.convert("1 kWh a kJ"))
    }

    @Test fun distinguishesBitsBytesAndDecimalPrefixes() {
        assertEquals("1.0 B = 8.0 b", UnitConversionEngine.convert("1 B a b"))
        assertEquals("1.0 kb = 1000.0 b", UnitConversionEngine.convert("1 kb a b"))
        assertEquals("8.0 Mb = 1.0 MB", UnitConversionEngine.convert("8 Mb a MB"))
        assertEquals("1.0 GB = 8.0 Gb", UnitConversionEngine.convert("1 GB a Gb"))
    }

    @Test fun distinguishesBinaryIecPrefixes() {
        assertEquals("1.0 KiB = 1024.0 B", UnitConversionEngine.convert("1 KiB a B"))
        assertEquals("8.0 Mib = 1.0 MiB", UnitConversionEngine.convert("8 Mib a MiB"))
        assertEquals("1.0 GiB = 8.0 Gib", UnitConversionEngine.convert("1 GiB a Gib"))
    }
''', "bit/byte and IEC conversion tests")

# Version the actual product after all three productivity layers are applied.
build = ROOT / "app/build.gradle.kts"
replace_once(build, "        versionCode = 36", "        versionCode = 37", "NeXtep version code 37")
replace_once(build,
    '        versionName = "2.3.8-moto-g06-es-glass-panes43-productivity"',
    '        versionName = "2.3.9-moto-g06-es-glass-panes43-productivity"',
    "NeXtep version name 2.3.9")
module = ROOT / "app/src/main/resources/META-INF/xposed/module.prop"
replace_once(module, "version=2.3.8-moto-g06-es-glass-panes43-productivity", "version=2.3.9-moto-g06-es-glass-panes43-productivity", "Xposed module version")
replace_once(module, "versionCode=36", "versionCode=37", "Xposed module version code")
mcp = PKG / "McpServerService.kt"
replace_once(mcp, '.put("version", "2.3.8")', '.put("version", "2.3.9")', "MCP server version")

source = desktop.read_text(encoding="utf-8")
if "widgetScroll.visibility = View.VISIBLE" not in source or "appsScroll.bringToFront()" not in source:
    raise SystemExit("HOME desktop must retain the widget canvas and expose an app drawer overlay")
searchSource = search.read_text(encoding="utf-8")
if "MAX_DOCUMENT_SCAN_NODES = 20_000" not in searchSource or "MAX_DOCUMENT_RESULTS = 200" not in searchSource:
    raise SystemExit("SAF search safety bounds are missing")
if "load(includeProfiles = true)" not in searchSource:
    raise SystemExit("Universal Search must include Android profile/clone applications")
print("PASS: integrated HOME widget canvas, persistent multi-root SAF search, expanded indexed results and case-aware SI/IEC conversions.")
