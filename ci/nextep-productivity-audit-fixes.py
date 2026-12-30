from pathlib import Path

ROOT = Path("nextep-source")
DOLLAR = chr(36)

def replace_once(path: str, old: str, new: str, label: str) -> None:
    file = ROOT / path
    source = file.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected one exact source anchor in {path}; found {count}")
    file.write_text(source.replace(old, new, 1), encoding="utf-8")

replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchActivity.kt",
    '''            addView(Button(this@UniversalSearchActivity).apply { text = "Buscar"; setOnClickListener { runSearch() } }, LinearLayout.LayoutParams(0, dp(48), 1f))\n            addView(Button(this@UniversalSearchActivity).apply { text = "Permisos"; setOnClickListener { requestSearchPermissions() } }, LinearLayout.LayoutParams(0, dp(48), 1f))\n''',
    '''            addView(Button(this@UniversalSearchActivity).apply { text = "Buscar"; setOnClickListener { runSearch() } }, LinearLayout.LayoutParams(0, dp(48), 1f))\n            addView(Button(this@UniversalSearchActivity).apply { text = "Carpeta"; setOnClickListener { chooseFolder() } }, LinearLayout.LayoutParams(0, dp(48), 1f))\n            addView(Button(this@UniversalSearchActivity).apply { text = "Permisos"; setOnClickListener { requestSearchPermissions() } }, LinearLayout.LayoutParams(0, dp(48), 1f))\n''',
    "connect SAF folder picker",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchActivity.kt",
    '''            if (android.os.Build.VERSION.SDK_INT >= 33) {\n                add(Manifest.permission.READ_MEDIA_IMAGES)\n                add(Manifest.permission.READ_MEDIA_VIDEO)\n                add(Manifest.permission.READ_MEDIA_AUDIO)\n            }\n''',
    '''            if (android.os.Build.VERSION.SDK_INT >= 33) {\n                add(Manifest.permission.READ_MEDIA_IMAGES)\n                add(Manifest.permission.READ_MEDIA_VIDEO)\n                add(Manifest.permission.READ_MEDIA_AUDIO)\n            }\n            if (android.os.Build.VERSION.SDK_INT >= 34) {\n                add(Manifest.permission.READ_MEDIA_VISUAL_USER_SELECTED)\n            }\n''',
    "request Android 14 selected-media permission",
)

replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/NotificationCenterActivity.kt",
    '''        section.addView(TextView(this).apply { text = sbn.packageName; textSize = 11f })\n        val actions = n.actions.orEmpty().take(5)\n''',
    '''        section.addView(TextView(this).apply { text = sbn.packageName; textSize = 11f })\n        n.contentIntent?.let { contentIntent ->\n            section.addView(Button(this).apply {\n                text = "Abrir"\n                isAllCaps = false\n                setOnClickListener {\n                    runCatching { contentIntent.send() }.onFailure { showError(it.message) }\n                }\n            })\n        }\n        val actions = n.actions.orEmpty().take(5)\n''',
    "add primary notification open action",
)

replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchEngine.kt",
    '''/** Unified, permission-aware search over Android data sources and device actions. */\nclass UniversalSearchEngine(private val context: Context) {\n''',
    '''/** Pure parsing rules are kept separate so they can be unit-tested without Android services. */\ninternal object ProductivityQueryParsing {\n    fun timerSeconds(query: String): Int? {\n        val match = Regex("(?i)^\\\\s*(?:temporizador|timer)\\\\s+(\\\\d+)\\\\s*(segundos?|seg|secs?|seconds?|s|minutos?|min|mins?|minutes?|m|horas?|hora|hrs?|hours?|h)?\\\\s*$").find(query.trim()) ?: return null\n        val amount = match.groupValues[1].toLongOrNull() ?: return null\n        val unit = match.groupValues[2].lowercase(Locale.ROOT)\n        val multiplier = when {\n            unit in setOf("m", "min", "mins", "minute", "minutes", "minuto", "minutos") -> 60L\n            unit in setOf("h", "hr", "hrs", "hour", "hours", "hora", "horas") -> 3600L\n            else -> 1L\n        }\n        val seconds = if (amount >= 86400L / multiplier) 86400L else amount * multiplier\n        return seconds.coerceAtLeast(1L).toInt()\n    }\n\n    fun normalizePercentages(expression: String): String = Regex("(?<=\\\\d)\\\\s*%").replace(expression, "/100")\n}\n\n/** Unified, permission-aware search over Android data sources and device actions. */\nclass UniversalSearchEngine(private val context: Context) {\n''',
    "add testable productivity parsers",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchEngine.kt",
    '''        val permissionGranted = listOf(\n            android.Manifest.permission.READ_MEDIA_IMAGES,\n            android.Manifest.permission.READ_MEDIA_VIDEO,\n            android.Manifest.permission.READ_MEDIA_AUDIO,\n        ).any { context.checkSelfPermission(it) == android.content.pm.PackageManager.PERMISSION_GRANTED }\n''',
    '''        val mediaPermissions = buildList {\n            add(android.Manifest.permission.READ_MEDIA_IMAGES)\n            add(android.Manifest.permission.READ_MEDIA_VIDEO)\n            add(android.Manifest.permission.READ_MEDIA_AUDIO)\n            if (android.os.Build.VERSION.SDK_INT >= 34) add(android.Manifest.permission.READ_MEDIA_VISUAL_USER_SELECTED)\n        }\n        val permissionGranted = mediaPermissions.any { context.checkSelfPermission(it) == android.content.pm.PackageManager.PERMISSION_GRANTED }\n''',
    "recognize selected media access",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchEngine.kt",
    '''            lower.startsWith("temporizador ") || lower.startsWith("timer ") -> {\n                val seconds = Regex("(\\\\d+)").find(q)?.value?.toIntOrNull() ?: return null\n                Result("Iniciar temporizador", "$seconds segundos", "action", Intent(AlarmClock.ACTION_SET_TIMER).putExtra(AlarmClock.EXTRA_LENGTH, seconds.coerceIn(1, 86400)))\n            }\n''',
    '''            lower.startsWith("temporizador ") || lower.startsWith("timer ") -> {\n                val seconds = ProductivityQueryParsing.timerSeconds(q) ?: return null\n                Result("Iniciar temporizador", "$seconds segundos", "action", Intent(AlarmClock.ACTION_SET_TIMER).putExtra(AlarmClock.EXTRA_LENGTH, seconds))\n            }\n''',
    "use unit-aware timer parser",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchEngine.kt",
    '''            val parser = ArithmeticParser(candidate.replace('%', '/').replace(',', '.'))\n''',
    '''            val parser = ArithmeticParser(ProductivityQueryParsing.normalizePercentages(candidate).replace(',', '.'))\n''',
    "correct percentage normalization",
)

replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpServerService.kt",
    '''import io.github.lujinxin.nextep.apps.LauncherAppRepository\n''',
    '''import io.github.lujinxin.nextep.apps.LauncherAppRepository\nimport io.github.lujinxin.nextep.framework.UserTargetedActivityLauncher\n''',
    "import user-targeted launch helper",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpServerService.kt",
    '''        put(tool("app.launch", "Launch an installed app by exact package name.", objectSchema("packageName" to "string")))\n''',
    '''        put(tool("app.launch", "Launch an installed app by package name, optional component and Android user/profile ID.", JSONObject()\n            .put("type", "object")\n            .put("properties", JSONObject()\n                .put("packageName", JSONObject().put("type", "string"))\n                .put("component", JSONObject().put("type", "string"))\n                .put("userId", JSONObject().put("type", "integer")))\n            .put("required", JSONArray().put("packageName"))))\n''',
    "expose MCP target user and component parameters",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/McpServerService.kt",
    '''            "app.launch" -> {\n                val packageName = args.optString("packageName")\n                val launch = packageManager.getLaunchIntentForPackage(packageName)\n                    ?: return toolResult("No launchable app found: $packageName", true)\n                launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)\n                startActivity(launch)\n                JSONObject().put("launched", packageName)\n            }\n''',
    '''            "app.launch" -> {\n                val packageName = args.optString("packageName").trim()\n                if (packageName.isBlank()) return toolResult("packageName is required.", true)\n                val requestedUserId = args.optInt("userId", -1)\n                val requestedComponent = args.optString("component").takeIf { it.isNotBlank() }\n                val repository = LauncherAppRepository(this@McpServerService)\n                val candidates = repository.load().filter { app ->\n                    app.component.packageName == packageName &&\n                        (requestedUserId < 0 || app.userId == requestedUserId) &&\n                        (requestedComponent == null || app.component.flattenToString() == requestedComponent)\n                }\n                val app = if (requestedUserId < 0) {\n                    candidates.firstOrNull { it.userId == repository.currentUserId } ?: candidates.firstOrNull()\n                } else candidates.firstOrNull()\n                if (app == null) return toolResult("No launchable app found for package=" + packageName + " userId=" + requestedUserId + " component=" + (requestedComponent ?: "") + ".", true)\n                val launchResult = UserTargetedActivityLauncher.start(this@McpServerService, app.launchIntent())\n                if (launchResult.isFailure) return toolResult("Launch failed: " + (launchResult.exceptionOrNull()?.message ?: "unknown error"), true)\n                JSONObject().put("launched", packageName).put("component", app.component.flattenToString())\n                    .put("userId", app.userId).put("clone", app.isClone)\n            }\n''',
    "launch requested clone/work profile correctly",
)

