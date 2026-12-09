# IRROVICAS — Foundation + SYSTEM Core inicial

**Fase actual:** 2 — SYSTEM Core (primera entrega funcional; fase todavía en desarrollo).  
**Plataforma:** Android · **Lenguaje:** Kotlin · **UI:** Jetpack Compose + Material 3.  
**Idioma de las tres aplicaciones:** español.

| Aplicación | Estado actual | applicationId |
|---|---|---|
| SYSTEM | CRUD local de Principios, Identidad, Antiidentidad, Rumbo y Planes. | com.irrovicas.system |
| BLOCKADE | Base inicial; las reglas son borradores, todavía no hay enforcement. | com.irrovicas.blockade |
| METRICS | Base inicial con eventos locales de demostración. | com.irrovicas.metrics |

## SYSTEM Core implementado

La primera entrega funcional de SYSTEM permite:

- Crear, consultar, editar y eliminar registros de Principios.
- Gestionar registros de Identidad y Antiidentidad.
- Registrar direcciones o rumbos personales.
- Crear y editar planes, y cambiar su estado entre **Borrador**, **Activo** y **Completado**.
- Validar títulos y contenido antes de guardar.
- Guardar los datos en Room y conservar el ajuste de vista compacta con DataStore.

### Persistencia y compatibilidad

La base Room pasa de la versión 1 a la 2 mediante una migración explícita. La migración conserva los principios existentes, incorpora su marca updatedAt y crea las tablas de Identidad, Antiidentidad, Rumbo y Planes. No se utiliza una migración destructiva.

## Lo que sigue pendiente dentro de SYSTEM

Esta entrega **no completa todavía SYSTEM Core**. Las siguientes áreas de la especificación aún deben implementarse:

- Goals como entidad separada y su relación con Planes.
- Decisions, Protocols y Execution.
- Archive y Knowledge.
- Emisión y transferencia validada de políticas para BLOCKADE.

Tampoco se debe confundir guardar datos de intención con ejecutar restricciones. SYSTEM no activa Accesibilidad, no consulta Usage Stats para enforcement y no bloquea aplicaciones.

## Abrir y compilar

Abre la carpeta irrovicas/ en Android Studio. Desde esa carpeta, ejecuta:

gradle clean test testDebugUnitTest lintDebug assembleDebug

Los APK debug se generan en apps/<app>/build/outputs/apk/debug/.

## Arquitectura

**SYSTEM decide; BLOCKADE ejecuta; METRICS observa.** El módulo neutral contracts:core define contratos versionados de política y evento. Cada aplicación mantiene su propia base Room y sus preferencias DataStore. No hay una base compartida ni sincronización en la nube en esta etapa.

La organización separa responsabilidades en capas: UI, presentación, dominio, datos y plataforma. La UI no debe contener reglas de negocio.

## Límites actuales

No hay bloqueo real, servicio de Accesibilidad, lectura de Usage Stats, supervisión en segundo plano, exportación a terceros, bloqueo de Ajustes ni impedimento de desinstalación. Estas capacidades no se simulan ni se anuncian como disponibles. Cualquier función futura que requiera permisos especiales debe explicar su propósito, mostrar su estado y poder revocarse. Strict Mode futuro deberá ser temporal y recuperable.

## Toolchain

AGP 9.4.1 · Gradle 9.6.0 · Kotlin 2.5.0 · JDK 17 · compileSdk 37 · targetSdk 37 · minSdk 35 · Compose BOM 2026.12.00 · Room 2.8.5 · DataStore 1.3.0 · KSP 2.3.15.
