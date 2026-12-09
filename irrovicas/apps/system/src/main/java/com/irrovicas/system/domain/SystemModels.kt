package com.irrovicas.system.domain

enum class SystemSection(
    val label: String,
    val description: String,
    val addLabel: String,
) {
    PRINCIPLES(
        label = "Principios",
        description = "Criterios que orientan tus decisiones y tu conducta.",
        addLabel = "Nuevo principio",
    ),
    IDENTITY(
        label = "Identidad",
        description = "La identidad que eliges construir y expresar.",
        addLabel = "Nuevo registro de identidad",
    ),
    ANTI_IDENTITY(
        label = "Antiidentidad",
        description = "Aquello que decides no alimentar ni convertirte.",
        addLabel = "Nuevo registro de antiidentidad",
    ),
    DIRECTION(
        label = "Rumbo",
        description = "La dirección general que quieres seguir.",
        addLabel = "Nueva dirección",
    ),
    PLANS(
        label = "Planes",
        description = "Objetivos y pasos concretos que convierten el rumbo en acción.",
        addLabel = "Nuevo plan",
    ),
}

enum class PlanStatus(val storageValue: String, val label: String) {
    DRAFT("DRAFT", "Borrador"),
    ACTIVE("ACTIVE", "Activo"),
    COMPLETED("COMPLETED", "Completado");

    companion object {
        fun fromStorage(value: String): PlanStatus =
            entries.firstOrNull { it.storageValue == value } ?: DRAFT
    }
}

data class SystemRecord(
    val id: String,
    val title: String,
    val content: String,
    val createdAt: Long,
    val updatedAt: Long,
    val status: PlanStatus? = null,
)

object SystemValidation {
    const val MAX_TITLE_LENGTH = 80
    const val MAX_CONTENT_LENGTH = 2_000

    fun error(title: String, content: String): String? {
        val cleanTitle = title.trim()
        val cleanContent = content.trim()

        return when {
            cleanTitle.isEmpty() -> "Escribe un título."
            cleanTitle.length > MAX_TITLE_LENGTH ->
                "El título no puede superar los $MAX_TITLE_LENGTH caracteres."
            cleanContent.isEmpty() -> "Añade una descripción o contenido."
            cleanContent.length > MAX_CONTENT_LENGTH ->
                "El contenido no puede superar los $MAX_CONTENT_LENGTH caracteres."
            else -> null
        }
    }
}