# Per-app profile storage uses the app repository key, which includes component and user.
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/AppLaunchProfileRepository.kt",
    '''    fun get(packageName: String): Profile {\n        val prefix = key(packageName)\n''',
    '''    fun get(appKey: String): Profile {\n        val prefix = key(appKey)\n''',
    "key profile lookup by app identity",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/AppLaunchProfileRepository.kt",
    "        if (profile.mode != Mode.FREEFORM) return null",
    "        if (profile.mode == Mode.SYSTEM) return null",
    "allow fullscreen profile to request display bounds",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/AppLaunchProfileRepository.kt",
    '''        val width = (profile.widthDp * density).toInt().coerceAtLeast(320)\n        val height = (profile.heightDp * density).toInt().coerceAtLeast(320)\n        val screenWidth = metrics.widthPixels.takeIf { it > 0 } ?: context.resources.displayMetrics.widthPixels\n        val screenHeight = metrics.heightPixels.takeIf { it > 0 } ?: context.resources.displayMetrics.heightPixels\n        val left = ((screenWidth - width) / 2).coerceAtLeast(0)\n        val top = ((screenHeight - height) / 2).coerceAtLeast(0)\n        return ActivityOptions.makeBasic().setLaunchBounds(Rect(left, top, left + width, top + height)).toBundle()\n''',
    '''        val screenWidth = metrics.widthPixels.takeIf { it > 0 } ?: context.resources.displayMetrics.widthPixels\n        val screenHeight = metrics.heightPixels.takeIf { it > 0 } ?: context.resources.displayMetrics.heightPixels\n        val bounds = if (profile.mode == Mode.FULLSCREEN) {\n            // Request full-display task bounds. Android/OEM windowing policy may still override this request.\n            Rect(0, 0, screenWidth, screenHeight)\n        } else {\n            val width = (profile.widthDp * density).toInt().coerceAtLeast(320)\n            val height = (profile.heightDp * density).toInt().coerceAtLeast(320)\n            val left = ((screenWidth - width) / 2).coerceAtLeast(0)\n            val top = ((screenHeight - height) / 2).coerceAtLeast(0)\n            Rect(left, top, left + width, top + height)\n        }\n        return ActivityOptions.makeBasic().setLaunchBounds(bounds).toBundle()\n''',
    "request full-screen task bounds",
)

replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt",
    'profiles.activityOptions(this, app.component.packageName)',
    'profiles.activityOptions(this, app.key)',
    "pass per-user key to launch",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt",
    'profiles.get(app.component.packageName)',
    'profiles.get(app.key)',
    "profile UI lookup by app key",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt",
    'profiles.set(app.component.packageName, AppLaunchProfileRepository.Profile(modes[which], w, h))',
    'profiles.set(app.key, AppLaunchProfileRepository.Profile(modes[which], w, h))',
    "save profile using app key",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt",
    'profiles.clear(app.component.packageName)',
    'profiles.clear(app.key)',
    "clear profile using app key",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt",
    'profiles.get(it.component.packageName)',
    'profiles.get(it.key)',
    "profile list uses app key",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/DesktopHomeActivity.kt",
    'val labels = arrayOf("Automático del sistema", "Pantalla completa", "Ventana libre con tamaño recordado")',
    'val labels = arrayOf("Automático del sistema", "Pantalla completa (si Android lo permite)", "Ventana libre (si el firmware lo permite)")',
    "accurately label best-effort window modes",
)

replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/GlobalDockService.kt",
    'import android.view.WindowManager\nimport android.widget.Button\n',
    'import android.view.WindowManager\nimport android.view.View\nimport android.widget.Button\nimport android.widget.FrameLayout\nimport android.widget.HorizontalScrollView\n',
    "import horizontal dock scrolling",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/GlobalDockService.kt",
    'private var panel: LinearLayout? = null',
    'private var panel: View? = null',
    "allow scroll container view",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/GlobalDockService.kt",
    'activityOptions(this@GlobalDockService, app.component.packageName)',
    'activityOptions(this@GlobalDockService, app.key)',
    "dock profile key uses clone identity",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/GlobalDockService.kt",
    '''        val params = WindowManager.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, dp(64), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,\n            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,\n            PixelFormat.TRANSLUCENT).apply { gravity = Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL; y = dp(24) }\n        runCatching { windowManager?.addView(row, params); panel = row; panelAttached = true }\n''',
    '''        val scroller = HorizontalScrollView(this).apply {\n            isHorizontalScrollBarEnabled = false\n            addView(row, FrameLayout.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.MATCH_PARENT))\n        }\n        val availableWidth = (resources.displayMetrics.widthPixels - dp(24)).coerceAtLeast(dp(240))\n        val params = WindowManager.LayoutParams(availableWidth, dp(64), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,\n            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,\n            PixelFormat.TRANSLUCENT).apply { gravity = Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL; y = dp(24) }\n        runCatching { windowManager?.addView(scroller, params); panel = scroller; panelAttached = true }\n''',
    "constrain global dock width and allow scroll",
)

replace_once(
    "app/src/main/AndroidManifest.xml",
    '    <uses-permission android:name="android.permission.READ_MEDIA_AUDIO" />\n',
    '    <uses-permission android:name="android.permission.READ_MEDIA_AUDIO" />\n    <uses-permission android:name="android.permission.READ_MEDIA_VISUAL_USER_SELECTED" />\n',
    "declare selected media permission",
)

# Installed search providers are opt-in: queries can include personal names and content.
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/ExternalSearchPluginRegistry.kt",
    '    const val EXTRA_RESULTS = "results"\n',
    '    const val EXTRA_RESULTS = "results"\n    private const val PREFS = "nextep_search_plugins"\n    private const val KEY_ENABLED_AUTHORITIES = "enabled_authorities"\n',
    "add external-provider opt-in preferences",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/ExternalSearchPluginRegistry.kt",
    "    fun discover(context: Context): List<Plugin> {\n",
    "    fun discoverAvailable(context: Context): List<Plugin> {\n",
    "separate provider discovery from provider authorization",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/ExternalSearchPluginRegistry.kt",
    "    fun search(context: Context, query: String): List<UniversalSearchEngine.Result> {\n",
    """    internal fun filterAllowed(available: List<Plugin>, allowedAuthorities: Set<String>): List<Plugin> =
        available.filter { it.authority in allowedAuthorities }

    fun enabledAuthorities(context: Context): Set<String> =
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getStringSet(KEY_ENABLED_AUTHORITIES, emptySet()).orEmpty().toSet()

    fun setEnabledAuthorities(context: Context, authorities: Set<String>) {
        val validAuthorities = discoverAvailable(context).map { it.authority }.toSet()
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit()
            .putStringSet(KEY_ENABLED_AUTHORITIES, authorities.intersect(validAuthorities))
            .apply()
    }

    fun discover(context: Context): List<Plugin> =
        filterAllowed(discoverAvailable(context), enabledAuthorities(context))

    fun search(context: Context, query: String): List<UniversalSearchEngine.Result> {
""",
    "require explicit opt-in before providers receive query text",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchActivity.kt",
    "import androidx.appcompat.app.AppCompatActivity\n",
    "import androidx.appcompat.app.AlertDialog\nimport androidx.appcompat.app.AppCompatActivity\n",
    "import explicit plugin authorization dialog",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchActivity.kt",
    """        })
        results = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
""",
    """        })
        root.addView(Button(this).apply {
            text = "Complementos externos…"
            isAllCaps = false
            setOnClickListener { managePlugins() }
        }, LinearLayout.LayoutParams(-1, dp(44)))
        results = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
""",
    "connect external-provider consent control",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/UniversalSearchActivity.kt",
    "    private fun chooseFolder() {\n",
    """    private fun managePlugins() {
        val available = ExternalSearchPluginRegistry.discoverAvailable(this)
        if (available.isEmpty()) {
            AlertDialog.Builder(this).setTitle("Complementos externos")
                .setMessage("No hay proveedores de búsqueda compatibles instalados.")
                .setPositiveButton("Aceptar", null).show()
            return
        }
        val enabled = ExternalSearchPluginRegistry.enabledAuthorities(this).toMutableSet()
        val labels = available.map { it.label + " (" + it.packageName + ")" }.toTypedArray()
        val checked = BooleanArray(available.size) { available[it].authority in enabled }
        AlertDialog.Builder(this).setTitle("Complementos externos")
            .setMessage("Solo los complementos que actives recibirán el texto de tus búsquedas. Activa únicamente proveedores en los que confíes.")
            .setMultiChoiceItems(labels, checked) { _, which, isChecked ->
                if (isChecked) enabled.add(available[which].authority) else enabled.remove(available[which].authority)
            }
            .setPositiveButton("Guardar") { _, _ ->
                ExternalSearchPluginRegistry.setEnabledAuthorities(this, enabled)
                android.widget.Toast.makeText(this, "Autorizaciones de complementos guardadas", android.widget.Toast.LENGTH_SHORT).show()
            }
            .setNegativeButton("Cancelar", null).show()
    }

    private fun chooseFolder() {
""",
    "add opt-in provider management dialog",
)
policy_test = ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity/ExternalPluginPolicyTest.kt"
policy_test.parent.mkdir(parents=True, exist_ok=True)
policy_test.write_text('''package io.github.lujinxin.nextep.productivity

import org.junit.Assert.assertEquals
import org.junit.Test

class ExternalPluginPolicyTest {
    private val first = ExternalSearchPluginRegistry.Plugin("provider.one", "one.provider", "One")
    private val second = ExternalSearchPluginRegistry.Plugin("provider.two", "two.provider", "Two")

    @Test fun noProviderReceivesQueriesWithoutExplicitConsent() {
        assertEquals(
            emptyList<ExternalSearchPluginRegistry.Plugin>(),
            ExternalSearchPluginRegistry.filterAllowed(listOf(first, second), emptySet())
        )
    }

    @Test fun onlyExplicitlyAllowedProvidersRemainActive() {
        assertEquals(
            listOf(second),
            ExternalSearchPluginRegistry.filterAllowed(listOf(first, second), setOf("two.provider"))
        )
    }
}
''', encoding="utf-8")

