# Home IoT — ESP8266 + Firebase (control de LED por umbral)

**Proyecto GCP:** `home-iot-0-01`
**Última actualización:** 14 agosto 2026 (proyecto funcional end-to-end: web → Firestore → ESP8266 → LED)

## Objetivo

Un ESP8266 consulta en la nube un valor umbral (`threshold`) para decidir si activa o no un LED. El valor se lee desde Firestore y se edita desde una web mobile-first con login de Google, desplegada en Firebase Hosting.

## Decisiones de arquitectura

### Por qué Firestore (y no Blynk / ThingSpeak / AWS IoT Core / etc.)

Se evaluaron varias plataformas IoT (Blynk, ThingSpeak, Adafruit IO, AWS IoT Core, Node-RED + MQTT self-hosted). Se descartaron por:
- Requerir cuentas/plataformas externas a Google Cloud, donde ya vive la infraestructura de MapIt (Cloud Run, MongoDB Atlas).
- Mayor complejidad para un caso de uso tan simple (un único valor de configuración).

Se eligió **Firestore** porque:
- Free tier permanente y generoso (ver límites abajo), sin coste ni tarjeta.
- REST API directa, apta para un microcontrolador con recursos limitados.
- Sin "cold starts" (a diferencia de exponer el valor vía Cloud Run).
- Convive en el mismo proyecto de GCP que el resto de infraestructura personal.

### Firebase vs Google Cloud

Firebase es una capa sobre Google Cloud pensada para consumo directo desde cliente (móvil/web/microcontrolador), con SDKs simplificados y reglas de seguridad declarativas. Firestore es el mismo producto en ambas consolas (Firebase y GCP), comparte proyecto, cuotas y facturación.

- **Firebase** → para que el ESP8266 y la futura web hablen directo con la base de datos, sin backend intermedio.
- **Google Cloud puro (Cloud Run)** → reservado para APIs con lógica de negocio, como el backend de MapIt.

## Estado actual

| Elemento | Estado |
|---|---|
| Proyecto Firebase creado | ✅ `home-iot-0-01` |
| Firestore creada | ✅ Modo Nativo, región `europe-southwest1` (Madrid) |
| Plan | ✅ Spark (`freeTier: true` confirmado por `gcloud`) |
| Colección `iot_bd` / documento `esp8266_01` con campo `threshold` | ✅ Creado (`threshold: 25`) |
| Reglas de seguridad publicadas | ✅ Lectura pública; escritura solo autenticada |
| Lectura verificada vía REST API | ✅ Confirmado con y sin autenticación |
| Firmware ESP8266 (lectura + control LED) | ✅ Verificado end-to-end |
| Web para editar el umbral | ✅ Desplegada en Firebase Hosting, control por móvil verificado |

## Próximos pasos

1. Endurecer TLS en el firmware: sustituir `setInsecure()` por validación real del certificado (Google Trust Services root CA).
2. Restringir la regla de escritura de `request.auth != null` (cualquier cuenta Google) a `request.auth.uid == "TU_UID"` (solo tu cuenta) — el UID se obtiene en Firebase console → Authentication → Users tras el primer login.

## Web de escritura

**Stack:** HTML/JS estático (sin build ni framework) + Firebase SDK modular v12.17.1 vía CDN (`gstatic.com`), Firebase Authentication (Google Sign-In) y Firestore.

**URL en producción:** https://home-iot-0-01.web.app

**Estructura del repo local:**
```
ESP8266_01/
├── firmware/
│   └── main_esp8266_firestore.py
├── WEB/
│   └── index.html
├── firebase.json
├── .firebaserc
└── home-iot-esp8266-firebase.md
```

**Diseño:** mobile-first, dial circular (gauge) de 0-50°C como control principal del umbral — con degradado frío→cálido, más stepper (+/-) y slider para ajuste fino. Sin `<form>`, sin dependencias de build.

**Flujo de autenticación:** Google Sign-In vía `signInWithPopup`. Sin sesión, solo se ve el botón de login; autenticado, se ve el control y el valor actual leído de Firestore. Cada guardado escribe `threshold`, `updatedAt` (`serverTimestamp`) y `updatedBy` (email) con `setDoc(..., { merge: true })`.

**Despliegue:**
```bash
npm install -g firebase-tools
cd ESP8266_01
firebase login
firebase init hosting   # directorio público: WEB · no SPA · no overwrite de index.html
firebase deploy --only hosting
```

**Reglas de seguridad actualizadas** (lectura pública sin cambios, escritura ahora permitida a cualquier usuario autenticado con Google — pendiente restringir a un solo UID, ver próximos pasos):
```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /iot_bd/{document} {
      allow read: if true;
      allow write: if request.auth != null;
    }
  }
}
```

