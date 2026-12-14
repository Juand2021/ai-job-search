# Tablero "Mis postulaciones" + revisión automática de Gmail

Al terminar esta guía tendrás:

1. Un **tablero privado** (un artefacto de Claude que solo tu cuenta abre, en el PC y en el celular) con el historial de vacantes, la casilla "Ya apliqué", las etapas de cada postulación y un panel de **Novedades**.
2. Una **tarea programada** que cada 2 horas lee tu Gmail, detecta respuestas de las empresas (rechazos, "vieron tu hoja de vida", pruebas técnicas, entrevistas, ofertas) y las anota sola en el tablero, con el enlace al correo.

Necesitas una cuenta de Claude con Claude Code (plan Pro o superior) y una cuenta de Gmail.

---

## Paso 1: Crear el tablero (`/tablero`)

En Claude Code, dentro del repo, escribe:

```text
/tablero
```

Claude publica `dashboard/mis-postulaciones.html` como artefacto **privado**, le declara una base de datos que solo tú puedes leer y escribir (`dashboard/capabilities.json`) y guarda su URL en `pipeline.config.json` (`dashboard_url`, archivo que git no sube).

- Si tu Claude Code no tiene el conector de Artefactos, abre [claude.ai](https://claude.ai), adjunta `dashboard/mis-postulaciones.html` y pide: *"publica este archivo como artefacto privado con las capacidades de base de datos de dashboard/capabilities.json"*. Luego copia la URL en `pipeline.config.json`:

  ```json
  { "dashboard_url": "https://claude.ai/artifact/<tu-id>" }
  ```

- Abre el enlace: debe decir "Mis postulaciones". Guárdalo en favoritos del celular.

Cómo se llena:

| Quién | Qué escribe en el tablero |
|---|---|
| `/scrape-navegador`, `/postular` | Vacantes nuevas en "Historial de vacantes", con su enlace |
| Tú, en el tablero | "Ya apliqué", cambios de etapa, notas, borrar postulaciones |
| `/sincronizar` | Une el tracker de tu PC (`job_search_tracker.csv`) con el tablero, en los dos sentidos |
| La tarea de Gmail (paso 3) | Respuestas de las empresas, como eventos con enlace al correo |

## Paso 2: Conectar Gmail a Claude

1. Entra a [claude.ai](https://claude.ai) → **Configuración** → **Conectores**.
2. Busca **Gmail** y pulsa **Conectar**; inicia sesión con la cuenta donde recibes las respuestas de las empresas y acepta los permisos.
3. Comprueba en una conversación: *"busca en mi Gmail el último correo de Computrabajo"*. Si responde, quedó listo.

La tarea solo **lee** correos: el prompt le prohíbe responder, enviar, borrar, etiquetar o abrir enlaces.

> Si prefieres hacerlo a mano en vez de con la tarea, `/gmail-sync` hace la misma revisión en tu PC y te pregunta antes de escribir.

## Paso 3: Crear la tarea programada (cada 2 horas)

1. Abre [`docs/tarea-gmail-prompt.md`](tarea-gmail-prompt.md) y reemplaza `{{TABLERO_URL}}`, `{{CORREO}}` y `{{ZONA}}` (o pídele a Claude: *"lléname el prompt de docs/tarea-gmail-prompt.md con mis datos"*; `/tablero` lo ofrece al final). No guardes la versión llena en el repo.
2. Ve a [claude.ai/code/routines](https://claude.ai/code/routines) (también en la app de escritorio: pestaña **Code** → **Scheduled**, o en la terminal con `/schedule`) y pulsa **New task**.
3. Llena el formulario:
   - **Nombre:** `Revisar respuestas de empresas en Gmail`
   - **Prompt:** el texto del bloque de `tarea-gmail-prompt.md`, ya lleno.
   - **Trigger → Schedule:** personalizado, cron `47 7-21/2 * * *` en tu zona horaria (cada 2 horas de 7:47 a. m. a 9:47 p. m.). Si prefieres menos, `47 7,13,19 * * *` (3 veces al día).
   - **Repository:** este repositorio (así la tarea tiene terminal para leer la hora; el prompt le prohíbe tocar el repo).
   - **Connectors:** marca **Gmail** y **Claude Artifacts** (el de artefactos). Quita los que no necesite.
   - **Notificaciones:** activa las push si quieres el aviso en el celular.
4. Pulsa **Run now** una vez para probar. El resumen debe empezar con lo más importante ("Rechazo: ...", "Entrevista: ...") o decir "sin novedades", y el tablero debe mostrar en **Novedades** la hora de la última revisión.

## Paso 4: El día a día

```text
/scrape-navegador          busca vacantes nuevas y las pone en el tablero
/postular <enlace>         evalúa, te pregunta tus habilidades y arma la hoja de vida (meta 90+)
(tú envías la postulación desde el portal y marcas "Ya apliqué" en el tablero)
/sincronizar               une el tracker de tu PC con el tablero
```

La tarea de Gmail hace el resto: cuando una empresa responde, lo verás en **Novedades**.

## Problemas comunes

| Síntoma | Qué hacer |
|---|---|
| El tablero dice "Ábrelo con tu cuenta de Claude para ver tus datos" | Ábrelo con la misma cuenta que lo creó (es privado). |
| La tarea dice que no encuentra las herramientas `db_*` | Agrega el conector de Artefactos a la tarea (paso 3). |
| La tarea no ve Gmail | Reconecta Gmail en Configuración → Conectores y agrégalo a la tarea. |
| Un correo quedó "sin emparejar" | La empresa o el cargo no coincidió con ninguna postulación; revísalo en Novedades y corrige a mano. |
| Computrabajo dice "tu candidatura sigue avanzando" pero era un rechazo | Es normal: el estado real está en los enlaces del correo y la tarea ya lo lee de ahí. |