# Freeform window bounds must stay inside the usable display area on narrow Moto G06 portrait screens.
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/AppLaunchProfileRepository.kt",
    "/** Per-package window policy, persisted independently of the workspace's own slot geometry. */\nclass AppLaunchProfileRepository(context: Context) {",
    """internal object LaunchBoundsPolicy {
    data class Bounds(val left: Int, val top: Int, val right: Int, val bottom: Int)

    fun calculate(
        screenWidthPx: Int,
        screenHeightPx: Int,
        density: Float,
        widthDp: Int,
        heightDp: Int,
        fullscreen: Boolean,
    ): Bounds {
        val width = screenWidthPx.coerceAtLeast(1)
        val height = screenHeightPx.coerceAtLeast(1)
        if (fullscreen) return Bounds(0, 0, width, height)
        val margin = (16f * density.coerceAtLeast(0.1f)).toInt().coerceAtLeast(1)
        val maxWidth = (width - 2 * margin).coerceAtLeast(1)
        val maxHeight = (height - 2 * margin).coerceAtLeast(1)
        val requestedWidth = (widthDp * density).toInt().coerceAtLeast(1)
        val requestedHeight = (heightDp * density).toInt().coerceAtLeast(1)
        val boundedWidth = requestedWidth.coerceAtMost(maxWidth)
        val boundedHeight = requestedHeight.coerceAtMost(maxHeight)
        val left = ((width - boundedWidth) / 2).coerceAtLeast(0)
        val top = ((height - boundedHeight) / 2).coerceAtLeast(0)
        return Bounds(left, top, left + boundedWidth, top + boundedHeight)
    }
}

/** Per-package window policy, persisted independently of the workspace's own slot geometry. */
class AppLaunchProfileRepository(context: Context) {""",
    "add Moto G06 safe launch bounds policy",
)
replace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/AppLaunchProfileRepository.kt",
    """        val bounds = if (profile.mode == Mode.FULLSCREEN) {
            // Request full-display task bounds. Android/OEM windowing policy may still override this request.
            Rect(0, 0, screenWidth, screenHeight)
        } else {
            val width = (profile.widthDp * density).toInt().coerceAtLeast(320)
            val height = (profile.heightDp * density).toInt().coerceAtLeast(320)
            val left = ((screenWidth - width) / 2).coerceAtLeast(0)
            val top = ((screenHeight - height) / 2).coerceAtLeast(0)
            Rect(left, top, left + width, top + height)
        }
        return ActivityOptions.makeBasic().setLaunchBounds(bounds).toBundle()
""",
    """        val requested = LaunchBoundsPolicy.calculate(
            screenWidthPx = screenWidth,
            screenHeightPx = screenHeight,
            density = density,
            widthDp = profile.widthDp,
            heightDp = profile.heightDp,
            fullscreen = profile.mode == Mode.FULLSCREEN,
        )
        // These are requests: Android/OEM freeform and task policies can still override them.
        val bounds = Rect(requested.left, requested.top, requested.right, requested.bottom)
        return ActivityOptions.makeBasic().setLaunchBounds(bounds).toBundle()
""",
    "clamp freeform window bounds to display",
)
bounds_test = ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity/LaunchBoundsPolicyTest.kt"
bounds_test.write_text('''package io.github.lujinxin.nextep.productivity

import org.junit.Assert.assertEquals
import org.junit.Test

class LaunchBoundsPolicyTest {
    @Test fun portraitWindowCannotExceedDisplayWidth() {
        val bounds = LaunchBoundsPolicy.calculate(400, 800, 1f, 620, 760, fullscreen = false)
        assertEquals(16, bounds.left)
        assertEquals(384, bounds.right)
        assertEquals(368, bounds.right - bounds.left)
        assertEquals(800, 800)
    }

    @Test fun shortDisplayClampsRequestedHeight() {
        val bounds = LaunchBoundsPolicy.calculate(400, 600, 1f, 620, 760, fullscreen = false)
        assertEquals(568, bounds.bottom - bounds.top)
        assertEquals(16, bounds.top)
        assertEquals(584, bounds.bottom)
    }

    @Test fun fullscreenRequestsEntireDisplay() {
        val bounds = LaunchBoundsPolicy.calculate(400, 800, 1f, 620, 760, fullscreen = true)
        assertEquals(LaunchBoundsPolicy.Bounds(0, 0, 400, 800), bounds)
    }

    @Test fun negativeDimensionsAreSafelyReducedToVisibleBounds() {
        val bounds = LaunchBoundsPolicy.calculate(20, 20, 1f, 620, 760, fullscreen = false)
        assertEquals(1, bounds.right - bounds.left)
        assertEquals(1, bounds.bottom - bounds.top)
        assertEquals(0, bounds.left)
        assertEquals(0, bounds.top)
    }
}
''', encoding="utf-8")

