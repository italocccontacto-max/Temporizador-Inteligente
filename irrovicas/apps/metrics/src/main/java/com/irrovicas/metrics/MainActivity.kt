package com.irrovicas.metrics

import android.content.Context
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
import kotlinx.coroutines.flow.Flow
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
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun save(value: MetricEvent)
    @Query("DELETE FROM metric_events WHERE demo = 1")
    suspend fun clearDemo()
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
    val blocked = events.count { it.type == "APP_BLOCKED" }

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
                        Text("Bloqueos registrados: ${blocked}")
                    }
                }
            }
            item {
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text("Privacidad local", style = MaterialTheme.typography.titleMedium)
                        Text("No hay nube ni acceso de terceros en Foundation. El registro está desactivado por defecto.")
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("Permitir eventos de demostración")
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
            items(events, key = { it.id }) { event ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text(event.type, style = MaterialTheme.typography.titleMedium)
                        Text(event.summary)
                        Text(if (event.demo) "DEMO" else "EVENTO")
                    }
                }
            }
            item {
                OutlinedButton(onClick = { scope.launch { db.dao().clearDemo() } }) {
                    Text("Eliminar eventos de demostración")
                }
            }
        }
    }
}
