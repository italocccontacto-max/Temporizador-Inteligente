# Repositorio personal — Temporizador Inteligente + IRROVICAS

Este repositorio conserva **Temporizador Inteligente** y desarrolla **IRROVICAS** como proyectos independientes dentro del mismo repositorio.

## Proyectos

- **Temporizador Inteligente v0.1.2:** app Android autónoma; su job de CI y sus artefactos se mantienen separados.
- **IRROVICAS:** tres APK independientes:
  - **SYSTEM:** gestión personal, intención, dirección y organización.
  - **BLOCKADE:** evaluación local de reglas, coincidencia de destinos, simulación explicable y resolución de conflictos.
  - **METRICS:** observabilidad y reportes.

## Estado de IRROVICAS

- **SYSTEM Core 0.2.0:** once apartados personales locales con Room.
- **BLOCKADE Core 0.4.0:** CRUD de reglas y horarios, emparejamiento comprobable de paquetes, dominios/subdominios, URL, palabras clave y contenido, simulador manual con explicación por regla, evaluación de condiciones, Allowlist y resolución determinista. Room migra sin borrar los borradores anteriores.
- **METRICS Foundation:** eventos locales de demostración; captura desactivada por defecto.

Las fuentes de SYSTEM se distribuyen en `irrovicas/system-core-v0.2.0-sources.tar.gz`. BLOCKADE se reconstruye desde el paquete base 0.2.0, aplica el parche de coincidencia de destinos 0.3.0 y luego el parche comprimido 0.4.0. GitHub Actions comprueba la base, aplica ambos parches y ejecuta pruebas, lint y compilación Android.

## Preparar fuentes para Android Studio

Desde la raíz del repositorio:

```bash
echo "e5b2f94e6fd615039de6ce14c8d993b3103d3a171e354c9f6544a9c106914ec3  irrovicas/system-core-v0.2.0-sources.tar.gz" | sha256sum --check -
tar -xzf irrovicas/system-core-v0.2.0-sources.tar.gz -C .
cat irrovicas/blockade-core-v0.2.0.part-* > /tmp/blockade-core-v0.2.0-sources.tar.xz
echo "65a7bfa0c0f05c61d4bba65dd0d19a9ae5306edc39c7d410bd7ce9031972dff7  /tmp/blockade-core-v0.2.0-sources.tar.xz" | sha256sum --check -
tar -xJf /tmp/blockade-core-v0.2.0-sources.tar.xz -C .
git apply --check patches/blockade-core-v0.3.0.patch
git apply --whitespace=error patches/blockade-core-v0.3.0.patch
base64 --decode patches/blockade-core-v0.4.0.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.4.0.patch
git apply --check /tmp/blockade-core-v0.4.0.patch
git apply --whitespace=error /tmp/blockade-core-v0.4.0.patch
cd irrovicas
gradle --no-daemon clean test testDebugUnitTest lintDebug assembleDebug
```

Los APK debug se generan en `apps/<app>/build/outputs/apk/debug/`. GitHub Actions conserva dos trabajos: Temporizador Inteligente v0.1.2 e IRROVICAS (tres APK).

## Límites funcionales actuales

**SYSTEM decide; BLOCKADE ejecuta; METRICS observa.** BLOCKADE evalúa reglas contra un objetivo de prueba escrito manualmente, pero todavía no obtiene observaciones Android ni bloquea aplicaciones, webs, contenido o notificaciones. No consulta Usage Stats, no activa Accesibilidad ni VPN y no lee actividad real de otras aplicaciones. METRICS no recibe todavía eventos de enforcement ni transmite datos a terceros. Los proveedores Android se añadirán como capacidades explícitas, visibles y revocables, con permisos y pruebas separados.
