// El campo de golf visto desde arriba: 18 hoyos, partidas andando y el tee del 1.
import { THREE, V, mat, dibujo, grano, caja, repetidas, arboles, funde, figura, anda, mez, lim, suave } from './escena.js';
import { azar, HOYOS } from './datos.js';
export const TONOG = { ritmo: 0xffffff, espera: 0xffb524, tarde: 0xffb524, lenta: 0xff5a4d };
const LAGOS = [[262, 452, 58, 24, .15], [112, 200, 22, 40, .5], [792, 392, 44, 24, -.3], [596, 158, 20, 32, .3], [380, 170, 34, 17, .1]];
const W = 1280, H = 880, ox = -140, oy = -130;                       // trozo de plano que se dibuja
const largo = pts => { const l = [0]; for (let i = 1; i < pts.length; i++) l.push(l[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1])); return l };
// Curva suave por los puntos del hoyo, muestreada
export const EJE = HOYOS.map(h => { const c = new THREE.CatmullRomCurve3(h.pts.map(p => V(p[0], 0, p[1])), false, 'centripetal'), p = c.getSpacedPoints(48).map(v => [v.x, v.z]); return p });
export const punto = (h, u) => { const e = EJE[h], k = lim(u, 0, 1) * 48, i = Math.min(47, k | 0), f = k - i; return [mez(e[i][0], e[i + 1][0], f), mez(e[i][1], e[i + 1][1], f)] };
const enLago = (x, y, m = 1) => { let d = 9; for (const [a, b, rx, ry, g] of LAGOS) { const c = Math.cos(g), s = Math.sin(g), dx = x - a, dy = y - b; d = Math.min(d, Math.hypot((dx * c + dy * s) / (rx * m), (-dx * s + dy * c) / (ry * m))) } return d };
export const alto = (x, y) => { const b = 3.4 * Math.sin(x / 83 + 1) * Math.cos(y / 71) + 2 * Math.sin((x + y) / 47) + 1.2 * Math.cos((x - y * 1.4) / 31), d = enLago(x, y), k = suave(1, 2.1, d); return d < 1 ? -5.4 : mez(-3.1, b, k) };
const CLAVES = { 3: [[0, 0], [.34, 0], [.62, .93], [.92, .96], [1, 1]], 4: [[0, 0], [.2, 0], [.4, .6], [.52, .6], [.66, .94], [.92, .97], [1, 1]], 5: [[0, 0], [.17, 0], [.33, .44], [.43, .44], [.56, .75], [.64, .75], [.74, .95], [.93, .97], [1, 1]] };
export function lugar(d) {      // dónde está la partida: punto del plano, si anda y hacia dónde
  if (d.fase === 'espera') { const p = punto(d.h, 0), q = d.h ? punto(d.h - 1, 1) : p; return { x: mez(q[0], p[0], .82), y: mez(q[1], p[1], .82), v: 0, sit: 'espera' } }
  const k = CLAVES[HOYOS[d.h].par]; let i = 0; while (i < k.length - 2 && d.u > k[i + 1][0]) i++; const f = lim((d.u - k[i][0]) / (k[i + 1][0] - k[i][0]), 0, 1), u = mez(k[i][1], k[i + 1][1], f), ult = i === k.length - 2; let p = punto(d.h, u);
  if (ult && d.h < 17) { const q = punto(d.h + 1, 0), g = punto(d.h, 1); p = [mez(g[0], q[0], f * .82), mez(g[1], q[1], f * .82)] }
  const v = k[i + 1][1] - k[i][1] > .05 || ult; return { x: p[0], y: p[1], v: v ? 1 : 0, u, sit: ult ? 'pasa' : v ? 'anda' : u < .01 ? 'tee' : u > .9 ? 'green' : 'calle' };
}

