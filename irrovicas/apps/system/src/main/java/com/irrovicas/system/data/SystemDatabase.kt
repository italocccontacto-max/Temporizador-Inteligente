package com.irrovicas.system.data

import android.content.Context
import androidx.room.ColumnInfo
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import androidx.room.migration.Migration
import androidx.sqlite.db.SupportSQLiteDatabase
import com.irrovicas.system.domain.PlanStatus
import com.irrovicas.system.domain.SystemRecord
import com.irrovicas.system.domain.SystemSection
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map

@Entity(tableName = "principles")
data class PrincipleEntity(
    @PrimaryKey val id: String,
    val title: String,
    val statement: String,
    val createdAt: Long,
    @ColumnInfo(defaultValue = "0") val updatedAt: Long,
)

@Entity(tableName = "identity_entries")
data class IdentityEntity(
    @PrimaryKey val id: String,
    val title: String,
    val content: String,
    val createdAt: Long,
    val updatedAt: Long,
)

@Entity(tableName = "anti_identity_entries")
data class AntiIdentityEntity(
    @PrimaryKey val id: String,
    val title: String,
    val content: String,
    val createdAt: Long,
    val updatedAt: Long,
)

@Entity(tableName = "directions")
data class DirectionEntity(
    @PrimaryKey val id: String,
    val title: String,
    val content: String,
    val createdAt: Long,
    val updatedAt: Long,
)

@Entity(tableName = "plans")
data class PlanEntity(
    @PrimaryKey val id: String,
    val title: String,
    val content: String,
    val status: String,
    val createdAt: Long,
    val updatedAt: Long,
)

@Dao
interface SystemDao {
    @Query("SELECT * FROM principles ORDER BY updatedAt DESC")
    fun observePrinciples(): Flow<List<PrincipleEntity>>

    @Query("SELECT * FROM identity_entries ORDER BY updatedAt DESC")
    fun observeIdentities(): Flow<List<IdentityEntity>>

    @Query("SELECT * FROM anti_identity_entries ORDER BY updatedAt DESC")
    fun observeAntiIdentities(): Flow<List<AntiIdentityEntity>>

    @Query("SELECT * FROM directions ORDER BY updatedAt DESC")
    fun observeDirections(): Flow<List<DirectionEntity>>

