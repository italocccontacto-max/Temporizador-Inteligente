# Repositorio personal — Temporizador Inteligente + IRROVICAS

Este repositorio conserva **Temporizador Inteligente** y desarrolla **IRROVICAS** como proyectos independientes dentro del mismo repositorio.

## Proyectos

- **Temporizador Inteligente v0.1.2:** app Android autónoma; su job de CI y sus artefactos se mantienen separados.
- **IRROVICAS:** tres APK independientes:
  - **SYSTEM:** gestión personal, intención, dirección y organización.
  - **BLOCKADE:** reglas y horarios, fuentes Android optativas para uso, restricciones voluntarias de lanzamiento y notificaciones, Quick Block/Pomodoro, Allowlist, estadísticas y eventos.
  - **METRICS:** registro local opt-in de eventos unidireccionales.

## Estado de IRROVICAS

- **SYSTEM Core 0.2.0:** once apartados personales locales con Room.
- **BLOCKADE Core 0.9.0:** incluye el Modo Estricto de 0.8.0 y añade compatibilidad de diagnóstico DPC: distingue Device Owner, Profile Owner y administrador clásico consultando el estado que informa Android; incorpora el callback de aprovisionamiento y muestra el componente DPC. **La integración es de solo lectura:** BLOCKADE no se concede Device Owner a sí misma, no activa el aprovisionamiento ni cambia políticas DPM, restricciones de desinstalación o controles del dispositivo. La asignación y cualquier política deben quedar a cargo del administrador autorizado del dispositivo.
- **METRICS:** recepción local de eventos BLOCKADE opt-in, protegida por permiso Android de firma compartida. METRICS no envía instrucciones de enforcement a BLOCKADE.

