"""Comandos de terminal. Se usan así:  uv run estudio <comando> [opciones]

Sin gastar nada (no llaman a la IA):
    inventario                 qué PDFs hay y cuánto costaría leerlos
    entregas                   próximas entregas de todas las asignaturas
    temas ASIG                 temas de una asignatura y cuáles has estudiado
    estudiado ASIG N [N...]    marca temas como estudiados
    entregada ASIG ID          marca una entrega como hecha
    plan [--dias 7]            plan de estudio de los próximos días
    hoy                        qué toca hoy
    gastos                     cuánto has gastado en la API
    oficina [--demo]           abre la oficina pixel art en el navegador

Con IA (gastan tokens):
    campus ASIG                el Agente Campus lee los PDFs de la asignatura
    plan --explicar            el Planificador te explica el plan y da consejos
    practicar ASIG N [--yo]    Profe crea ejercicios, el Alumno (o tú) responde y el Profe corrige

ASIG puede ser solo un trozo del nombre: "sistemas", "termo"...
"""

import argparse
import sys
from datetime import date
from pathlib import Path

from . import config, pdfs
from .agentes import campus, planificador
from .almacen import Almacen, buscar_asignatura
from .config import Rutas
from .llm import PRECIOS, ClienteIA, ErrorIA, resumen_gastos
from .modelos import EjercicioParaAlumno, HojaRespuestas, Respuesta


def _ia(rutas: Rutas) -> ClienteIA:
    return ClienteIA(registro=rutas.datos / "gastos.jsonl")


def _asig_materiales(texto: str, rutas: Rutas) -> str:
    return buscar_asignatura(texto, pdfs.asignaturas(rutas.materiales))


def _asig_datos(texto: str, rutas: Rutas) -> str:
    return buscar_asignatura(texto, Almacen(rutas.datos).asignaturas_con_datos())


# ── Comandos ──────────────────────────────────────────────────────────────


def cmd_inventario(args, rutas: Rutas) -> None:
    nombres = pdfs.asignaturas(rutas.materiales)
    if not nombres:
        print(f"No hay asignaturas en {rutas.materiales}. Mira materiales/LEEME.md para saber cómo organizarlas.")
        return
    precio_entrada, precio_salida = PRECIOS.get(config.MODELO, PRECIOS["claude-opus-5-5"])
    total = 0.0
    almacen = Almacen(rutas.datos)
    for nombre in nombres:
        print(f"\n== {nombre}")
        tokens = 0
        for doc in pdfs.documentos(rutas.materiales, nombre):
            paginas = pdfs.extraer_paginas(doc.ruta, almacen.carpeta(nombre) / "texto")
            t = pdfs.estimar_tokens("\n".join(paginas))
            vacias = sum(1 for p in paginas if not p)
            aviso = f"  ⚠ {vacias} páginas sin texto (¿escaneadas?)" if vacias > len(paginas) / 2 else ""
            print(f"  [{doc.tipo:9}] {doc.nombre}  ({len(paginas)} págs, ~{t:,} tokens){aviso}")
            if doc.tipo in ("guia", "evaluable", "manual"):
                tokens += t
        coste = (tokens * precio_entrada + 8000 * precio_salida) / 1_000_000
        total += coste
        print(f"  → Leerla con el Agente Campus: ~{tokens:,} tokens ≈ {coste:.2f} $ con {config.MODELO}")
    print(f"\nTotal aproximado para todas: {total:.2f} $ (se hace una sola vez por asignatura)")


def cmd_campus(args, rutas: Rutas) -> None:
    asignatura = _asig_materiales(args.asignatura, rutas)
    print(f"El Agente Campus está leyendo {asignatura}... (puede tardar un par de minutos)")
    calendario, temario = campus.leer_asignatura(asignatura, rutas, _ia(rutas), args.hoy)
    if calendario:
        print(f"\nCalendario: {len(calendario.entregas)} entregas/exámenes. Evaluación: {calendario.evaluacion}")
        for e in sorted(calendario.entregas, key=lambda e: e.fecha):
            print(f"  {e.fecha:%d/%m/%Y}  [{e.id}] {e.titulo}  ({e.peso or 'peso ?'}, ~{e.horas_estimadas:g} h)")
    if temario:
        print(f"\nTemario: {len(temario.temas)} temas")
        for t in temario.temas:
            print(f"  {t.numero}. {t.titulo} (~{t.horas_estudio_estimadas:g} h)")
    carpeta = Almacen(rutas.datos).carpeta(asignatura)
    print(f"\nGuardado en {carpeta}. Revisa las fechas: si alguna está mal, corrígela en calendario.json.")


