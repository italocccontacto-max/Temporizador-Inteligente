# Temporizador Inteligente

Proyecto Android en Kotlin. La fuente candidata **v0.1.1** está publicada en este repositorio como ZIP.

## Archivo fuente

- [temporizador-inteligente-v0.1.1-candidato.zip](temporizador-inteligente-v0.1.1-candidato.zip)
- SHA-256 esperado: `5813a5dd22fe769106bdb22c71f91bf639c4c510343f935fb23c785de0022826`

El workflow de compilación está en `.github/workflows/build-apk.yml` (raíz del repositorio). Verifica la integridad del ZIP, lo extrae, ejecuta las pruebas unitarias y construye el APK debug con JDK 17, Gradle 9.6.0 y Android SDK 36.

## Generar el APK desde GitHub

1. Abre la pestaña **Actions** de este repositorio.
2. Selecciona **Build Android APK**.
3. Pulsa **Run workflow**, deja seleccionada la rama `main` y vuelve a pulsar **Run workflow**.
4. Abre la ejecución recién creada. Espera a que termine.
5. Cuando el resultado sea verde (**Success**), baja hasta **Artifacts**.
6. Descarga `temporizador-inteligente-debug-apk` y extrae ese ZIP. Dentro estará `app-debug.apk`.

También se puede abrir directamente el workflow: https://github.com/italocccontacto-max/Temporizador-Inteligente/actions/workflows/build-apk.yml

## Instalar en Android

1. Descarga `app-debug.apk` en el teléfono.
2. Ábrelo desde Descargas y confirma la instalación. Si Android lo solicita, permite temporalmente que el navegador/gestor de archivos instale esta aplicación.
3. Abre **Temporizador inteligente** y permite las notificaciones.
4. En la app, entra en **Permitir alarmas exactas** y activa el permiso para alarmas y recordatorios.
5. Cuando uses reconocimiento de voz, concede el permiso de micrófono.
6. Para el botón del panel, pulsa **Añadir botón a Ajustes rápidos** y acepta la solicitud de Android.

## Estado de verificación

- El ZIP publicado coincide byte por byte con el archivo candidato local (mismo tamaño y SHA de objeto Git).
- El workflow se encuentra activo y configurado en la raíz.
- **La compilación Android aún no está verificada**: debe completarse una ejecución de Actions con resultado verde. El APK debug todavía no debe considerarse generado hasta que aparezca en Artifacts.
- Después de instalarlo, todavía hace falta probar el temporizador en un dispositivo físico, incluidos los permisos y los avisos con la pantalla apagada.

## Datos de compilación

- Nombre: `0.1.1`
- `applicationId`: `com.temporizador.inteligente`
- `minSdk`: 26 (Android 8.0)
- `targetSdk`: 35
- `compileSdk`: 36