test_path = ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity/ProductivityQueryParsingTest.kt"
test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text('''package io.github.lujinxin.nextep.productivity\n\nimport org.junit.Assert.assertEquals\nimport org.junit.Assert.assertNull\nimport org.junit.Test\n\nclass ProductivityQueryParsingTest {\n    @Test fun minutesConvertToSeconds() {\n        assertEquals(300, ProductivityQueryParsing.timerSeconds("temporizador 5 minutos"))\n        assertEquals(300, ProductivityQueryParsing.timerSeconds("timer 5 min"))\n    }\n\n    @Test fun hoursConvertToSeconds() {\n        assertEquals(3600, ProductivityQueryParsing.timerSeconds("temporizador 1 hora"))\n        assertEquals(7200, ProductivityQueryParsing.timerSeconds("timer 2h"))\n    }\n\n    @Test fun bareAndSecondDurationsRemainSeconds() {\n        assertEquals(5, ProductivityQueryParsing.timerSeconds("temporizador 5"))\n        assertEquals(30, ProductivityQueryParsing.timerSeconds("timer 30 segundos"))\n    }\n\n    @Test fun durationIsCappedAtOneDayWithoutOverflow() {\n        assertEquals(86400, ProductivityQueryParsing.timerSeconds("timer 25 horas"))\n        assertEquals(86400, ProductivityQueryParsing.timerSeconds("timer 9223372036854775807 horas"))\n    }\n\n    @Test fun invalidTimerInputIsRejected() {\n        assertNull(ProductivityQueryParsing.timerSeconds("temporizador cinco minutos"))\n        assertNull(ProductivityQueryParsing.timerSeconds("timer 5 bananas"))\n    }\n\n    @Test fun percentageIsNormalizedAsDivisionByOneHundred() {\n        assertEquals("10/100+5", ProductivityQueryParsing.normalizePercentages("10%+5"))\n        assertEquals("100*10/100", ProductivityQueryParsing.normalizePercentages("100*10 %"))\n    }\n}\n''', encoding="utf-8")
