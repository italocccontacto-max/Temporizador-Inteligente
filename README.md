# Repositorio personal — Temporizador Inteligente + IRROVICAS

Este repositorio conserva **Temporizador Inteligente** y añade **IRROVICAS**. No se ha creado otro repositorio.

## Proyectos

- **Temporizador Inteligente:** el proyecto existente y su corrección v0.1.2 permanecen dentro de este repositorio.
- **IRROVICAS:** nuevo proyecto Gradle en `irrovicas/`, formado por tres APK independientes:
  - **SYSTEM:** gestión personal y dirección.
  - **BLOCKADE:** reglas y enforcement técnico.
  - **METRICS:** observabilidad, métricas y reportes.

La base IRROVICAS Foundation está en español y utiliza Kotlin, Jetpack Compose, Room, DataStore y contratos tipados.

## Compilar IRROVICAS

Abre `irrovicas/` en Android Studio o ejecuta:

```bash
cd irrovicas
gradle clean test testDebugUnitTest lintDebug assembleDebug
```

Los tres APK se publican como artefacto `irrovicas-foundation-0.1.0-apks` en GitHub Actions.

## GitHub Actions

[Build Android APK](.github/workflows/build-apk.yml) conserva el trabajo de compilación del temporizador y añade otro trabajo independiente para los tres APK de IRROVICAS.

## Principio del sistema

SYSTEM decide; BLOCKADE ejecuta; METRICS observa. La Foundation no activa vigilancia de fondo, servicios privilegiados, bloqueo real, envío a terceros ni restricciones del sistema operativo.
