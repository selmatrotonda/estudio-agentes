# Estudio Agentes · Study Agents

> 🇪🇸 [Español](#-español) · 🇬🇧 [English](#-english)

> 🚧 **Estado / Status:** los cuatro agentes y la oficina visual están programados y cubiertos por pruebas automáticas; falta la primera ejecución con la API real. · All four agents and the visual office are implemented and covered by automated tests; the first run against the real API is pending.

![La oficina pixel art: cuatro agentes en sus mesas, el plan de hoy y las próximas entregas](docs/oficina.jpg)

---

## 🇪🇸 Español

### El problema

Estudio Ingeniería de Organización Industrial a distancia mientras trabajo a media jornada. Tengo dos problemas:

1. **No sé qué tengo que estudiar cada día.**
2. **Me cuesta tener controladas las entregas y sus fechas.**

El material está repartido en muchos PDFs (guías docentes, temas, enunciados), y las fechas cambian entre asignaturas y documentos.

### La solución

Un sistema de **cuatro agentes de IA** que colaboran, cada uno con un papel concreto:

| Agente | Qué hace | ¿Usa IA? |
|---|---|---|
| 📚 **Campus** | Lee los PDFs que descargo del campus y extrae temario, tareas y fechas de entrega. | Sí |
| 🗓️ **Planificador** | Con esas fechas y mi disponibilidad, genera un plan de estudio semanal y diario. | Calcula con código; la IA solo lo explica (opcional) |
| 🧑‍🎓 **Alumno** | Mi "gemelo": solo conoce los temas que marco como estudiados y resuelve ejercicios de práctica. | Sí |
| 👩‍🏫 **Profe** | Crea ejercicios a partir del temario, corrige y detecta qué conceptos debo repasar. | Sí |

Las lagunas que detecta el Profe vuelven al Planificador, que añade repasos al plan: **un ciclo que se ajusta a lo que realmente sé**.

### Cómo funciona

```
PDFs ──► Campus ──► calendario + temario ──► Planificador ──► plan diario
                                                  ▲
                                                  │ lagunas
             temas estudiados ──► Alumno ◄──► Profe
```

- **Cada agente es un módulo de Python** con su propio papel e instrucciones (`src/estudio/agentes/`).
- **Se comunican mediante ficheros JSON** en `datos/`: cada paso se puede revisar y corregir a mano.
- **Un orquestador decide el orden** (`orquestador.py`). La IA no decide el flujo, así es predecible y fácil de depurar.
- **El Planificador usa un algoritmo clásico** de secuenciación (*Earliest Deadline First*) con capacidad diaria limitada: es un problema de organización de la producción, y el código no se equivoca con las fechas.
- **Salidas estructuradas:** Claude responde siempre con objetos validados (Pydantic), nunca con texto libre.
- **Una sola puerta a la API** (`llm.py`): gestiona errores, apunta el coste de cada llamada y permite probarlo todo sin gastar.

### Uso ético

El Agente Alumno **solo hace ejercicios de práctica** generados a partir del manual. Por diseño, ni el Alumno ni el Profe reciben los enunciados de las actividades evaluables (hay una prueba automática que lo comprueba), y el sistema no genera nada que se entregue en la universidad.

### Privacidad

Los PDFs del campus y mis datos personales **no se publican**: `materiales/`, `datos/` y la clave de API (`.env`) están excluidos de Git. La demo pública usa dos asignaturas inventadas en `ejemplo/`.

### Instalación

Necesitas [uv](https://docs.astral.sh/uv/) (instala Python y las librerías automáticamente).

```bash
git clone https://github.com/selmatrotonda/estudio-agentes.git
cd estudio-agentes
uv sync
```

Para los comandos con IA, copia `.env.example` como `.env` y pon tu clave de API de Anthropic.

### Uso

Prueba la demo con las asignaturas de ejemplo (no necesita clave ni gasta nada):

```bash
uv run estudio --datos ejemplo/datos --hoy 2026-12-01 plan
```

Con tus propias asignaturas:

```bash
uv run estudio inventario                  # qué PDFs hay y cuánto costaría leerlos (gratis)
uv run estudio campus sistemas             # el Agente Campus lee la asignatura (IA)
uv run estudio entregas                    # próximas entregas
uv run estudio estudiado sistemas 1 2      # marca los temas 1 y 2 como estudiados
uv run estudio hoy                         # qué toca hoy
uv run estudio plan --dias 7 --explicar    # plan semanal explicado por la IA
uv run estudio practicar sistemas 1        # Profe ⇄ Alumno: práctica y lagunas (IA)
uv run estudio practicar sistemas 1 --yo   # igual, pero respondes tú
uv run estudio gastos                      # cuánto llevas gastado en la API
```

### La oficina

```bash
uv run estudio oficina                                              # con tus datos
uv run estudio --datos ejemplo/datos --hoy 2026-12-01 oficina --demo  # demo: los agentes simulan una jornada
```

Se abre en el navegador (`http://localhost:8000`). Cada agente es un personaje en su mesa y cambia según lo que hace: Campus lee con un libro sacado de la estantería, el Planificador rellena el calendario de la pared, el Alumno escribe con lápiz, el Profe corrige en rojo… y cuando descansan, café y zetas. El flexo de quien trabaja se enciende, la ventana muestra el cielo según la hora real y el reloj de la pared marca la hora de verdad. Al lado: qué toca hoy y las próximas entregas.

Funciona con un pequeño servidor de la librería estándar de Python que lee `datos/estado_agentes.json`, donde cada agente apunta lo que está haciendo. El arte está dibujado con código, píxel a píxel (sin imágenes externas), y el suelo de azulejos es un guiño a Valencia.

Pruebas automáticas: `uv run pytest`

### Tecnología

- **Python 3.13** + **SDK oficial de Anthropic** (Claude Opus 5.5 por defecto, configurable).
- **Pydantic** para los modelos de datos y las salidas estructuradas.
- **pypdf** para extraer el texto de los PDFs en local (menos tokens, menos coste).
- **uv** para gestionar Python y dependencias; **pytest** para las pruebas.

### Hoja de ruta

- [x] Fase 0 — Preparación del proyecto
- [x] Fase 1 — Agente Campus
- [x] Fase 2 — Agente Planificador → **MVP**
- [x] Fase 3 — Agente Alumno
- [x] Fase 4 — Agente Profe y ciclo de repaso
- [ ] Fase 5 — Primera ejecución con mis asignaturas reales, ajuste de instrucciones y costes
- [x] Fase 6 — Oficina visual en pixel art
- [ ] Fase 7 — Demo grabada (GIF) y documentación final

---

## 🇬🇧 English

### The problem

I study Industrial Organization Engineering online while working part-time. I have two problems:

1. **I don't know what to study each day.**
2. **It's hard to keep track of assignments and their deadlines.**

The material is spread across many PDFs (course guides, units, assignment briefs), and deadlines vary between courses and documents.

### The solution

A system of **four collaborating AI agents**, each with a specific role:

| Agent | What it does | Uses AI? |
|---|---|---|
| 📚 **Campus** | Reads the PDFs I download from the university campus and extracts the syllabus, assignments and deadlines. | Yes |
| 🗓️ **Planner** | Uses those deadlines and my availability to build a weekly and daily study plan. | Computed in code; AI only explains it (optional) |
| 🧑‍🎓 **Student** | My "twin": it only knows the units I mark as studied and solves practice exercises. | Yes |
| 👩‍🏫 **Teacher** | Creates exercises from the syllabus, grades answers and finds which concepts I need to review. | Yes |

The gaps the Teacher finds feed back into the Planner, which schedules reviews: **a loop that adapts to what I actually know**.

### How it works

```
PDFs ──► Campus ──► calendar + syllabus ──► Planner ──► daily plan
                                               ▲
                                               │ gaps
             studied units ──► Student ◄──► Teacher
```

- **Each agent is a Python module** with its own role and instructions (`src/estudio/agentes/`).
- **Agents communicate through JSON files** in `datos/`: every step can be reviewed and fixed by hand.
- **An orchestrator decides the order** (`orquestador.py`). The AI doesn't control the flow, which keeps it predictable and easy to debug.
- **The Planner uses a classic scheduling algorithm** (*Earliest Deadline First*) with limited daily capacity: it is a production-planning problem, and code doesn't get dates wrong.
- **Structured outputs:** Claude always answers with validated objects (Pydantic), never free text.
- **A single gateway to the API** (`llm.py`): handles errors, logs the cost of each call and makes everything testable without spending money.

### Ethical use

The Student agent **only does practice exercises** generated from the course textbook. By design, neither the Student nor the Teacher ever receives graded assignment briefs (an automated test checks this), and the system never produces anything that is submitted to the university.

### Privacy

Campus PDFs and personal data are **never published**: `materiales/`, `datos/` and the API key (`.env`) are excluded from Git. The public demo uses two made-up courses in `ejemplo/`.

### Installation

You need [uv](https://docs.astral.sh/uv/) (it installs Python and the libraries automatically).

```bash
git clone https://github.com/selmatrotonda/estudio-agentes.git
cd estudio-agentes
uv sync
```

For AI commands, copy `.env.example` to `.env` and add your Anthropic API key.

### Usage

Try the demo with the example courses (no key needed, costs nothing):

```bash
uv run estudio --datos ejemplo/datos --hoy 2026-12-01 plan
```

See the Spanish section above for the full list of commands. Run the tests with `uv run pytest`.

### The office

```bash
uv run estudio --datos ejemplo/datos --hoy 2026-12-01 oficina --demo
```

Opens a pixel-art office in the browser where each agent is a character at its desk whose animation follows what it is doing (reading, planning, solving exercises, grading, resting). The working agent's desk lamp switches on, the window shows the sky for the real time of day and the wall clock shows the actual time. A side panel lists today's study blocks and upcoming deadlines. It is served by a tiny standard-library Python server that reads `datos/estado_agentes.json`; all the art is drawn in code, pixel by pixel.

### Tech stack

- **Python 3.13** + the official **Anthropic SDK** (Claude Opus 5.5 by default, configurable).
- **Pydantic** for data models and structured outputs.
- **pypdf** to extract PDF text locally (fewer tokens, lower cost).
- **uv** for Python and dependencies; **pytest** for tests.

### Roadmap

- [x] Phase 0 — Project setup
- [x] Phase 1 — Campus agent
- [x] Phase 2 — Planner agent → **MVP**
- [x] Phase 3 — Student agent
- [x] Phase 4 — Teacher agent and review loop
- [ ] Phase 5 — First run with my real courses, prompt and cost tuning
- [x] Phase 6 — Pixel-art visual office
- [ ] Phase 7 — Recorded demo (GIF) and final documentation
