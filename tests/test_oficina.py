"""Pruebas de la oficina visual: los datos que recibe la página y el servidor web."""

import json
import threading
import urllib.request
from datetime import date
from functools import partial
from http.server import ThreadingHTTPServer

from estudio import estado
from estudio.oficina import GUION_DEMO, SEGUNDOS_POR_PASO, WEB, Manejador, datos_oficina, estado_agentes


def test_sin_fichero_todos_descansan(tmp_path):
    agentes = estado_agentes(tmp_path, demo=False)
    assert set(agentes) == {"campus", "planificador", "profe", "alumno"}
    assert all(a["estado"] == "descansando" for a in agentes.values())


def test_lee_lo_que_marcan_los_agentes(tmp_path):
    estado.marcar(tmp_path, "profe", "corrigiendo", "Tema 3")
    agentes = estado_agentes(tmp_path, demo=False)
    assert agentes["profe"]["estado"] == "corrigiendo"
    assert agentes["profe"]["detalle"] == "Tema 3"
    assert agentes["campus"]["estado"] == "descansando"


def test_modo_demo_sigue_el_guion(tmp_path):
    for paso, (agente, est, _) in enumerate(GUION_DEMO):
        agentes = estado_agentes(tmp_path, demo=True, ahora=paso * SEGUNDOS_POR_PASO + 1)
        activos = [a for a, info in agentes.items() if info["estado"] != "descansando"]
        assert activos == [agente] and agentes[agente]["estado"] == est


def test_datos_para_la_pagina_con_el_ejemplo(rutas_ejemplo):
    d = datos_oficina(rutas_ejemplo, date(2026, 12, 1))
    assert d["hoy"] == "2026-12-01"
    assert d["hoy_toca"] and sum(b["horas"] for b in d["hoy_toca"]) <= 2.5
    assert d["entregas"][0]["titulo"] == "Test 1 (temas 1 y 2)" and d["entregas"][0]["dias"] == 3
    # calcular "hoy toca" no debe marcar al Planificador como trabajando
    assert not (rutas_ejemplo.datos / "estado_agentes.json").exists()


def test_el_servidor_responde(rutas_ejemplo):
    manejador = type("M", (Manejador,), {"rutas": rutas_ejemplo, "hoy_fijo": date(2026, 12, 1), "demo": True})
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), partial(manejador, directory=str(WEB)))
    hilo = threading.Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    try:
        base = f"http://127.0.0.1:{servidor.server_address[1]}"
        with urllib.request.urlopen(f"{base}/api/estado") as r:
            assert json.loads(r.read())["demo"] is True
        with urllib.request.urlopen(f"{base}/") as r:
            assert "Oficina de estudio" in r.read().decode("utf-8")
    finally:
        servidor.shutdown()
        servidor.server_close()
