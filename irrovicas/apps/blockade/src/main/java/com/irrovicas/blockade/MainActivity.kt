package com.irrovicas.blockade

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

@Entity(tableName = "draft_rules")
data class DraftRule(@PrimaryKey val id: String, val title: String, val target: String, val createdAt: Long)

@Dao
interface BlockadeDao {
    @Query("SELECT * FROM draft_rules ORDER BY createdAt DESC")
    fun observe(): Flow<List<DraftRule>>
    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun save(value: DraftRule)
}

@Database(entities = [DraftRule::class], version = 1, exportSchema = false)
abstract class BlockadeDatabase : RoomDatabase() {
    abstract fun dao(): BlockadeDao
    companion object {
        @Volatile private var instance: BlockadeDatabase? = null
        fun get(context: Context): BlockadeDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(context.applicationContext, BlockadeDatabase::class.java, "blockade.db")
                .build().also { instance = it }
        }
    }
}

enum class RestrictionLevel(val severity: Int) { ALLOW(0), BLOCK_LAUNCH(1), BLOCK_APP(2) }
object RestrictionResolver {
    fun strictest(levels: Iterable<RestrictionLevel>): RestrictionLevel =
        levels.maxByOrNull { it.severity } ?: RestrictionLevel.ALLOW
}

private val Context.blockadeStore by preferencesDataStore("blockade_preferences")
private val SHOW_NOTICE = booleanPreferencesKey("show_foundation_notice")

private fun observeFoundationNotice(context: Context): Flow<Boolean> =
    context.blockadeStore.data.map { it[SHOW_NOTICE] ?: true }

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { BlockadeScreen() }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun BlockadeScreen() {
    val context = LocalContext.current
    val db = remember { BlockadeDatabase.get(context) }
    val scope = rememberCoroutineScope()
    var rules by remember { mutableStateOf(emptyList<DraftRule>()) }
    var title by remember { mutableStateOf("") }
    var target by remember { mutableStateOf("") }
    val showNotice by observeFoundationNotice(context).collectAsState(initial = true)

    LaunchedEffect(db) { db.dao().observe().collect { rules = it } }

    Scaffold(topBar = { TopAppBar(title = { Text("IRROVICAS BLOCKADE") }) }) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).padding(18.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Text("Control técnico", style = MaterialTheme.typography.headlineSmall)
                Text("BLOCKADE será propietario de la evaluación y del enforcement técnico.")
            }
            if (showNotice) {
                item {
                    Card(Modifier.fillMaxWidth()) {
                        Column(Modifier.padding(14.dp)) {
                            Text("Foundation · Sin enforcement", style = MaterialTheme.typography.titleMedium)
                            Text("Las reglas se guardan como borradores. Todavía no bloquean aplicaciones, webs ni contenido.")
                            Text("No se activa Accesibilidad ni se recopila actividad en segundo plano.")
                        }
                    }
                }
            }
            item {
                OutlinedTextField(
                    value = title,
                    onValueChange = { title = it },
                    label = { Text("Nombre de regla") },
                    modifier = Modifier.fillMaxWidth(),
                )
                OutlinedTextField(
                    value = target,
                    onValueChange = { target = it },
                    label = { Text("Aplicación o destino") },
                    modifier = Modifier.fillMaxWidth(),
                )
                Button(
                    enabled = title.isNotBlank() && target.isNotBlank(),
                    onClick = {
                        scope.launch {
                            db.dao().save(
                                DraftRule(UUID.randomUUID().toString(), title.trim(), target.trim(), System.currentTimeMillis()),
                            )
                            title = ""
                            target = ""
                        }
                    },
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Guardar borrador") }
            }
            item { Text("Borradores: ${rules.size}", style = MaterialTheme.typography.titleLarge) }
            items(rules, key = { it.id }) { rule ->
                Card(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp)) {
                        Text(rule.title, style = MaterialTheme.typography.titleMedium)
                        Text(rule.target)
                        Text("BORRADOR · No está bloqueando", style = MaterialTheme.typography.labelSmall)
                    }
                }
            }
            item {
                Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                    Text("Mostrar aviso de fase")
                    Switch(
                        checked = showNotice,
                        onCheckedChange = { value ->
                            scope.launch { context.blockadeStore.edit { it[SHOW_NOTICE] = value } }
                        },
                    )
                }
            }
        }
    }
}
