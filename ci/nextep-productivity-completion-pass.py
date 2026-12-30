#!/usr/bin/env python3
"""Complete NeXtep MCP dispatch, notification event history, widget order and dock catalogue."""
from pathlib import Path
import os

ROOT = Path(os.environ.get("NEXTEP_SOURCE_DIR", "nextep-source"))
PKG = ROOT / "app/src/main/kotlin/io/github/lujinxin/nextep"
TEST = ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep"

def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact anchor, got {count} in {path}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")

mcp = PKG / "productivity/McpServerService.kt"
replace_once(mcp, '''            "ui.click_text" -> {
''', '''            "ui.inspect" -> {
                val svc = NeXtepProductivityAccessibilityService.instance
                    ?: return toolResult("Accessibility service is not enabled.", true)
                val maxNodes = args.optInt("maxNodes", 250).coerceIn(1, 500)
                val maxDepth = args.optInt("maxDepth", 28).coerceIn(1, 40)
                JSONArray().apply { svc.inspectTree(maxNodes, maxDepth).forEach { put(JSONObject(it)) } }
            }
            "ui.wait" -> {
                val svc = NeXtepProductivityAccessibilityService.instance
                    ?: return toolResult("Accessibility service is not enabled.", true)
                val target = args.optString("text").trim()
                if (target.isBlank() || target.length > 160) return toolResult("text must contain 1 to 160 characters.", true)
                val timeoutMs = args.optLong("timeoutMs", 5_000L).coerceIn(0L, 10_000L)
                JSONObject(svc.waitForText(target, timeoutMs))
            }
            "displays.list" -> displayList()
            "diagnostics.snapshot" -> diagnosticsSnapshot()
            "diagnostics.events.list" -> McpDiagnostics.events(this@McpServerService, args.optInt("limit", 100))
            "ui.click_text" -> {
''', "MCP required tool dispatch")
replace_once(mcp,
'''        put(JSONObject().put("uri", "nextep://ui/visible-text").put("name", "Visible UI text").put("mimeType", "application/json"))
''',
'''        put(JSONObject().put("uri", "nextep://ui/visible-text").put("name", "Visible UI text").put("mimeType", "application/json"))
        put(JSONObject().put("uri", "nextep://diagnostics/snapshot").put("name", "NeXtep diagnostics snapshot").put("mimeType", "application/json"))
        put(JSONObject().put("uri", "nextep://diagnostics/events").put("name", "NeXtep diagnostic events").put("mimeType", "application/json"))
''', "MCP diagnostics resources")
replace_once(mcp,
'''            "nextep://ui/visible-text" -> NeXtepProductivityAccessibilityService.instance?.readVisibleText()?.toString()
                ?: "Accessibility service is not enabled."
''',
'''            "nextep://ui/visible-text" -> NeXtepProductivityAccessibilityService.instance?.readVisibleText()?.toString()
                ?: "Accessibility service is not enabled."
            "nextep://diagnostics/snapshot" -> diagnosticsSnapshot().toString()
            "nextep://diagnostics/events" -> McpDiagnostics.events(this, 200).toString()
''', "MCP diagnostics resource readers")

