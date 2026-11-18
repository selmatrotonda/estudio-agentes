# Estudio Agentes · Study Agents

> 🇪🇸 [Español](#-español) · 🇬🇧 [English](#-english)

> 🚧 **Estado / Status:** Fase 0 — preparación del proyecto / project setup.

---

## 🇪🇸 Español

### El problema

Estudio Ingeniería de Organización Industrial a distancia mientras trabajo a media jornada. Tengo dos problemas:

1. **No sé qué tengo que estudiar cada día.**
2. **Me cuesta tener controladas las entregas y sus fechas.**

El material está repartido en muchos PDFs (guías docentes, temas, enunciados), y las fechas cambian entre asignaturas y documentos.

### La solución

Un sistema de **cuatro agentes de IA** que colaboran, cada uno con un papel concreto:

| Agente | Qué hace |
|---|---|
| 📚 **Campus** | Lee los PDFs que descargo del campus y extrae temario, tareas y fechas de entrega. |
| 🗓️ **Planificador** | Con esas fechas y mi disponibilidad, genera un plan de estudio semanal y diario. |
| 🧑‍🎓 **Alumno** | Mi "gemelo": solo conoce los temas que marco como estudiados y resuelve ejercicios de práctica. |
| 👩‍🏫 **Profe** | Crea ejercicios a partir del temario, corrige al Alumno y detecta qué temas debo repasar. |

Los resultados del Profe vuelven al Planificador, que añade repasos al plan: **un ciclo que se ajusta a lo que realmente sé**.

### Cómo funciona

```
PDFs ──► Campus ──► temario + entregas ──► Planificador ──► plan diario
                                               ▲
                                               │ lagunas
            temas estudiados ──► Alumno ◄──► Profe
```

- Cada agente es un módulo de Python con su propio papel y sus instrucciones.
- Los agentes se comunican mediante ficheros JSON; un programa principal decide el orden.
- Las fechas y el reparto de horas se calculan con código (un problema clásico de planificación); la IA de Claude se usa para leer documentos, priorizar, explicar y practicar.

### Uso ético

El Agente Alumno **solo hace ejercicios de práctica** generados a partir del temario. Por diseño, nunca recibe los enunciados de las actividades evaluables, y el sistema no genera nada que se entregue en la universidad.

### Privacidad

Los PDFs del campus y mis datos personales **no se publican**: las carpetas `materiales/` y `datos/` están excluidas de Git. La demo pública usará una asignatura de ejemplo inventada.

### Tecnología

- **Python** + **SDK oficial de Anthropic** (API de Claude) con salidas estructuradas.
- **pypdf** para extraer el texto de los PDFs en local (menos tokens, menos coste).
- **uv** para gestionar Python y dependencias.
- Fase final: interfaz web tipo oficina en **pixel art**, donde cada agente es un personaje que cambia de estado.

### Hoja de ruta

- [ ] Fase 0 — Preparación del proyecto
- [ ] Fase 1 — Agente Campus (1 asignatura)
- [ ] Fase 2 — Agente Planificador → **MVP**
- [ ] Fase 3 — Agente Alumno
- [ ] Fase 4 — Agente Profe y ciclo de repaso
- [ ] Fase 5 — Varias asignaturas, pruebas y control de costes
- [ ] Fase 6 — Oficina visual en pixel art
- [ ] Fase 7 — Demo y documentación final

### Instalación

*Se completará en la fase 1.*

---

## 🇬🇧 English

### The problem

I study Industrial Organization Engineering online while working part-time. I have two problems:

1. **I don't know what to study each day.**
2. **It's hard to keep track of assignments and their deadlines.**

The material is spread across many PDFs (course guides, units, assignment briefs), and deadlines vary between courses and documents.

### The solution

A system of **four collaborating AI agents**, each with a specific role:

| Agent | What it does |
|---|---|
| 📚 **Campus** | Reads the PDFs I download from the university campus and extracts the syllabus, assignments and deadlines. |
| 🗓️ **Planner** | Uses those deadlines and my availability to build a weekly and daily study plan. |
| 🧑‍🎓 **Student** | My "twin": it only knows the units I mark as studied and solves practice exercises. |
| 👩‍🏫 **Teacher** | Creates exercises from the syllabus, grades the Student and finds which units I need to review. |

The Teacher's results feed back into the Planner, which schedules reviews: **a loop that adapts to what I actually know**.

### How it works

```
PDFs ──► Campus ──► syllabus + deadlines ──► Planner ──► daily plan
                                                ▲
                                                │ gaps
             studied units ──► Student ◄──► Teacher
```

- Each agent is a Python module with its own role and instructions.
- Agents communicate through JSON files; a main program decides the order.
- Dates and time allocation are computed in code (a classic scheduling problem); Claude is used to read documents, prioritize, explain and practice.

### Ethical use

The Student agent **only does practice exercises** generated from the syllabus. By design, it never receives the briefs of graded assignments, and the system never produces anything that is submitted to the university.

### Privacy

Campus PDFs and personal data are **never published**: the `materiales/` and `datos/` folders are excluded from Git. The public demo will use a made-up example course.

### Tech stack

- **Python** + the official **Anthropic SDK** (Claude API) with structured outputs.
- **pypdf** to extract PDF text locally (fewer tokens, lower cost).
- **uv** to manage Python and dependencies.
- Final phase: a **pixel-art office** web interface where each agent is a character that changes state.

### Roadmap

- [ ] Phase 0 — Project setup
- [ ] Phase 1 — Campus agent (1 course)
- [ ] Phase 2 — Planner agent → **MVP**
- [ ] Phase 3 — Student agent
- [ ] Phase 4 — Teacher agent and review loop
- [ ] Phase 5 — Multiple courses, tests and cost control
- [ ] Phase 6 — Pixel-art visual office
- [ ] Phase 7 — Demo and final documentation

### Installation

*Coming in phase 1.*
