package com.irrovicas.system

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

@Entity(tableName = "principles")
data class Principle(@PrimaryKey val id: String, val title: String, val statement: String, val createdAt: Long)

@Dao
interface SystemDao {
    @Query("SELECT * FROM principles ORDER BY createdAt DESC")
    fun observePrinciples(): Flow<List<Principle>>
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun save(value: Principle)
}

@Database(entities = [Principle::class], version = 1, exportSchema = false)
abstract class SystemDatabase : RoomDatabase() {
    abstract fun dao(): SystemDao
    companion object {
        @Volatile private var instance: SystemDatabase? = null
        fun get(context: Context): SystemDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(context.applicationContext, SystemDatabase::class.java, "system.db")
                .build().also { instance = it }
        }
    }
}

private val Context.systemStore by preferencesDataStore("system_preferences")
private val COMPACT = booleanPreferencesKey("compact_mode")

private fun observeCompactMode(context: Context): Flow<Boolean> =
    context.systemStore.data.map { it[COMPACT] ?: false }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { SystemScreen() }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SystemScreen() {
    val context = LocalContext.current
    val db = remember { SystemDatabase.get(context) }
    val scope = rememberCoroutineScope()
    var items by remember { mutableStateOf(emptyList<Principle>()) }
    var title by remember { mutableStateOf("") }
    var statement by remember { mutableStateOf("") }
    val compact by observeCompactMode(context).collectAsState(initial = false)

    LaunchedEffect(db) { db.dao().observePrinciples().collect { items = it } }

    MaterialTheme {
        Scaffold(topBar = { TopAppBar(title = { Text("IRROVICAS SYSTEM") }) }) { padding ->
            LazyColumn(
                modifier = Modifier.fillMaxSize().padding(padding).padding(18.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                item {
                    Text("Dirección personal", style = MaterialTheme.typography.headlineSmall)
                    Text("SYSTEM define intención, principios y rumbo. No ejecuta bloqueos al dispositivo.")
                    Text("NÚCLEO · Principios · Identidad · Antiidentidad", style = MaterialTheme.typography.titleMedium)
                    Text("ORIENTACIÓN · Rumbo · Plan", style = MaterialTheme.typography.titleMedium)
                    Text("OPERACIÓN · Decisiones · Protocolos · Ejecución", style = MaterialTheme.typography.titleMedium)
                    Text("MEMORIA · Archivo · Conocimiento", style = MaterialTheme.typography.titleMedium)
                }
                item {
                    OutlinedTextField(
                        value = title,
                        onValueChange = { title = it },
                        label = { Text("Principio") },
                        modifier = Modifier.fillMaxWidth(),
                    )
                    OutlinedTextField(
                        value = statement,
                        onValueChange = { statement = it },
                        label = { Text("Qué significa para ti") },
                        modifier = Modifier.fillMaxWidth(),
                    )
                    Button(
                        enabled = title.isNotBlank() && statement.isNotBlank(),
                        onClick = {
                            scope.launch {
                                db.dao().save(
                                    Principle(
                                        UUID.randomUUID().toString(),
                                        title.trim(),
                                        statement.trim(),
                                        System.currentTimeMillis(),
                                    ),
                                )
                                title = ""
                                statement = ""
                            }
                        },
                        modifier = Modifier.fillMaxWidth(),
                    ) { Text("Guardar principio") }
                }
                item { Text("Principios guardados: ${items.size}", style = MaterialTheme.typography.titleLarge) }
                items(items, key = { it.id }) { value ->
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(14.dp)) {
                            Text(value.title, style = MaterialTheme.typography.titleMedium)
                            Text(value.statement)
                        }
                    }
                }
                item {
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text("Vista compacta")
                        Switch(
                            checked = compact,
                            onCheckedChange = { enabled ->
                                scope.launch { context.systemStore.edit { it[COMPACT] = enabled } }
                            },
                        )
                    }
                }
            }
        }
    }
}
