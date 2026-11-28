// Oficina pixel art. El lienzo mide 320×180 píxeles "reales" y el navegador lo
// amplía sin suavizar (image-rendering: pixelated). Todo se dibuja con rectángulos.

const W = 320, H = 180;
const lienzo = document.getElementById("lienzo");
const ctx = lienzo.getContext("2d");
const MOVIMIENTO_REDUCIDO = matchMedia("(prefers-reduced-motion: reduce)").matches;

const AGENTES = [
  { id: "campus", nombre: "Campus", rol: "Lee tus PDFs del campus", x: 48,
    ropa: "#3e6b48", sombra: "#2c4f34", pelo: "#2a1e1a", piel: "#f1c9a5", gafas: true },
  { id: "planificador", nombre: "Planificador", rol: "Organiza tu semana", x: 124,
    ropa: "#2b3f73", sombra: "#1f2f57", pelo: "#6b4128", piel: "#e0ac84", corbata: "#f08a24" },
  { id: "alumno", nombre: "Alumno", rol: "Tu gemelo de estudio", x: 200,
    ropa: "#f08a24", sombra: "#c96b12", pelo: "#3b2418", piel: "#f3cfae", coleta: true },
  { id: "profe", nombre: "Profe", rol: "Crea y corrige ejercicios", x: 276,
    ropa: "#7a2e3a", sombra: "#5c202b", pelo: "#c3c7d1", piel: "#e8b993", gafas: true },
];

const MESA_Y = 126; // altura de la superficie de las mesas
let datos = { agentes: {}, hoy_toca: [], entregas: [], avisos: [], gasto_usd: 0, demo: false };
let tic = 0;

function r(x, y, w, h, color) { ctx.fillStyle = color; ctx.fillRect(x, y, w, h); }
function trabaja(id) { const a = datos.agentes[id]; return a && a.estado && a.estado !== "descansando"; }
function estadoDe(id) { return (datos.agentes[id] && datos.agentes[id].estado) || "descansando"; }

// ── Cielo según la hora real ─────────────────────────────────────────────
function momentoDelDia(h) {
  if (h >= 8 && h < 17) return "dia";
  if ((h >= 17 && h < 20) || (h >= 6 && h < 8)) return "atardecer";
  return "noche";
}
const CIELOS = {
  dia: ["#7fb8ea", "#94c4ef", "#aad1f3", "#c2def6"],
  atardecer: ["#3b3f7a", "#8a4f86", "#d1667a", "#f39a55"],
  noche: ["#10122e", "#161a3f", "#1d224f", "#252b5e"],
};

// ── Suelo de azulejos (se dibuja una vez y se reutiliza) ─────────────────
const AZULEJO = [
  "bb........bb",
  "b..........b",
  "............",
  ".....bb.....",
  "....bllb....",
  "...bl..lb...",
  "...bl..lb...",
  "....bllb....",
  ".....bb.....",
  "............",
  "b..........b",
  "bb........bb",
];
const suelo = document.createElement("canvas");
suelo.width = W; suelo.height = 84;
(() => {
  const s = suelo.getContext("2d");
  const colores = { ".": "#dfe5ee", b: "#2f5da8", l: "#7ea3d8" };
  for (let ty = 0; ty < 7; ty++) for (let tx = 0; tx < 27; tx++)
    AZULEJO.forEach((fila, y) => [...fila].forEach((c, x) => {
      s.fillStyle = colores[c]; s.fillRect(tx * 12 + x, ty * 12 + y, 1, 1);
    }));
  // sombra junto a la pared, para dar profundidad
  for (let y = 0; y < 10; y++) { s.fillStyle = `rgba(28,31,59,${0.35 - y * 0.035})`; s.fillRect(0, y, W, 1); }
})();

