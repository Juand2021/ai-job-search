# Primeros pasos

Este repositorio es un asistente de búsqueda de empleo que corre en **Claude Code**: busca vacantes, evalúa tu afinidad con cada una, te pregunta por tus habilidades, arma tu hoja de vida a la medida en LaTeX (1 página, lista para ATS), lleva el historial de tus postulaciones en un tablero privado y revisa tu Gmail para anotar las respuestas de las empresas. Está pensado para buscar empleo en Colombia y en español (funciona también en inglés).

**Nunca envía una postulación por ti:** el clic final siempre es tuyo.

## 1. Instalar

1. [Claude Code](https://code.claude.com/docs) (terminal, app de escritorio o claude.ai/code).
2. Python 3.10+ y Git.
3. LaTeX para compilar las hojas de vida: [MiKTeX](https://miktex.org/) en Windows; en Linux `texlive-luatex texlive-latex-extra fonts-crosextra-carlito`. Detalles en [`SETUP.md`](../SETUP.md).
4. Clona tu copia del repositorio y ábrela con Claude Code.

## 2. Tu perfil (`/setup`)

```text
/setup
```

Claude te entrevista (o lee tu hoja de vida en PDF desde `documents/`) y llena tu perfil, tus criterios de evaluación y tus hojas maestras. Responde con calma: la regla del proyecto es **no asumir nada**, así que preguntará todo lo que no esté claro.

Las hojas maestras vienen llenas con una **persona ficticia** (Valentina Ríos Cárdenas) solo como ejemplo de formato; `/setup` las reemplaza con tus datos.

## 3. Tus datos personales no se suben

Tu perfil y tus hojas de vida viven en archivos que, en el repositorio público, son plantillas. Al terminar, `/setup` corre:

```bash
python tools/datos_personales.py guardar
```

que copia tus archivos a la carpeta `personal/` (git la ignora) y le dice a git que no vea los cambios de esos archivos. También guarda en `personal/frases-privadas.txt` tu nombre, correo y teléfono: un hook local bloquea cualquier commit que los contenga.

| Cuando... | Corre |
|---|---|
| Editaste tu perfil | `python tools/datos_personales.py guardar` |
| Cambias de computador o clonas de nuevo | copia tu carpeta `personal/` a la raíz del repo y corre `python tools/datos_personales.py aplicar` |
| Vas a hacer `git pull` | `python tools/datos_personales.py quitar`, luego `git pull`, luego `aplicar` |
| Quieres confirmar que nada personal se va a subir | `python tools/datos_personales.py revisar` |
| Quieres ver el estado | `python tools/datos_personales.py estado` |

Haz una copia de respaldo de `personal/` (por ejemplo en tu nube privada): es la única copia de tu perfil fuera de tu PC.

> En Linux o Mac usa `python3` en vez de `python`.

## 4. Tablero y Gmail

Sigue [`tablero-y-gmail.md`](tablero-y-gmail.md): `/tablero` crea tu tablero privado, y en dos pasos más conectas Gmail y creas la tarea que revisa respuestas cada 2 horas.

## 5. Postularte

```text
/scrape-navegador            buscar vacantes nuevas (portales colombianos y empresas objetivo)
/postular <enlace o texto>   evaluar, preguntarte tus habilidades y crear la hoja de vida
/outcome <empresa>           registrar que enviaste la postulación o lo que pasó después
/sincronizar                 unir el tracker de tu PC con el tablero
/interview <empresa>         preparar una entrevista
```

`/postular` siempre se detiene **una vez** antes de escribir: te muestra cada requisito de la vacante que no está claro en tu perfil y te pregunta si lo tienes y dónde lo usaste. La meta es una afinidad de **90 o más** sin inventar nada; lo que confirmas queda guardado en tu perfil para las siguientes vacantes. Ajustes en [`postular.md`](postular.md).
