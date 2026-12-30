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
old_profile = '''    fun set(packageName: String, profile: Profile) {\n        require(packageName.isNotBlank())\n        prefs.edit()\n            .putString("''' + DOLLAR + '''{key(packageName)}.mode", profile.mode.name)\n            .putInt("''' + DOLLAR + '''{key(packageName)}.width", profile.widthDp.coerceIn(320, 1600))\n            .putInt("''' + DOLLAR + '''{key(packageName)}.height", profile.heightDp.coerceIn(320, 1600))\n            .apply()\n    }\n\n    fun clear(packageName: String) { prefs.edit().remove("''' + DOLLAR + '''{key(packageName)}.mode").remove("''' + DOLLAR + '''{key(packageName)}.width").remove("''' + DOLLAR + '''{key(packageName)}.height").apply() }\n\n    fun activityOptions(context: Context, packageName: String): android.os.Bundle? {\n        val profile = get(packageName)\n        if (profile.mode != Mode.FREEFORM) return null\n'''\nnew_profile = '''    fun set(appKey: String, profile: Profile) {\n        require(appKey.isNotBlank())\n        prefs.edit()\n            .putString("''' + DOLLAR + '''{key(appKey)}.mode", profile.mode.name)\n            .putInt("''' + DOLLAR + '''{key(appKey)}.width", profile.widthDp.coerceIn(320, 1600))\n            .putInt("''' + DOLLAR + '''{key(appKey)}.height", profile.heightDp.coerceIn(320, 1600))\n            .apply()\n    }\n\n    fun clear(appKey: String) { prefs.edit().remove("''' + DOLLAR + '''{key(appKey)}.mode").remove("''' + DOLLAR + '''{key(appKey)}.width").remove("''' + DOLLAR + '''{key(appKey)}.height").apply() }\n\n    fun activityOptions(context: Context, appKey: String): android.os.Bundle? {\n        val profile = get(appKey)\n        if (profile.mode == Mode.SYSTEM) return null\n'''\nreplace_once(
    "app/src/main/kotlin/io/github/lujinxin/nextep/productivity/AppLaunchProfileRepository.kt",
    old_profile,
    new_profile,
    "key stored profile by application identity",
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
    'import android.view.WindowManager\nimport android.view.View\nimport android.widget.Button\nimport android.widget.HorizontalScrollView\n',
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
    '''        val scroller = HorizontalScrollView(this).apply {\n            isHorizontalScrollBarEnabled = false\n            addView(row, HorizontalScrollView.LayoutParams(WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.MATCH_PARENT))\n        }\n        val availableWidth = (resources.displayMetrics.widthPixels - dp(24)).coerceAtLeast(dp(240))\n        val params = WindowManager.LayoutParams(availableWidth, dp(64), WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,\n            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,\n            PixelFormat.TRANSLUCENT).apply { gravity = Gravity.BOTTOM or Gravity.CENTER_HORIZONTAL; y = dp(24) }\n        runCatching { windowManager?.addView(scroller, params); panel = scroller; panelAttached = true }\n''',
    "constrain global dock width and allow scroll",
)

replace_once(
    "app/src/main/AndroidManifest.xml",
    '    <uses-permission android:name="android.permission.READ_MEDIA_AUDIO" />\n',
    '    <uses-permission android:name="android.permission.READ_MEDIA_AUDIO" />\n    <uses-permission android:name="android.permission.READ_MEDIA_VISUAL_USER_SELECTED" />\n',
    "declare selected media permission",
)

test_path = ROOT / "app/src/test/kotlin/io/github/lujinxin/nextep/productivity/ProductivityQueryParsingTest.kt"
test_path.parent.mkdir(parents=True, exist_ok=True)
test_path.write_text('''package io.github.lujinxin.nextep.productivity\n\nimport org.junit.Assert.assertEquals\nimport org.junit.Assert.assertNull\nimport org.junit.Test\n\nclass ProductivityQueryParsingTest {\n    @Test fun minutesConvertToSeconds() {\n        assertEquals(300, ProductivityQueryParsing.timerSeconds("temporizador 5 minutos"))\n        assertEquals(300, ProductivityQueryParsing.timerSeconds("timer 5 min"))\n    }\n\n    @Test fun hoursConvertToSeconds() {\n        assertEquals(3600, ProductivityQueryParsing.timerSeconds("temporizador 1 hora"))\n        assertEquals(7200, ProductivityQueryParsing.timerSeconds("timer 2h"))\n    }\n\n    @Test fun bareAndSecondDurationsRemainSeconds() {\n        assertEquals(5, ProductivityQueryParsing.timerSeconds("temporizador 5"))\n        assertEquals(30, ProductivityQueryParsing.timerSeconds("timer 30 segundos"))\n    }\n\n    @Test fun durationIsCappedAtOneDayWithoutOverflow() {\n        assertEquals(86400, ProductivityQueryParsing.timerSeconds("timer 25 horas"))\n        assertEquals(86400, ProductivityQueryParsing.timerSeconds("timer 9223372036854775807 horas"))\n    }\n\n    @Test fun invalidTimerInputIsRejected() {\n        assertNull(ProductivityQueryParsing.timerSeconds("temporizador cinco minutos"))\n        assertNull(ProductivityQueryParsing.timerSeconds("timer 5 bananas"))\n    }\n\n    @Test fun percentageIsNormalizedAsDivisionByOneHundred() {\n        assertEquals("10/100+5", ProductivityQueryParsing.normalizePercentages("10%+5"))\n        assertEquals("100*10/100", ProductivityQueryParsing.normalizePercentages("100*10 %"))\n    }\n}\n''', encoding="utf-8")