// ── Pared y objetos de la pared ──────────────────────────────────────────
function pared(momento) {
  r(0, 0, W, 96, "#c9d1e2");
  for (let x = 0; x < W; x += 16) r(x, 0, 1, 84, "#bfc8db"); // juntas del papel pintado
  r(0, 84, W, 12, "#9aa6c2"); // zócalo
  r(0, 84, W, 2, "#e6eaf0");
  r(0, 94, W, 2, "#6f7aa0");
  estanteria();
  calendario();
  ventana(momento);
  reloj();
  diploma();
}

function estanteria() { // detrás de Campus
  r(24, 18, 48, 66, "#6b4429");
  r(26, 20, 44, 62, "#4a2e1b");
  const libros = ["#2f5da8", "#e2595b", "#f08a24", "#6fae5f", "#e6eaf0", "#8a4f86", "#f3c85a"];
  for (let balda = 0; balda < 3; balda++) {
    const y = 22 + balda * 21;
    for (let i = 0, x = 28; x < 66; i++) {
      const ancho = 3 + ((i * 7 + balda * 3) % 3);
      const alto = 13 + ((i * 5 + balda) % 5);
      // cuando Campus lee, falta un libro: lo tiene en la mesa
      if (!(balda === 1 && i === 3 && trabaja("campus"))) r(x, y + 18 - alto, ancho, alto, libros[(i + balda * 2) % libros.length]);
      x += ancho + 1;
    }
    r(26, y + 18, 44, 2, "#6b4429");
  }
}

function calendario() { // detrás del Planificador
  r(98, 16, 52, 46, "#6f7aa0");
  r(100, 18, 48, 42, "#f4f6fa");
  r(100, 18, 48, 7, "#f08a24");
  const activo = trabaja("planificador");
  const rellenas = activo ? (tic % 28) + 1 : 9;
  for (let fila = 0; fila < 4; fila++) for (let col = 0; col < 7; col++) {
    const n = fila * 7 + col;
    const x = 102 + col * 6.5, y = 28 + fila * 7.5;
    r(Math.round(x), Math.round(y), 5, 5, n < rellenas ? (n % 5 === 0 ? "#f08a24" : "#2f5da8") : "#dfe5ee");
  }
}

function ventana(momento) { // detrás del Alumno
  r(174, 14, 52, 52, "#8a5a3c");
  const cielo = CIELOS[momento];
  cielo.forEach((c, i) => r(176, 16 + i * 12, 48, 12, c));
  if (momento === "noche") {
    [[180, 20], [190, 28], [205, 19], [216, 33], [184, 40], [211, 24], [198, 38]].forEach(([x, y], i) => {
      if ((tic + i * 3) % 11 !== 0) r(x, y, 1, 1, "#f4f6fa");
    });
    r(212, 19, 6, 6, "#f4f1d0"); r(214, 19, 4, 4, CIELOS.noche[0]); // luna
  } else if (momento === "dia") {
    r(208, 20, 8, 8, "#fff3b0");
  } else {
    r(186, 44, 10, 5, "#ffd27a");
  }
  // tejados lejanos
  const tejado = momento === "dia" ? "#8d97b5" : momento === "atardecer" ? "#4a3d6b" : "#0c0e24";
  [[176, 54, 10, 12], [186, 50, 8, 16], [194, 56, 12, 10], [206, 47, 6, 19], [212, 53, 12, 13]].forEach(
    ([x, y, w, h]) => r(x, y, w, h, tejado));
  if (momento !== "dia") [[188, 54], [208, 51], [197, 59]].forEach(([x, y]) => r(x, y, 1, 1, "#ffd27a"));
  r(199, 16, 2, 48, "#8a5a3c"); r(176, 39, 48, 2, "#8a5a3c"); // cruz de la ventana
  r(172, 66, 56, 3, "#6b4429"); // alféizar
}

