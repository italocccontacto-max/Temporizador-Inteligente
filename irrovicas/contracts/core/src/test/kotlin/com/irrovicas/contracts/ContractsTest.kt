package com.irrovicas.contracts

import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test

class ContractsTest {
    @Test fun policyHasVersionedSchema() {
        val value = PolicyContract(
            id = "policy-1",
            title = "Sesión de estudio",
            createdAtEpochMillis = 1_800_000_000_000,
            restrictions = listOf(RestrictionContract("com.example.social", RestrictionMode.BLOCK_APP, "Enfoque")),
        )
        assertEquals(CONTRACT_SCHEMA_VERSION, value.schemaVersion)
        assertEquals(RestrictionMode.BLOCK_APP, value.restrictions.single().mode)
    }

    @Test fun policyRejectsBlankId() {
        assertThrows(IllegalArgumentException::class.java) {
            PolicyContract(id = " ", title = "Plan", createdAtEpochMillis = 1_800_000_000_000, restrictions = emptyList())
        }
    }

    @Test fun metricsContractIsAnEventNotACommand() {
        val event = EnforcementEventContract(
            id = "event-1",
            type = EnforcementEventType.APP_BLOCKED,
            target = "com.example.social",
            occurredAtEpochMillis = 1_800_000_000_000,
        )
        assertEquals(EnforcementEventType.APP_BLOCKED, event.type)
    }
}
