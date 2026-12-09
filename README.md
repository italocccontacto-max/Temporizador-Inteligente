# Temporizador Inteligente

Proyecto Android en Kotlin. La rama `main` conserva la fuente base v0.1.1 y aplica de forma reproducible el parche de corrección **v0.1.2**.

## Corrección v0.1.2

Se corrige la referencia temporal de la notificación de cuenta regresiva. La notificación ahora utiliza `TimerSnapshot.deadlineWallClock` para `Notification.when`, en lugar de `deadlineElapsedRealtime`. Son relojes distintos: el primero es hora Unix (epoch) y el segundo es tiempo transcurrido desde el arranque del dispositivo. La mezcla provocaba el contador negativo visible en la notificación.

El parche también eleva `versionCode` a 3 y `versionName` a `0.1.2`.

## Fuentes y reproducibilidad

- Base fuente v0.1.1: `temporizador-inteligente-v0.1.1-candidato.zip`
- Parche v0.1.2: `patches/temporizador-inteligente-v0.1.2.patch`
- Workflow: `.github/workflows/build-apk.yml`

El workflow verifica el SHA-256 de la fuente base, comprueba y aplica el parche, ejecuta las pruebas unitarias, construye el APK debug y empaqueta una copia completa de la fuente corregida.

## Generar y descargar

1. Abre la pestaña **Actions**.
2. Selecciona **Build Android APK**.
3. También puedes pulsar **Run workflow** en la rama `main` para repetir la compilación.
4. Cuando la ejecución termine con **Success**, abre sus artefactos.
5. Descarga `temporizador-inteligente-v0.1.2-artifacts`. Contiene:
   - `temporizador-inteligente-v0.1.2-debug.apk`
   - `temporizador-inteligente-v0.1.2-source.zip`

Workflow: https://github.com/italocccontacto-max/Temporizador-Inteligente/actions/workflows/build-apk.yml

## Instalación y prueba

El APK es una compilación debug. Cada ejecución de GitHub Actions puede crear una clave debug distinta; si Android rechaza la instalación como actualización por incompatibilidad de firma, termina o cancela cualquier temporizador activo, desinstala la versión debug anterior e instala la nueva. La desinstalación borra los datos locales de la aplicación.

1. Instala el APK en Android. El `versionCode` 3 permite actualizar la instalación v0.1.1 con la misma firma de depuración del flujo.
2. Abre la aplicación y concede notificaciones.
3. Activa el acceso a alarmas exactas.
4. Inicia un temporizador corto y revisa que la notificación muestre una cuenta regresiva positiva y coherente.
5. Prueba también «Sumar 1 minuto» y «Finalizar».

## Configuración Android

- `applicationId`: `com.temporizador.inteligente`
- `minSdk`: 26 (Android 8.0)
- `targetSdk`: 35
- `compileSdk`: 36
- Java: 17
- Gradle: 9.6.0