function circulo(cx, cy, radio, color) {
  for (let y = -radio; y <= radio; y++) {
    const w = Math.round(Math.sqrt(radio * radio - y * y));
    r(cx - w, cy + y, w * 2 + 1, 1, color);
  }
}
function linea(x0, y0, x1, y1, color) {
  const pasos = Math.max(Math.abs(x1 - x0), Math.abs(y1 - y0));
  for (let i = 0; i <= pasos; i++) r(Math.round(x0 + (x1 - x0) * i / pasos), Math.round(y0 + (y1 - y0) * i / pasos), 1, 1, color);
}
function reloj() { // detrás del Profe, con la hora de verdad
  const ahora = new Date();
  circulo(276, 27, 10, "#2f5da8");
  circulo(276, 27, 8, "#f4f6fa");
  const min = ahora.getMinutes(), hora = (ahora.getHours() % 12) + min / 60;
  const am = (min / 60) * Math.PI * 2 - Math.PI / 2, ah = (hora / 12) * Math.PI * 2 - Math.PI / 2;
  linea(276, 27, 276 + Math.round(Math.cos(am) * 6), 27 + Math.round(Math.sin(am) * 6), "#1c1f3b");
  linea(276, 27, 276 + Math.round(Math.cos(ah) * 4), 27 + Math.round(Math.sin(ah) * 4), "#f08a24");
}

function diploma() {
  r(256, 44, 40, 30, "#8a5a3c");
  r(258, 46, 36, 26, "#f4f6fa");
  r(262, 50, 28, 2, "#2f5da8");
  [56, 60, 64].forEach((y) => r(262, y, 22, 1, "#a9b0cc"));
  r(284, 63, 6, 6, "#e2595b");
}

// ── Muebles ──────────────────────────────────────────────────────────────
function silla(cx) {
  r(cx - 10, 110, 20, 18, "#3a3f5c");
  r(cx - 9, 111, 18, 2, "#4c5277");
}
function mesa(cx) {
  r(cx - 24, 158, 48, 10, "rgba(28,31,59,0.25)"); // sombra
  r(cx - 26, MESA_Y, 52, 4, "#a8744c");
  r(cx - 26, MESA_Y + 4, 52, 2, "#7a5034");
  r(cx - 24, MESA_Y + 6, 48, 26, "#8a5a3c");
  r(cx - 24, MESA_Y + 6, 48, 2, "#6b4429");
  r(cx - 4, MESA_Y + 16, 8, 2, "#c99a6a"); // tirador
  r(cx - 24, MESA_Y + 32, 3, 8, "#6b4429");
  r(cx + 21, MESA_Y + 32, 3, 8, "#6b4429");
}
function flexo(cx, encendido) {
  const x = cx + 17;
  if (encendido) for (let i = 0; i < 14; i++) r(x - 3 - Math.floor(i / 2), 112 + i, 10 + i, 1, "rgba(255,214,130,0.22)");
  r(x, MESA_Y - 2, 7, 2, "#2b2d40");
  r(x + 3, 112, 1, 12, "#2b2d40");
  r(x - 1, 108, 9, 4, encendido ? "#ffd27a" : "#4a4e6a");
  if (encendido) r(x, 111, 7, 1, "#fff3c4");
}
function naranjo() { // un guiño a Valencia
  r(302, 150, 14, 12, "#c0643a");
  r(302, 150, 14, 2, "#d9794a");
  r(308, 128, 2, 22, "#6b4429");
  circulo(309, 124, 9, "#3f7a3c");
  circulo(307, 121, 5, "#5e9a52");
  [[304, 120], [312, 124], [306, 128], [313, 118]].forEach(([x, y]) => r(x, y, 2, 2, "#f08a24"));
}