    @Query("SELECT * FROM plans ORDER BY updatedAt DESC")
    fun observePlans(): Flow<List<PlanEntity>>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun savePrinciple(value: PrincipleEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun saveIdentity(value: IdentityEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun saveAntiIdentity(value: AntiIdentityEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun saveDirection(value: DirectionEntity)

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun savePlan(value: PlanEntity)

    @Query("DELETE FROM principles WHERE id = :id")
    suspend fun deletePrinciple(id: String)

    @Query("DELETE FROM identity_entries WHERE id = :id")
    suspend fun deleteIdentity(id: String)

    @Query("DELETE FROM anti_identity_entries WHERE id = :id")
    suspend fun deleteAntiIdentity(id: String)

    @Query("DELETE FROM directions WHERE id = :id")
    suspend fun deleteDirection(id: String)

    @Query("DELETE FROM plans WHERE id = :id")
    suspend fun deletePlan(id: String)

    @Query("UPDATE plans SET status = :status, updatedAt = :updatedAt WHERE id = :id")
    suspend fun updatePlanStatus(id: String, status: String, updatedAt: Long)
}

@Database(
    entities = [
        PrincipleEntity::class,
        IdentityEntity::class,
        AntiIdentityEntity::class,
        DirectionEntity::class,
        PlanEntity::class,
    ],
    version = 2,
    exportSchema = false,
)
abstract class SystemDatabase : RoomDatabase() {
    abstract fun dao(): SystemDao

    companion object {
        private val MIGRATION_1_2 = object : Migration(1, 2) {
            override fun migrate(db: SupportSQLiteDatabase) {
                db.execSQL(
                    "ALTER TABLE principles ADD COLUMN updatedAt INTEGER NOT NULL DEFAULT 0",
                )
                db.execSQL("UPDATE principles SET updatedAt = createdAt WHERE updatedAt = 0")
                db.execSQL(
                    """
                    CREATE TABLE IF NOT EXISTS identity_entries (
                        id TEXT NOT NULL PRIMARY KEY,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        createdAt INTEGER NOT NULL,
                        updatedAt INTEGER NOT NULL
                    )
                    """.trimIndent(),
                )
                db.execSQL(
                    """
                    CREATE TABLE IF NOT EXISTS anti_identity_entries (
                        id TEXT NOT NULL PRIMARY KEY,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        createdAt INTEGER NOT NULL,
                        updatedAt INTEGER NOT NULL
                    )
                    """.trimIndent(),
                )
                db.execSQL(
                    """
                    CREATE TABLE IF NOT EXISTS directions (
                        id TEXT NOT NULL PRIMARY KEY,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        createdAt INTEGER NOT NULL,
                        updatedAt INTEGER NOT NULL
                    )
                    """.trimIndent(),
                )
                db.execSQL(
                    """
                    CREATE TABLE IF NOT EXISTS plans (
                        id TEXT NOT NULL PRIMARY KEY,
                        title TEXT NOT NULL,
                        content TEXT NOT NULL,
                        status TEXT NOT NULL,
                        createdAt INTEGER NOT NULL,
                        updatedAt INTEGER NOT NULL
                    )
                    """.trimIndent(),
                )
            }
        }

        @Volatile
        private var instance: SystemDatabase? = null

        fun get(context: Context): SystemDatabase = instance ?: synchronized(this) {
            instance ?: Room.databaseBuilder(
                context.applicationContext,
                SystemDatabase::class.java,
                "system.db",
            )
                .addMigrations(MIGRATION_1_2)
                .build()
                .also { instance = it }
        }
    }
}

class SystemRepository(private val dao: SystemDao) {
    fun observe(section: SystemSection): Flow<List<SystemRecord>> = when (section) {
        SystemSection.PRINCIPLES -> dao.observePrinciples().map { rows ->
            rows.map {
                SystemRecord(it.id, it.title, it.statement, it.createdAt, it.updatedAt)
            }
        }
        SystemSection.IDENTITY -> dao.observeIdentities().map { rows ->
            rows.map { SystemRecord(it.id, it.title, it.content, it.createdAt, it.updatedAt) }
        }
        SystemSection.ANTI_IDENTITY -> dao.observeAntiIdentities().map { rows ->
            rows.map { SystemRecord(it.id, it.title, it.content, it.createdAt, it.updatedAt) }
        }
        SystemSection.DIRECTION -> dao.observeDirections().map { rows ->
            rows.map { SystemRecord(it.id, it.title, it.content, it.createdAt, it.updatedAt) }
        }
        SystemSection.PLANS -> dao.observePlans().map { rows ->
            rows.map {
                SystemRecord(
                    id = it.id,
                    title = it.title,
                    content = it.content,
                    createdAt = it.createdAt,
                    updatedAt = it.updatedAt,
                    status = PlanStatus.fromStorage(it.status),
                )
            }
        }
    }

    suspend fun save(section: SystemSection, record: SystemRecord) {
        when (section) {
            SystemSection.PRINCIPLES -> dao.savePrinciple(
                PrincipleEntity(
                    record.id,
                    record.title,
                    record.content,
                    record.createdAt,
                    record.updatedAt,
                ),
            )
            SystemSection.IDENTITY -> dao.saveIdentity(
                IdentityEntity(
                    record.id,
                    record.title,
                    record.content,
                    record.createdAt,
                    record.updatedAt,
                ),
            )
            SystemSection.ANTI_IDENTITY -> dao.saveAntiIdentity(
                AntiIdentityEntity(
                    record.id,
                    record.title,
                    record.content,
                    record.createdAt,
                    record.updatedAt,
                ),
            )
            SystemSection.DIRECTION -> dao.saveDirection(
                DirectionEntity(
                    record.id,
                    record.title,
                    record.content,
                    record.createdAt,
                    record.updatedAt,
                ),
            )
            SystemSection.PLANS -> dao.savePlan(
                PlanEntity(
                    record.id,
                    record.title,
                    record.content,
                    (record.status ?: PlanStatus.DRAFT).storageValue,
                    record.createdAt,
                    record.updatedAt,
                ),
            )
        }
    }

    suspend fun delete(section: SystemSection, id: String) {
        when (section) {
            SystemSection.PRINCIPLES -> dao.deletePrinciple(id)
            SystemSection.IDENTITY -> dao.deleteIdentity(id)
            SystemSection.ANTI_IDENTITY -> dao.deleteAntiIdentity(id)
            SystemSection.DIRECTION -> dao.deleteDirection(id)
            SystemSection.PLANS -> dao.deletePlan(id)
        }
    }

    suspend fun updatePlanStatus(id: String, status: PlanStatus, updatedAt: Long) {
        dao.updatePlanStatus(id, status.storageValue, updatedAt)
    }
}
