# ESP8266_01 — control de LED por umbral de temperatura (Firebase)

Contexto rápido para trabajar con Claude Code en este dispositivo. Reglas
generales del repo en [`../CLAUDE.md`](../CLAUDE.md). Bitácora completa
(arquitectura, decisiones, estado, próximos pasos) en
[`../home-iot-esp8266-firebase.md`](../home-iot-esp8266-firebase.md) —
consúltala para el porqué de las decisiones, este fichero es solo el qué.

## Proyecto Firebase

- ID de proyecto: `home-iot-0-01`.
- Firestore modo Nativo, región `europe-southwest1` (Madrid), plan **Spark**
  (free tier) — no activar Cloud Storage for Firebase.
- Documento único: `iot_bd/esp8266_01` → `{ threshold: number, updatedAt: timestamp, updatedBy: string }`.

## Firmware — `firmware/Interruptor Firebase.py`

- MicroPython (no Arduino/C++). Hay un `.ino` antiguo mencionado en la
  bitácora que **no se usa actualmente** — no lo toques salvo que se pida
  migrar a Arduino.
- Pines: LED integrado `Pin(2)` (activo en LOW), sensor DHT11 en `Pin(14)`.
- Poll a Firestore cada 30s vía REST (`urequests`, no incluida por defecto
  en el firmware — hay que subirla al dispositivo junto al script).
- TLS sin verificar (`ussl`/`setInsecure()`) — pendiente endurecer con la
  CA root de Google Trust Services (ver próximos pasos en la bitácora).
- **El SSID y la password del WiFi están hardcodeados en texto plano en el
  script.** Es un problema conocido, señálalo en cualquier revisión pero no
  lo cambies de forma unilateral.

## Web — `WEB/index.html`

- Single-file HTML/JS/CSS, sin build, Firebase SDK modular v12.17.1 vía CDN
  (`gstatic.com`).
- Auth: Google Sign-In (`signInWithPopup`). Sin sesión solo se ve el botón
  de login; autenticado se ve el gauge/slider y el valor leído de Firestore.
- Guardar escribe `threshold`, `updatedAt` (`serverTimestamp()`) y
  `updatedBy` (email) con `setDoc(..., { merge: true })`.
- Desplegado en Firebase Hosting: https://home-iot-0-01.web.app

## Reglas de seguridad Firestore (vigentes)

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

Pendiente (ver bitácora): restringir `allow write` a
`request.auth.uid == "<TU_UID>"` en vez de cualquier cuenta Google
autenticada.

## Comandos de despliegue

```bash
cd ESP8266_01
firebase deploy --only hosting          # solo la web
firebase deploy --only firestore:rules  # solo reglas de seguridad
```

## Pendientes conocidos (ver bitácora para más detalle)

1. TLS real en firmware (validar certificado, no `setInsecure()`).
2. Restringir la regla de escritura a un único UID.