// ── Personajes ───────────────────────────────────────────────────────────
function personaje(a) {
  const estado = estadoDe(a.id);
  const activo = estado !== "descansando";
  const respira = !MOVIMIENTO_REDUCIDO && activo && tic % 4 < 2 ? 1 : 0;
  const cx = a.x, y = 100 + respira;

  if (a.coleta) r(cx + 4, y + 4, 4, 9, a.pelo);
  r(cx - 7, y + 14, 14, 14, a.ropa);          // tronco
  r(cx - 7, y + 14, 2, 14, a.sombra);
  r(cx - 2, y + 14, 4, 2, a.sombra);          // cuello de la ropa
  if (a.corbata) r(cx - 1, y + 16, 2, 8, a.corbata);
  r(cx - 1, y + 12, 2, 2, a.piel);            // cuello
  r(cx - 5, y + 2, 10, 10, a.piel);           // cara
  r(cx - 6, y, 12, 4, a.pelo);                // pelo
  r(cx - 6, y + 4, 2, 5, a.pelo);
  r(cx + 4, y + 4, 2, a.coleta ? 8 : 4, a.pelo);

  // ojos: miran hacia abajo cuando trabajan, cerrados cuando descansan
  const parpadeo = tic % 17 === 0;
  if (!activo) { r(cx - 3, y + 7, 2, 1, "#2a1e1a"); r(cx + 1, y + 7, 2, 1, "#2a1e1a"); }
  else if (!parpadeo) { r(cx - 3, y + 7, 1, 2, "#2a1e1a"); r(cx + 2, y + 7, 1, 2, "#2a1e1a"); }
  if (a.gafas) { r(cx - 4, y + 6, 3, 1, "#1c1f3b"); r(cx + 1, y + 6, 3, 1, "#1c1f3b"); r(cx - 1, y + 6, 2, 1, "#1c1f3b"); }
  r(cx - 1, y + 10, 2, 1, "#c27a62");         // boca

  // brazos y objetos de la mesa, según lo que esté haciendo
  const manga = (x) => r(x, y + 16, 2, MESA_Y - y - 17, a.ropa);
  const mano = (x, yy = MESA_Y - 2) => r(x, yy, 3, 2, a.piel);
  const f = MOVIMIENTO_REDUCIDO ? 0 : tic;

  if (estado === "leyendo") {
    r(cx - 10, MESA_Y - 6, 20, 6, "#f4f6fa");
    r(cx, MESA_Y - 6, 1, 6, "#a9b0cc");
    for (let i = 0; i < 3; i++) { r(cx - 8, MESA_Y - 5 + i * 2, 6, 1, "#a9b0cc"); r(cx + 2, MESA_Y - 5 + i * 2, 6, 1, "#a9b0cc"); }
    if (f % 8 < 2) r(cx + 1 + (f % 8) * 3, MESA_Y - 8, 2, 8, "#ffffff"); // pasa la página
    manga(cx - 9); manga(cx + 7); mano(cx - 11, MESA_Y - 4); mano(cx + 8, MESA_Y - 4);
  } else if (estado === "planificando") {
    r(cx - 14, MESA_Y - 3, 10, 3, "#2f5da8");
    r(cx - 3, MESA_Y - 4, 12, 4, "#f4f6fa");
    for (let i = 0; i < (f % 6) + 1; i++) r(cx - 2 + i * 2, MESA_Y - 2, 1, 1, "#2f5da8");
    manga(cx - 9); manga(cx + 6);
    mano(cx - 11); mano(cx - 1 + (f % 6) * 2, MESA_Y - 3);
    r(cx + (f % 6) * 2, MESA_Y - 6, 1, 4, "#1c1f3b");
  } else if (estado === "haciendo ejercicios") {
    r(cx - 8, MESA_Y - 5, 16, 5, "#f4f6fa");
    const lineas = (f % 12) / 4 | 0;
    for (let i = 0; i < lineas; i++) r(cx - 6, MESA_Y - 4 + i * 2, 12, 1, "#7a7f9e");
    const px = cx - 6 + (f % 4) * 3;
    manga(cx - 9); manga(cx + 6);
    mano(cx - 11); mano(px, MESA_Y - 3);
    r(px + 1, MESA_Y - 8, 1, 5, "#f3c85a"); r(px + 1, MESA_Y - 9, 1, 1, "#e2595b"); // lápiz
  } else if (estado === "corrigiendo") {
    r(cx - 8, MESA_Y - 5, 16, 5, "#f4f6fa");
    const marcas = (f % 10) / 3 | 0;
    for (let i = 0; i < marcas; i++) {
      const mx = cx - 6 + i * 5;
      r(mx, MESA_Y - 3, 1, 1, "#e2595b"); r(mx + 1, MESA_Y - 2, 1, 1, "#e2595b");
      r(mx + 2, MESA_Y - 3, 1, 1, "#e2595b"); r(mx + 3, MESA_Y - 4, 1, 1, "#e2595b");
    }
    manga(cx - 9); manga(cx + 6);
    mano(cx - 11); mano(cx - 4 + marcas * 5, MESA_Y - 3);
    r(cx - 3 + marcas * 5, MESA_Y - 8, 1, 5, "#e2595b");
  } else if (estado === "preparando ejercicios") {
    const hojas = (f % 6) + 1;
    for (let i = 0; i < hojas; i++) r(cx - 14, MESA_Y - 1 - i, 10, 1, i % 2 ? "#f4f6fa" : "#dfe5ee");
    r(cx - 2, MESA_Y - 4, 12, 4, "#f4f6fa");
    manga(cx - 9); manga(cx + 6); mano(cx - 11, MESA_Y - 2 - hojas); mano(cx + 4, MESA_Y - 3);
  } else { // descansando: manos juntas, café humeante y zetas
    manga(cx - 7); manga(cx + 5); mano(cx - 4); mano(cx + 1);
    r(cx + 9, MESA_Y - 5, 5, 5, "#e6eaf0"); r(cx + 14, MESA_Y - 4, 2, 2, "#e6eaf0"); r(cx + 10, MESA_Y - 5, 3, 1, "#6b4429");
    if (!MOVIMIENTO_REDUCIDO) {
      const v = tic % 6;
      r(cx + 10 + (v % 2), MESA_Y - 8 - v, 1, 2, "rgba(255,255,255,0.6)");
      const z = tic % 12;
      if (z < 9) zeta(cx + 7 + (z >> 2), y - 2 - z, "#e6eaf0");
    }
  }
}
function zeta(x, y, color) { r(x, y, 3, 1, color); r(x + 1, y + 1, 1, 1, color); r(x, y + 2, 3, 1, color); }