export function mundoGolf(club) {
  const r = azar(club.def.semilla * 13 + 5), g = new THREE.Group(), P = (x, y, up = 0) => V(x - 500, alto(x, y) + up, y - 310);
  const E = 2.6, lienzo = dibujo(W * E, H * E, (x, w, h) => {
    x.scale(E, E); x.translate(-ox, -oy); x.fillStyle = '#4a6d35'; x.fillRect(ox, oy, W, H);
    for (let i = 0; i < 900; i++) { x.fillStyle = `rgba(${r() < .5 ? '120,140,72' : '32,62,30'},${.05 + r() * .08})`; x.beginPath(); x.ellipse(ox + r() * W, oy + r() * H, 8 + r() * 34, 6 + r() * 20, r() * 3, 0, 7); x.fill() }
    const via = (e, gr, c) => { x.strokeStyle = c; x.lineWidth = gr; x.lineCap = x.lineJoin = 'round'; x.beginPath(); e.forEach((p, i) => i ? x.lineTo(...p) : x.moveTo(...p)); x.stroke() };
    EJE.forEach((e, i) => via(e, HOYOS[i].par === 3 ? 26 : 44, 'rgba(84,124,56,.9)'));
    EJE.forEach((e, i) => {
      if (HOYOS[i].par === 3) return; const c = e.slice(5, 45); x.save(); x.beginPath(); const gr = 13 + (i % 3) * 1.6, L = [], R = []; c.forEach((p, k) => { const a = c[Math.max(0, k - 1)], b = c[Math.min(c.length - 1, k + 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]), nx = -(b[1] - a[1]) / d, ny = (b[0] - a[0]) / d, s = gr * (1 + .2 * Math.sin(k * .42 + i)) * suave(-2, 5, k) * suave(-2, 5, c.length - 1 - k); L.push([p[0] + nx * s, p[1] + ny * s]); R.push([p[0] - nx * s, p[1] - ny * s]) });
      [...L, ...R.reverse()].forEach((p, k) => k ? x.lineTo(...p) : x.moveTo(...p)); x.closePath(); x.fillStyle = '#84b04f'; x.fill(); x.clip();
      const a = Math.atan2(e[48][1] - e[0][1], e[48][0] - e[0][0]) + .5; x.translate(e[24][0], e[24][1]); x.rotate(a); for (let s = -40; s < 40; s++) { x.fillStyle = s % 2 ? 'rgba(255,255,220,.13)' : 'rgba(30,70,20,.09)'; x.fillRect(s * 9, -400, 9, 800) } x.restore();
    });
    // caminos de buggy
    x.setLineDash([]); EJE.forEach((e, i) => { const f = e.map((p, k) => { const b = e[Math.min(48, k + 1)], a = e[Math.max(0, k - 1)], d = Math.hypot(b[0] - a[0], b[1] - a[1]); return [p[0] - (b[1] - a[1]) / d * 23, p[1] + (b[0] - a[0]) / d * 23] }); via(f, 1.9, 'rgba(214,200,170,.85)') });
    // bunkers, salidas y greens
    const bk = (a, b, s) => { x.save(); x.translate(a, b); x.rotate(r() * 3); x.beginPath(); for (let k = 0; k <= 20; k++) { const t = k / 20 * 6.2832, d = s * (1 + .22 * Math.sin(t * 3 + a) + .14 * Math.sin(t * 2 + b)); x[k ? 'lineTo' : 'moveTo'](Math.cos(t) * d * 1.35, Math.sin(t) * d * .8) } x.fillStyle = '#4f7235'; x.lineWidth = 1.6; x.strokeStyle = '#4b6d33'; x.stroke(); x.fillStyle = '#ecdcb0'; x.fill(); x.fillStyle = 'rgba(255,250,225,.5)'; x.beginPath(); x.ellipse(-s * .2, -s * .1, s * .8, s * .4, 0, 0, 7); x.fill(); x.restore() };
    EJE.forEach((e, i) => {
      const f = e[48], a = Math.atan2(f[1] - e[45][1], f[0] - e[45][0]); for (const k of [-1, 1]) if (r() < .85) bk(f[0] + Math.cos(a + k * 1.5) * 15, f[1] + Math.sin(a + k * 1.5) * 15, 4 + r() * 2.6); if (HOYOS[i].par > 3) { const p = e[28], q = e[30], b = Math.atan2(q[1] - p[1], q[0] - p[0]) + (r() < .5 ? 1.57 : -1.57); bk(p[0] + Math.cos(b) * 17, p[1] + Math.sin(b) * 17, 4.6 + r() * 2) }
      x.fillStyle = '#93bf5c'; x.beginPath(); x.ellipse(f[0], f[1], 14, 11.5, a, 0, 7); x.fill(); x.save(); x.beginPath(); x.ellipse(f[0], f[1], 11, 8.8, a, 0, 7); x.clip(); x.fillStyle = '#a9d670'; x.fillRect(f[0] - 20, f[1] - 20, 40, 40); x.translate(f[0], f[1]); x.rotate(a); for (let s = -8; s < 8; s++) { x.fillStyle = s % 2 ? 'rgba(255,255,255,.12)' : 'rgba(40,90,20,.06)'; x.fillRect(s * 2, -20, 2, 40) } x.restore();
      const b = Math.atan2(e[2][1] - e[0][1], e[2][0] - e[0][0]); x.save(); x.translate(e[0][0], e[0][1]); x.rotate(b); x.fillStyle = '#9ac963'; x.fillRect(-6, -4.5, 12, 9); x.strokeStyle = 'rgba(60,95,35,.6)'; x.lineWidth = .7; x.strokeRect(-6, -4.5, 12, 9); x.restore();
    });
    for (const [a, b, rx, ry, q] of LAGOS) { x.fillStyle = '#7c8f56'; x.beginPath(); x.ellipse(a, b, rx * 1.16, ry * 1.2, q, 0, 7); x.fill(); x.fillStyle = '#cbbd8c'; x.beginPath(); x.ellipse(a, b, rx * 1.05, ry * 1.07, q, 0, 7); x.fill() }
    // zona del club: putting green, campo de prácticas y plaza
    x.fillStyle = '#d6ccba'; x.beginPath(); x.roundRect(452, 556, 96, 62, 10); x.fill(); x.fillStyle = '#a9d670'; x.beginPath(); x.ellipse(500, 520, 21, 11, .1, 0, 7); x.fill(); x.fillStyle = '#7ea84c'; x.fillRect(575, 575, 200, 46); for (let i = 0; i < 20; i += 2) { x.fillStyle = 'rgba(255,255,255,.1)'; x.fillRect(575 + i * 10, 575, 10, 46) } x.fillStyle = '#6a7175'; x.fillRect(330, 588, 112, 40);
    x.setTransform(1, 0, 0, 1, 0, 0); grano(x, w, h, 120000, .09, r);
  });
  const geo = new THREE.PlaneGeometry(W, H, 256, 176), p = geo.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, alto(p.getX(i) + ox + W / 2, -p.getY(i) + oy + H / 2)); geo.computeVertexNormals();
  const T = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: lienzo, roughness: .98 })); T.rotation.x = -Math.PI / 2; T.position.set(ox + W / 2 - 500, 0, oy + H / 2 - 310); T.receiveShadow = true; T.userData.foto = 'no'; g.add(T); const somb = new THREE.Mesh(geo, new THREE.ShadowMaterial({ opacity: .5 })); somb.rotation.copy(T.rotation); somb.position.copy(T.position).setY(.1); somb.receiveShadow = true; somb.visible = false; somb.userData.foto = 'si'; g.add(somb);
  const lej = new THREE.Mesh(new THREE.CircleGeometry(2600, 40), mat(0x4a6d35, { roughness: 1 })); lej.rotation.x = -Math.PI / 2; lej.position.y = -8; g.add(lej);
  const agua = new THREE.MeshPhysicalMaterial({ color: 0x2f7f93, roughness: .08, metalness: .1, envMapIntensity: 1.7, clearcoat: 1 }); for (const [a, b, rx, ry, q] of LAGOS) { const o = new THREE.Mesh(new THREE.CircleGeometry(1, 48), agua); o.scale.set(rx * 1.02, ry * 1.02, 1); o.rotation.set(-Math.PI / 2, 0, -q); o.position.set(a - 500, -3.6, b - 310); o.receiveShadow = true; g.add(o) }
  // árboles fuera de calles
  const seg = EJE.flatMap((e, i) => e.filter((_, k) => k % 3 === 0).map(q => [q[0], q[1], HOYOS[i].par === 3 ? 20 : 27])), cerca = (x, y) => { for (const s of seg) { const dx = s[0] - x, dy = s[1] - y; if (dx * dx + dy * dy < s[2] * s[2]) return true } return false }, ar = [];
  for (let i = 0; i < 26000 && ar.length < 2600; i++) { const fuera = r() < .5, x = fuera ? ox + r() * W : 20 + r() * 960, y = fuera ? oy + r() * H : 20 + r() * 580; if (cerca(x, y) || enLago(x, y, 1.2) < 1 || (x > 320 && x < 800 && y > 505 && y < 650)) continue; if (Math.sin(x / 38) * Math.cos(y / 31) + r() * 1.5 < .42) continue; ar.push([x - 500, y - 310, 3 + r() * 3.6, alto(x, y)]) } const bos = new THREE.Group(); bos.userData.foto = 'no'; g.add(bos); arboles(bos, ar, r, undefined, .34);
  // banderas
  const paño = [], as = []; const col = [0xff5a4d, 0xffffff, 0xffc93c]; EJE.forEach((e, i) => { const q = P(e[48][0], e[48][1]), m = new THREE.Mesh(new THREE.BoxGeometry(.5, 13, .5), mat(0xffffff)), f = new THREE.Mesh(new THREE.PlaneGeometry(6, 3.6).translate(3, 0, 0), mat(col[i % 3], { side: THREE.DoubleSide })); f.position.set(q.x, q.y + 11, q.z); f.castShadow = m.castShadow = true; m.position.set(q.x, q.y + 6.5, q.z); m.userData.foto = f.userData.foto = 'si'; paño.push(f); g.add(m, f) });
  // casa club
  const c = new THREE.Group(); c.position.set(0, alto(500, 588) + .3, 588 - 310); g.add(c); const cal = mat(0xf5f0e6), te = mat(0xb5684a), ven = new THREE.MeshStandardMaterial({ color: 0x35525c, roughness: .1, metalness: .3, emissive: 0xffc27a, emissiveIntensity: 0 });
  const tejado = (w, d, h, x, y, z) => { const s = new THREE.Shape(); s.moveTo(-d / 2, 0); s.lineTo(0, h); s.lineTo(d / 2, 0); const o = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: w, bevelEnabled: false }), te); o.rotation.y = Math.PI / 2; o.position.set(x - w / 2, y, z); o.castShadow = o.receiveShadow = true; return o };
  c.add(caja(58, 9, 17, cal, 0, 4.5, 6), tejado(62, 21, 7, 0, 9, 6), caja(16, 13, 21, cal, 0, 6.5, 5), tejado(18, 25, 6, 0, 13, 5), caja(66, 1, 30, mat(0xcfc0a5), 0, .1, 2)); for (let x = -26; x <= 26; x += 5.2) if (Math.abs(x) > 8) c.add(caja(3.4, 5, .4, ven, x, 4, -2.6, false)); c.add(caja(9, 7, .4, ven, 0, 4.6, -5.6, false));
  const so = []; for (let i = 0; i < 9; i++) so.push([-27 + i * 6.7, 3.6, -9 - (i % 2) * 3, 1]); c.add(repetidas(new THREE.ConeGeometry(2.5, 1.3, 8), mat(0xffffff), so)); const bu = [], cb = []; for (let i = 0; i < 10; i++) { bu.push([40 + i * 3.6, 1.4, 2, [2.2, 1.5, 3.6]]); cb.push([40 + i * 3.6, 3.7, 2, [2.3, .25, 3.4]]) } c.add(repetidas(new THREE.BoxGeometry(1, 1, 1), mat(0xf2f2ee), bu), repetidas(new THREE.BoxGeometry(1, 1, 1), mat(0x2f6f66), cb));
  const co = []; for (let i = 0; i < 30; i++) if (r() < .8) co.push([-164 + (i % 15) * 7, alto(400, 605) + 1.6, 285 + (i / 15 | 0) * 18, [3.6, 2.6, 7.6]]); const ct = [0xf4f4f2, 0x24303a, 0xb9c0c4, 0x9f2f2a, 0x2e5b86]; g.add(repetidas(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ roughness: .35, metalness: .3 }), co, () => ct[r() * 5 | 0]));
  const pr = []; for (let i = 0; i < 8; i++) { const f = figura(r, { palo: 1 }); f.scale.setScalar(3); f.position.copy(P(578, 580 + i * 5)); f.rotation.y = Math.PI / 2; f.userData.foto = 'si'; g.add(f); pr.push(f) }
  funde(g);
  // partidas
  const part = new Map(), anil = new THREE.RingGeometry(.86, 1, 40), dis = new THREE.CircleGeometry(1, 40), hits = [], bolaG = new THREE.SphereGeometry(.5, 8, 6);
  const nueva = x => { const G = new THREE.Group(), _ = G.userData.foto = 'si', m = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .9, toneMapped: false, depthWrite: false, depthTest: false }), an = new THREE.Mesh(anil, m), md = new THREE.MeshBasicMaterial({ color: 0xffffff, transparent: true, opacity: .16, depthWrite: false }), di = new THREE.Mesh(dis, md); an.rotation.x = di.rotation.x = -Math.PI / 2; an.position.y = di.position.y = .5; an.renderOrder = 2; G.add(an, di);
    const fs = x.jug.map((_, i) => { const f = figura(r, { palo: 1 }); G.add(f); return f }); let bg = null; if (x.buggy) { bg = new THREE.Group(); bg.add(caja(1.3, .6, 2.4, mat(0xf4f4f0), 0, .55, 0), caja(1.35, .1, 1.9, mat(0x2f6f66), 0, 2, 0), caja(.08, 1.3, .08, mat(0x333333), .55, 1.3, .8), caja(.08, 1.3, .08, mat(0x333333), -.55, 1.3, -.8)); G.add(bg) }
    const b = new THREE.Mesh(bolaG, new THREE.MeshBasicMaterial({ color: 0xffffff })); b.visible = false; b.userData.foto = 'si'; g.add(b); const h = new THREE.Mesh(new THREE.SphereGeometry(1, 8, 6), new THREE.MeshBasicMaterial({ visible: false })); h.userData.partida = x.id; G.add(h); hits.push(h); g.add(G); return { G, an, m, md, di, fs, bg, b, h, n: x.jug.length, rum: 0 } };
  const quita = (id, o) => { g.remove(o.G, o.b); hits.splice(hits.indexOf(o.h), 1); part.delete(id) };
  return {
    g, cielo: 0xd3e4e4, sombra: 560, niebla: 1500, bordes: [-1, 1].flatMap(a => [-292, 306].map(b => [a * 472, b])), camara: { x: 0, z: 0, d: 1120, az: 0, po: .62 }, lim: { d: [70, 1700], r: 400 }, hits, part, P,
    placa() { this.al = () => { }; for (const o of part.values()) { o.G.visible = o.b.visible = false } },
    enFoto(si) { somb.visible = si }, luces: [{ r: [0, 270, 30, 14], c: [.95, .6, .3, 16] }, { r: [-114, 294, 50, 14], c: [.3, .3, .28, 14] }],
    luz(n) { ven.emissiveIntensity = n * 1.6 },
    al(dt, ts, t, sel, dist) {
      const S = lim(dist / 128, 1.5, 8), vis = new Set(); paño.forEach((f, i) => { f.rotation.y = .5 + Math.sin(ts * 1.6 + i) * .22 });
      pr.forEach((f, i) => anda(f, dt, 0, ((ts * .32 + i * .37) % 1.6) / .5 < 1 ? ((ts * .32 + i * .37) % 1.6) / .5 : 0));
      const lista = club.campo(t), te = club.tee(t), prox = te.sig[0]; if (prox && prox.s[0] - t < 12) lista.push({ g: prox, d: { fase: 'putt' }, e: 'ritmo' });
      for (const c of lista) {
        vis.add(c.g.id); let o = part.get(c.g.id); if (o && o.n !== c.g.jug.length) { quita(c.g.id, o); o = null } if (!o) part.set(c.g.id, o = nueva(c.g)); o.c = c;
        const q = c.d.fase === 'putt' ? { x: 500, y: 520, v: 0, sit: 'putt' } : lugar(c.d); o.q = q; const pos = P(q.x, q.y), sal = o.G.position.distanceTo(pos) > 60 || !o.ya; o.ya = 1; o.G.position.lerp(pos, sal ? 1 : Math.min(1, dt * 5));
        const d2 = c.d.fase === 'juega' ? lugar({ ...c.d, u: Math.min(1, c.d.u + .03) }) : q, ob = c.d.fase === 'juega' ? punto(c.d.h, 1) : [500, 500]; let ru = q.v && Math.hypot(d2.x - q.x, d2.y - q.y) > .2 ? Math.atan2(d2.x - q.x, d2.y - q.y) : Math.atan2(ob[0] - q.x, ob[1] - q.y); let e = ru - o.rum; o.rum += Math.atan2(Math.sin(e), Math.cos(e)) * Math.min(1, dt * 4);
        const el = sel === c.g.id, col = new THREE.Color(TONOG[c.e]), R = S * (el ? 3.2 : 2.7); o.an.scale.setScalar(R); o.di.scale.setScalar(R); o.h.scale.setScalar(R * 1.35); o.m.color.lerp(col, .2); o.md.color.copy(o.m.color); o.m.opacity = el ? 1 : .85; o.md.opacity = el ? .4 : .2;
        const gol = ((ts + c.g.id * 1.7) % 5.2) / 1.1, puede = !q.v && q.sit !== 'espera' && q.sit !== 'putt', tur = Math.floor((ts + c.g.id * 1.7) / 5.2) % o.n;
        o.fs.forEach((f, i) => { f.scale.setScalar(S); const a = o.rum + (i - (o.n - 1) / 2) * (q.v ? .9 : 1.5), rr = q.sit === 'green' || q.sit === 'putt' ? 1.7 : q.v ? 1 : i === tur && puede ? .2 : 1.8, lx = q.v ? (i - (o.n - 1) / 2) * 1.05 : Math.sin(a + (i ? 2.4 : 0)) * rr, lz = q.v ? (i % 2) * -1.1 : Math.cos(a + (i ? 2.4 : 0)) * rr, co = Math.cos(o.rum), si = Math.sin(o.rum), X = (q.v ? lx * co + lz * si : lx) * S, Z = (q.v ? -lx * si + lz * co : lz) * S; f.position.x = mez(f.position.x, X, Math.min(1, dt * 3)); f.position.z = mez(f.position.z, Z, Math.min(1, dt * 3)); f.rotation.y = q.v ? o.rum : i === tur && puede ? o.rum - 1.4 : Math.atan2(-f.position.x, -f.position.z); anda(f, dt, q.v ? 1.5 : 0, i === tur && puede && gol < 1 ? gol : 0) });
        if (o.bg) { o.bg.scale.setScalar(S); o.bg.rotation.y = o.rum; o.bg.position.set(-Math.cos(o.rum) * 2.4 * S, 0, Math.sin(o.rum) * 2.4 * S) }
        const vu = (gol - .55) / 1.3; if (puede && q.sit !== 'green' && vu > 0 && vu < 1 && c.d.fase === 'juega') { const k = CLAVES[HOYOS[c.d.h].par].find(z => z[1] > q.u + .05), B = punto(c.d.h, k ? k[1] : .95), b = P(B[0] + Math.sin(tur * 9) * 8, B[1] + Math.cos(tur * 7) * 8); o.b.visible = true; o.b.scale.setScalar(S * .5); o.b.position.lerpVectors(pos, b, vu); o.b.position.y += Math.sin(vu * Math.PI) * pos.distanceTo(b) * .2 } else o.b.visible = false;
      }
      for (const [id, o] of part) if (!vis.has(id)) quita(id, o);
    }
  };
}
