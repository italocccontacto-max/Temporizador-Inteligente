package com.irrovicas.system

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.weight
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Scaffold
import androidx.compose.material3.SnackbarHost
import androidx.compose.material3.SnackbarHostState
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.datastore.preferences.core.booleanPreferencesKey
import androidx.datastore.preferences.core.edit
import androidx.datastore.preferences.preferencesDataStore
import com.irrovicas.system.data.SystemDatabase
import com.irrovicas.system.data.SystemRepository
import com.irrovicas.system.domain.PlanStatus
import com.irrovicas.system.domain.SystemRecord
import com.irrovicas.system.domain.SystemSection
import com.irrovicas.system.domain.SystemValidation
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.launch
import java.util.UUID

private val Context.systemStore by preferencesDataStore("system_preferences")
private val COMPACT = booleanPreferencesKey("compact_mode")

private fun observeCompactMode(context: Context) =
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
    val database = remember { SystemDatabase.get(context) }
    val repository = remember(database) { SystemRepository(database.dao()) }
    val scope = rememberCoroutineScope()
    val snackbar = remember { SnackbarHostState() }

    var section by remember { mutableStateOf(SystemSection.PRINCIPLES) }
    var title by remember { mutableStateOf("") }
    var content by remember { mutableStateOf("") }
    var editingRecord by remember { mutableStateOf<SystemRecord?>(null) }
    var validationError by remember { mutableStateOf<String?>(null) }

    val compact by observeCompactMode(context).collectAsState(initial = false)
    val recordsFlow = remember(repository, section) { repository.observe(section) }
    val records by recordsFlow.collectAsState(initial = emptyList())

    LaunchedEffect(section) {
        title = ""
        content = ""
        editingRecord = null
        validationError = null
    }

    MaterialTheme {
        Scaffold(
            topBar = {
                TopAppBar(
                    title = {
                        Column {
                            Text("IRROVICAS SYSTEM")
                            Text(
                                "Intención · Dirección · Organización",
                                style = MaterialTheme.typography.labelSmall,
                            )
                        }
                    },
                )
            },
            snackbarHost = { SnackbarHost(snackbar) },
        ) { innerPadding ->
            LazyColumn(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding)
                    .padding(horizontal = 16.dp),
                verticalArrangement = Arrangement.spacedBy(if (compact) 8.dp else 14.dp),
            ) {
                item {
                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(
                            "Tu sistema personal",
                            style = MaterialTheme.typography.headlineSmall,
                            fontWeight = FontWeight.SemiBold,
                        )
                        Text(
                            "SYSTEM define la intención y el rumbo. " +
                                "No ejecuta bloqueos ni controla permisos del dispositivo.",
                            style = MaterialTheme.typography.bodyMedium,
                        )
                    }
                }

                item {
                    TabRow(selectedTabIndex = SystemSection.entries.indexOf(section)) {
                        SystemSection.entries.forEach { tab ->
                            Tab(
                                selected = section == tab,
                                onClick = { section = tab },
                                text = { Text(tab.label) },
                            )
                        }
                    }
                }

                item {
                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text(section.label, style = MaterialTheme.typography.titleLarge)
                        Text(section.description, style = MaterialTheme.typography.bodyMedium)
                        Text(
                            "\${records.size} registros guardados en este apartado",
                            style = MaterialTheme.typography.labelMedium,
                        )
                    }
                }

                item {
                    Card(Modifier.fillMaxWidth()) {
                        Column(
                            Modifier.padding(16.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Text(
                                editingRecord?.let { "Editar registro" } ?: section.addLabel,
                                style = MaterialTheme.typography.titleMedium,
                            )
                            OutlinedTextField(
                                value = title,
                                onValueChange = {
                                    title = it
                                    validationError = null
                                },
                                label = { Text("Título") },
                                singleLine = true,
                                modifier = Modifier.fillMaxWidth(),
                            )
                            OutlinedTextField(
                                value = content,
                                onValueChange = {
                                    content = it
                                    validationError = null
                                },
                                label = {
                                    Text(
                                        if (section == SystemSection.PLANS) {
                                            "Objetivo y pasos"
                                        } else {
                                            "Descripción"
                                        },
                                    )
                                },
                                minLines = 3,
                                maxLines = 6,
                                modifier = Modifier.fillMaxWidth(),
                            )
                            validationError?.let {
                                Text(it, color = MaterialTheme.colorScheme.error)
                            }
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                Button(
                                    enabled = title.isNotBlank() && content.isNotBlank(),
                                    onClick = {
                                        val error = SystemValidation.error(title, content)
                                        if (error != null) {
                                            validationError = error
                                        } else {
                                            val now = System.currentTimeMillis()
                                            val previous = editingRecord
                                            val record = SystemRecord(
                                                id = previous?.id ?: UUID.randomUUID().toString(),
                                                title = title.trim(),
                                                content = content.trim(),
                                                createdAt = previous?.createdAt ?: now,
                                                updatedAt = now,
                                                status = if (section == SystemSection.PLANS) {
                                                    previous?.status ?: PlanStatus.DRAFT
                                                } else {
                                                    null
                                                },
                                            )
                                            scope.launch {
                                                try {
                                                    repository.save(section, record)
                                                    title = ""
                                                    content = ""
                                                    editingRecord = null
                                                    validationError = null
                                                    snackbar.showSnackbar("Registro guardado.")
                                                } catch (_: Exception) {
                                                    snackbar.showSnackbar(
                                                        "No se pudo guardar. Vuelve a intentarlo.",
                                                    )
                                                }
                                            }
                                        }
                                    },
                                ) {
                                    Text(if (editingRecord == null) "Guardar" else "Guardar cambios")
                                }
                                if (editingRecord != null) {
                                    OutlinedButton(
                                        onClick = {
                                            editingRecord = null
                                            title = ""
                                            content = ""
                                            validationError = null
                                        },
                                    ) { Text("Cancelar") }
                                }
                            }
                        }
                    }
                }

                if (records.isEmpty()) {
                    item {
                        Text(
                            "Todavía no hay registros aquí. Crea el primero arriba.",
                            style = MaterialTheme.typography.bodyMedium,
                        )
                    }
                }

                items(records, key = { it.id }) { record ->
                    SystemRecordCard(
                        section = section,
                        record = record,
                        onEdit = {
                            editingRecord = record
                            title = record.title
                            content = record.content
                            validationError = null
                        },
                        onDelete = {
                            scope.launch {
                                try {
                                    repository.delete(section, record.id)
                                    if (editingRecord?.id == record.id) {
                                        editingRecord = null
                                        title = ""
                                        content = ""
                                    }
                                    snackbar.showSnackbar("Registro eliminado.")
                                } catch (_: Exception) {
                                    snackbar.showSnackbar("No se pudo eliminar el registro.")
                                }
                            }
                        },
                        onPlanStatusChange = { status ->
                            scope.launch {
                                try {
                                    repository.updatePlanStatus(
                                        record.id,
                                        status,
                                        System.currentTimeMillis(),
                                    )
                                } catch (_: Exception) {
                                    snackbar.showSnackbar("No se pudo actualizar el plan.")
                                }
                            }
                        },
                    )
                }

                item {
                    Spacer(Modifier.height(4.dp))
                    Row(
                        Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                    ) {
                        Column(Modifier.weight(1f)) {
                            Text("Vista compacta", fontWeight = FontWeight.Medium)
                            Text(
                                "Reduce el espacio entre elementos.",
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                        Switch(
                            checked = compact,
                            onCheckedChange = { enabled ->
                                scope.launch {
                                    context.systemStore.edit { it[COMPACT] = enabled }
                                }
                            },
                        )
                    }
                    Spacer(Modifier.height(24.dp))
                }
            }
        }
    }
}

