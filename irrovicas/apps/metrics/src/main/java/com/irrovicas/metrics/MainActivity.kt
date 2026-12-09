package com.irrovicas.metrics

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.room.*
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.preferencesDataStore
import com.irrovicas.contracts.CONTRACT_SCHEMA_VERSION
import com.irrovicas.contracts.EnforcementEventContract
import com.irrovicas.contracts.EnforcementEventType
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.first
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import java.util.UUID

@Entity(tableName = "metric_events")
data class MetricEvent(
    @PrimaryKey val id: String,
    val type: String,
    val summary: String,
    val occurredAt: Long,
    val demo: Boolean,
)

@Dao
interface MetricsDao {
    @Query("SELECT * FROM metric_events ORDER BY occurredAt DESC")
    fun observe(): Flow<List<MetricEvent>>
    @Insert(onConflict = OnConflictStrategy.IGNORE)
    suspend fun save(value: MetricEvent)
    @Query("DELETE FROM metric_events WHERE demo = 1")
    suspend fun clearDemo()
    @Query("DELETE FROM metric_events")
    suspend fun clearAll()
}

@Database(entities = [MetricEvent::class], version = 1, exportSchema = false)
abstract class MetricsDatabase : RoomDatabase() {
    abstract fun dao(): MetricsDao
    companion object {
        @Volatile private var instance: MetricsDatabase? = null
        fun get(context: Context): MetricsDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(context.applicationContext, MetricsDatabase::class.java, "metrics.db")
                .build().also { instance = it }
        }
    }
}

private val Context.metricsStore by preferencesDataStore("metrics_preferences")
private val LOCAL_COLLECTION = booleanPreferencesKey("local_collection_enabled")

private fun observeLocalCollection(context: Context): Flow<Boolean> =
    context.metricsStore.data.map { it[LOCAL_COLLECTION] ?: false }

/**
 * One-way receiver for BLOCKADE facts only. The permission is signature protected in BLOCKADE's
 * manifest, the package is explicit, and no event is written without the METRICS opt-in toggle.
 * No notification body, screen text, full URL, query string, or browser page title is accepted.
 */
class EnforcementEventReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != ACTION_ENFORCEMENT_EVENT) return
        val schema = intent.getIntExtra(EXTRA_SCHEMA_VERSION, -1)
        if (schema != CONTRACT_SCHEMA_VERSION) return

        val id = intent.getStringExtra(EXTRA_ID)?.takeIf { it.length in 1..100 } ?: return
        val type = runCatching {
            EnforcementEventType.valueOf(intent.getStringExtra(EXTRA_TYPE).orEmpty())
        }.getOrNull() ?: return
        val target = intent.getStringExtra(EXTRA_TARGET)?.takeIf { it.length in 1..253 } ?: return
        val occurredAt = intent.getLongExtra(EXTRA_OCCURRED_AT, 0L).takeIf { it > 0L } ?: return
        val contract = runCatching {
            EnforcementEventContract(
                schemaVersion = schema,
                id = id,
                type = type,
                target = target,
                occurredAtEpochMillis = occurredAt,
            )
        }.getOrNull() ?: return

        val pending = goAsync()
        CoroutineScope(SupervisorJob() + Dispatchers.IO).launch {
            try {
                val enabled = context.metricsStore.data.first()[LOCAL_COLLECTION] ?: false
                if (!enabled) return@launch
                MetricsDatabase.get(context).dao().save(
                    MetricEvent(
                        id = contract.id,
                        type = contract.type.name,
                        summary = contract.target,
                        occurredAt = contract.occurredAtEpochMillis,
                        demo = false,
                    ),
                )
            } finally {
                pending.finish()
            }
        }
    }

    companion object {
        const val ACTION_ENFORCEMENT_EVENT = "com.irrovicas.metrics.RECEIVE_ENFORCEMENT_EVENT"
        private const val EXTRA_SCHEMA_VERSION = "schemaVersion"
        private const val EXTRA_ID = "eventId"
        private const val EXTRA_TYPE = "eventType"
        private const val EXTRA_TARGET = "target"
        private const val EXTRA_OCCURRED_AT = "occurredAt"
    }
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MetricsScreen() }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MetricsScreen() {
    val context = LocalContext.current
    val db = remember { MetricsDatabase.get(context) }
    val scope = rememberCoroutineScope()
    var events by remember { mutableStateOf(emptyList<MetricEvent>()) }
    val enabled by observeLocalCollection(context).collectAsState(initial = false)
    LaunchedEffect(db) { db.dao().observe().collect { events = it } }
    val blocked = events.count {
        it.type in setOf("APP_BLOCKED", "NOTIFICATION_BLOCKED", "WEBSITE_BLOCKED", "CONTENT_BLOCKED")
    }

    Scaffold(topBar = { TopAppBar(title = { Text("IRROVICAS METRICS") }) }) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Text("Observabilidad y reportes", style = MaterialTheme.typography.headlineSmall)
                Text("METRICS observa y presenta eventos; no activa, edita ni elimina restricciones.")
            }
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(16.dp)) {
                        Text("Resumen local", style = MaterialTheme.typography.titleLarge)
                        Text("Eventos registrados: ${events.size}")
                        Text("Bloqueos registrados: $blocked")
                        Text("No hay sincronización remota ni acceso de terceros en esta entrega.")
                    }
                }
            }
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text("Privacidad local", style = MaterialTheme.typography.titleMedium)
                        Text("El registro está desactivado por defecto. Al activarlo, BLOCKADE puede enviar solo el tipo de evento, un ID y el paquete o dominio normalizado.")
                        Text("No se guardan títulos de notificaciones, texto de pantalla ni URLs completas.")
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("Permitir eventos locales de BLOCKADE y pruebas")
                            Switch(
                                checked = enabled,
                                onCheckedChange = { value ->
                                    scope.launch { context.metricsStore.edit { it[LOCAL_COLLECTION] = value } }
                                },
                            )
                        }
                    }
                }
            }
            item {
                Button(
                    enabled = enabled,
                    onClick = {
                        scope.launch {
                            db.dao().save(
                                MetricEvent(
                                    UUID.randomUUID().toString(),
                                    "APP_BLOCKED",
                                    "Evento de demostración; no procede del uso real del dispositivo.",
                                    System.currentTimeMillis(),
                                    true,
                                ),
                            )
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Añadir evento de demostración") }
            }
            item { Text("Historial local", style = MaterialTheme.typography.titleLarge) }
            if (events.isEmpty()) {
                item { Text("Todavía no hay eventos registrados.") }
            }
            items(events, key = { it.id }) { event ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text(event.type, style = MaterialTheme.typography.titleMedium)
                        Text(event.summary)
                        Text(if (event.demo) "DEMO" else "EVENTO LOCAL")
                    }
                }
            }
            item {
                OutlinedButton(
                    enabled = events.isNotEmpty(),
                    onClick = { scope.launch { db.dao().clearAll() } },
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Borrar todo el historial local") }
            }
        }
    }
}