Las fuentes de SYSTEM se distribuyen en `irrovicas/system-core-v0.2.0-sources.tar.gz`. BLOCKADE se reconstruye desde el paquete base 0.2.0 y aplica secuencialmente los parches 0.3.0, 0.4.0, 0.5.0, 0.6.0, 0.7.0, 0.7.1, 0.8.0 y 0.9.0. Los parches comprimidos y fragmentados se verifican por SHA-256 antes de aplicarlos. GitHub Actions ejecuta pruebas, lint y builds de las tres aplicaciones.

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
base64 --decode patches/blockade-core-v0.5.0.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.5.0.patch
git apply --check /tmp/blockade-core-v0.5.0.patch
git apply --whitespace=error /tmp/blockade-core-v0.5.0.patch
cat patches/blockade-core-v0.6.0.part-* > /tmp/blockade-core-v0.6.0.patch.gz.b64
echo "7cba77ef8510c9596fa68e640e931d6c4160597549e82287990fbe49b52688c8  /tmp/blockade-core-v0.6.0.patch.gz.b64" | sha256sum --check -
base64 --decode /tmp/blockade-core-v0.6.0.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.6.0.patch
echo "97820f417a723ab8a11c317271f7bb89f3b381a1d7f7e68c3d235045ee009e18  /tmp/blockade-core-v0.6.0.patch" | sha256sum --check -
git apply --check --exclude=irrovicas/apps/blockade/src/main/AndroidManifest.xml /tmp/blockade-core-v0.6.0.patch
git apply --whitespace=error --exclude=irrovicas/apps/blockade/src/main/AndroidManifest.xml /tmp/blockade-core-v0.6.0.patch
git apply --check patches/blockade-core-v0.6.0-manifest.patch
git apply --whitespace=error patches/blockade-core-v0.6.0-manifest.patch
git apply --check patches/blockade-core-v0.6.0-hotfix-01.patch
git apply --whitespace=error patches/blockade-core-v0.6.0-hotfix-01.patch
echo "c60ff4a9dad73298c0ed69da6108b2bf3ae8d4317f4f697811ab228183237535  patches/blockade-core-v0.7.0-quick-settings.patch.gz.b64" | sha256sum --check -
base64 --decode patches/blockade-core-v0.7.0-quick-settings.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.7.0-quick-settings.patch
git apply --check /tmp/blockade-core-v0.7.0-quick-settings.patch
git apply --whitespace=error /tmp/blockade-core-v0.7.0-quick-settings.patch
echo "e794e969b901f83c74e5dc8aea0706664931780ac07470c6c2f55c5350a73dce  patches/blockade-core-v0.7.0-hotfix-01.patch.gz.b64" | sha256sum --check -
base64 --decode patches/blockade-core-v0.7.0-hotfix-01.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.7.0-hotfix-01.patch
git apply --check /tmp/blockade-core-v0.7.0-hotfix-01.patch
git apply --whitespace=error /tmp/blockade-core-v0.7.0-hotfix-01.patch
echo "1caf587bb04a1566abdd8d0252ae5255f1dd0d0a4e37e80bf89da51dc0fd62c0  patches/blockade-core-v0.7.1-restore-preset-ui.patch.gz.b64" | sha256sum --check -
base64 --decode patches/blockade-core-v0.7.1-restore-preset-ui.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.7.1-restore-preset-ui.patch
echo "5c743d575c295721d0cfef483dbb0c2c279df4ab3346518a0321154fcf8cb674  /tmp/blockade-core-v0.7.1-restore-preset-ui.patch" | sha256sum --check -
git apply --check /tmp/blockade-core-v0.7.1-restore-preset-ui.patch
git apply --whitespace=error /tmp/blockade-core-v0.7.1-restore-preset-ui.patch
echo "b0c7f142427216bd2acd18737c5b475fcd57a6cc02f721d0269a67106c64a055  patches/blockade-core-v0.8.0-strict-mode.patch.gz.b64" | sha256sum --check -
base64 --decode patches/blockade-core-v0.8.0-strict-mode.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.8.0-strict-mode.patch
echo "a7374949f4f49ffc897228be9aa40af1f3755b7521081e8d4a86dcb09087920d  /tmp/blockade-core-v0.8.0-strict-mode.patch" | sha256sum --check -
git apply --check /tmp/blockade-core-v0.8.0-strict-mode.patch
git apply --whitespace=error /tmp/blockade-core-v0.8.0-strict-mode.patch
cat patches/blockade-core-v0.9.0-dpc-diagnostics.part-* > /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch.gz.b64
echo "a25c4983462ad5ad219e61dc1c509f2fc574951ca5f5ffd3804dab1d4bbd20de  /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch.gz.b64" | sha256sum --check -
base64 --decode /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch.gz.b64 | gzip --decompress > /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch
echo "dc202141caa3aad353422cf40ce19d55abc39343e0643505b8f33c0d08c3a1f9  /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch" | sha256sum --check -
git apply --check /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch
git apply --whitespace=error /tmp/blockade-core-v0.9.0-dpc-diagnostics.patch
cd irrovicas
gradle --no-daemon clean test testDebugUnitTest lintDebug assembleDebug
```

Los APK debug se generan en `apps/<app>/build/outputs/apk/debug/`. GitHub Actions conserva dos trabajos: Temporizador Inteligente v0.1.2 e IRROVICAS (tres APK).

## Funciones que siguen pendientes

El avance 0.9.0 todavía no completa todos los requisitos originales. Permanecen pendientes el proveedor real de bloqueo web/URL, los adaptadores específicos para Reels/Shorts/Stories/Channels/Statuses, un proveedor de contenido adulto, el auto-bloqueo de apps recién instaladas, detección de navegadores no compatibles, proveedores automáticos de ubicación y Wi-Fi, hábitos/enfoque avanzados, tendencias/ahorro de tiempo, backup/restore y pruebas instrumentadas en hardware real.

**Límites del Modo Estricto:** la protección de desinstalación usa el Administrador de dispositivo clásico y no impide todos los métodos de recuperación del sistema; el bloqueo de Ajustes es una interceptación basada en Accesibilidad y depende del fabricante; aprobación por contacto, Recent Apps y pantalla dividida todavía no están implementados. La salida de emergencia de 24 horas protege frente a bloqueos accidentales. Android/OEM conserva el control final y puede detener servicios, revocar permisos, reiniciar en Modo Seguro o permitir acceso a superficies del sistema.

## Privacidad y límites de plataforma

UsageStats, Accesibilidad y Acceso a notificaciones se habilitan manualmente en Ajustes y pueden revocarse. El servicio de Accesibilidad solo observa cambios de ventana y el identificador del paquete; no lee texto, URL ni árboles de pantalla. El listener de notificaciones solo usa el paquete y la clave de la notificación para reglas explícitas; no lee títulos, texto o extras. METRICS no persiste eventos hasta que el usuario active la recepción local y no existe sincronización remota en esta entrega.
