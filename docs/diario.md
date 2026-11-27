# Diario de aprendizaje

Qué hemos hecho en cada fase, por qué, y cómo explicarlo en una entrevista.

---

## Fase 0 — Preparación (18/11/2026)

### Qué hicimos
- Creamos la carpeta del proyecto con un README bilingüe, un `.gitignore`, un `.env.example` y este diario.
- Instalamos **Git** (historial de cambios), **uv** (gestor de Python) y **GitHub CLI** (conexión con GitHub).
- Iniciamos el repositorio e hicimos el primer *commit*.

### Conceptos clave
- **Repositorio (repo):** una carpeta cuyo historial de cambios guarda Git. Puedes volver a cualquier versión anterior.
- **Commit:** una "foto" del proyecto en un momento dado, con un mensaje que explica qué cambió y por qué. Muchos commits pequeños y claros cuentan la historia del proyecto.
- **GitHub:** una web que guarda una copia de tu repo en internet. Sirve de copia de seguridad y de escaparate para el portafolio.
- **`.gitignore`:** la lista de cosas que Git **no** debe guardar nunca. Aquí: la clave de API (`.env`), los PDFs del campus y tus datos personales.
- **Clave de API:** una contraseña que identifica a tu programa ante Anthropic para pagar su uso. Vive solo en `.env` y nunca se sube.

### Cómo explicarlo en una entrevista
> "Desde el primer commit separé el código público de los datos privados: los PDFs de la universidad, mis datos y la clave de API están excluidos con `.gitignore`, y la demo pública usa datos de ejemplo."

---

## Fases 1 a 4 — Los cuatro agentes (27/11/2026)

### Qué hicimos
- Exploramos el campus (Blackboard) desde el navegador e hicimos inventario: **143 ficheros** en las 8 asignaturas del primer semestre. Chrome no dejó descargarlos automáticamente, así que creamos las carpetas para meterlos a mano (ver `materiales/LEEME.md`).
- Programamos los cuatro agentes, el orquestador y los comandos de terminal.
- Escribimos **27 pruebas automáticas** que se ejecutan sin la API (gratis).

### El mapa del código (`src/estudio/`)

| Fichero | Para qué sirve |
|---|---|
| `modelos.py` | La "forma" de cada dato (Tema, Entrega, Plan, Ejercicio...) con Pydantic |
| `config.py` | Rutas de carpetas y modelo de IA (se cambian en `.env`) |
| `pdfs.py` | Encuentra los PDFs, los clasifica y extrae el texto en local |
| `almacen.py` | Guarda y lee los JSON en `datos/` |
| `llm.py` | La única puerta a la API de Claude: errores, costes, salidas estructuradas |
| `estado.py` | Qué hace cada agente ahora (para la futura oficina pixel art) |
| `agentes/campus.py` | Lee guías y manual → calendario y temario |
| `agentes/planificador.py` | Algoritmo de planificación + explicación opcional con IA |
| `agentes/profe.py` | Crea ejercicios y corrige |
| `agentes/alumno.py` | El gemelo: responde solo con lo estudiado |
| `orquestador.py` | Coordina Profe → Alumno → Profe y guarda las lagunas |
| `cli.py` | Los comandos `uv run estudio ...` |

### Conceptos clave
- **Agente:** un programa con un papel concreto que usa un modelo de IA para una parte de su trabajo. Aquí cada agente es una función con sus propias instrucciones (el *system prompt*) y solo recibe la información que necesita.
- **Orquestación por código:** el orden de los pasos lo decide Python, no la IA. Es más barato, predecible y fácil de depurar que dejar que un agente decida solo qué hacer.
- **Salidas estructuradas:** en vez de pedirle a Claude "dame las fechas" y luego interpretar su texto, le pasamos una clase (`Calendario`) y la API garantiza que la respuesta tenga exactamente esos campos.
- **Algoritmo EDF (Earliest Deadline First):** se atiende primero lo que vence antes. Es una regla clásica de secuenciación de la producción. Añadimos capacidad diaria (tus horas) y un máximo por tarea y día para no saturarte.
- **Inyección de dependencias:** los agentes reciben el cliente de IA como parámetro. En las pruebas le pasamos una IA falsa (`IAFalsa`) que no gasta dinero y apunta qué se le envió.
- **Pruebas automáticas:** pequeños programas que comprueban que el código hace lo que debe. Una de ellas verifica la garantía ética: que el texto de los documentos evaluables nunca llega al Alumno ni al Profe.

### Decisiones y por qué
- **¿Por qué el Planificador no usa IA para planificar?** Porque sumar horas y comparar fechas es justo lo que el código hace perfecto y la IA puede fallar. La IA se usa donde aporta: leer documentos, crear ejercicios, corregir y explicar.
- **¿Por qué extraer el texto del PDF en local?** Un PDF enviado entero cuesta más tokens (cada página va también como imagen). El texto solo es varias veces más barato.
- **¿Por qué el Alumno solo ve resúmenes?** Para que sus fallos se parezcan a los de alguien que acaba de estudiar el tema. Con el modo `--yo`, respondes tú y las lagunas son las tuyas de verdad.
- **¿Por qué los JSON intermedios?** Para revisar y corregir a mano lo que extrae la IA antes de planificar. Una fecha mal es peor que no tenerla.

### Cómo explicarlo en una entrevista
> "Diseñé un sistema multiagente en el que cada agente tiene un papel acotado y recibe solo la información que necesita. La coordinación la hace código determinista, no la IA, y la planificación es un algoritmo EDF con restricciones de capacidad, porque es un problema clásico de mi carrera. Uso salidas estructuradas para que las respuestas del modelo sean datos validados, centralizo las llamadas a la API para controlar errores y costes, y tengo pruebas automáticas, incluida una que garantiza que el agente de práctica nunca ve las actividades evaluables."
