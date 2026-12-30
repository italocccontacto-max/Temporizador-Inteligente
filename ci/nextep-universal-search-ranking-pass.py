#!/usr/bin/env python3
"""Add accent-insensitive, prefix/subsequence/fuzzy search ranking and correct the as-built matrix."""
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

ranker = PKG / "SearchRankingPolicy.kt"
ranker.write_text(r'''package io.github.lujinxin.nextep.productivity

import java.text.Normalizer
import java.util.Locale

/** Deterministic local ranking; provider-level permissions and scan limits remain authoritative. */
internal object SearchRankingPolicy {
    fun normalize(value: String): String =
        MARKS.replace(Normalizer.normalize(value, Normalizer.Form.NFD), "")
            .lowercase(Locale.ROOT)
            .replace(NON_ALNUM, " ")
            .trim()
            .replace(MULTI_SPACE, " ")

    fun score(query: String, candidate: String): Int {
        val q = normalize(query)
        val c = normalize(candidate)
        if (q.isEmpty() || c.isEmpty() || q.length < 2) return 0
        if (q == c) return 1_000
        if (c.startsWith(q)) return 900 - (c.length - q.length).coerceAtMost(100)
        val queryTokens = q.split(' ').filter(String::isNotBlank)
        val candidateTokens = c.split(' ').filter(String::isNotBlank)
        if (queryTokens.isEmpty() || candidateTokens.isEmpty()) return 0
        if (queryTokens.size == 1) {
            val token = queryTokens.single()
            if (candidateTokens.any { it.startsWith(token) }) return 850
            val index = c.indexOf(q)
            if (index >= 0) return 760 - index.coerceAtMost(100)
            return candidateTokens.maxOfOrNull { tokenScore(token, it) } ?: 0
        }
        val scores = queryTokens.map { token ->
            candidateTokens.maxOfOrNull { tokenScore(token, it) } ?: 0
        }
        if (scores.any { it == 0 }) return 0
        return (scores.average().toInt() + 35).coerceAtMost(820)
    }

    fun score(query: String, title: String, detail: String, category: String): Int {
        val base = maxOf(score(query, title), score(query, detail))
        if (base == 0) return if (category == "web") 1 else 0
        val boost = when (category) {
            "calculator", "converter" -> 240
            "action" -> 180
            "app" -> 150
            "contact", "calendar", "shortcut" -> 90
            "file", "media" -> 70
            "plugin" -> 40
            "location" -> 20
            "web" -> -420
            else -> 0
        }
        return base + boost
    }

    fun <T> sort(query: String, values: List<T>, title: (T) -> String,
        detail: (T) -> String, category: (T) -> String): List<T> =
        values.withIndex()
            .map { item ->
                item.index to (score(query, title(item.value), detail(item.value), category(item.value)) to item.value)
            }
            .sortedWith(compareByDescending<Pair<Int, Pair<Int, T>>> { it.second.first }.thenBy { it.first })
            .map { it.second.second }

    private fun tokenScore(query: String, candidate: String): Int {
        if (query == candidate) return 1_000
        if (candidate.startsWith(query)) return 840 - (candidate.length - query.length).coerceAtMost(100)
        if (candidate.contains(query)) return 700 - candidate.indexOf(query).coerceAtMost(100)
        if (query.length >= 3 && isSubsequence(query, candidate)) {
            return 500 - (candidate.length - query.length).coerceAtMost(100)
        }
        if (query.length < 4 || candidate.length < 4) return 0
        val distance = damerauLevenshtein(query, candidate)
        val allowed = if (query.length <= 7) 1 else 2
        return if (distance in 1..allowed) 620 - distance * 100 else 0
    }

    private fun isSubsequence(query: String, candidate: String): Boolean {
        var position = 0
        for (character in candidate) {
            if (position < query.length && query[position] == character) position++
        }
        return position == query.length
    }

    private fun damerauLevenshtein(left: String, right: String): Int {
        if (kotlin.math.abs(left.length - right.length) > 2) return 3
        val distance = Array(left.length + 1) { IntArray(right.length + 1) }
        for (i in 0..left.length) distance[i][0] = i
        for (j in 0..right.length) distance[0][j] = j
        for (i in 1..left.length) for (j in 1..right.length) {
            val cost = if (left[i - 1] == right[j - 1]) 0 else 1
            var value = minOf(distance[i - 1][j] + 1, distance[i][j - 1] + 1, distance[i - 1][j - 1] + cost)
            if (i > 1 && j > 1 && left[i - 1] == right[j - 2] && left[i - 2] == right[j - 1]) {
                value = minOf(value, distance[i - 2][j - 2] + 1)
            }
            distance[i][j] = value
        }
        return distance[left.length][right.length]
    }

    private val MARKS = Regex("\\p{M}+")
    private val NON_ALNUM = Regex("[^\\p{L}\\p{N}]+")
    private val MULTI_SPACE = Regex("\\s+")
}
''', encoding="utf-8")