// ── Escena completa ──────────────────────────────────────────────────────
function dibujar() {
  const momento = momentoDelDia(new Date().getHours());
  pared(momento);
  ctx.drawImage(suelo, 0, 96);
  naranjo();
  for (const a of AGENTES) { silla(a.x); personaje(a); mesa(a.x); }
  if (momento === "noche") r(0, 0, W, H, "rgba(16,18,46,0.28)"); // de noche la sala se oscurece...
  for (const a of AGENTES) flexo(a.x, trabaja(a.id));            // ...y los flexos destacan
}

// ── Textos (HTML encima del lienzo) ──────────────────────────────────────
const NOMBRES_ESTADO = {
  "leyendo": "Leyendo", "planificando": "Planificando", "preparando ejercicios": "Preparando ejercicios",
  "haciendo ejercicios": "Haciendo ejercicios", "corrigiendo": "Corrigiendo", "descansando": "Descansando",
};

function el(etiqueta, props = {}, ...hijos) {
  const e = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(props)) {
    if (k === "data") Object.entries(v).forEach(([dk, dv]) => (e.dataset[dk] = dv));
    else if (k === "style") Object.entries(v).forEach(([sk, sv]) => e.style.setProperty(sk, sv));
    else e[k] = v;
  }
  hijos.flat().forEach((h) => e.append(h));
  return e;
}

