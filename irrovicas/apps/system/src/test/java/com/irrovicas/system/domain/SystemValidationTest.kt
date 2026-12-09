package com.irrovicas.system.domain

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Test

class SystemValidationTest {
    @Test
    fun rejectsBlankTitle() {
        assertEquals("Escribe un título.", SystemValidation.error("  ", "Contenido válido"))
    }

    @Test
    fun rejectsBlankContent() {
        assertEquals(
            "Añade una descripción o contenido.",
            SystemValidation.error("Título válido", "  "),
        )
    }

    @Test
    fun acceptsTrimmedValuesAtTheLimit() {
        assertNull(
            SystemValidation.error(
                "x".repeat(SystemValidation.MAX_TITLE_LENGTH),
                "y".repeat(SystemValidation.MAX_CONTENT_LENGTH),
            ),
        )
    }

    @Test
    fun rejectsTitleBeyondLimit() {
        assertEquals(
            "El título no puede superar los 80 caracteres.",
            SystemValidation.error("x".repeat(81), "Contenido válido"),
        )
    }

    @Test
    fun rejectsContentBeyondLimit() {
        assertEquals(
            "El contenido no puede superar los 2000 caracteres.",
            SystemValidation.error("Título válido", "x".repeat(2_001)),
        )
    }

    @Test
    fun rejectsWhitespaceAroundOnlyContent() {
        assertEquals(
            "Añade una descripción o contenido.",
            SystemValidation.error("Título válido", " \\n\\t "),
        )
    }
}