engine = PKG / "UniversalSearchEngine.kt"
replace_once(engine,
'''        runCatching { LauncherAppRepository(context).load(includeProfiles = true).asSequence()
            .filter { it.label.contains(query, true) || it.component.packageName.contains(query, true) }
            .take(50).forEach { app -> out += Result(app.label, app.component.packageName + if (app.isClone) " · clon" else "", "app", app.launchIntent()) }
        }
''',
'''        runCatching {
            LauncherAppRepository(context).load(includeProfiles = true)
                .map { app ->
                    val detail = app.component.packageName + if (app.isClone) " · clon" else ""
                    val relevance = maxOf(
                        SearchRankingPolicy.score(query, app.label),
                        SearchRankingPolicy.score(query, app.component.packageName),
                    )
                    Triple(app, detail, relevance)
                }
                .filter { it.third > 0 }
                .sortedWith(compareByDescending<Triple<LauncherAppRepository.AppEntry, String, Int>> { it.third }
                    .thenBy { it.first.label.lowercase(Locale.ROOT) })
                .take(50)
                .forEach { (app, detail, _) -> out += Result(app.label, detail, "app", app.launchIntent()) }
        }
''', "rank app and clone results")

old_return = '        return out.distinctBy { "' + "$" + '{it.category}:' + "$" + '{it.title}:' + "$" + '{it.detail}" }.take(200)\n'
new_return = '''        val unique = out.distinctBy { item -> item.category + ":" + item.title + ":" + item.detail }
        return SearchRankingPolicy.sort(query, unique, Result::title, Result::detail, Result::category).take(200)
'''
replace_once(engine, old_return, new_return, "globally rank search results")

tests = TEST / "SearchRankingPolicyTest.kt"
tests.write_text('''package io.github.lujinxin.nextep.productivity

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SearchRankingPolicyTest {
    @Test fun normalizesCaseDiacriticsAndWhitespace() {
        assertEquals("peru", SearchRankingPolicy.normalize("  PERÚ  "))
        assertEquals("san jose", SearchRankingPolicy.normalize("San José"))
    }

    @Test fun exactPrefixAndSubstringMatchesHaveDescendingRelevance() {
        val exact = SearchRankingPolicy.score("spotify", "Spotify")
        val prefix = SearchRankingPolicy.score("spot", "Spotify")
        val substring = SearchRankingPolicy.score("tify", "Spotify")
        assertTrue(exact > prefix)
        assertTrue(prefix > substring)
    }

    @Test fun toleratesSmallTypingErrorsWithoutBroadShortQueryMatches() {
        assertTrue(SearchRankingPolicy.score("spotfy", "Spotify") > 0)
        assertTrue(SearchRankingPolicy.score("whatsap", "WhatsApp") > 0)
        assertEquals(0, SearchRankingPolicy.score("xyzzq", "Gmail"))
        assertTrue(SearchRankingPolicy.score("sp", "Spotify") > 0)
        assertEquals(0, SearchRankingPolicy.score("s", "Spotify"))
    }

    @Test fun everyTermMustMatchForMultiWordQueries() {
        assertTrue(SearchRankingPolicy.score("google cal", "Google Calendar") > 0)
        assertEquals(0, SearchRankingPolicy.score("google camera", "Google Calendar"))
    }

    @Test fun appResultsRankAboveGenericWebFallbacks() {
        data class Item(val title: String, val detail: String, val category: String)
        val values = listOf(
            Item("Buscar Spotify en la web", "Google", "web"),
            Item("Spotify", "com.spotify.music", "app"),
        )
        val sorted = SearchRankingPolicy.sort("Spotify", values, Item::title, Item::detail, Item::category)
        assertEquals("Spotify", sorted.first().title)
        assertEquals("Buscar Spotify en la web", sorted.last().title)
    }
}
''', encoding="utf-8")

