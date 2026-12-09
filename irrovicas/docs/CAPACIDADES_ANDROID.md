# Capacidades Android — límites y decisiones

| Capacidad | Requisito real | Regla de diseño |
|---|---|---|
| Usage Stats | `PACKAGE_USAGE_STATS` y concesión manual del usuario desde Ajustes. | No es un permiso runtime corriente; BLOCKADE no puede concedérselo a sí misma. |
| Accesibilidad | El usuario debe activar el servicio expresamente en Ajustes. | No se activa ocultamente ni se asume disponibilidad permanente. |
| Device Owner | Aprovisionamiento como propietario del dispositivo o rol administrativo elegible. | Una APK normal no adquiere ese rol al instalarse. |
| Overlay | Acceso especial concedido manualmente. | No es un mecanismo universal de enforcement. |
| Ubicación | Permisos runtime y restricciones para uso en segundo plano. | Condición opcional; la regla debe definir qué ocurre si no está disponible. |
| Wi-Fi/red | APIs y permisos cambian según versión Android. | No se supone acceso irrestricto a identificadores de red. |
| Batería/segundo plano | Doze, límites de ejecución y personalizaciones del fabricante. | No se promete ejecución ininterrumpida. |
| Desinstalación / Safe Mode | Control del sistema operativo y roles administrativos específicos. | No se promete impedirlo en una APK convencional. |

METRICS será local-first. La exportación futura requerirá consentimiento específico, propósito, destinatario y revocación. Strict Mode no ocultará su estado ni impedirá el acceso a funciones de recuperación del dispositivo.