history = PKG / "productivity/NotificationHistoryRepository.kt"
history.write_text(r'''package io.github.lujinxin.nextep.productivity

import android.content.ContentValues
import android.content.Context
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import android.service.notification.StatusBarNotification
import org.json.JSONArray
import java.security.MessageDigest

/** Opt-in, local notification lifecycle history. Disabled by default. */
class NotificationHistoryRepository(context: Context) {
    private val appContext = context.applicationContext
    private val prefs = appContext.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
    private val database by lazy { NotificationHistoryDatabase(appContext) }
    data class Entry(
        val packageName: String, val title: String, val body: String,
        val postedAt: Long, val removedAt: Long, val removalReason: Int,
        val ongoing: Boolean, val eventId: Long = 0L,
    )

    init { migrateLegacyRowsOnce() }
    @Synchronized fun isEnabled(): Boolean = prefs.getBoolean(KEY_ENABLED, false)
    @Synchronized fun setEnabled(enabled: Boolean) {
        prefs.edit().putBoolean(KEY_ENABLED, enabled).apply()
        McpDiagnostics.record(appContext, "notifications.history", if (enabled) "enabled" else "disabled")
    }
    fun recordPosted(sbn: StatusBarNotification) = record(sbn, removedAt = 0L, reason = 0)
    fun recordRemoved(sbn: StatusBarNotification, reason: Int = 0) =
        record(sbn, removedAt = System.currentTimeMillis(), reason = reason)

    @Synchronized private fun record(sbn: StatusBarNotification, removedAt: Long, reason: Int) {
        if (!isEnabled() || sbn.packageName == appContext.packageName) return
        runCatching {
            val keyHash = digest(sbn.key)
            val now = System.currentTimeMillis()
            val values = ContentValues().apply {
                put(COL_KEY_HASH, keyHash)
                put(COL_PACKAGE, sbn.packageName.take(200))
                put(COL_TITLE, sbn.notification.extras.getCharSequence(android.app.Notification.EXTRA_TITLE)?.toString().orEmpty().take(500))
                put(COL_BODY, (sbn.notification.extras.getCharSequence(android.app.Notification.EXTRA_BIG_TEXT)?.toString()
                    ?: sbn.notification.extras.getCharSequence(android.app.Notification.EXTRA_TEXT)?.toString().orEmpty()).take(1000))
                put(COL_POSTED, sbn.postTime.takeIf { it > 0L } ?: now)
                put(COL_REMOVED, removedAt)
                put(COL_REASON, reason)
                put(COL_ONGOING, if (sbn.isOngoing) 1 else 0)
            }
            val db = database.writableDatabase
            db.beginTransaction()
            try {
                val activeId = db.rawQuery(
                    "SELECT $COL_ID FROM $TABLE WHERE $COL_KEY_HASH=? AND $COL_REMOVED=0 ORDER BY $COL_ID DESC LIMIT 1",
                    arrayOf(keyHash),
                ).use { if (it.moveToFirst()) it.getLong(0) else null }
                when {
                    activeId != null -> db.update(TABLE, values, "$COL_ID=?", arrayOf(activeId.toString()))
                    removedAt == 0L -> db.insertOrThrow(TABLE, null, values)
                    // Ignore duplicate or out-of-order removal callbacks.
                }
                prune(db, now)
                db.setTransactionSuccessful()
            } finally { db.endTransaction() }
        }.onFailure { McpDiagnostics.record(appContext, "notifications.history", "write_failed=" + it.javaClass.simpleName) }
    }

    @Synchronized fun history(limit: Int = 1_000): List<Entry> {
        val cutoff = System.currentTimeMillis() - RETENTION_MS
        return runCatching {
            database.readableDatabase.query(
                TABLE, arrayOf(COL_ID, COL_PACKAGE, COL_TITLE, COL_BODY, COL_POSTED, COL_REMOVED, COL_REASON, COL_ONGOING),
                "$COL_POSTED>=?", arrayOf(cutoff.toString()), null, null,
                "$COL_POSTED DESC, $COL_ID DESC", limit.coerceIn(1, MAX_ROWS).toString(),
            ).use { cursor ->
                buildList {
                    while (cursor.moveToNext()) add(Entry(
                        packageName=cursor.getString(1).orEmpty(), title=cursor.getString(2).orEmpty(),
                        body=cursor.getString(3).orEmpty(), postedAt=cursor.getLong(4), removedAt=cursor.getLong(5),
                        removalReason=cursor.getInt(6), ongoing=cursor.getInt(7)!=0, eventId=cursor.getLong(0),
                    ))
                }
            }
        }.getOrDefault(emptyList())
    }

    @Synchronized fun clear() {
        runCatching { database.writableDatabase.delete(TABLE, null, null) }
        McpDiagnostics.record(appContext, "notifications.history", "cleared")
    }

    private fun migrateLegacyRowsOnce() {
        runCatching {
            val oldRows = runCatching { JSONArray(prefs.getString(KEY_ROWS, "[]") ?: "[]") }.getOrDefault(JSONArray())
            val db = database.writableDatabase
            db.beginTransaction()
            try {
                val migrated = db.rawQuery("SELECT 1 FROM $META_TABLE WHERE key=? LIMIT 1", arrayOf(META_LEGACY_IMPORTED)).use { it.moveToFirst() }
                if (!migrated) {
                    for (index in 0 until oldRows.length()) {
                        val row = oldRows.optJSONObject(index) ?: continue
                        val values = ContentValues().apply {
                            put(COL_KEY_HASH,row.optString("keyHash")); put(COL_PACKAGE,row.optString("packageName"))
                            put(COL_TITLE,row.optString("title")); put(COL_BODY,row.optString("body"))
                            put(COL_POSTED,row.optLong("postedAt")); put(COL_REMOVED,row.optLong("removedAt"))
                            put(COL_REASON,row.optInt("removalReason")); put(COL_ONGOING,if(row.optBoolean("ongoing")) 1 else 0)
                        }
                        db.insert(TABLE, null, values)
                    }
                    db.insertWithOnConflict(META_TABLE, null, ContentValues().apply {
                        put("key",META_LEGACY_IMPORTED); put("value","1")
                    }, SQLiteDatabase.CONFLICT_REPLACE)
                }
                prune(db, System.currentTimeMillis())
                db.setTransactionSuccessful()
            } finally { db.endTransaction() }
        }.onFailure { McpDiagnostics.record(appContext, "notifications.history", "migration_failed=" + it.javaClass.simpleName) }
    }

    private fun prune(db: SQLiteDatabase, now: Long) {
        db.delete(TABLE, "$COL_POSTED<?", arrayOf((now-RETENTION_MS).toString()))
        db.delete(TABLE, "$COL_ID NOT IN (SELECT $COL_ID FROM $TABLE ORDER BY $COL_POSTED DESC, $COL_ID DESC LIMIT ?)", arrayOf(MAX_ROWS.toString()))
    }
    private fun digest(value: String): String = MessageDigest.getInstance("SHA-256")
        .digest(value.toByteArray(Charsets.UTF_8)).joinToString("") { "%02x".format(it) }

    companion object {
        private const val PREFS="nextep_notification_history"
        private const val KEY_ENABLED="history_enabled"
        private const val KEY_ROWS="rows"
        private const val DB_NAME="nextep_notification_history.db"
        private const val TABLE="notification_events"
        private const val META_TABLE="history_meta"
        private const val META_LEGACY_IMPORTED="legacy_json_imported"
        private const val COL_ID="_id"; private const val COL_KEY_HASH="key_hash"
        private const val COL_PACKAGE="package_name"; private const val COL_TITLE="title"
        private const val COL_BODY="body"; private const val COL_POSTED="posted_at"
        private const val COL_REMOVED="removed_at"; private const val COL_REASON="removal_reason"
        private const val COL_ONGOING="ongoing"
        private const val MAX_ROWS=2_000
        private const val RETENTION_MS=90L*24*60*60*1_000
    }
    private class NotificationHistoryDatabase(context: Context) :
        SQLiteOpenHelper(context, DB_NAME, null, 1) {
        override fun onCreate(db: SQLiteDatabase) {
            db.execSQL("CREATE TABLE $TABLE ($COL_ID INTEGER PRIMARY KEY AUTOINCREMENT, $COL_KEY_HASH TEXT NOT NULL, $COL_PACKAGE TEXT NOT NULL, $COL_TITLE TEXT NOT NULL, $COL_BODY TEXT NOT NULL, $COL_POSTED INTEGER NOT NULL, $COL_REMOVED INTEGER NOT NULL DEFAULT 0, $COL_REASON INTEGER NOT NULL DEFAULT 0, $COL_ONGOING INTEGER NOT NULL DEFAULT 0)")
            db.execSQL("CREATE INDEX idx_notification_key_state ON $TABLE($COL_KEY_HASH, $COL_REMOVED, $COL_ID)")
            db.execSQL("CREATE INDEX idx_notification_posted ON $TABLE($COL_POSTED DESC, $COL_ID DESC)")
            db.execSQL("CREATE TABLE $META_TABLE (key TEXT PRIMARY KEY NOT NULL, value TEXT NOT NULL)")
        }
        override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) = Unit
    }
}
''', encoding="utf-8")

