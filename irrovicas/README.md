# IRROVICAS — Foundation 0.1.0

**Fase:** 1 — Foundation · **Plataforma:** Android · **Lenguaje:** Kotlin · **UI:** Jetpack Compose + Material 3.  
**Idioma de las tres aplicaciones:** español.

| Aplicación | Dominio | applicationId |
|---|---|---|
| SYSTEM | Principios, identidad, antiidentidad, rumbo, planes, decisiones, protocolos, ejecución, archivo y conocimiento. | `com.irrovicas.system` |
| BLOCKADE | Reglas técnicas y futuro enforcement. En esta fase solo guarda borradores. | `com.irrovicas.blockade` |
| METRICS | Eventos, agregación y reportes locales. En esta fase usa eventos de demostración. | `com.irrovicas.metrics` |

## Abrir y compilar

Abre esta carpeta `irrovicas/` en Android Studio. Desde ella:

```bash
gradle clean test lintDebug assembleDebug
```

Los APK debug están en `apps/<app>/build/outputs/apk/debug/`.

## Arquitectura

SYSTEM decide; BLOCKADE ejecuta; METRICS observa. El módulo neutral `:contracts:core` define contratos versionados de política y evento. Cada app conserva su propia base Room y preferencias DataStore. No hay base compartida ni sincronización en la nube en Foundation.

## Límites de esta versión

No hay bloqueo real, servicio de Accesibilidad, lectura de Usage Stats, supervisión en segundo plano, exportación a terceros, bloqueo de Ajustes o impedimento de desinstalación. Estas capacidades no se simulan ni se anuncian como disponibles. Cualquier función futura que requiera permisos especiales debe explicar su propósito, mostrar su estado y poder revocarse. Strict Mode futuro deberá ser temporal y recuperable.

## Toolchain

AGP 9.4.1 · Gradle 9.6.0 · Kotlin 2.5.0 · JDK 17 · compileSdk 37 · targetSdk 37 · minSdk 35 · Compose BOM 2026.12.00 · Room 2.8.5 · DataStore 1.3.0 · KSP 2.3.15.
