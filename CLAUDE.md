# IoT Home — proyectos multi-dispositivo (Firmware + Firebase)

Repo personal de proyectos IoT domésticos. Cada dispositivo vive en su propia
carpeta de primer nivel con firmware, web de control y documentación propios.
Este fichero contiene las reglas **generales**, válidas para todos los
dispositivos. Cada dispositivo tiene además su propio `CLAUDE.md` con
contexto específico.

## Estructura del repo

```
FireBase/
├── CLAUDE.md                  <- este fichero (reglas generales)
├── .claude/agents/            <- agentes compartidos entre dispositivos
└── <DISPOSITIVO>/
    ├── CLAUDE.md               <- contexto específico del dispositivo
    ├── firmware/                <- código del microcontrolador
    ├── WEB/                     <- web de control (Firebase Hosting)
    ├── firebase.json, .firebaserc
    ├── .claude/skills/           <- skills de Firebase/Firebase-adjacent
    └── <dispositivo>-*.md        <- bitácora/documentación del proyecto
```

Dispositivos actuales:
- **`ESP8266_01/`** — control de LED por umbral de temperatura vía
  Firestore. Ver [`ESP8266_01/CLAUDE.md`](ESP8266_01/CLAUDE.md) y la
  bitácora [`ESP8266_01/../home-iot-esp8266-firebase.md`](home-iot-esp8266-firebase.md).

Al añadir un dispositivo nuevo, sigue la misma estructura (`firmware/`,
`WEB/`, `firebase.json`, `.firebaserc`, `CLAUDE.md` propio) para que los
agentes genéricos de `.claude/agents/` funcionen sin cambios.

## Stack y convenciones

- Microcontrolador: MicroPython por defecto (ver el `CLAUDE.md` de cada
  dispositivo si usa Arduino/C++ en su lugar).
- Backend: Firebase (Firestore para datos/config, Auth para login, Hosting
  para la web de control). Sin backend intermedio — el firmware y la web
  hablan directo con Firestore vía REST/SDK.
- Web de control: HTML/JS/CSS en un único fichero, mobile-first, **sin
  build ni framework** (no añadir webpack/vite/npm salvo que se pida
  explícitamente).
- El `apiKey` dentro de `firebaseConfig` en la web es público por diseño
  (es así como funcionan las apps web de Firebase) — no es un secreto y no
  hace falta ocultarlo.
- Credenciales de infraestructura (WiFi, tokens, etc.) hardcodeadas en
  firmware **sí son un problema real** — señálalas en cualquier revisión,
  pero no las edites/roques sin que se pida explícitamente.

## Estado del repo

- Todavía no es un repositorio git. Si se inicializa, decidir con el
  usuario si cada dispositivo comparte el mismo repo o tiene el suyo antes
  de asumir nada.

## Agentes disponibles (`.claude/agents/`)

| Agente | Cuándo usarlo |
|---|---|
| `firmware-reviewer` | Tras editar código en `<dispositivo>/firmware/` |
| `firestore-auditor` | Cambios en reglas de seguridad, auth o lecturas/escrituras a Firestore |
| `web-ui-reviewer` | Tras editar la web de control (`WEB/*.html`) |
| `deploy-checklist` | Antes de un `firebase deploy` |
| `github-ops` | Estado de commits, PRs y GitHub Actions (cuando haya repo/remoto) |

Al terminar cada iteración de trabajo (una tarea o cambio lógico completo),
propón al usuario qué agentes de esta tabla son relevantes según lo que se
haya tocado (p. ej. un cambio solo en `firmware/` no necesita
`web-ui-reviewer`) y espera confirmación antes de lanzarlos.

## Reglas generales de trabajo

- Las skills de Firebase ya instaladas en `<dispositivo>/.claude/skills/`
  son la referencia antes de improvisar sobre Firestore/Auth/Hosting/Security
  Rules — consúltalas primero.
- No propongas migrar el free tier (Spark) a Blaze sin que el usuario lo
  pida explícitamente; es una decisión de coste.
- Los ficheros `*.md` de bitácora por dispositivo (arquitectura, estado,
  próximos pasos) son la fuente de verdad del historial de decisiones —
  actualízalos cuando el usuario confirme un cambio de estado relevante
  (nuevo hito, incidencia resuelta, próximo paso completado), no en cada
  edición menor.
