// Lo común a todas las escenas: cámara, luz según la hora, figuras y rótulos.
import * as THREE from 'three';
import { mergeGeometries } from './vendor/BufferGeometryUtils.js';
import { RoomEnvironment } from './vendor/RoomEnvironment.js';
import { FW, FH, FOTOS, baja, fondo, vacia } from './foto.js';
export { THREE };
export const V = (x, y, z) => new THREE.Vector3(x, y, z);
const mez = (a, b, k) => a + (b - a) * k, lim = (x, a, b) => Math.min(b, Math.max(a, x));
export { mez, lim };
export const suave = (a, b, x) => { x = lim((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x) };
export const quieto = matchMedia('(prefers-reduced-motion:reduce)').matches;

export class Escena {
  constructor(lienzo) {
    this.lienzo = lienzo; const r = this.r = new THREE.WebGLRenderer({ canvas: lienzo, antialias: true, powerPreference: 'high-performance' });
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap; r.toneMapping = THREE.ACESFilmicToneMapping; r.outputColorSpace = THREE.SRGBColorSpace;
    this.s = new THREE.Scene(); this.s.fog = new THREE.Fog(0xffffff, 200, 600);
    const pm = new THREE.PMREMGenerator(r); this.s.environment = pm.fromScene(new RoomEnvironment(), .04).texture;
    this.cam = new THREE.PerspectiveCamera(32, 1, 2, 9000);
    this.sol = new THREE.DirectionalLight(0xffffff, 3); this.sol.castShadow = true; this.sol.shadow.mapSize.set(2048, 2048); this.sol.shadow.bias = -.0004; this.sol.shadow.normalBias = .06; this.s.add(this.sol, this.sol.target);
    this.cielo = new THREE.HemisphereLight(0xffffff, 0x445544, 1); this.s.add(this.cielo);
    this.fo = fondo(); this.s.add(this.fo.o); this.fcam = new THREE.PerspectiveCamera(32, FW / FH, 2, 9000); this.fc = { x: FW / 2, y: FH / 2, k: 1 }; this.fq = { ...this.fc }; this.foto = false; this.ts = 0;
    this.mundo = null; this.noche = 0; this.c = { x: 0, z: 0, d: 100, az: 0, po: .7 }; this.q = { ...this.c }; this.base = { ...this.c }; this.lim = { d: [20, 200], r: 60 };
    this.margen = { i: 0, d: 0, a: 0, b: 0 }; this.gestos();
  }
  // La foto: null si no hay o no carga, y entonces se queda el 3D.
  async cargaFoto(id) { this.fotos ||= {}; try { return this.fotos[id] ||= await baja(id) } catch { return null } }
  ponFoto(id, tex) {
    this.quitaFoto?.(); this.quitaFoto = null; this.foto = !!tex; this.fo.o.visible = !!tex; if (!tex) { this.w = 0; this.talla(); return this.volver() }
    const q = this.fp = FOTOS[id], c = this.fcam, s = Math.sin(q.po); c.position.set(q.x + Math.sin(q.az) * s * q.d, Math.cos(q.po) * q.d, q.z + Math.cos(q.az) * s * q.d); c.lookAt(q.x, 0, q.z); c.updateMatrixWorld(); c.updateProjectionMatrix();
    const u = this.fo.u; u.f.value = tex; u.inv.value.copy(c.matrixWorld).multiply(c.projectionMatrixInverse); u.ojo.value.copy(c.position); u.nub.value = this.mundo.sombra * .55; const L = this.mundo.luces || []; u.nl.value = L.length; L.forEach((l, i) => { u.luz.value[i].set(...l.r); u.col.value[i].set(...l.c) });
    const f = vacia(this.mundo.g); this.mundo.enFoto?.(true); this.quitaFoto = () => { f(); this.mundo.enFoto?.(false) }; this.volver(); this.fc = { ...this.fq, k: this.fq.k * (quieto ? 1 : 1.12) };
  }
  pf(x, y, z) { const v = (this._pf ||= V(0, 0, 0)).set(x, y, z).project(this.fcam); return [(v.x + 1) / 2 * FW, (1 - v.y) / 2 * FH] }
  get dist() { return this.foto ? this.fp.d * this.fc.k * this.h / FH : this.c.d }
  sigue(p, k) { if (this.foto) { const [x, y] = this.pf(p.x, p.y, p.z), q = this.fq, m = this.margen; q.x += (x + (m.d - m.i) / 2 * q.k - q.x) * k; q.y += (y + (m.b - m.a) / 2 * q.k - q.y) * k } else { this.q.x += (p.x - this.q.x) * k; this.q.z += (p.z - this.q.z) * k } }
  pon(mundo) { this.quitaFoto = null; this.foto = false; this.fo.o.visible = false; if (this.mundo) { this.s.remove(this.mundo.g); this.mundo.g.traverse(o => { o.geometry?.dispose(); (Array.isArray(o.material) ? o.material : [o.material]).forEach(m => { m?.map?.dispose(); m?.dispose?.() }) }) } this.mundo = mundo; this.s.add(mundo.g); this.base = { ...mundo.camara }; this.lim = mundo.lim; this.volver(); this.c = { ...this.q, d: this.q.d * 1.3, po: this.q.po * .72, az: this.q.az - .22 };
    const k = this.sol.shadow.camera, R = mundo.sombra; k.left = -R; k.right = R; k.top = R; k.bottom = -R; k.near = 1; k.far = R * 6; k.updateProjectionMatrix(); this.sol.shadow.normalBias = R / 900; if (quieto) this.c = { ...this.q } }
  volver() { if (this.foto) { const P = (this.mundo.bordesFoto || this.mundo.bordes).map(([x, z]) => this.pf(x, 0, z)), a = Math.min(...P.map(p => p[0])), b = Math.max(...P.map(p => p[0])), c = Math.min(...P.map(p => p[1])), d = Math.max(...P.map(p => p[1])), m = this.margen, k = Math.max((b - a) / this.libreW(), (d - c) / this.libreH()) * 1.03; this.k0 = k; this.fq = { k, x: (a + b) / 2 + (m.d - m.i) / 2 * k, y: (c + d) / 2 + (m.b - m.a) / 2 * k }; return }
    this.q = this.cuadra({ ...this.base }) }
  arriba() { this.q = this.cuadra({ ...this.base, az: 0, po: .02 }) }
  // Distancia y centro para que las esquinas del club quepan en el hueco que dejan los paneles.
  cuadra(q) {
    const W = this.libreW(), H = this.libreH(), f = this.h / 2 / Math.tan(this.cam.fov * Math.PI / 360), s = Math.sin(q.po), c = Math.cos(q.po), sa = Math.sin(q.az), ca = Math.cos(q.az);
    for (let i = 0; i < 14; i++) {
      let a = 1e9, b = -1e9, m = 1e9, n = -1e9;
      for (const [x, z] of this.mundo.bordes) { const X = x - q.x, Z = z - q.z, dx = X * ca - Z * sa, df = X * sa + Z * ca, y = -df * c, h = q.d - df * s, u = dx * f / h, v = -y * f / h; a = Math.min(a, u); b = Math.max(b, u); m = Math.min(m, v); n = Math.max(n, v) }
      const k = Math.max((b - a) / W, (n - m) / H); const cu = (a + b) / 2 * q.d / f, cv = (m + n) / 2 * q.d / f / Math.max(.3, c); q.x += cu * ca + cv * sa; q.z += -cu * sa + cv * ca; q.d *= k * (i > 11 ? 1 : 1);
    }
    return q;
  }
  ve(x, z, d, po) { if (this.foto) { const [u, v] = this.pf(x, 1, z), m = this.margen, k = Math.min(this.k0, Math.max(.42, FH * d / this.fp.d / this.h, FH * d / this.fp.d * .66 / Math.min(this.libreW(), this.libreH()))); this.fq = { k, x: u + (m.d - m.i) / 2 * k, y: v + (m.b - m.a) / 2 * k }; return } this.q = { ...this.q, x, z, d, po: po ?? Math.max(.62, Math.min(this.q.po, .95)) } }
  libreW() { return this.w - this.margen.i - this.margen.d } libreH() { return this.h - this.margen.a - this.margen.b }
  talla() { const e = this.lienzo.parentElement, w = e.clientWidth, h = e.clientHeight; if (w === this.w && h === this.h) return; this.w = w; this.h = h; this.r.setPixelRatio(Math.min(devicePixelRatio || 1, w < 700 ? 2 : 1.75)); this.r.setSize(w, h, false); this.cam.aspect = this.foto ? FW / FH : w / h; this.cam.updateProjectionMatrix(); if (this.mundo) this.volver() }
  gestos() {
    const e = this.lienzo, P = new Map(); let mov = 0, sep = 0;
    e.addEventListener('pointerdown', v => { e.setPointerCapture(v.pointerId); P.set(v.pointerId, { x: v.clientX, y: v.clientY }); mov = 0; sep = 0 });
    e.addEventListener('pointermove', v => {
      const p = P.get(v.pointerId); if (!p) { this.encima?.(v); return } const dx = v.clientX - p.x, dy = v.clientY - p.y; p.x = v.clientX; p.y = v.clientY; mov += Math.abs(dx) + Math.abs(dy);
      if (P.size === 2) { const [a, b] = [...P.values()], s = Math.hypot(a.x - b.x, a.y - b.y); if (sep) this.zum(sep / s); sep = s; this.q.az -= dx * .002; return }
      if (this.foto) { const q = this.fq; q.x = lim(q.x - dx * q.k, 0, FW); q.y = lim(q.y - dy * q.k, 0, FH); this.fc.x = q.x; this.fc.y = q.y; return }
      if (v.shiftKey || v.buttons === 2) { this.q.az -= dx * .005; this.q.po = lim(this.q.po - dy * .004, .02, 1.2) }
      else { const k = this.c.d * .0011, c = Math.cos(this.c.az), s = Math.sin(this.c.az); this.q.x = lim(this.q.x - (dx * c + dy * s) * k, -this.lim.r * 1.4, this.lim.r * 1.4); this.q.z = lim(this.q.z - (-dx * s + dy * c) * k * 1.25, -this.lim.r, this.lim.r) }
    });
    const fin = v => { if (P.delete(v.pointerId) && mov < 7 && v.type === 'pointerup') this.toca?.(v) };
    e.addEventListener('pointerup', fin); e.addEventListener('pointercancel', fin); e.addEventListener('contextmenu', v => v.preventDefault());
    e.addEventListener('wheel', v => { v.preventDefault(); this.zum(Math.exp(lim(v.deltaY, -120, 120) * .0016)) }, { passive: false });
  }
  zum(k) { if (this.foto) { const m = this.margen, q = this.fq, n = lim(q.k * k, Math.min(.36, this.k0), this.k0 * 1.12); q.x += (m.d - m.i) / 2 * (n - q.k); q.y += (m.b - m.a) / 2 * (n - q.k); q.k = n; return } this.q.d = lim(this.q.d * k, this.lim.d[0], Math.max(this.lim.d[1], this.q.d)) }
  gira(a) { this.q.az += a }
  hora(t) {      // t en minutos: sol, color del cielo y noche
    const h = t / 60, dia = suave(7.1, 8.6, h) * (1 - suave(19.6, 21.1, h)), k = lim((h - 7.4) / 13.4, 0, 1), alto = Math.sin(k * Math.PI), dor = (1 - suave(.12, .55, alto)) * dia;
    this.noche = 1 - dia; const R = this.mundo?.sombra || 60, n = this.noche;
    const az = mez(-1.15, 1.25, k); if (dia > .04) this.sol.position.set(Math.sin(az) * R * 2.2, R * (.5 + alto * 2), -R * (.75 + .25 * Math.cos(az))); else this.sol.position.set(-R * .9, R * 2.3, -R);
    this.sol.color.set(0xfff1dc).lerp(new THREE.Color(0xffa45c), dor).lerp(new THREE.Color(0x8fb2ff), n); this.sol.intensity = mez(2.95, .4, n) * mez(1, .82, dor);
    this.cielo.color.set(0xdcecff).lerp(new THREE.Color(0xffc7a0), dor * .6).lerp(new THREE.Color(0x2b4270), n); this.cielo.groundColor.set(0x6c7a52).lerp(new THREE.Color(0x141c26), n); this.cielo.intensity = mez(1.05, .34, n);
    const f = new THREE.Color(this.mundo?.cielo || 0xcfe3e6).lerp(new THREE.Color(0xf0b88f), dor * .7).lerp(new THREE.Color(0x0b1420), n); this.s.background = f; this.s.fog.color.copy(f); this.s.environmentIntensity = mez(.42, .12, n); this.r.toneMappingExposure = mez(.98, 1.12, n);
    if (this.foto) { const u = this.fo.u; u.n.value = n; u.dor.value = dor; this.sol.position.copy(this.solFoto ||= V(0, 0, 0)); if (dia > .04) { const k = (11 - 7.4) / 13.4, z = mez(-1.15, 1.25, k); this.sol.position.set(Math.sin(z) * R * 2.2, R * (.5 + Math.sin(k * Math.PI) * 2), -R * (.75 + .25 * Math.cos(z))) } else this.sol.position.set(-R * .4, R * 2.6, -R * .3); this.sol.intensity = mez(3.1, 1.9, n) * mez(1, .8, dor); this.sol.color.lerp(new THREE.Color(0xfff2dc), n); this.cielo.intensity = mez(1.1, .8, n); this.cielo.color.lerp(new THREE.Color(0xffffff), n * .7); this.s.background = null }
    this.mundo?.luz?.(n);
  }
  pinta(dt) {
    this.ts += dt; if (this.foto) {
      const k = quieto ? 1 : 1 - Math.exp(-dt * 4.2), c = this.fc, q = this.fq; for (const p in c) c[p] = mez(c[p], q[p], k); const w = this.w * c.k, h = this.h * c.k, u = this.fo.u; u.rec.value.set(c.x - w / 2, c.y - h / 2, w, h); u.ts.value = quieto ? 0 : this.ts; this.mundo.luces?.forEach((l, i) => u.col.value[i].set(...l.c));
      this.cam.position.copy(this.fcam.position); this.cam.quaternion.copy(this.fcam.quaternion); this.cam.aspect = FW / FH; this.cam.setViewOffset(FW, FH, c.x - w / 2, c.y - h / 2, w, h); this.s.fog.near = 1e6; this.s.fog.far = 2e6; this.r.render(this.s, this.cam); return;
    }
    const k = quieto ? 1 : 1 - Math.exp(-dt * 3.4), c = this.c, q = this.q; for (const p in c) c[p] = mez(c[p], q[p], k);
    const o = this.margen, W = this.w, H = this.h, s = Math.sin(c.po), y = Math.cos(c.po);
    this.cam.position.set(c.x + Math.sin(c.az) * s * c.d, y * c.d, c.z + Math.cos(c.az) * s * c.d); this.cam.up.set(-Math.sin(c.az) * (c.po < .1 ? 1 : 0), c.po < .1 ? 0 : 1, -Math.cos(c.az) * (c.po < .1 ? 1 : 0)); this.cam.lookAt(c.x, 0, c.z);
    this.cam.setViewOffset(W, H, (o.d - o.i) / 2, (o.b - o.a) / 2, W, H); this.s.fog.near = c.d * 1.5; this.s.fog.far = c.d * 2 + this.mundo.niebla;
    this.r.render(this.s, this.cam);
  }
  proy(v, o) { o.copy(v).project(this.cam); return [(o.x + 1) / 2 * this.w, (1 - o.y) / 2 * this.h, o.z] }
  rayo(v) { const b = this.lienzo.getBoundingClientRect(), r = this._ray ||= new THREE.Raycaster(); r.setFromCamera(new THREE.Vector2((v.clientX - b.left) / b.width * 2 - 1, 1 - (v.clientY - b.top) / b.height * 2), this.cam); return r }
}

// ---------- materiales, dibujos y piezas
const mats = new Map();
export const mat = (c, o = {}) => { const k = c + JSON.stringify(o); let m = mats.get(k); if (!m) { m = new THREE.MeshStandardMaterial({ color: c, roughness: .8, ...o }); m.dispose = () => { }; mats.set(k, m) } return m };
export function dibujo(w, h, f, rep) { const c = document.createElement('canvas'); c.width = w; c.height = h; f(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; if (rep) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(...rep) } return t }
export function grano(x, w, h, n, a, r = Math.random) { for (let i = 0; i < n; i++) { x.fillStyle = r() < .5 ? `rgba(255,255,255,${a * r()})` : `rgba(0,0,0,${a * r()})`; const s = 1 + r() * 2; x.fillRect(r() * w, r() * h, s, s) } }
export const caja = (w, h, d, m, x = 0, y = 0, z = 0, sombra = true) => { const o = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); o.position.set(x, y, z); o.castShadow = sombra; o.receiveShadow = true; o.userData.f = 1; return o };
// Junta todas las cajas quietas del mismo material en una sola pieza: de mil dibujos por imagen a unos cientos.
export function funde(g) {
  g.updateMatrixWorld(true); const L = new Map(), inv = g.matrixWorld.clone().invert(); g.traverse(o => { if (!o.userData.f) return; for (let p = o.parent; p; p = p.parent) if (p.userData.cu || p.userData.vivo) return; const k = o.material.uuid + o.castShadow; (L.get(k) || L.set(k, []).get(k)).push(o) });
  for (const l of L.values()) { const m = new THREE.Mesh(mergeGeometries(l.map(o => o.geometry.clone().applyMatrix4(o.matrixWorld.clone().premultiply(inv)))), l[0].material); m.castShadow = l[0].castShadow; m.receiveShadow = true; l.forEach(o => { o.removeFromParent(); o.geometry.dispose() }); g.add(m) }
}
export function repetidas(geo, m, puestos, color) {     // puestos: [x,y,z,escala,giro,escalaY?]
  const o = new THREE.InstancedMesh(geo, m, puestos.length), M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = V(0, 1, 0), c = new THREE.Color();
  puestos.forEach((p, i) => { const [x, y, z, s = 1, g = 0, sy = s] = p; Q.setFromAxisAngle(Y, g); M.compose(V(x, y, z), Q, Array.isArray(s) ? V(...s) : V(s, sy, s)); o.setMatrixAt(i, M); if (color) o.setColorAt(i, c.set(color(i))) }); o.castShadow = o.receiveShadow = true; return o;
}
export function arboles(g, lista, r, tonos = [0x4f7a3a, 0x5d8a43, 0x3f6b35, 0x6f944a], pino = .3, fino = false) {
  const cop = new THREE.IcosahedronGeometry(1, fino ? 3 : 1), p = cop.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1 + Math.sin(p.getX(i) * 7 + p.getY(i) * 5 + p.getZ(i) * 6) * .09 + (fino ? Math.sin(p.getX(i) * 13 + p.getZ(i) * 11) * Math.cos(p.getY(i) * 12) * .07 : 0); p.setXYZ(i, p.getX(i) * k, p.getY(i) * k, p.getZ(i) * k) } cop.computeVertexNormals();
  const con = new THREE.ConeGeometry(1, 2.6, 7), tr = new THREE.CylinderGeometry(.13, .2, 1, 6), A = [], B = [], T = [];
  for (const [x, z, s, y = 0] of lista) { T.push([x, y + s * .5, z, s]); if (r() < pino) B.push([x, y + s * 1.9, z, s * .62, r() * 6, s * .95]); else { A.push([x, y + s * 1.65, z, s, r() * 6, s * .92]); A.push([x + (r() - .5) * s * 1.1, y + s * 1.3, z + (r() - .5) * s * 1.1, s * .68, r() * 6]) } }
  const hoja = new THREE.MeshStandardMaterial({ roughness: .95 }), co = () => tonos[r() * tonos.length | 0];
  if (A.length) g.add(repetidas(cop, hoja, A, co)); if (B.length) g.add(repetidas(con, hoja, B, () => [0x2f5a3a, 0x37633c, 0x2a5236][r() * 3 | 0])); g.add(repetidas(tr, mat(0x6b4d36), T));
}