def cmd_temas(args, rutas: Rutas) -> None:
    almacen = Almacen(rutas.datos)
    asignatura = _asig_datos(args.asignatura, rutas)
    temario, progreso = almacen.temario(asignatura), almacen.progreso(asignatura)
    if not temario:
        print("Aún no hay temario. Ejecuta: estudio campus", asignatura)
        return
    for t in temario.temas:
        marca = "[x]" if t.numero in progreso.estudiados else "[ ]"
        lagunas = sum(1 for l in progreso.lagunas if l.tema == t.numero)
        extra = f"  ({lagunas} lagunas por repasar)" if lagunas else ""
        print(f"{marca} {t.numero}. {t.titulo}{extra}")


def cmd_estudiado(args, rutas: Rutas) -> None:
    almacen = Almacen(rutas.datos)
    asignatura = _asig_datos(args.asignatura, rutas)
    progreso = almacen.progreso(asignatura)
    progreso.estudiados = sorted(set(progreso.estudiados) | set(args.temas))
    almacen.guardar_progreso(asignatura, progreso)
    print(f"{asignatura}: temas estudiados {progreso.estudiados}")


def cmd_entregada(args, rutas: Rutas) -> None:
    almacen = Almacen(rutas.datos)
    asignatura = _asig_datos(args.asignatura, rutas)
    calendario = almacen.calendario(asignatura)
    ids = [e.id for e in calendario.entregas] if calendario else []
    if args.id not in ids:
        print(f"No existe la entrega «{args.id}». Las que hay: {', '.join(ids)}")
        return
    progreso = almacen.progreso(asignatura)
    if args.id not in progreso.entregadas:
        progreso.entregadas.append(args.id)
    almacen.guardar_progreso(asignatura, progreso)
    print(f"Marcada como entregada: {args.id}. ¡Bien hecho!")


def cmd_entregas(args, rutas: Rutas) -> None:
    almacen = Almacen(rutas.datos)
    hoy = args.hoy or date.today()
    filas = []
    for a in almacen.asignaturas_con_datos():
        cal, prog = almacen.calendario(a), almacen.progreso(a)
        for e in (cal.entregas if cal else []):
            if e.id not in prog.entregadas and e.fecha >= hoy:
                filas.append((e.fecha, a, e))
    if not filas:
        print("No hay entregas pendientes.")
    for fecha, a, e in sorted(filas, key=lambda f: f[0]):
        dias = (fecha - hoy).days
        print(f"{fecha:%d/%m/%Y} (en {dias:>3} días)  {a} · {e.titulo}  [{e.id}]")


def cmd_plan(args, rutas: Rutas) -> None:
    hoy = args.hoy or date.today()
    if not rutas.disponibilidad.exists():
        print(f"Falta el fichero de disponibilidad: {rutas.disponibilidad}")
        return
    almacen = Almacen(rutas.datos)
    plan = planificador.planificar(almacen, planificador.cargar_disponibilidad(rutas.disponibilidad), hoy)
    texto = planificador.como_texto(plan, hoy, args.dias)
    print(texto)
    (rutas.datos / "plan.md").write_text(f"# Plan de estudio ({hoy:%d/%m/%Y})\n\n{texto}\n", encoding="utf-8")
    if getattr(args, "explicar", False):
        explicacion = planificador.explicar(plan, hoy, _ia(rutas), almacen)
        print(f"\n### El Planificador te explica\n{explicacion.resumen}")
        for c in explicacion.consejos:
            print(f"- {c}")


def cmd_hoy(args, rutas: Rutas) -> None:
    args.dias, args.explicar = 1, False
    cmd_plan(args, rutas)


def _responder_yo(ejercicios: list[EjercicioParaAlumno]) -> HojaRespuestas:
    """Modo --yo: muestra cada ejercicio y lee tu respuesta (línea vacía para terminar)."""
    respuestas = []
    for e in ejercicios:
        print(f"\n── Ejercicio {e.numero} ({e.tipo}) ──\n{e.enunciado}\n\nTu respuesta (línea vacía para terminar):")
        lineas = []
        while (linea := input()) != "":
            lineas.append(linea)
        confianza = input("¿Confianza? (alta/media/baja) [media]: ").strip().lower() or "media"
        if confianza not in ("alta", "media", "baja"):
            confianza = "media"
        respuestas.append(Respuesta(numero=e.numero, respuesta="\n".join(lineas), confianza=confianza))
    return HojaRespuestas(respuestas=respuestas)


