"""Oficina visual: un pequeño servidor web local que enseña a los agentes trabajando.

Al ejecutar `uv run estudio oficina` se abre http://localhost:8000 en el navegador.
La página (carpeta web/) pregunta cada 2 segundos a /api/estado qué hace cada
agente, qué toca hoy y qué entregas se acercan, y anima a cada personaje.

Usa solo la librería estándar de Python (http.server): no hace falta instalar nada.

Con --demo los agentes simulan una jornada de trabajo en bucle, útil para ver la
oficina sin gastar tokens o para grabar un GIF para el portafolio.
"""

import json
import time
import webbrowser
from datetime import date, datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .agentes import planificador
from .almacen import Almacen
from .config import Rutas
from .llm import resumen_gastos

WEB = Path(__file__).parent / "web"
AGENTES = ["campus", "planificador", "profe", "alumno"]

# Guion del modo demo: (agente, estado, detalle). Cada paso dura SEGUNDOS_POR_PASO.
GUION_DEMO = [
    ("campus", "leyendo", "Sistemas de Producción: manual"),
    ("planificador", "planificando", "Plan de la semana"),
    ("profe", "preparando ejercicios", "Tema 2 · 5 ejercicios"),
    ("alumno", "haciendo ejercicios", "Tema 2 · ejercicio 3 de 5"),
    ("profe", "corrigiendo", "Tema 2 · nota media 6,4"),
    ("planificador", "planificando", "Añadiendo 2 repasos"),
]
SEGUNDOS_POR_PASO = 6


def estado_agentes(datos: Path, demo: bool, ahora: float | None = None) -> dict:
    """Qué hace cada agente: lo lee de estado_agentes.json (o del guion demo)."""
    base = {a: {"estado": "descansando", "detalle": "", "desde": None} for a in AGENTES}
    if demo:
        paso = int((ahora if ahora is not None else time.time()) // SEGUNDOS_POR_PASO) % len(GUION_DEMO)
        agente, estado, detalle = GUION_DEMO[paso]
        base[agente] = {"estado": estado, "detalle": detalle, "desde": None}
        return base
    fichero = datos / "estado_agentes.json"
    if fichero.exists():
        try:
            base.update(json.loads(fichero.read_text(encoding="utf-8")))
        except json.JSONDecodeError:
            pass  # el fichero se está escribiendo justo ahora: en 2 segundos se vuelve a leer
    return base


def datos_oficina(rutas: Rutas, hoy: date, demo: bool = False, ahora: float | None = None) -> dict:
    """Todo lo que necesita la página, en un solo JSON."""
    almacen = Almacen(rutas.datos)

    # Qué toca hoy: se calcula con el algoritmo del Planificador (sin marcarlo como "trabajando")
    hoy_toca, avisos = [], []
    if rutas.disponibilidad.exists():
        disp = planificador.cargar_disponibilidad(rutas.disponibilidad)
        tareas, avisos_tareas = planificador.crear_tareas(planificador.cargar_todo(almacen), hoy, disp)
        bloques, avisos_reparto = planificador.repartir(tareas, disp, hoy)
        hoy_toca = [{"asignatura": b.asignatura, "descripcion": b.descripcion, "horas": b.horas, "tipo": b.tipo}
                    for b in bloques if b.fecha == hoy]
        avisos = avisos_tareas + avisos_reparto

    entregas = []
    for a in almacen.asignaturas_con_datos():
        cal, prog = almacen.calendario(a), almacen.progreso(a)
        for e in (cal.entregas if cal else []):
            if e.id not in prog.entregadas and e.fecha >= hoy:
                entregas.append({"asignatura": a, "titulo": e.titulo, "fecha": e.fecha.isoformat(),
                                 "dias": (e.fecha - hoy).days, "tipo": e.tipo})
    entregas.sort(key=lambda e: e["fecha"])

    return {
        "hoy": hoy.isoformat(),
        "demo": demo,
        "agentes": estado_agentes(rutas.datos, demo, ahora),
        "hoy_toca": hoy_toca,
        "entregas": entregas[:6],
        "avisos": avisos[:3],
        "gasto_usd": resumen_gastos(rutas.datos / "gastos.jsonl")["total_usd"],
    }


class Manejador(SimpleHTTPRequestHandler):
    """Sirve los ficheros de web/ y responde a /api/estado."""

    rutas: Rutas
    hoy_fijo: date | None
    demo: bool

    def do_GET(self):
        if self.path.split("?")[0] == "/api/estado":
            hoy = self.hoy_fijo or date.today()
            cuerpo = json.dumps(datos_oficina(self.rutas, hoy, self.demo), ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
            return
        super().do_GET()

    def log_message(self, formato, *args):  # no llenar la terminal con cada petición
        pass


def servir(rutas: Rutas, puerto: int = 8000, demo: bool = False, hoy: date | None = None, abrir: bool = True) -> None:
    manejador = type("ManejadorOficina", (Manejador,), {"rutas": rutas, "hoy_fijo": hoy, "demo": demo})
    # Solo escucha en tu ordenador (127.0.0.1): nadie más de la red puede verla
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), partial(manejador, directory=str(WEB)))
    url = f"http://localhost:{puerto}"
    print(f"Oficina abierta en {url}{'  (modo demo)' if demo else ''}. Pulsa Ctrl+C para cerrarla.")
    if abrir:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print(f"\nOficina cerrada ({datetime.now():%H:%M}).")
    finally:
        servidor.server_close()