widgets = PKG / "productivity/WidgetWorkspaceController.kt"
replace_once(widgets,
    'val ids = prefs.getStringSet(KEY_IDS, emptySet()).orEmpty().mapNotNull(String::toIntOrNull).sortedBy { position(it).yDp }',
    'val ids = prefs.getStringSet(KEY_IDS, emptySet()).orEmpty().mapNotNull(String::toIntOrNull).sortedWith(compareBy<Int> { zOrder(it) }.thenBy { position(it).yDp })',
    "widget z-order render order")
replace_once(widgets,
    'setOnTouchListener { handle, event -> resizeTouch(id, card, handle, placement, info.minWidth, info.minHeight, event) }',
    'setOnTouchListener { handle, event -> resizeTouch(id, card, handle, placement, info.minResizeWidth.takeIf { it > 0 } ?: info.minWidth, info.minResizeHeight.takeIf { it > 0 } ?: info.minHeight, info.resizeMode, event) }',
    "provider resize constraints")
replace_once(widgets,
    'private fun resizeTouch(id: Int, card: View, handle: View, start: WidgetPlacement,\n        providerMinWidth: Int, providerMinHeight: Int, event: MotionEvent): Boolean {',
    'private fun resizeTouch(id: Int, card: View, handle: View, start: WidgetPlacement,\n        providerMinWidth: Int, providerMinHeight: Int, resizeMode: Int, event: MotionEvent): Boolean {',
    "resize method signature")
