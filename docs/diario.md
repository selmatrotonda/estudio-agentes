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
