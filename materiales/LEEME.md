# Materiales (privado)

Aquí van los PDFs que descargas del campus. **Esta carpeta no se sube a GitHub**
(solo este LEEME), porque el material es de la universidad.

Ya están creadas las carpetas de las 8 asignaturas del primer semestre. Dentro de
cada una hay 4 subcarpetas. **Lo importante es en cuál pones cada PDF:**

| Subcarpeta | Qué va dentro | Dónde está en el campus |
|---|---|---|
| `guias/` | Guía docente y Guía de la asignatura | *Información de la asignatura* |
| `manual/` | El manual de la asignatura (solo el principal) | *Contenido de la asignatura → Recursos de aprendizaje → Manual de la asignatura* |
| `evaluables/` | Enunciados de tareas, actividades y exámenes | *Actividades y Evaluación Final* |
| `otros/` | Presentaciones de clase, anexos, apuntes | *Contenido de la asignatura → Materiales del docente* |

```
materiales/
└── Sistemas de Producción/
    ├── guias/        GD SP Oct 2026.pdf, Guía docente....pdf
    ├── manual/       21GIOI_..._nueva_imagen.pdf
    ├── evaluables/   enunciado tarea 2.pdf
    └── otros/        presentación sesión 1.pdf
```

## Por qué importa

- **El Agente Campus** lee `guias/` y `evaluables/` para sacar las fechas, y `manual/` para el temario.
- **Los agentes Profe y Alumno** solo usan el manual. **Nunca** reciben lo que hay en
  `evaluables/`: así los ejercicios son siempre de práctica y nunca la tarea que entregas.
- Si un PDF no está en ninguna subcarpeta, el programa adivina el tipo por el nombre y,
  ante la duda, lo trata como evaluable (la opción más segura).

Cuando tengas los PDFs, comprueba que se leen bien (gratis, no usa la IA):

```
uv run estudio inventario
```