replace_once(widgets,
    '                handle.tag = floatArrayOf(event.rawX, event.rawY, start.widthDp.toFloat(), start.heightDp.toFloat())\n',
    '                raiseWidget(id, card)\n                handle.tag = floatArrayOf(event.rawX, event.rawY, start.widthDp.toFloat(), start.heightDp.toFloat())\n',
    "bring resized widget to front")
replace_once(widgets,
    '''                val next = WidgetPlacementPolicy.clamp(WidgetPlacementSpec(\n                    start.xDp, start.yDp,\n                    (values[2] + (event.rawX - values[0]) / density).toInt(),\n                    (values[3] + (event.rawY - values[1]) / density).toInt(),\n                ), widthDp, minWidthDp = max(160, providerMinWidth), minHeightDp = max(120, providerMinHeight))\n''',
    '''                val canResizeHorizontally = (resizeMode and AppWidgetProviderInfo.RESIZE_HORIZONTAL) != 0\n                val canResizeVertically = (resizeMode and AppWidgetProviderInfo.RESIZE_VERTICAL) != 0\n                val requestedWidth = if (canResizeHorizontally) (values[2] + (event.rawX - values[0]) / density).toInt() else start.widthDp\n                val requestedHeight = if (canResizeVertically) (values[3] + (event.rawY - values[1]) / density).toInt() else start.heightDp\n                val next = WidgetPlacementPolicy.clamp(WidgetPlacementSpec(\n                    start.xDp, start.yDp, requestedWidth, requestedHeight,\n                ), widthDp, minWidthDp = max(160, providerMinWidth), minHeightDp = max(120, providerMinHeight))\n''',
    "resize only provider-supported axes")
replace_once(widgets,
    '''                    val next = WidgetPlacementPolicy.clamp(WidgetPlacementSpec(\n                        start.xDp, start.yDp,\n                        (lp.width / activity.resources.displayMetrics.density).toInt(),\n                        (lp.height / activity.resources.displayMetrics.density).toInt(),\n                    ), widthDp, minWidthDp = max(160, providerMinWidth), minHeightDp = max(120, providerMinHeight)).toPlacement()\n''',
    '''                    val canResizeHorizontally = (resizeMode and AppWidgetProviderInfo.RESIZE_HORIZONTAL) != 0\n                    val canResizeVertically = (resizeMode and AppWidgetProviderInfo.RESIZE_VERTICAL) != 0\n                    val requestedWidth = if (canResizeHorizontally) (lp.width / activity.resources.displayMetrics.density).toInt() else start.widthDp\n                    val requestedHeight = if (canResizeVertically) (lp.height / activity.resources.displayMetrics.density).toInt() else start.heightDp\n                    val next = WidgetPlacementPolicy.clamp(WidgetPlacementSpec(\n                        start.xDp, start.yDp, requestedWidth, requestedHeight,\n                    ), widthDp, minWidthDp = max(160, providerMinWidth), minHeightDp = max(120, providerMinHeight)).toPlacement()\n''',
    "persist only provider-supported resize axes")
replace_once(widgets,
    '                card.bringToFront()\n                handle.tag = floatArrayOf(event.rawX, event.rawY, start.xDp.toFloat(), start.yDp.toFloat())',
    '                raiseWidget(id, card)\n                handle.tag = floatArrayOf(event.rawX, event.rawY, start.xDp.toFloat(), start.yDp.toFloat())',
    "persist drag stacking order")