function pintarTextos() {
  const bocadillos = document.getElementById("bocadillos");
  bocadillos.replaceChildren(...AGENTES.filter((a) => trabaja(a.id)).map((a) => {
    const info = datos.agentes[a.id];
    return el("div", { className: "bocadillo", style: { left: `${(a.x / W) * 100}%`, top: `${(93 / H) * 100}%` } },
      NOMBRES_ESTADO[info.estado] || info.estado, info.detalle ? el("small", { textContent: info.detalle }) : "");
  }));

  document.getElementById("fichas").replaceChildren(...AGENTES.map((a) => {
    const info = datos.agentes[a.id] || { estado: "descansando", detalle: "" };
    return el("li", { className: "ficha", data: { activo: String(trabaja(a.id)) } },
      el("div", { className: "ficha-cabeza" }, el("span", { className: "muestra", style: { "--c": a.ropa } }),
        el("strong", { textContent: a.nombre })),
      el("p", { className: "rol", textContent: a.rol }),
      el("span", { className: "estado", textContent: NOMBRES_ESTADO[info.estado] || info.estado }),
      el("p", { className: "detalle", textContent: info.detalle || "" }));
  }));

  const hoy = document.getElementById("hoy");
  hoy.replaceChildren(...(datos.hoy_toca.length
    ? datos.hoy_toca.map((b) => el("li", { data: { tipo: b.tipo } }, b.descripcion,
        el("span", { className: "meta", textContent: `${formatoHoras(b.horas)} · ${b.asignatura}` })))
    : [el("li", { className: "vacio", textContent: "Nada planificado para hoy. Lee una asignatura con «uv run estudio campus»." })]));

  const entregas = document.getElementById("entregas");
  entregas.replaceChildren(...(datos.entregas.length
    ? datos.entregas.map((e) => el("li", { data: { tipo: e.tipo, urgente: String(e.dias <= 3) } },
        el("span", { className: "dias", textContent: e.dias === 0 ? "Hoy · " : e.dias === 1 ? "Mañana · " : `En ${e.dias} días · ` }),
        e.titulo, el("span", { className: "meta", textContent: `${formatoFecha(e.fecha)} · ${e.asignatura}` })))
    : [el("li", { className: "vacio", textContent: "No hay entregas pendientes." })]));

  const avisos = datos.avisos || [];
  document.getElementById("bloque-avisos").hidden = avisos.length === 0;
  document.getElementById("avisos").replaceChildren(...avisos.map((t) => el("li", { textContent: t })));
  document.getElementById("gasto").textContent = `${(datos.gasto_usd || 0).toFixed(2).replace(".", ",")} $`;
  document.getElementById("sello-demo").hidden = !datos.demo;
  if (datos.hoy) document.getElementById("fecha").textContent = `Hoy es ${formatoFecha(datos.hoy, true)}`;
}

function formatoHoras(h) { return `${String(h).replace(".", ",")} h`; }
function formatoFecha(iso, larga = false) {
  const [a, m, d] = iso.split("-").map(Number);
  return new Date(a, m - 1, d).toLocaleDateString("es-ES", larga
    ? { weekday: "long", day: "numeric", month: "long" } : { day: "numeric", month: "short" });
}

// ── Bucle: datos cada 2 s, animación cada 250 ms ─────────────────────────
async function actualizar() {
  try {
    const respuesta = await fetch("/api/estado", { cache: "no-store" });
    if (!respuesta.ok) throw new Error(respuesta.status);
    datos = await respuesta.json();
    document.getElementById("error").hidden = true;
    pintarTextos();
  } catch {
    document.getElementById("error").hidden = false;
  }
}

function relojCabecera() {
  document.getElementById("reloj").textContent = new Date().toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
}

dibujar();
actualizar();
relojCabecera();
setInterval(actualizar, 2000);
setInterval(relojCabecera, 10000);
setInterval(() => { tic++; dibujar(); }, MOVIMIENTO_REDUCIDO ? 2000 : 250);
