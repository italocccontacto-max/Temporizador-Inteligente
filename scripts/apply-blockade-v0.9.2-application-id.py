#!/usr/bin/env python3
"""Apply the BLOCKADE 0.9.2 standalone-install identity to reconstructed 0.9.1 sources."""
from pathlib import Path

ROOT = Path("irrovicas")


def replace_once(path: str, old: str, new: str, label: str) -> None:
    file = ROOT / path
    content = file.read_text(encoding="utf-8")
    count = content.count(old)
    if count != 1:
        raise SystemExit(f"{label}: expected exactly one match in {path}; found {count}")
    file.write_text(content.replace(old, new, 1), encoding="utf-8")


gradle = ROOT / "apps/blockade/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
for old in (
    'applicationId = "com.irrovicas.blockade"',
    "versionCode = 11",
    'versionName = "0.9.1"',
):
    if old not in g:
        raise SystemExit(f"Unexpected BLOCKADE version: missing {old!r}")
g = g.replace('applicationId = "com.irrovicas.blockade"',
              'applicationId = "com.irrovicas.ecosistema.blockade"', 1)
g = g.replace("versionCode = 11", "versionCode = 12", 1)
g = g.replace('versionName = "0.9.1"', 'versionName = "0.9.2"', 1)
gradle.write_text(g, encoding="utf-8")

manifest = ROOT / "apps/blockade/src/main/AndroidManifest.xml"
m = manifest.read_text(encoding="utf-8")
old_label = 'android:label="IRROVICAS BLOCKADE"'
if m.count(old_label) != 3:
    raise SystemExit("Unexpected manifest: expected three base app/admin labels")
m = m.replace(old_label, 'android:label="IRROVICAS BLOCKADE · 0.9.2"')
m = m.replace('android:label="IRROVICAS BLOCKADE · Notificaciones"',
              'android:label="IRROVICAS BLOCKADE 0.9.2 · Notificaciones"')
manifest.write_text(m, encoding="utf-8")

owner = ROOT / "apps/blockade/src/main/java/com/irrovicas/blockade/platform/BlockadeDeviceOwner.kt"
o = owner.read_text(encoding="utf-8")
commands = {
    "adb shell dpm set-device-owner --user 0 com.irrovicas.blockade/.admin.IrrovicasAdminReceiver":
    "adb shell dpm set-device-owner --user 0 com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver",
    "adb shell dpm remove-active-admin --user 0 com.irrovicas.blockade/.admin.IrrovicasAdminReceiver":
    "adb shell dpm remove-active-admin --user 0 com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver",
    "adb shell dpm remove-active-admin --user 0 com.irrovicas.blockade/.platform.BlockadeDeviceAdminReceiver":
    "adb shell dpm remove-active-admin --user 0 com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.platform.BlockadeDeviceAdminReceiver",
}
for old, new in commands.items():
    if o.count(old) != 1:
        raise SystemExit(f"Expected one DPM command in BlockadeDeviceOwner.kt: {old}")
    o = o.replace(old, new, 1)
owner.write_text(o, encoding="utf-8")

guide = ROOT / "apps/blockade/README_DEVICE_OWNER_ES.md"
d = guide.read_text(encoding="utf-8")
d = d.replace("# BLOCKADE 0.9.1 — Device Owner opcional y recuperación ADB",
              "# BLOCKADE 0.9.2 — paquete independiente, Device Owner opcional y recuperación ADB", 1)
marker = "## Qué se añadió en 0.9.1\n"
section = """## Qué se añadió en 0.9.2

- El identificador de aplicación cambió de `com.irrovicas.blockade` a `com.irrovicas.ecosistema.blockade`; Android la instala como una aplicación independiente.
- El nombre visible incluye `0.9.2` para distinguirla de la app anterior.
- El `namespace` y las clases Kotlin siguen bajo `com.irrovicas.blockade`; no se renombró el código interno.
- Los datos de la app anterior no se migran ni se comparten.
- Android solo permite un Device Owner por dispositivo/usuario. Si la app anterior sigue siendo Device Owner, esta nueva app puede instalarse, pero no asumir ese rol simultáneamente.

"""
if d.count(marker) != 1:
    raise SystemExit("Missing 0.9.1 section in Device Owner guide")
d = d.replace(marker, section + marker, 1)
d = d.replace("Lista de paquetes permitidos limitada a `com.irrovicas.blockade`.",
              "Lista de paquetes permitidos limitada a `com.irrovicas.ecosistema.blockade`.", 1)