@Composable
private fun SystemRecordCard(
    section: SystemSection,
    record: SystemRecord,
    onEdit: () -> Unit,
    onDelete: () -> Unit,
    onPlanStatusChange: (PlanStatus) -> Unit,
) {
    Card(Modifier.fillMaxWidth()) {
        Column(
            Modifier.padding(14.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            Text(record.title, style = MaterialTheme.typography.titleMedium)
            Text(record.content, style = MaterialTheme.typography.bodyMedium)
            record.status?.let { status ->
                Text(
                    "Estado: \${status.label}",
                    style = MaterialTheme.typography.labelMedium,
                )
                when (status) {
                    PlanStatus.DRAFT -> {
                        Button(onClick = { onPlanStatusChange(PlanStatus.ACTIVE) }) {
                            Text("Activar plan")
                        }
                    }
                    PlanStatus.ACTIVE -> {
                        Button(onClick = { onPlanStatusChange(PlanStatus.COMPLETED) }) {
                            Text("Marcar completado")
                        }
                    }
                    PlanStatus.COMPLETED -> {
                        TextButton(onClick = { onPlanStatusChange(PlanStatus.ACTIVE) }) {
                            Text("Reabrir plan")
                        }
                    }
                }
            }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                TextButton(onClick = onEdit) { Text("Editar") }
                TextButton(onClick = onDelete) { Text("Eliminar") }
            }
        }
    }
}
