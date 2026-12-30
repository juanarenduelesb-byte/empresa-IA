// Clubes de raqueta: pistas, club social, focos y partidos en juego.
import { THREE, V, mat, dibujo, grano, caja, repetidas, arboles, funde, figura, anda, mez, lim, suave } from './escena.js';
import { azar } from './datos.js';
export const TONO = { libre: 0x35c98a, juega: 0xffffff, fin: 0xffb524, debe: 0xff5a4d, cerrada: 0x8b969c };
const SUELO = { azul: ['#1f63b8', '#2a72c9'], verde: ['#1f8a6b', '#2a9a79'], terracota: ['#b9512f', '#c65f3b'], tierra: ['#a84c28', '#b45a33'], dura: ['#1d5f8f', '#2e7f6a'] };

function texPista(p, r) {
  const P = p.tipo === 'padel';
  if (P) return dibujo(512, 1024, (x, w, h) => {
    const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, SUELO[p.color][1]); g.addColorStop(1, SUELO[p.color][0]); x.fillStyle = g; x.fillRect(0, 0, w, h); grano(x, w, h, 16000, .13, r);
    for (const y of [.12, .5, .88]) { const s = x.createRadialGradient(w / 2, h * y, 10, w / 2, h * y, 230); s.addColorStop(0, 'rgba(235,222,190,.16)'); s.addColorStop(1, 'rgba(235,222,190,0)'); x.fillStyle = s; x.fillRect(0, 0, w, h) }
    const m = w / 10; x.strokeStyle = 'rgba(255,255,255,.95)'; x.lineWidth = 5; const l = (a, b, c, d) => { x.beginPath(); x.moveTo(a * m, b * m); x.lineTo(c * m, d * m); x.stroke() }; l(0, 3.05, 10, 3.05); l(0, 16.95, 10, 16.95); l(5, 2.85, 5, 17.15);
  });
  return dibujo(768, 1536, (x, w, h) => {      // 18 x 36 m con su fondo
    const m = w / 18, t = p.color === 'tierra'; x.fillStyle = t ? SUELO.tierra[0] : SUELO.dura[1]; x.fillRect(0, 0, w, h);
    const X = 9 - 5.485, Y = 18 - 11.885; if (!t) { x.fillStyle = SUELO.dura[0]; x.fillRect(X * m, Y * m, 10.97 * m, 23.77 * m) } grano(x, w, h, 26000, t ? .17 : .1, r);
    if (t) for (let i = 0; i < 90; i++) { x.strokeStyle = `rgba(255,225,200,${.03 + r() * .05})`; x.lineWidth = 2 + r() * 5; x.beginPath(); const a = r() * w, b = (r() < .5 ? .14 : .86) * h + (r() - .5) * 260; x.moveTo(a, b); x.lineTo(a + (r() - .5) * 120, b + (r() - .5) * 60); x.stroke() }
    x.strokeStyle = 'rgba(255,255,255,.95)'; x.lineWidth = 4; const q = (a, b, c, d) => x.strokeRect((X + a) * m, (Y + b) * m, c * m, d * m); q(0, 0, 10.97, 23.77); q(1.37, 0, 8.23, 23.77); q(1.37, 5.485, 8.23, 12.8); x.beginPath(); x.moveTo(9 * m, (Y + 5.485) * m); x.lineTo(9 * m, (Y + 18.285) * m); x.stroke();
  });
}
const rejilla = (a, b) => dibujo(64, 64, (x) => { x.clearRect(0, 0, 64, 64); x.strokeStyle = 'rgba(40,52,58,.9)'; x.lineWidth = 5; x.strokeRect(0, 0, 64, 64) }, [a, b]);
const red = () => dibujo(64, 64, x => { x.clearRect(0, 0, 64, 64); x.strokeStyle = 'rgba(20,28,32,.85)'; x.lineWidth = 4; for (let i = 0; i <= 64; i += 16) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 64); x.moveTo(0, i); x.lineTo(64, i); x.stroke() } }, [24, 2]);

