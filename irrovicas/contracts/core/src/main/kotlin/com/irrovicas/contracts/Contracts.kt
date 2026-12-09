package com.irrovicas.contracts

const val CONTRACT_SCHEMA_VERSION = 1

/** SYSTEM expresa intención; BLOCKADE decide cómo implementar una política válida. */
data class PolicyContract(
    val schemaVersion: Int = CONTRACT_SCHEMA_VERSION,
    val id: String,
    val title: String,
    val createdAtEpochMillis: Long,
    val restrictions: List<RestrictionContract>,
) {
    init {
        require(schemaVersion > 0)
        require(id.isNotBlank())
        require(title.isNotBlank())
        require(createdAtEpochMillis > 0)
    }
}

data class RestrictionContract(
    val target: String,
    val mode: RestrictionMode,
    val reason: String,
) {
    init { require(target.isNotBlank()) }
}

enum class RestrictionMode { BLOCK_APP, BLOCK_LAUNCH, BLOCK_WEBSITE, LIMIT_USAGE }

/** BLOCKADE emite hechos; METRICS no recibe órdenes de enforcement. */
data class EnforcementEventContract(
    val schemaVersion: Int = CONTRACT_SCHEMA_VERSION,
    val id: String,
    val type: EnforcementEventType,
    val target: String,
    val occurredAtEpochMillis: Long,
) {
    init {
        require(schemaVersion > 0)
        require(id.isNotBlank())
        require(target.isNotBlank())
        require(occurredAtEpochMillis > 0)
    }
}

enum class EnforcementEventType {
    APP_OPENED,
    APP_BLOCKED,
    NOTIFICATION_BLOCKED,
    WEBSITE_BLOCKED,
    CONTENT_BLOCKED,
    UNSUPPORTED_BROWSER,
    RULE_STARTED,
    RULE_ENDED,
    USAGE_LIMIT_REACHED,
    OPEN_LIMIT_REACHED,
    STRICT_MODE_ACTIVATED,
    STRICT_MODE_UNLOCKED,
}