replace_once(widgets,
    '    private fun position(id: Int): WidgetPlacement {\n',
    '''    private fun raiseWidget(id: Int, card: View) {\n        card.bringToFront()\n        val next = prefs.getLong(KEY_Z_COUNTER, 0L) + 1L\n        prefs.edit().putLong(KEY_Z_COUNTER, next).putLong("z_order_$id", next).apply()\n    }\n\n    private fun zOrder(id: Int): Long = prefs.getLong("z_order_$id", 0L)\n\n    private fun position(id: Int): WidgetPlacement {\n''',
    "widget z-order persistence helpers")
replace_once(widgets,
    '        prefs.edit().putStringSet(KEY_IDS, ids).remove("placement_$id").apply()',
    '        prefs.edit().putStringSet(KEY_IDS, ids).remove("placement_$id").remove("z_order_$id").apply()',
    "remove widget z-order metadata")
replace_once(widgets,
    '''        ids += id.toString()\n        prefs.edit().putStringSet(KEY_IDS, ids).apply()\n''',
    '''        if (ids.add(id.toString())) {\n            val next = prefs.getLong(KEY_Z_COUNTER, 0L) + 1L\n            prefs.edit().putStringSet(KEY_IDS, ids).putLong(KEY_Z_COUNTER, next).putLong("z_order_$id", next).apply()\n        }\n''',
    "widget initial z-order")
replace_once(widgets,
    '        private const val KEY_IDS = "widget_ids"',
    '        private const val KEY_IDS = "widget_ids"\n        private const val KEY_Z_COUNTER = "widget_z_counter"',
    "widget z-order preference key")

dock_policy = PKG / "systemui/GlobalSystemDockPolicy.kt"
replace_once(dock_policy, '    const val MAX_APPS = 36', '    const val MAX_APPS = Int.MAX_VALUE', "unbounded global dock app cap")
dock_test = TEST / "systemui/GlobalSystemDockPolicyTest.kt"
replace_once(dock_test,
    '''    @Test fun onlyInstalledCatalogueEntriesAreSelectedAndMaximumIsEnforced() {\n        val entries = (0 until 50).map { "app:$it" }\n        assertEquals(36, GlobalSystemDockPolicy.selectAppKeys(\n            favourites = listOf("not-installed"), recents = emptyList(), catalogue = entries,\n        ).size)\n        assertTrue(GlobalSystemDockPolicy.selectAppKeys(emptyList(), emptyList(), entries, 0).isEmpty())\n    }\n''',
    '''    @Test fun completeInstalledCatalogueIsNotTruncatedByAnArbitraryDockLimit() {\n        val entries = (0 until 250).map { "app:$it" }\n        assertEquals(250, GlobalSystemDockPolicy.selectAppKeys(\n            favourites = listOf("not-installed"), recents = emptyList(), catalogue = entries,\n        ).size)\n    }\n\n    @Test fun explicitPolicyLimitCanStillBeAppliedByAConstrainedSurface() {\n        val entries = (0 until 50).map { "app:$it" }\n        assertEquals(7, GlobalSystemDockPolicy.selectAppKeys(emptyList(), emptyList(), entries, 7).size)\n    }\n''', "global dock catalogue tests")

source = mcp.read_text(encoding="utf-8")
for name in ("ui.inspect", "ui.wait", "displays.list", "diagnostics.snapshot", "diagnostics.events.list"):
    if f'tool("{name}"' not in source or f'"{name}" ->' not in source:
        raise SystemExit(f"MCP tool {name} advertised without executable dispatcher")
build_file = ROOT / "app/build.gradle.kts"
replace_once(build_file, "        versionCode = 35", "        versionCode = 36", "NeXtep version code")
replace_once(build_file, '        versionName = "2.3.7-moto-g06-es-glass-panes43-productivity"', '        versionName = "2.3.8-moto-g06-es-glass-panes43-productivity"', "NeXtep version name")
module_prop = ROOT / "app/src/main/resources/META-INF/xposed/module.prop"
replace_once(module_prop, "version=2.3.7-moto-g06-es-glass-panes43-productivity", "version=2.3.8-moto-g06-es-glass-panes43-productivity", "Xposed module version")
replace_once(module_prop, "versionCode=35", "versionCode=36", "Xposed module version code")
replace_once(mcp, '.put("version", "2.3.7")', '.put("version", "2.3.8")', "MCP server version")
print("PASS: MCP tool dispatch, diagnostics resources, SQLite notification events, widget z-order and unlimited dock catalogue.")