// ---------- figuras: personas pequeñas con articulaciones
const G = { cab: new THREE.SphereGeometry(.15, 14, 10), pelo: new THREE.SphereGeometry(.165, 12, 8, 0, 6.3, 0, 1.7), tor: new THREE.CapsuleGeometry(.175, .34, 4, 10), cad: new THREE.CapsuleGeometry(.17, .1, 4, 10), pier: new THREE.CapsuleGeometry(.075, .62, 3, 8), braz: new THREE.CapsuleGeometry(.055, .42, 3, 8), zap: new THREE.BoxGeometry(.13, .09, .28), vis: new THREE.CylinderGeometry(.17, .17, .03, 12, 1, false, -1.2, 2.4) };
for (const k in G) G[k].dispose = () => { }; G.pier.translate(0, -.36, 0); G.braz.translate(0, -.24, 0);
const PIEL = [0xf0c8a4, 0xe0ac84, 0xc98d62, 0x9a6644], PELO = [0x2c2019, 0x5b3a22, 0x8a6236, 0x1b1816, 0xc9a15e], ROPA = [0xffffff, 0xff6b4a, 0xffc93c, 0x23c2ae, 0x2a4b8d, 0xf28cb1, 0x1f2a30, 0x9ddb62], BAJO = [0x1c2733, 0xffffff, 0x2f4a6b, 0x3a3f45];
export function figura(r, o = {}) {
  const g = new THREE.Group(), cu = new THREE.Group(), pl = mat(o.piel ?? PIEL[r() * 4 | 0], { roughness: .7 }), ro = mat(o.ropa ?? ROPA[r() * 8 | 0]), ba = mat(o.bajo ?? BAJO[r() * 4 | 0]), pe = mat(PELO[r() * 5 | 0], { roughness: .95 });
  const pz = (geo, m, x, y, z, padre = cu) => { const q = new THREE.Mesh(geo, m); q.position.set(x, y, z); q.castShadow = true; padre.add(q); return q };
  pz(G.tor, ro, 0, 1.2, 0); pz(G.cad, ba, 0, .88, 0); pz(G.cab, pl, 0, 1.68, 0); const p = pz(G.pelo, pe, 0, 1.7, -.02); if (o.gorra || r() < .3) { p.material = mat(o.gorra ?? 0xffffff); pz(G.vis, p.material, 0, 1.72, .08) }
  const j = [-1, 1].map(s => { const k = new THREE.Group(); k.position.set(s * .1, .82, 0); cu.add(k); pz(G.pier, pl, 0, 0, 0, k); pz(G.zap, mat(0xffffff), 0, -.77, .05, k); return k });
  const b = [-1, 1].map(s => { const k = new THREE.Group(); k.position.set(s * .25, 1.42, 0); cu.add(k); pz(G.braz, pl, 0, 0, 0, k); return k });
  if (o.pala) { const k = new THREE.Group(); k.position.set(0, -.5, .04); k.rotation.x = 1.35; b[1].add(k); const c = o.pala === 'padel' ? 0x111820 : 0xe8463c, m = pz(new THREE.CylinderGeometry(.13, .13, .035, 14), mat(c, { roughness: .4 }), 0, .42, 0, k); m.rotation.x = Math.PI / 2; m.scale.z = 1.18; if (o.pala === 'tenis') m.scale.multiplyScalar(1.25); pz(new THREE.CylinderGeometry(.018, .018, .3, 6), mat(0x222222), 0, .16, 0, k) }
  if (o.palo) { const k = new THREE.Group(); k.position.set(0, -.48, 0); b[1].add(k); const m = pz(new THREE.CylinderGeometry(.014, .014, 1, 5), mat(0xd8dde0, { metalness: .8, roughness: .3 }), 0, -.45, 0, k); pz(new THREE.BoxGeometry(.05, .06, .13), mat(0x1c2226), 0, -.94, .05, k) }
  g.add(cu); g.userData = { cu, j, b, fase: r() * 6 }; return g;
}
// v: velocidad (m/s) · golpe: 0 a 1 · pone la figura en postura
export function anda(f, dt, v, golpe = 0, lado = 1) {
  const u = f.userData, k = Math.min(1, v / 2.4); u.fase += dt * (3 + v * 2.6) * (v > .08 ? 1 : 0); const s = Math.sin(u.fase) * .75 * k;
  u.j[0].rotation.x = s; u.j[1].rotation.x = -s; u.b[0].rotation.x = -s * .8 - .25; u.b[0].rotation.z = -.18; u.cu.rotation.x = .08 + k * .1; u.cu.position.y = Math.abs(Math.cos(u.fase)) * .05 * k;
  if (golpe > 0) { const g = Math.sin(golpe * Math.PI); u.b[1].rotation.set(-1.4 + golpe * -1.1, 0, .9 - golpe * 1.8 * lado); u.cu.rotation.y = (golpe - .5) * -1.1 * g } else { u.b[1].rotation.set(-.95 + s * .4, 0, .22); u.cu.rotation.y *= .8 }
}