export function mundoPistas(club) {
  const def = club.def, r = azar(def.semilla * 7 + 3), g = new THREE.Group(), xs = def.pistas.map(p => p.x), zs = def.pistas.map(p => p.z), ten = def.pistas.some(p => p.tipo === 'tenis');
  const X = Math.max(...xs.map(Math.abs)) + (ten ? 14 : 11), Z = Math.max(...zs.map(Math.abs)) + (def.pistas.some(p => p.tipo === 'tenis' && p.z) ? 21 : 19);
  // terreno
  const cesped = dibujo(512, 512, (x, w, h) => { x.fillStyle = '#6f9450'; x.fillRect(0, 0, w, h); for (let i = 0; i < 8; i++) { x.fillStyle = i % 2 ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.035)'; x.fillRect(i * 64, 0, 64, h) } grano(x, w, h, 22000, .1, r) }, [26, 26]);
  const suelo = new THREE.Mesh(new THREE.PlaneGeometry(900, 900), new THREE.MeshStandardMaterial({ map: cesped, roughness: 1 })); suelo.rotation.x = -Math.PI / 2; suelo.position.y = -.12; suelo.receiveShadow = true; g.add(suelo);
  const losa = dibujo(512, 512, (x, w, h) => { x.fillStyle = '#cfc5b4'; x.fillRect(0, 0, w, h); for (let i = 0; i < 8; i++) for (let j = 0; j < 8; j++) { x.fillStyle = `rgba(${r() < .5 ? '255,250,240' : '110,95,75'},${r() * .1})`; x.fillRect(i * 64 + 1, j * 64 + 1, 62, 62) } x.strokeStyle = 'rgba(120,105,85,.28)'; x.lineWidth = 2; for (let i = 0; i <= 512; i += 64) { x.beginPath(); x.moveTo(i, 0); x.lineTo(i, 512); x.moveTo(0, i); x.lineTo(512, i); x.stroke() } grano(x, w, h, 9000, .08, r) }, [X / 6, Z / 6]);
  const pl = new THREE.Mesh(new THREE.BoxGeometry(X * 2, .1, Z * 2), new THREE.MeshStandardMaterial({ map: losa, roughness: .92 })); pl.position.y = -.05; pl.receiveShadow = true; g.add(pl);
  // pistas
  const halo = dibujo(256, 256, (x, w) => { const s = x.createRadialGradient(128, 128, 6, 128, 128, 128); s.addColorStop(0, 'rgba(255,255,255,1)'); s.addColorStop(.45, 'rgba(255,255,255,.42)'); s.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = s; x.fillRect(0, 0, w, w) });
  const cristal = new THREE.MeshPhysicalMaterial({ color: 0xcfeaf0, transparent: true, opacity: .2, roughness: .04, metalness: 0, envMapIntensity: 2.4, side: THREE.DoubleSide, depthWrite: false }), acero = mat(0x2a3439, { metalness: .5, roughness: .45 }), mallas = new THREE.MeshStandardMaterial({ map: rejilla(9, 5), transparent: true, side: THREE.DoubleSide, alphaTest: .25, roughness: .7 }), redm = new THREE.MeshStandardMaterial({ map: red(), transparent: true, side: THREE.DoubleSide, alphaTest: .3 });
  const banda = mat(0xffffff), foco = new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xfff3d6, emissiveIntensity: 0 }), P = [], focos = [];
  for (const p of def.pistas) {
    const G = new THREE.Group(); G.position.set(p.x, 0, p.z); g.add(G); const pad = p.tipo === 'padel', w = pad ? 10 : 18, l = pad ? 20 : 36, map = texPista(p, r), m = new THREE.MeshStandardMaterial({ map, roughness: .85, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: 0 });
    const s = new THREE.Mesh(new THREE.PlaneGeometry(w, l), m); s.rotation.x = -Math.PI / 2; s.position.y = .03; s.receiveShadow = true; G.add(s);
    if (pad) {
      const pn = (a, h, x, y, z, gi, mm) => { const q = new THREE.Mesh(new THREE.PlaneGeometry(a, h), mm); q.position.set(x, y, z); q.rotation.y = gi; G.add(q) };
      for (const k of [-1, 1]) { pn(10, 3, 0, 1.5, k * 10, 0, cristal); pn(10, 1, 0, 3.5, k * 10, 0, mallas); for (const q of [-1, 1]) { pn(4, 3, k * 5, 1.5, q * 8, Math.PI / 2, cristal) } pn(12, 3, k * 5, 1.5, 0, Math.PI / 2, mallas) }
      const po = []; for (const k of [-1, 1]) { for (let x = -5; x <= 5; x += 2.5) po.push([x, 2, k * 10, [1, 4, 1]]); for (const z of [-8, -6, -3, 3, 6, 8]) po.push([k * 5, 1.5, z, [1, 3, 1]]) } G.add(repetidas(new THREE.BoxGeometry(.09, 1, .09), acero, po));
      for (const k of [-1, 1]) { G.add(caja(10.1, .09, .09, acero, 0, 4, k * 10), caja(10.1, .06, .06, acero, 0, 3, k * 10), caja(.07, .07, 20, acero, k * 5, 3, 0)) }
    } else {
      const po = []; for (let x = -9; x <= 9; x += 3) for (const k of [-1, 1]) po.push([x, 1.5, k * 18, [1, 3, 1]]); for (let z = -15; z <= 15; z += 6) for (const k of [-1, 1]) po.push([k * 9, .55, z, [1, 1.1, 1]]); G.add(repetidas(new THREE.BoxGeometry(.08, 1, .08), acero, po));
      const ml = new THREE.MeshStandardMaterial({ map: rejilla(18, 3), transparent: true, side: THREE.DoubleSide, alphaTest: .25 }); for (const k of [-1, 1]) { const q = new THREE.Mesh(new THREE.PlaneGeometry(18, 3), ml); q.position.set(0, 1.5, k * 18); G.add(q) }
      G.add(caja(.7, .75, .7, mat(0xf4f1ea), 7.6, .38, 0), caja(.6, 1.7, .6, acero, 7.6, .9, 0), caja(2.4, .1, .5, mat(0xb98a55), 8, .5, 5), caja(2.4, .1, .5, mat(0xb98a55), 8, .5, -5));
    }
    const an = pad ? 10 : 12.8, rr = new THREE.Mesh(new THREE.PlaneGeometry(an, .92), redm); rr.userData.foto = 'si'; rr.position.set(0, .46, 0); G.add(rr, caja(an, .07, .05, banda, 0, .92, 0), caja(.1, 1.05, .1, acero, -an / 2, .52, 0), caja(.1, 1.05, .1, acero, an / 2, .52, 0));
    // marco de estado
    const mm = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .9, toneMapped: false }), W = pad ? 10.9 : 18.3, L = pad ? 20.9 : 36.3, marco = new THREE.Group(); marco.userData.foto = 'si'; for (const k of [-1, 1]) { const a = new THREE.Mesh(new THREE.PlaneGeometry(W, .34), mm), b = new THREE.Mesh(new THREE.PlaneGeometry(.34, L), mm); a.rotation.x = b.rotation.x = -Math.PI / 2; a.position.set(0, .045, k * L / 2); b.position.set(k * W / 2, .045, 0); marco.add(a, b) } G.add(marco);
    const am = new THREE.MeshBasicMaterial({ map: halo, color: 0xffffff, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }), ha = new THREE.Mesh(new THREE.PlaneGeometry(w * 2.3, l * 1.7), am); ha.rotation.x = -Math.PI / 2; ha.position.y = .06; ha.userData.foto = 'si'; G.add(ha);
    const lu = new THREE.MeshBasicMaterial({ map: halo, color: 0xffe9bd, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }), lz = new THREE.Mesh(new THREE.PlaneGeometry(w * 2.1, l * 1.55), lu); lz.rotation.x = -Math.PI / 2; lz.position.y = .07; G.add(lz);
    for (const k of [-1, 1]) for (const q of [-1, 1]) { const x = k * (w / 2 + .45), z = q * (pad ? 5.2 : 9), H = pad ? 6.4 : 8.5; G.add(caja(.12, H, .12, acero, x, H / 2, z)); const f = caja(.28, .16, 1.1, foco, x - k * .45, H, z, false); f.rotation.z = k * .45; G.add(f); focos.push([p.x + x - k * .5, H, p.z + z]) }
    if (p.central) for (const k of [0, 1, 2]) G.add(caja(9, .5, .9, mat([0xe9e4da, 0xded7ca, 0xd2cabb][k]), 0, .25 + k * .5, 11.6 + k * .9));
    const hit = new THREE.Mesh(new THREE.BoxGeometry(w, 2.4, l), new THREE.MeshBasicMaterial({ visible: false })); hit.position.y = 1.2; hit.userData.pista = p.n; G.add(hit);
    const bo = new THREE.Mesh(new THREE.SphereGeometry(.1, 10, 8), new THREE.MeshStandardMaterial({ color: 0xe6ff4a, emissive: 0xc8f02a, emissiveIntensity: .7 })); bo.castShadow = true; bo.visible = false; bo.userData.foto = 'si'; G.add(bo);
    P.push({ p, G, m, mm, am, lu, hit, bo, pad, w, l, gente: new THREE.Group(), clave: '', alto: pad ? 4.4 : 3.4 }); P.at(-1).gente.userData.foto = 'si'; G.add(P.at(-1).gente);
  }
  // brillo de los focos de noche
  const sp = new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(focos.flat(), 3)), spm = new THREE.PointsMaterial({ map: halo, size: 4.6, color: 0xfff0cc, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false }); g.add(new THREE.Points(sp, spm));
  const somb = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), new THREE.ShadowMaterial({ opacity: .5 })); somb.rotation.x = -Math.PI / 2; somb.position.y = .03; somb.receiveShadow = true; somb.visible = false; somb.userData.foto = 'si'; g.add(somb);
  // club social con terraza
  const cl = new THREE.Group(), cz = -Z - 8, vent = new THREE.MeshStandardMaterial({ color: 0x35525c, roughness: .1, metalness: .3, emissive: 0xffc27a, emissiveIntensity: 0, envMapIntensity: 1.6 }), mad = mat(0xa9774a, { roughness: .7 }), cal = mat(0xf3eee4), cu = mat(0x39444a); cl.position.set(0, 0, cz); g.add(cl);
  const an = Math.min(X * 1.5, 58); cl.add(caja(an, 4.2, 9, cal, 0, 2.1, -3), caja(an * .42, 3.4, 7, cal, -an * .2, 5.8, -3.6), caja(an + 3, .4, 13, cu, 0, 4.4, -1.4), caja(an * .42 + 2, .35, 9, cu, -an * .2, 7.7, -3.2));
  for (let x = -an / 2 + 2; x < an / 2 - 1; x += 3.2) cl.add(caja(2.7, 3, .15, vent, x, 1.8, 1.55, false)); for (let x = -an * .39; x < -an * .02; x += 3) cl.add(caja(2.4, 2.2, .15, vent, x, 5.9, -.02, false)); for (let x = -an / 2; x <= an / 2; x += an / 8) cl.add(caja(.22, 4.2, .22, mad, x, 2.1, 4.6));
  const te = caja(an + 4, .16, 9, mad, 0, .02, 6.2); cl.add(te);
  const mesas = [], sill = [], som = []; for (let i = 0; i < an / 5.2; i++) { const x = -an / 2 + 2.6 + i * 5.2, z = 6.6 + (i % 2) * 1.6; mesas.push([x, .82, z]); for (let k = 0; k < 4; k++) sill.push([x + Math.cos(k * 1.57 + .7) * 1.05, .35, z + Math.sin(k * 1.57 + .7) * 1.05]); som.push([x, z]) }
  cl.add(repetidas(new THREE.CylinderGeometry(.6, .6, .07, 16), mat(0xffffff), mesas), repetidas(new THREE.BoxGeometry(.5, .55, .5), mat(0x2f6f66), sill)); som.forEach(([x, z], i) => { const u = new THREE.Mesh(new THREE.ConeGeometry(1.75, .6, 8), mat(i % 3 === 1 ? 0xe9a23b : 0xfdf8ee)); u.position.set(x, 2.75, z); u.castShadow = true; cl.add(u, caja(.06, 2.5, .06, acero, x, 1.4, z)) });
  const cli = []; for (let i = 0; i < sill.length; i++) if (r() < .42) { const f = figura(r); f.position.set(sill[i][0], -.18, sill[i][2]); f.lookAt(cl.localToWorld(V(mesas[i / 4 | 0][0], -.18, mesas[i / 4 | 0][2]))); f.userData.j.forEach(q => q.rotation.x = -1.45); f.userData.b.forEach(q => q.rotation.x = -.8); f.userData.foto = 'si'; cl.add(f); cli.push(f) }
  const tl = new THREE.Mesh(new THREE.PlaneGeometry(an * 1.5, 34), new THREE.MeshBasicMaterial({ map: halo, color: 0xffb266, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false })); tl.rotation.x = -Math.PI / 2; tl.position.set(0, .14, 6); cl.add(tl);
  // aparcamiento, setos y árboles
  const ap = caja(X * 1.7, .06, 13, mat(0x555d61, { roughness: 1 }), 0, -.07, cz - 17); g.add(ap); const co = [], cr = []; for (let i = 0; i < X * 1.7 / 3 - 1; i++) { const x = -X * .85 + 2 + i * 3; g.add(caja(.1, .02, 5, banda, x - 1.5, -.03, cz - 19, false)); if (r() < .72) { co.push([x, .55, cz - 19, [1.8, .7, 4.2]]); cr.push([x, 1.1, cz - 19.2, [1.6, .6, 2.2]]) } }
  const ct = [0xf4f4f2, 0x24303a, 0xb9c0c4, 0x9f2f2a, 0x2e5b86, 0x6d7a5a]; g.add(repetidas(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: .35, metalness: .3 }), co, () => ct[r() * 6 | 0]), repetidas(new THREE.BoxGeometry(1, 1, 1), mat(0x1a2228, { roughness: .15 }), cr));
  const se = []; for (let x = -X - 1; x <= X + 1; x += 1.5) se.push([x, .5, Z + 1.4, [1.7, 1.2 + r() * .3, 1.3], r() * .3]); for (let z = -Z; z <= Z + 1; z += 1.5) for (const k of [-1, 1]) se.push([k * (X + 1.4), .5, z, [1.3, 1.2 + r() * .3, 1.7], r() * .3]); g.add(repetidas(new THREE.IcosahedronGeometry(.72, 1), new THREE.MeshStandardMaterial({ roughness: 1, flatShading: true }), se, () => [0x456f38, 0x4f7c3f, 0x3d6533][r() * 3 | 0]));
  const ar = []; for (let i = 0; i < 230; i++) { const a = r() * 6.283, d = 1.09 + r() * r() * 1.5, x = Math.cos(a) * (X + 7) * d, z = Math.sin(a) * (Z + 7) * d * (Math.sin(a) < 0 ? 1.5 : 1); if (Math.abs(x) < X + 3.5 && z < Z + 3.5 && z > cz - 27) continue; if (z > Z + 3 && z < Z + 12 && r() < .75) continue; ar.push([x, z, (z > Z ? 1.3 : 1.8) + r() * 1.5]) } const bos = new THREE.Group(); bos.userData.foto = 'no'; g.add(bos); arboles(bos, ar, r, undefined, .16, true);
  const ma = []; for (const p of def.pistas) if (p.tipo === 'padel' && r() < .8) ma.push([p.x + 8, p.z + (r() < .5 ? 8 : -8)]); ma.forEach(([x, z]) => { if (Math.abs(x) < X - 1) g.add(caja(1.3, .7, 1.3, mat(0xeae3d6), x, .35, z)) }); arboles(g, ma.filter(m => Math.abs(m[0]) < X - 1).map(([x, z]) => [x, z, .95, .6]), r, [0x5d8a43, 0x7a9a55], 0, true);

  funde(g);
  // ---------- partidos
  const LUZ = { n: 0 }; let foto = false;
  const luces = P.map(o => ({ r: [o.p.x, o.p.z, o.w / 2, o.l / 2], c: [0, 0, 0, o.pad ? 5 : 7] })); luces.push({ r: [0, cz + 5.5, an / 2, 2.5], c: [.95, .6, .3, 5] });
  function llena(o, x) {
    o.gente.clear(); const N = x.jug.length, pala = o.pad ? 'padel' : 'tenis'; o.fs = x.jug.map((_, i) => { const f = figura(r, { pala }); f.scale.setScalar(o.pad ? 1.12 : 1.3); const l = i < N / 2 ? -1 : 1, k = N === 4 ? (i % 2 ? 1 : -1) : 0; f.userData.casa = [l, k]; const c = casa(o, l, k); f.position.set(c[0], 0, c[1]); o.gente.add(f); return f });
    o.sem = x.id * 97; o.ini = r() * 40; o.bo.visible = true;
  }
  const casa = (o, l, k) => o.pad ? [k * 2.5, l * 6.6] : [k * 2.4, l * (k ? 9 : 11.6)];
  const azn = (s, i) => { const v = Math.sin(s * 12.9898 + i * 78.233) * 43758.5453; return v - Math.floor(v) };
  // el golpe i: quién pega, desde dónde. Determinista para que no haya saltos.
  function tiro(o, i) {
    const T = o.pad ? 1.05 : 1.35, C = 11, c = Math.floor(i / C), n = i - c * C, l = (c + n) % 2 ? 1 : -1, a = azn(o.sem + c, n), b = azn(o.sem + c, n + 50), N = o.fs.length, k = N === 4 ? (a < .5 ? -1 : 1) : 0;
    const x = o.pad ? (N === 4 ? k * (1 + b * 3) : (a - .5) * 6) : (N === 4 ? k * (1 + b * 3) : (a - .5) * 7.4), z = l * (n === 0 ? (o.pad ? 7 : 12) : o.pad ? (b < .25 ? 3 : 6 + a * 2.6) : 9.6 + b * 2.6);
    return { l, k, x, z, T, saque: n === 0, y: b < .25 && o.pad ? 1.9 : 1 };
  }
  function juega(o, dt, ts) {
    const T = o.pad ? 1.05 : 1.35, C = 11, R = C * T + 2.6; let q = (ts + o.ini) % (R * 5000); const c = Math.floor(q / R), u = q - c * R, en = u < (C - 1) * T, n = en ? Math.floor(u / T) : C - 1, f = en ? (u - n * T) / T : 1, A = tiro(o, c * C + n), B = tiro(o, c * C + Math.min(n + 1, C - 1));
    if (en) { o.bo.visible = true; const h = Math.abs(B.z - A.z) > (o.pad ? 14 : 20) ? 2.6 : 1.9, bote = .74; let y; if (f < bote) { const k = f / bote; y = mez(A.y, .12, k) + Math.sin(k * Math.PI) * h } else { const k = (f - bote) / (1 - bote); y = mez(.12, B.y, k) + Math.sin(k * Math.PI) * .35 } o.bo.position.set(mez(A.x, B.x, f), y, mez(A.z, B.z, f)) } else o.bo.visible = false;
    for (const F of o.fs) {
      const U = F.userData, [l, k] = U.casa; let [X0, Z0] = casa(o, l, k), g = 0, vel = 1.6;
      if (en) { if (B.l === l && (B.k === k || !k) && n < C - 1) { X0 = B.x - .45 * -l; Z0 = B.z + l * .35; vel = 5.2; if (f > .78) g = (f - .78) / .5 } else if (A.l === l && (A.k === k || !k)) { X0 = A.x + .45 * l; Z0 = A.z + l * .35; vel = 3.4; if (f < .24) g = .45 + f * 2.2 } else { X0 += (B.x - X0) * .16; Z0 += Math.sin(ts * .7 + U.fase * .01) * .4 } } else { vel = 1.5; X0 += Math.sin(l * 3 + k + c) * .8 }
      const dx = X0 - F.position.x, dz = Z0 - F.position.z, d = Math.hypot(dx, dz), v = Math.min(vel, d * 4.5); if (d > .01) { F.position.x += dx / d * v * dt; F.position.z += dz / d * v * dt }
      const rum = en || d < .4 ? (l < 0 ? 0 : Math.PI) + (o.bo.visible ? lim((o.bo.position.x - F.position.x) * .07 * -l, -.5, .5) : 0) : Math.atan2(dx, dz); let e = rum - F.rotation.y; e = Math.atan2(Math.sin(e), Math.cos(e)); F.rotation.y += e * Math.min(1, dt * 9); anda(F, dt, v, lim(g, 0, 1), 1);
    }
  }
  const D = Math.max(X * 2 / 1.72, Z * 2) * 1.42;
  return {
    g, cielo: 0xcfe0dc, sombra: Math.max(X, Z) + 16, niebla: 420, bordes: [-1, 1].flatMap(a => [-1, 1].map(b => [a * X, b * Z])), camara: { x: 0, z: 0, d: D, az: -.24, po: .74 }, lim: { d: [24, D * 1.7], r: Math.max(X, Z) }, luces, enFoto(si) { foto = si; somb.visible = si; redm.opacity = si ? .55 : 1 }, bordesFoto: [[-X, Z + 2], [X, Z + 2], [-X, cz - 6], [X, cz - 6]], pistas: P, hits: P.map(o => o.hit),
    placa() { for (const o of P) { o.gente.visible = o.mm.visible = o.am.visible = o.lu.visible = false; o.bo.scale.setScalar(0) } },
    luz(n) { LUZ.n = n; foco.emissiveIntensity = n * 6; vent.emissiveIntensity = n * 1.5; tl.material.opacity = n * .32; spm.opacity = n * .85 },
    al(dt, ts, t, sel) {
      for (const o of P) {
        const s = club.estado(o.p.n, t), clave = s.x ? 'r' + s.x.id : ''; if (clave !== o.clave) { o.clave = clave; if (s.x) llena(o, s.x); else { o.gente.clear(); o.fs = null; o.bo.visible = false } } o.s = s;
        const el = sel === o.p.n, pul = s.e === 'debe' || s.e === 'fin' ? .5 + .5 * Math.sin(ts * 2.4) : 1; o.mm.color.lerp(new THREE.Color(TONO[s.e]), .15); o.mm.opacity = el ? 1 : s.e === 'juega' ? (foto ? .22 : .55) : .7 + .3 * pul; o.am.color.copy(o.mm.color); o.am.opacity = mez(o.am.opacity, (el ? .3 : s.e === 'juega' ? 0 : .1 + .1 * pul) * mez(.75, 1, LUZ.n), .12);
        const on = s.e === 'cerrada' ? 0 : s.x || (s.e === 'libre' && t < club.def.cierra) ? (s.x ? 1 : .55) : 0; o.m.emissiveIntensity = mez(o.m.emissiveIntensity, LUZ.n * .62 * on, .1); o.lu.opacity = mez(o.lu.opacity, LUZ.n * .42 * on, .1); o.m.color.setScalar(s.e === 'cerrada' ? .5 : 1); if (foto) { const L = luces[P.indexOf(o)].c, q = mez(L[1], on * .98, .1); L[0] = q * 1.02; L[1] = q; L[2] = q * .9 }
        if (o.fs) juega(o, dt, ts);
      }
    }
  };
}