def cmd_practicar(args, rutas: Rutas) -> None:
    from .orquestador import sesion_practica  # solo se carga si se usa

    asignatura = _asig_datos(args.asignatura, rutas)
    quien = "tú" if args.yo else "el Agente Alumno"
    print(f"El Profe prepara {args.cuantos} ejercicios del tema {args.tema}; responderá {quien}...")
    examen, hoja, correccion = sesion_practica(asignatura, args.tema, rutas, _ia(rutas), args.cuantos,
                                               _responder_yo if args.yo else None)
    respuestas = {r.numero: r for r in hoja.respuestas}
    for nota in correccion.notas:
        r = respuestas.get(nota.numero)
        print(f"\nEjercicio {nota.numero}: {nota.puntuacion:g}/10 (confianza {r.confianza if r else '?'})\n  {nota.comentario}")
    media = sum(n.puntuacion for n in correccion.notas) / max(len(correccion.notas), 1)
    print(f"\nNota media: {media:.1f}/10\n{correccion.resumen}")
    if correccion.lagunas:
        print("\nLagunas (se añadirán repasos al plan):")
        for l in correccion.lagunas:
            print(f"  - {l.concepto}: {l.que_repasar}")


def cmd_oficina(args, rutas: Rutas) -> None:
    from .oficina import servir

    servir(rutas, puerto=args.puerto, demo=args.demo, hoy=args.hoy, abrir=not args.no_abrir)


def cmd_gastos(args, rutas: Rutas) -> None:
    r = resumen_gastos(rutas.datos / "gastos.jsonl")
    print(f"Llamadas a la API: {r['llamadas']}  ·  Total: {r['total_usd']:.2f} $")
    for agente, usd in r["por_agente"].items():
        print(f"  {agente:13} {usd:.2f} $")


# ── Montaje de los comandos ───────────────────────────────────────────────


def crear_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="estudio", description="Tus agentes de estudio.",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    p.add_argument("--materiales", type=Path, help="carpeta de PDFs (por defecto: materiales/)")
    p.add_argument("--datos", type=Path, help="carpeta de datos (por defecto: datos/)")
    p.add_argument("--disponibilidad", type=Path, help="fichero de horas (por defecto: disponibilidad.toml)")
    p.add_argument("--hoy", type=date.fromisoformat, help="simula otra fecha, p. ej. 2026-12-01")
    sub = p.add_subparsers(dest="comando", required=True)

    sub.add_parser("inventario").set_defaults(func=cmd_inventario)
    s = sub.add_parser("campus"); s.add_argument("asignatura"); s.set_defaults(func=cmd_campus)
    s = sub.add_parser("temas"); s.add_argument("asignatura"); s.set_defaults(func=cmd_temas)
    s = sub.add_parser("estudiado"); s.add_argument("asignatura"); s.add_argument("temas", type=int, nargs="+")
    s.set_defaults(func=cmd_estudiado)
    s = sub.add_parser("entregada"); s.add_argument("asignatura"); s.add_argument("id"); s.set_defaults(func=cmd_entregada)
    sub.add_parser("entregas").set_defaults(func=cmd_entregas)
    s = sub.add_parser("plan"); s.add_argument("--dias", type=int, default=7)
    s.add_argument("--explicar", action="store_true", help="la IA explica el plan (gasta tokens)")
    s.set_defaults(func=cmd_plan)
    sub.add_parser("hoy").set_defaults(func=cmd_hoy)
    s = sub.add_parser("practicar"); s.add_argument("asignatura"); s.add_argument("tema", type=int)
    s.add_argument("--cuantos", type=int, default=5); s.add_argument("--yo", action="store_true", help="respondes tú")
    s.set_defaults(func=cmd_practicar)
    sub.add_parser("gastos").set_defaults(func=cmd_gastos)
    s = sub.add_parser("oficina"); s.add_argument("--puerto", type=int, default=8000)
    s.add_argument("--demo", action="store_true", help="los agentes simulan una jornada (no gasta tokens)")
    s.add_argument("--no-abrir", action="store_true", help="no abrir el navegador automáticamente")
    s.set_defaults(func=cmd_oficina)
    return p


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # tildes bien en la terminal de Windows
    args = crear_parser().parse_args(argv)
    defecto = Rutas.por_defecto()
    rutas = Rutas(
        materiales=args.materiales or defecto.materiales,
        datos=args.datos or defecto.datos,
        disponibilidad=args.disponibilidad or defecto.disponibilidad,
    )
    try:
        args.func(args, rutas)
    except (ErrorIA, ValueError, FileNotFoundError) as e:
        print(f"\nError: {e}", file=sys.stderr)
        return 1
    except Exception as e:  # errores de los agentes con mensaje propio (p. ej. TemaNoEstudiado)
        if type(e).__module__.startswith("estudio"):
            print(f"\nError: {e}", file=sys.stderr)
            return 1
        raise
    return 0


if __name__ == "__main__":
    sys.exit(main())