status = ROOT / "docs/PRODUCTIVITY_FEATURES_STATUS.md"
status.write_text('''# NeXtep — matriz de productividad (código 2.4.2)

Esta matriz separa las funciones presentes en el código de sus dependencias y límites. Compilar o pasar pruebas unitarias no certifica el comportamiento en un teléfono físico.

## Escritorio y Dock

| Área | Implementación en código | Dependencias y límites |
|---|---|---|
| HOME | DesktopHomeActivity | Debe seleccionarse manualmente como HOME predeterminado. |
| Dock global | GlobalSystemDockView creado desde NeXtepWindowController dentro de SystemUI | Requiere hook activo en com.android.systemui mediante LSPosed/Vector; no depende del permiso de superposición de la app. No sustituye SystemUI de forma independiente. |
| Catálogo del Dock | Catálogo desplazable de TopAppRepository.searchableApps | LauncherAppRepository enumera perfiles y clones cuando el fabricante los expone; puede haber restricciones por perfil/API OEM. |
| Controles del Dock | Inicio, búsqueda, widgets, notificaciones y ajustes; icono abre app; pulsación larga fija/quita favorito | No incluye gestor completo de tareas/ventanas ni vistas previas universales. |
| Escritorio HOME | AppWidgetHost integrado en DesktopHomeActivity; cajón de apps superpuesto al lienzo | La superficie sigue siendo la ventana HOME de una Activity, no un compositor de escritorio del sistema. |
| Widgets | Arrastre, posición, tamaño y orden z persistentes; resize sujeto al resizeMode y mínimos del proveedor | No fuerza redimensionado cuando un proveedor lo prohíbe. No convierte apps normales en ventanas libres. |
| Ventanas de apps | WorkspaceController y controladores de SystemUI | FREEFORM depende del soporte/configuración del firmware Motorola; no equivale a una experiencia universal en todos los Android. |

## Notificaciones

| Área | Implementación en código | Dependencias y límites |
|---|---|---|
| Notificaciones activas | NotificationListenerService y centro NeXtep | Requiere acceso explícito a notificaciones. |
| Historial de retiradas | SQLite local, opt-in desactivado por defecto, 90 días y máximo 2.000 ocurrencias; migración única del JSON anterior | Conserva texto/metadatos, fechas y motivo de retirada; no conserva PendingIntent ni permite reejecutar acciones antiguas. |
| Acciones | Todos los campos de texto y choices RemoteInput publicados por la notificación | La app destino puede publicar acciones incompletas, caducadas o no ejecutables. |
| Adjuntos RemoteInput | Selector Android por cada campo de datos; validación allowedDataTypes; addDataResultToIntent y ClipData con permiso de lectura | Android 8+ y tipos MIME declarados por la app notificante. Compatibilidad real pendiente de prueba con varias apps destino. |

## Búsqueda universal

| Fuente | Implementación | Permisos y límites |
|---|---|---|
| Apps, perfiles y clones | LauncherAppRepository, ranking exacto/prefijo/subcadena/subsecuencia/distancia de edición | Depende de perfiles visibles para Android/OEM. |
| Accesos directos | ShortcutSearchRepository | Android puede limitar los accesos directos a la app HOME. |
| Contactos | ContactsContract | READ_CONTACTS; consulta base sigue limitada por LIKE del proveedor antes del ranking. |
| Calendario | CalendarContract | READ_CALENDAR; prioriza eventos futuros y título. |
| Medios | MediaStore | READ_MEDIA y selección visual según versión Android. |
| Archivos | SAF en árboles elegidos explícitamente por usuario; BFS limitado a 20.000 nodos, profundidad 32 y 200 resultados | Respeta Scoped Storage; no ve carpetas no concedidas. |
| Plugins | Descubrimiento de proveedores externos compatibles | Cobertura depende de proveedores instalados. |
| Ranking | Normalización de mayúsculas/diacríticos; coincidencia exacta, prefijo, subcadena, subsecuencia y distancia de edición acotada; ranking estable por categoría | No equivale a toda la experiencia de Kvaesitso; las fuentes de contenido siguen condicionadas por permisos y consultas del proveedor. |
| Conversiones | Motor local con unidades registradas, SI/IEC y bits/bytes | No incluye cotización de divisas en tiempo real. |

## MCP

| Área | Implementación | Dependencias y límites |
|---|---|---|
| Transporte | HTTP POST en 127.0.0.1:8765/mcp, respuesta JSON o SSE por solicitud | Bearer token local propio; no equivale a OAuth 2.1 remoto. No se expone a la LAN. |
| Revisión | server/discover; sin initialize/initialized; _meta de versión/capacidades por solicitud; MCP-Protocol-Version, Mcp-Method y Mcp-Name validados contra el cuerpo | Se declara 2026-07-28; no se ha certificado con suite oficial ni con cliente externo en dispositivo. |
| Tools | apps.list, app.launch, windows.list, ui.inspect, ui.wait, displays.list, diagnostics.snapshot, diagnostics.events.list y el resto de tools/list | UI requiere AccessibilityService; algunas acciones requieren permisos Android o confirmación del usuario. |
| MRTR | requestState HMAC ligado a token, herramienta, digest de argumentos, expiración y nonce de un solo uso; reintento permite nuevo ID JSON-RPC | Pruebas unitarias de firma, cambio de ID, expiración, alteración y replay; pendiente cliente MCP real. |
| Subscripciones | subscriptions/listen con acuse SSE, cambios de recursos y keep-alive | Suscripción de recursos; no se anuncian listChanged para tools/prompts. |

## Estado de verificación

- Base auditada: 2.4.1, versionCode 39.
- 2.4.2 añade ranking global de búsqueda y esta matriz corregida; es candidata hasta que CI pase compilación, JUnit, verificación de artefacto, alineación y firma.
- Ninguna prueba unitaria sustituye validación física en Moto G06/G17 ni interoperabilidad MCP externa.
''', encoding="utf-8")

build = ROOT / "app/build.gradle.kts"
replace_once(build, "        versionCode = 39", "        versionCode = 40", "NeXtep version code 40")
replace_once(build,
    '        versionName = "2.4.1-moto-g06-es-glass-panes43-productivity"',
    '        versionName = "2.4.2-moto-g06-es-glass-panes43-productivity"',
    "NeXtep version name 2.4.2")
module = ROOT / "app/src/main/resources/META-INF/xposed/module.prop"
replace_once(module, "version=2.4.1-moto-g06-es-glass-panes43-productivity", "version=2.4.2-moto-g06-es-glass-panes43-productivity", "Xposed module version")
replace_once(module, "versionCode=39", "versionCode=40", "Xposed module version code")
mcp = PKG / "McpServerService.kt"
replace_once(mcp, '.put("version", "2.4.1")', '.put("version", "2.4.2")', "MCP server version")
print("PASS: universal search ranking and accurate as-built matrix updated; version 2.4.2.")