d = d.replace("Se conserva el componente DPC utilizado por la implementación anterior:\n\n`com.irrovicas.blockade/.admin.IrrovicasAdminReceiver`",
              "La compilación nueva expone el receptor DPC con la misma clase Kotlin, pero bajo el nuevo paquete de aplicación:\n\n`com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver`\n\nNo es el mismo componente administrativo de la app antigua: esa instalación conserva el paquete `com.irrovicas.blockade`. La compilación nueva mantiene además su propio receptor clásico `com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.platform.BlockadeDeviceAdminReceiver`.", 1)
d = d.replace("adb shell dpm set-device-owner --user 0 com.irrovicas.blockade/.admin.IrrovicasAdminReceiver",
              "adb shell dpm set-device-owner --user 0 com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver", 1)
d = d.replace("APK debug 0.9.1", "APK debug 0.9.2")
d = d.replace("com.irrovicas.blockade/.admin.IrrovicasAdminReceiver",
              "com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver")
d = d.replace("adb shell dpm remove-active-admin --user 0 com.irrovicas.blockade/.admin.IrrovicasAdminReceiver",
              "adb shell dpm remove-active-admin --user 0 com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver")
d = d.replace("com.irrovicas.blockade/.platform.BlockadeDeviceAdminReceiver",
              "com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.platform.BlockadeDeviceAdminReceiver")
d = d.replace("adb shell dpm remove-active-admin --user 0 com.irrovicas.blockade/.platform.BlockadeDeviceAdminReceiver",
              "adb shell dpm remove-active-admin --user 0 com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.platform.BlockadeDeviceAdminReceiver")
d = d.replace("- Se conserva el nombre exacto del componente DPC de la implementación anterior para evitar romper la identidad de una instalación ya aprovisionada. Aun así, actualizar un APK firmado con otra clave puede requerir una migración de firma; esto no se ha probado en el teléfono.",
              "- La clase Kotlin del DPC se conserva dentro del namespace interno, pero el package de la app cambió: la instalación anterior y esta 0.9.2 son componentes administrativos distintos. La nueva app no hereda el Device Owner ni los datos de la anterior.")
d += """
\n## Instalación junto a la app anterior

El paquete `com.irrovicas.blockade` permanece intacto. Esta compilación utiliza `com.irrovicas.ecosistema.blockade`; Android debe ofrecer **Instalar**, no **Actualizar**. Si muestra Actualizar, cancela la instalación y verifica qué APK estás abriendo.
"""
guide.write_text(d, encoding="utf-8")

readme = ROOT / "README.md"
r = readme.read_text(encoding="utf-8")
r = r.replace("## BLOCKADE Core 0.9.1", "## BLOCKADE Core 0.9.2", 1)
r = r.replace("Se mantiene el receptor `.admin.IrrovicasAdminReceiver` de la app anterior como compatibilidad",
              "Se conserva la clase DPC `.admin.IrrovicasAdminReceiver` bajo el namespace interno, pero el package de aplicación cambió", 1)
r = r.replace("En 0.9.1 el APK debug se marca", "En 0.9.2 el APK debug se marca", 1)
r += """
\n## Identidad de instalación de BLOCKADE 0.9.2

El `applicationId` es `com.irrovicas.ecosistema.blockade`, distinto del paquete anterior `com.irrovicas.blockade`. Las dos aplicaciones pueden permanecer instaladas a la vez; sus datos no se comparten. Android admite un solo Device Owner por dispositivo/usuario: si la app anterior conserva ese rol, la nueva app no puede convertirse también en Device Owner hasta que el titular retire el rol anterior por el procedimiento autorizado.
"""
readme.write_text(r, encoding="utf-8")

# Guardrails: fail the workflow if the generated identity is not exactly what was intended.
final_gradle = gradle.read_text(encoding="utf-8")
if 'applicationId = "com.irrovicas.ecosistema.blockade"' not in final_gradle:
    raise SystemExit("BLOCKADE applicationId was not updated")
if 'applicationId = "com.irrovicas.blockade"' in final_gradle:
    raise SystemExit("Old BLOCKADE applicationId remains active")
if "com.irrovicas.ecosistema.blockade/com.irrovicas.blockade.admin.IrrovicasAdminReceiver" not in owner.read_text(encoding="utf-8"):
    raise SystemExit("DPC component command was not updated")
print("BLOCKADE 0.9.2 identity applied and verified.")