**Incidencia durante el despliegue:** `firebase init` fallaba con `Failed to list Firebase projects` (401 al refrescar el token OAuth). Causa: sesión local del CLI caducada (token guardado desde noviembre 2025). Solución: `firebase logout` + `firebase login` para regenerar credenciales desde cero.

**Prueba end-to-end verificada:** cambio de umbral desde el móvil (web en producción) reflejado correctamente en el LED del ESP8266 tras el siguiente ciclo de polling.

## Firmware ESP8266

**Framework:** MicroPython (no Arduino/C++ — se detectó por la sintaxis `dht.DHT11(Pin(14))` del sensor ya en uso).

**Archivo:** `main_esp8266_firestore.py`

- Sensor: DHT11 en `Pin(14)`, se compara la **temperatura** contra el `threshold`.
- Actuador: LED integrado en `Pin(2)` (activo en LOW; ajustar según placa).
- Polling cada 30s (~2.880 lecturas/día, muy por debajo del límite gratuito de 50.000/día).
- Dependencia externa: `urequests.py` (no incluida en el firmware por defecto, hay que subirla al dispositivo junto al script — [micropython-lib](https://github.com/micropython/micropython-lib/blob/master/python-ecosys/urequests/urequests.py)).
- TLS sin verificar (`ussl` sin validación de certificado) — pendiente de endurecer, ver próximos pasos.

> Nota: existe también una versión inicial en Arduino/C++ (`esp8266_firestore_threshold.ino`) escrita antes de confirmar que el dispositivo corre MicroPython. Se mantiene en el repo por si en el futuro se migra a ese framework, pero **no es la que se usa actualmente**.

**Prueba end-to-end verificada:** se cambió el `threshold` de 25 a 28 desde la consola de Firebase mientras el firmware corría. El siguiente ciclo de polling (≤30s) detectó el cambio correctamente:

```
Umbral actualizado: 25
Temperatura: 31 | Umbral: 25
...
Umbral actualizado: 28
Temperatura: 31 | Umbral: 28
```

Confirma el flujo completo: Firestore → lectura periódica → comparación con sensor → actualización del LED.

## Notas técnicas

**Reglas de seguridad iniciales (histórico — ver sección "Web de escritura" para la versión vigente):**
```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /iot_bd/{document} {
      allow read: if true;
      allow write: if false;
    }
  }
}
```

**Verificación de lectura pública (sin token, tal como lo hará el ESP8266):**
```bash
curl "https://firestore.googleapis.com/v1/projects/home-iot-0-01/databases/(default)/documents/iot_bd/esp8266_01"
```
Confirmado: devuelve el documento correctamente sin autenticación.

**Endpoint REST para lectura (sin autenticación, según reglas publicadas):**
```
GET https://firestore.googleapis.com/v1/projects/home-iot-0-01/databases/(default)/documents/iot_bd/esp8266_01
```

**Comando de consulta verificado desde Cloud Shell (usa el token de gcloud, autenticado — para depuración desde tu propia cuenta):**
```bash
curl -H "Authorization: Bearer $(gcloud auth print-access-token)" \
  "https://firestore.googleapis.com/v1/projects/home-iot-0-01/databases/(default)/documents/iot_bd"
```
Respuesta confirmada:
```json
{
  "documents": [
    {
      "name": "projects/home-iot-0-01/databases/(default)/documents/iot_bd/esp8266_01",
      "fields": { "threshold": { "integerValue": "25" } },
      "createTime": "2026-08-14T09:05:37.320244Z",
      "updateTime": "2026-08-14T09:05:37.320244Z"
    }
  ]
}
```

**Comandos gcloud usados:**
```bash
gcloud config set project home-iot-0-01
gcloud firestore databases describe --database='(default)'
gcloud firestore databases list
```
> Nota: las reglas de seguridad de Firestore **no** se gestionan con `gcloud ... get-iam-policy` (eso es IAM de proyecto). Se gestionan desde la consola de Firebase (pestaña "Reglas") o con Firebase CLI (`firebase deploy --only firestore:rules`).

**Límites del free tier de Firestore (plan Spark):**
- 1 GiB almacenado
- 50.000 lecturas/día
- 20.000 escrituras/día
- 20.000 eliminaciones/día
- 10 GiB de salida/mes

**Aviso importante:** desde el 3 de febrero de 2026, el bucket por defecto de **Cloud Storage for Firebase** requiere plan Blaze (pago por uso) — ya no funciona en Spark. Firestore no se ve afectado por este cambio. Mientras no se necesite subir archivos binarios, no activar Cloud Storage for Firebase para mantenerse en el tier gratuito.
