# Repositorio personal — Temporizador Inteligente + IRROVICAS

Este repositorio conserva **Temporizador Inteligente** y añade **IRROVICAS**. Son proyectos independientes dentro del mismo repositorio.

## Proyectos

- **Temporizador Inteligente v0.1.2:** app Android autónoma. Su job de CI y sus artefactos se mantienen separados.
- **IRROVICAS:** tres APK independientes:
  - **SYSTEM:** gestión personal, intención, dirección y organización.
  - **BLOCKADE:** reglas y futuro enforcement técnico.
  - **METRICS:** observabilidad y reportes.

IRROVICAS está escrito en Kotlin y usa Jetpack Compose, Room, DataStore y contratos tipados.

## SYSTEM Core v0.2.0

El avance nuevo amplía SYSTEM de cinco a once apartados: Principios, Identidad, Antiidentidad, Rumbo, Objetivos, Planes, Decisiones, Protocolos, Ejecución, Archivo y Conocimiento.

El paquete de fuentes es `irrovicas/system-core-v0.2.0-sources.tar.gz`. Para trabajar con el código actualizado en Android Studio, extrae el paquete desde la raíz del repositorio:

```bash
tar -xzf irrovicas/system-core-v0.2.0-sources.tar.gz -C .
```

Después abre `irrovicas/` en Android Studio. GitHub Actions aplica automáticamente ese paquete antes de compilar y probar IRROVICAS.

**SHA-256 del paquete:**
`e5b2f94e6fd615039de6ce14c8d993b3103d3a171e354c9f6544a9c106914ec3`

## Compilación

Desde la carpeta `irrovicas/`:

```bash
gradle --no-daemon clean test testDebugUnitTest lintDebug assembleDebug
```

Los APK debug se generan en `apps/<app>/build/outputs/apk/debug/`. El workflow conserva dos jobs: Temporizador Inteligente v0.1.2 e IRROVICAS (tres APK).

## Principio de arquitectura y límites

**SYSTEM decide; BLOCKADE ejecuta; METRICS observa.** SYSTEM organiza información y no ejecuta restricciones. En esta Foundation, BLOCKADE solo persiste borradores y METRICS usa eventos locales de demostración, con captura desactivada por defecto. No se activa vigilancia de fondo, accesibilidad, Usage Stats, exportación a terceros ni restricciones del sistema operativo.
