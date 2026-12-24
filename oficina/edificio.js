// Oficina en forma de edificio: siete plantas, una por departamento, con los estados reales de la oficina.
// Se monta igual que oficina3d.js: mount(host, bridge) devuelve el mismo interfaz que usa index.html.
// Personas (Quaternius) y muebles (Poly Haven) son CC0 y se cargan de assets/ si están; si no, se usan figuras propias.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { GTAOPass } from 'three/addons/postprocessing/GTAOPass.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const V3 = (x, y, z) => new THREE.Vector3(x, y, z);
const RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
// Colores de planta legibles de día y de noche (los de la oficina son para fondo claro)
const NIGHT_C = { dir: '#8C8CFF', com: '#5BB4FF', pro: '#E0A54A', ing: '#A9B0D6', cal: '#F27C8A', adm: '#C9CBD6', sect: '#7FC26A' };
const ORDER = ['com', 'sect', 'pro', 'ing', 'cal', 'adm', 'dir']; // de abajo arriba
const PERSONAS = ['Suit_Male', 'Suit_Female', 'Casual_Male', 'Casual_Female', 'Casual2_Male', 'Casual2_Female', 'Casual3_Male', 'OldClassy_Female'];

/* ---------- Posición del sol en Madrid (fórmula de la NOAA, simplificada) ---------- */
export function sunAt(d = new Date()) {
  const R = Math.PI / 180, lat = 40.4168 * R, lon = -3.7038;
  const start = Date.UTC(d.getUTCFullYear(), 0, 0), day = Math.floor((d.getTime() - start) / 864e5);
  const hr = d.getUTCHours() + d.getUTCMinutes() / 60 + d.getUTCSeconds() / 3600;
  const g = (2 * Math.PI / 365) * (day - 1 + (hr - 12) / 24);
  const decl = 0.006918 - 0.399912 * Math.cos(g) + 0.070257 * Math.sin(g) - 0.006758 * Math.cos(2 * g) + 0.000907 * Math.sin(2 * g) - 0.002697 * Math.cos(3 * g) + 0.00148 * Math.sin(3 * g);
  const eqt = 229.18 * (0.000075 + 0.001868 * Math.cos(g) - 0.032077 * Math.sin(g) - 0.014615 * Math.cos(2 * g) - 0.040849 * Math.sin(2 * g));
  const ha = ((hr * 60 + eqt + 4 * lon) / 4 - 180) * R;
  const cz = Math.sin(lat) * Math.sin(decl) + Math.cos(lat) * Math.cos(decl) * Math.cos(ha);
  const el = 90 - Math.acos(Math.max(-1, Math.min(1, cz))) / R;
  const az = Math.atan2(Math.sin(ha), Math.cos(ha) * Math.sin(lat) - Math.tan(decl) * Math.cos(lat)) + Math.PI;
  return { el, az };
}

const CSS = `
.ed-ui{position:absolute;inset:0;pointer-events:none;z-index:3;font-family:inherit}
.ed-ui>*{pointer-events:auto}
.ed-g{background:color-mix(in srgb,var(--paper,#fff) 74%,transparent);-webkit-backdrop-filter:blur(20px) saturate(170%);backdrop-filter:blur(20px) saturate(170%);border:1px solid color-mix(in srgb,var(--ink,#000) 10%,transparent);box-shadow:0 14px 36px -16px rgba(0,0,0,.45);color:var(--ink,#111)}
.ed-lift{position:absolute;right:12px;top:12px;bottom:60px;width:224px;border-radius:22px;padding:8px;display:flex;flex-direction:column;gap:3px;overflow:auto;scrollbar-width:none}
.ed-lift h4{margin:6px 10px 6px;font-size:11px;font-weight:600;letter-spacing:.04em;color:var(--ink-muted,#666)}
.ed-fl{display:grid;grid-template-columns:28px minmax(0,1fr) auto;align-items:center;gap:9px;min-height:44px;padding:5px 8px;border-radius:14px;border:0;background:none;color:inherit;font:inherit;text-align:left;cursor:pointer;transition:background .2s,transform .2s}
.ed-fl:hover,.ed-fl.hov{background:color-mix(in srgb,var(--ink,#000) 7%,transparent)}
.ed-fl.on{background:var(--accent-tint,#eef)}
.ed-fl:active{transform:scale(.97)}
.ed-fl .n{width:28px;height:28px;border-radius:9px;display:grid;place-items:center;font-size:12px;font-weight:700;box-shadow:inset 0 0 0 1.5px var(--c)}
.ed-fl .t{font-size:13px;font-weight:600;line-height:1.2;overflow:hidden;text-overflow:ellipsis}
.ed-fl .t small{display:block;font-size:11.5px;font-weight:400;color:var(--ink-muted,#666);margin-top:1px}
.ed-fl .w{min-width:20px;height:20px;padding:0 6px;border-radius:999px;background:var(--warn,#a60);color:#fff;font-size:11px;font-weight:700;display:grid;place-items:center}
.ed-fl .w:empty{display:none}
.ed-fl.off .t{opacity:.55}
.ed-tip{position:absolute;padding:10px 12px;border-radius:16px;min-width:200px;opacity:0;transform:translate(14px,-50%);transition:opacity .15s;pointer-events:none}
.ed-tip.on{opacity:1}
.ed-tip .k{font-size:11px;color:var(--ink-muted,#666);font-weight:600}
.ed-tip .h{font-size:15px;font-weight:600;margin:2px 0 6px}
.ed-tip .s{display:flex;gap:10px;font-size:12px;color:var(--ink-muted,#666)}.ed-tip .s b{color:var(--ink,#111)}
.ed-pan{position:absolute;left:12px;top:12px;bottom:60px;width:300px;border-radius:22px;padding:14px;display:flex;flex-direction:column;gap:10px;opacity:0;transform:translateX(-16px);transition:opacity .3s,transform .4s cubic-bezier(.3,1.1,.4,1);pointer-events:none}
.ed-pan.on{opacity:1;transform:none;pointer-events:auto}
.ed-pan .k{font-size:11px;font-weight:600;color:var(--accent,#44f)}
.ed-pan h3{margin:2px 0 0;font-size:21px;letter-spacing:-.02em;line-height:1.15}
.ed-pan .d{margin:0;font-size:13px;color:var(--ink-muted,#666)}
.ed-st{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}
.ed-st div{padding:8px;border-radius:12px;background:color-mix(in srgb,var(--ink,#000) 5%,transparent)}
.ed-st b{display:block;font-size:18px}.ed-st span{font-size:11px;color:var(--ink-muted,#666)}
.ed-ags{overflow:auto;display:flex;flex-direction:column;gap:5px;min-height:0}
.ed-ag{display:grid;grid-template-columns:30px minmax(0,1fr) auto;gap:9px;align-items:center;padding:7px 9px;border-radius:12px;border:0;background:color-mix(in srgb,var(--ink,#000) 4%,transparent);color:inherit;font:inherit;text-align:left;cursor:pointer}
.ed-ag:hover{background:color-mix(in srgb,var(--ink,#000) 9%,transparent)}
.ed-ag .av{width:30px;height:30px;border-radius:9px;display:grid;place-items:center;font-size:11px;font-weight:700;color:#fff;background:var(--c)}
.ed-ag .nm{font-size:13px;font-weight:500;line-height:1.2}.ed-ag .nm small{display:block;font-size:11px;color:var(--ink-muted,#666)}
.ed-ag .b{font-size:11px;font-weight:600;padding:3px 8px;border-radius:999px;white-space:nowrap}
.ed-ag .b.work{background:var(--accent-tint,#eef);color:var(--accent,#44f)}.ed-ag .b.wait{background:var(--warn-tint,#fe9);color:var(--warn,#a60)}.ed-ag .b.free{background:color-mix(in srgb,var(--ink,#000) 7%,transparent);color:var(--ink-muted,#666)}.ed-ag .b.talk{background:var(--good-tint,#dfd);color:var(--good,#070)}
.ed-act{display:flex;gap:6px;margin-top:auto}
.ed-b{min-height:44px;border-radius:999px;border:0;font:inherit;font-weight:600;font-size:13.5px;cursor:pointer;padding:0 14px}
.ed-b.p{flex:1;background:var(--accent,#44f);color:var(--on-accent,#fff)}.ed-b.g{background:color-mix(in srgb,var(--ink,#000) 8%,transparent);color:inherit;width:44px;padding:0}
.ed-b:disabled{opacity:.35;cursor:default}
.ed-sky{position:absolute;left:12px;top:12px;padding:7px 12px;border-radius:999px;font-size:12px;color:var(--ink-muted,#666);transition:opacity .3s}
.ed-in .ed-sky{opacity:0}
.ed-ui.ed-narrow .ed-lift{width:168px}.ed-ui.ed-narrow .ed-fl .t small{display:none}.ed-ui.ed-narrow .ed-pan{width:262px}.ed-ui.ed-narrow.ed-in .ed-lift{opacity:0;pointer-events:none}
.ed-load{position:absolute;left:50%;top:14px;transform:translateX(-50%);padding:7px 12px;border-radius:999px;font-size:12px;color:var(--ink-muted,#666);transition:opacity .4s}
@media (max-width:760px){
 .ed-lift{top:auto;left:8px;right:8px;bottom:8px;width:auto;height:auto;flex-direction:row;overflow-x:auto;border-radius:18px;padding:5px}
 .ed-lift h4,.ed-fl .t small,.ed-fl .w{display:none}.ed-fl{flex:none;grid-template-columns:28px auto}
 .ed-pan{left:8px;right:8px;top:auto;bottom:8px;width:auto;max-height:62%;transform:translateY(16px)}
 .ed-in .ed-lift{opacity:0;pointer-events:none}
 .ed-sky{display:none}
}`;

export function mount(host, bridge) {
  const MOBILE = host.clientWidth < 760 || matchMedia('(pointer:coarse)').matches;
  let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const esc = (t) => String(t == null ? '' : t).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const ini = (n) => String(n).split(/\s+/).filter((w) => w.length > 2).slice(0, 2).map((w) => w[0]).join('').toUpperCase() || String(n).slice(0, 2).toUpperCase();
  const LABEL = { work: 'Trabajando', wait: 'Espera tu OK', free: 'Libre', talk: 'Hablando' };

  /* ---------- Datos de la oficina ---------- */
  const deps = bridge.departments();
  const DEP = ORDER.map((id) => deps.find((d) => d.id === id)).filter(Boolean).map((d) => ({ id: d.id, n: d.n, d: d.d, c: NIGHT_C[d.id] || d.c }));
  const agents = bridge.agents().map((a) => ({ id: a.id, n: a.n, dep: a.dep }));
  const N = DEP.length;

  /* ---------- Renderer y escena ---------- */
  if (!document.getElementById('ed-css')) { const st = document.createElement('style'); st.id = 'ed-css'; st.textContent = CSS; document.head.appendChild(st); }
  host.innerHTML = '';
  const canvas = document.createElement('canvas'); canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;outline:none'; canvas.tabIndex = 0;
  canvas.setAttribute('aria-label', 'Edificio de la oficina: siete plantas, una por departamento');
  host.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  let DPR = Math.min(devicePixelRatio, MOBILE ? 1.4 : 1.75); renderer.setPixelRatio(DPR);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.shadowMap.enabled = !MOBILE; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  const scene = new THREE.Scene();
  scene.fog = new THREE.Fog('#1b2036', 110, 650);
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 3000);

  /* ---------- Cielo según la hora ---------- */
  const skyMat = new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { top: { value: new THREE.Color() }, mid: { value: new THREE.Color() }, hor: { value: new THREE.Color() }, sun: { value: V3(-0.5, 0.1, -0.8).normalize() }, stars: { value: 0 }, disc: { value: 0 } },
    vertexShader: 'varying vec3 vP; void main(){ vP = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `varying vec3 vP; uniform vec3 top, mid, hor, sun; uniform float stars, disc;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233)))*43758.5453); }
      void main(){ float y = vP.y;
        vec3 c = mix(mid, top, smoothstep(0.08, 0.6, y));
        float glow = pow(max(dot(normalize(vec3(vP.x,0.0,vP.z)), normalize(vec3(sun.x,0.0,sun.z))),0.0), 3.0);
        c = mix(c, hor, (1.0 - smoothstep(-0.02, 0.22, y)) * (0.35 + 0.65*glow));
        float sd = max(dot(vP, normalize(sun)), 0.0); c += vec3(1.0,0.93,0.8) * (pow(sd, 900.0) * 6.0 + pow(sd, 12.0) * 0.25) * disc;
        c = mix(c, vec3(0.05,0.06,0.12), smoothstep(0.0,-0.2,y));
        vec2 g = floor(vP.xz/ (vP.y+0.4) * 420.0); c += step(0.9985, h(g)) * smoothstep(0.25, 0.7, y) * 0.7 * stars;
        gl_FragColor = vec4(c,1.0); }`
  });
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(2400, 48, 24), skyMat));
  const hemi = new THREE.HemisphereLight('#7f8fd0', '#1a1410', 0.55); scene.add(hemi);
  const key = new THREE.DirectionalLight('#ffb98a', 0.9); key.castShadow = !MOBILE;
  key.shadow.mapSize.set(2048, 2048); Object.assign(key.shadow.camera, { left: -60, right: 60, top: 60, bottom: -60, near: 10, far: 400 }); key.shadow.bias = -0.0005; key.shadow.normalBias = 0.04;
  scene.add(key, key.target);
  let envTex = null;
  function buildEnv(nightish) {
    const env = new THREE.Scene();
    env.add(new THREE.Mesh(new THREE.SphereGeometry(100, 32, 16), skyMat));
    const lm = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd7a8').multiplyScalar(nightish ? 3 : 0.6) }), dk = new THREE.MeshBasicMaterial({ color: nightish ? '#0c1020' : '#6a7280' });
    const r2 = (() => { let s2 = 5; return () => (s2 = (s2 * 16807) % 2147483647) / 2147483647; })();
    for (let k = 0; k < 40; k++) { const a = r2() * Math.PI * 2, h = 2 + r2() * 12; const b = new THREE.Mesh(new THREE.BoxGeometry(4 + r2() * 10, h, 1), k % 3 ? dk : lm); b.position.set(Math.cos(a) * 60, h / 2 - 4, Math.sin(a) * 60); b.lookAt(0, h / 2 - 4, 0); env.add(b); }
    const pm = new THREE.PMREMGenerator(renderer); const t = pm.fromScene(env, 0.02).texture; pm.dispose();
    if (envTex) envTex.dispose(); envTex = t; scene.environment = t;
  }

  /* ---------- Posproceso ---------- */
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  let gtao = null;
  if (!MOBILE) { try { gtao = new GTAOPass(scene, camera, 256, 256); gtao.output = GTAOPass.OUTPUT.Default; gtao.blendIntensity = 1; gtao.updateGtaoMaterial({ radius: 0.5, distanceExponent: 1.2, thickness: 1, scale: 1.15, samples: 12 }); gtao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 6, rings: 2, samples: 12 }); gtao.enabled = false; composer.addPass(gtao); } catch (e) { gtao = null; } }
  const bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), 0.5, 0.45, 0.88); composer.addPass(bloom);
  const grade = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, t: { value: 0 }, vig: { value: 0.9 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }',
    fragmentShader: `uniform sampler2D tDiffuse; uniform float t, vig; varying vec2 vUv;
      float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898,78.233))+t)*43758.5453); }
      void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv - 0.5; float v = 1.0 - dot(d,d) * vig;
        c.rgb *= v; c.rgb += (h(vUv*1000.0) - 0.5) * 0.018; gl_FragColor = c; }`
  }); composer.addPass(grade);
  composer.addPass(new OutputPass());

/* ================= Texturas procedurales ================= */
function canvasTex(w, h, draw, rep = [1, 1], srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(rep[0], rep[1]);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const paverTex = canvasTex(512, 512, (g, w, h) => {
  g.fillStyle = '#4a4a50'; g.fillRect(0, 0, w, h);
  for (let y = 0; y < h; y += 64) for (let x = 0; x < w; x += 128) { const v = 66 + Math.random() * 18; g.fillStyle = `rgb(${v},${v},${v + 4})`; g.fillRect(x + ((y / 64) % 2) * 64 + 2, y + 2, 124, 60); }
}, [10, 10]);
const asphaltTex = canvasTex(256, 256, (g, w, h) => {
  g.fillStyle = '#26272b'; g.fillRect(0, 0, w, h);
  for (let k = 0; k < 2500; k++) { const v = 30 + Math.random() * 30; g.fillStyle = `rgb(${v},${v},${v})`; g.fillRect(Math.random() * w, Math.random() * h, 1.5, 1.5); }
}, [30, 2]);
const carpetTex = canvasTex(128, 128, (g, w, h) => {
  g.fillStyle = '#56585e'; g.fillRect(0, 0, w, h);
  for (let k = 0; k < 1800; k++) { const v = 70 + Math.random() * 26; g.fillStyle = `rgb(${v},${v},${v + 3})`; g.fillRect(Math.random() * w, Math.random() * h, 1, 1); }
}, [8, 6]);
function facadeTex(lit) {
  return canvasTex(256, 512, (g, w, h) => {
    g.fillStyle = lit ? '#000' : '#1b2130'; g.fillRect(0, 0, w, h);
    const cw = 32, ch = 32;
    for (let y = 0; y < h; y += ch) for (let x = 0; x < w; x += cw) {
      if (lit) {
        const r = Math.random(); if (r < 0.3) { const warm = Math.random() < 0.7; g.fillStyle = warm ? `rgba(255,${200 + Math.random() * 30},${140 + Math.random() * 40},${0.45 + Math.random() * 0.5})` : `rgba(170,195,255,${0.4 + Math.random() * 0.4})`; g.fillRect(x + 4, y + 4, cw - 8, ch - 12); }
      } else {
        const v = 34 + Math.random() * 16; g.fillStyle = `rgb(${v},${v + 6},${v + 18})`; g.fillRect(x + 3, y + 3, cw - 6, ch - 10);
        g.fillStyle = '#2a2f3a'; g.fillRect(x, y + ch - 7, cw, 7);
      }
    }
  });
}
const cityColor = facadeTex(false), cityLit = facadeTex(true);
const radial = (inner) => canvasTex(128, 128, (g, w, h) => { const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, inner); r.addColorStop(1, 'rgba(0,0,0,0)'); g.fillStyle = r; g.fillRect(0, 0, w, h); });
const poolTex = radial('rgba(255,196,130,0.85)');
const aoTex = radial('rgba(0,0,0,0.85)');

/* ================= Medidas del edificio (en metros) ================= */
const W = 26, D = 17, FH = 3.7, LOBBY = 5.6;
const floorY = (i) => LOBBY + i * FH;
const TOP = floorY(N);
const SLAB = 0.35, SPANDREL = 0.95;

/* ================= Materiales ================= */
const M = {
  alu: new THREE.MeshStandardMaterial({ color: '#4b5059', metalness: 0.9, roughness: 0.32 }),
  aluDark: new THREE.MeshStandardMaterial({ color: '#23262c', metalness: 0.85, roughness: 0.38 }),
  spandrel: new THREE.MeshStandardMaterial({ color: '#191c22', metalness: 0.6, roughness: 0.28 }),
  concrete: new THREE.MeshStandardMaterial({ color: '#8a8a86', roughness: 0.9, metalness: 0.0 }),
  stone: new THREE.MeshStandardMaterial({ color: '#b9b4aa', roughness: 0.7, metalness: 0.05 }),
  paver: new THREE.MeshStandardMaterial({ map: paverTex, roughness: 0.85, metalness: 0.05 }),
  asphalt: new THREE.MeshStandardMaterial({ map: asphaltTex, roughness: 0.6, metalness: 0.1, color: '#9a9a9a' }),
  curb: new THREE.MeshStandardMaterial({ color: '#7d7c78', roughness: 0.8 }),
  grass: new THREE.MeshStandardMaterial({ color: '#2f3d28', roughness: 1 }),
  trunk: new THREE.MeshStandardMaterial({ color: '#3b2f27', roughness: 1 }),
  leaf: new THREE.MeshStandardMaterial({ color: '#2c4a2a', roughness: 0.9, flatShading: true }),
  leaf2: new THREE.MeshStandardMaterial({ color: '#36563a', roughness: 0.9, flatShading: true }),
  pole: new THREE.MeshStandardMaterial({ color: '#2a2c30', metalness: 0.7, roughness: 0.4 }),
  lampHead: new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffd6a0').multiplyScalar(2.2) }),
  mark: new THREE.MeshBasicMaterial({ color: '#c9c9c2', fog: true })
};
const glassExt = () => new THREE.MeshPhysicalMaterial({ color: '#55658a', metalness: 0.1, roughness: 0.04, transparent: true, opacity: 0.2, envMapIntensity: 1.6, side: THREE.DoubleSide, depthWrite: false, clearcoat: 1, clearcoatRoughness: 0.05 });

/* ================= Solar: plaza, calle, aceras ================= */
const site = new THREE.Group(); scene.add(site);
{
  const g = new THREE.Mesh(new THREE.PlaneGeometry(5000, 5000), new THREE.MeshStandardMaterial({ color: '#15171c', roughness: 0.95 }));
  g.rotation.x = -Math.PI / 2; g.receiveShadow = true; site.add(g);
  const plaza = new THREE.Mesh(new THREE.BoxGeometry(W + 26, 0.25, D + 24), M.paver); plaza.position.set(0, 0.125, -1); plaza.receiveShadow = true; site.add(plaza);
  const ao = new THREE.Mesh(new THREE.PlaneGeometry(W + 10, D + 10), new THREE.MeshBasicMaterial({ map: aoTex, transparent: true, depthWrite: false, opacity: 0.8 }));
  ao.rotation.x = -Math.PI / 2; ao.position.y = 0.26; site.add(ao);
  // Calle delante
  const RZ = D / 2 + 17.5;
  const road = new THREE.Mesh(new THREE.PlaneGeometry(900, 11), M.asphalt); road.rotation.x = -Math.PI / 2; road.position.set(0, 0.02, RZ); road.receiveShadow = true; site.add(road);
  for (let x = -300; x < 300; x += 7) { const d = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.16), M.mark); d.rotation.x = -Math.PI / 2; d.position.set(x, 0.03, RZ); site.add(d); }
  for (const z of [RZ - 5.4, RZ + 5.4]) { const l = new THREE.Mesh(new THREE.PlaneGeometry(900, 0.12), M.mark); l.rotation.x = -Math.PI / 2; l.position.set(0, 0.03, z); site.add(l); }
  // Paso de cebra
  for (let k = 0; k < 7; k++) { const z = new THREE.Mesh(new THREE.PlaneGeometry(0.55, 9.6), M.mark); z.rotation.x = -Math.PI / 2; z.position.set(-6 + k * 1.1 + 22, 0.031, RZ); site.add(z); }
  const curb = new THREE.Mesh(new THREE.BoxGeometry(900, 0.2, 0.3), M.curb); curb.position.set(0, 0.1, RZ - 5.65); site.add(curb);
  const curb2 = curb.clone(); curb2.position.z = RZ + 5.65; site.add(curb2);
  const walk = new THREE.Mesh(new THREE.BoxGeometry(900, 0.2, 6), M.paver.clone()); walk.material.map = paverTex.clone(); walk.material.map.repeat.set(140, 1); walk.material.map.needsUpdate = true;
  walk.position.set(0, 0.1, RZ + 8.8); walk.receiveShadow = true; site.add(walk);
  // Jardineras laterales con césped
  for (const x of [-(W / 2 + 9), W / 2 + 9]) { const bed = new THREE.Mesh(new THREE.BoxGeometry(6, 0.55, D + 6), M.stone); bed.position.set(x, 0.27, -1); site.add(bed); const gr = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.1, D + 5.5), M.grass); gr.position.set(x, 0.58, -1); site.add(gr); }
  site.userData.RZ = RZ;
}
const RZ = site.userData.RZ;

/* Árboles */
function tree(x, z, s = 1) {
  const t = new THREE.Group(); t.position.set(x, 0, z); t.scale.setScalar(s);
  const tr = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.18, 3.2, 8), M.trunk); tr.position.y = 1.6; tr.castShadow = true; t.add(tr);
  for (let k = 0; k < 6; k++) { const b = new THREE.Mesh(new THREE.IcosahedronGeometry(1.1 + rnd() * 0.6, 1), k % 2 ? M.leaf : M.leaf2); b.position.set((rnd() - 0.5) * 1.8, 3.6 + rnd() * 1.4, (rnd() - 0.5) * 1.8); b.castShadow = true; t.add(b); }
  scene.add(t);
}
for (let x = -60; x <= 60; x += 9) if (Math.abs(x - 22) > 4) tree(x, RZ - 7.3, 0.9 + rnd() * 0.25);
for (const x of [-(W / 2 + 9), W / 2 + 9]) for (let z = -D / 2 + 1; z <= D / 2 + 1; z += 6) tree(x, z, 0.85 + rnd() * 0.2);

/* Farolas con su charco de luz */
const pools = [];
function lamp(x, z, face = 1) {
  const p = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.1, 7, 8), M.pole); p.position.set(x, 3.5, z); scene.add(p);
  const arm = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.08, 1.6), M.pole); arm.position.set(x, 6.95, z + face * 0.8); scene.add(arm);
  const head = new THREE.Mesh(new THREE.BoxGeometry(0.35, 0.1, 0.7), M.lampHead); head.position.set(x, 6.88, z + face * 1.5); scene.add(head);
  const pool = new THREE.Mesh(new THREE.PlaneGeometry(13, 13), new THREE.MeshBasicMaterial({ map: poolTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.55 }));
  pool.rotation.x = -Math.PI / 2; pool.position.set(x, 0.24, z + face * 1.6); scene.add(pool); pools.push(pool);
}
for (let x = -63; x <= 63; x += 21) { lamp(x, RZ - 6.2, 1); lamp(x + 10.5, RZ + 6.2, -1); }

/* Coches */
const cars = [];
{
  const bodyC = ['#1d1f24', '#d9d9d6', '#2f3a52', '#5a1d22', '#7c7f86', '#0f0f12'];
  for (let k = 0; k < (MOBILE ? 6 : 10); k++) {
    const dir = k % 2 ? 1 : -1, c = new THREE.Group();
    const col = bodyC[k % bodyC.length];
    const bm = new THREE.MeshStandardMaterial({ color: col, metalness: 0.7, roughness: 0.25, envMapIntensity: 1.2 });
    const b = new THREE.Mesh(new RoundedBoxGeometry(4.3, 0.75, 1.8, 2, 0.2), bm); b.position.y = 0.6; b.castShadow = true; c.add(b);
    const cab = new THREE.Mesh(new RoundedBoxGeometry(2.3, 0.6, 1.62, 2, 0.22), new THREE.MeshStandardMaterial({ color: '#0d1018', metalness: 0.5, roughness: 0.1, envMapIntensity: 1.5 })); cab.position.set(-0.2, 1.18, 0); c.add(cab);
    const head = new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff4dd').multiplyScalar(3) }), tail = new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff2a2a').multiplyScalar(2.5) });
    for (const s of [-0.62, 0.62]) { const h = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.14, 0.38), head); h.position.set(2.16, 0.7, s); c.add(h); const t = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.12, 0.42), tail); t.position.set(-2.16, 0.72, s); c.add(t); }
    const beam = new THREE.Mesh(new THREE.PlaneGeometry(9, 4.5), new THREE.MeshBasicMaterial({ map: radial('rgba(255,240,210,0.5)'), transparent: true, depthWrite: false, blending: THREE.AdditiveBlending }));
    beam.rotation.x = -Math.PI / 2; beam.position.set(5.5, 0.05, 0); c.add(beam);
    c.rotation.y = dir > 0 ? 0 : Math.PI;
    const lane = RZ + (dir > 0 ? 2.6 : -2.6);
    c.position.set(-160 + k * 34 + rnd() * 10, 0.05, lane); scene.add(c);
    cars.push({ c, dir, v: 9 + rnd() * 6 });
  }
}

/* Luz de trabajo con sombras para la planta en la que estás */
const work = new THREE.SpotLight('#fff1dc', 0, 30, 1.25, 0.85, 1.1);
work.castShadow = !MOBILE; work.shadow.mapSize.set(1024, 1024); work.shadow.bias = -0.0004; work.shadow.normalBias = 0.02; work.shadow.camera.near = 0.5; work.shadow.camera.far = 6;
scene.add(work, work.target);


/* ================= Ciudad alrededor ================= */
let cityMat;
{
  const n = MOBILE ? 22 : 38;
  const mat = cityMat = new THREE.MeshStandardMaterial({ map: cityColor, emissiveMap: cityLit, emissive: '#ffffff', emissiveIntensity: 0.9, roughness: 0.55, metalness: 0.35, envMapIntensity: 0.6 });
  let k = 0, tries = 0;
  const camA = Math.atan2(Math.sin(0.55), Math.cos(0.55));
  while (k < n && tries++ < 2000) {
    const a = rnd() * Math.PI * 2, r = 75 + rnd() * 170;
    const x = Math.sin(a) * r, z = Math.cos(a) * r;
    const da = Math.abs(((a - camA) + Math.PI * 3) % (Math.PI * 2) - Math.PI);
    if (da < 0.95 && r < 200) continue;
    if (Math.abs(z - RZ) < 16 && Math.abs(x) < 220) continue;
    const w = 14 + rnd() * 18, d = 14 + rnd() * 18, h = 9 + Math.pow(rnd(), 1.8) * (r > 170 ? 48 : 30);
    const geo = new THREE.BoxGeometry(w, h, d);
    const uv = geo.attributes.uv, nrm = geo.attributes.normal;
    for (let v = 0; v < uv.count; v++) {
      const ny = Math.abs(nrm.getY(v)), nx = Math.abs(nrm.getX(v));
      if (ny > 0.5) { uv.setXY(v, 0, 0); continue; }
      const sx = (nx > 0.5 ? d : w) / 12.8, sy = h / 57.6;
      uv.setXY(v, uv.getX(v) * sx + k * 0.37, uv.getY(v) * sy + k * 0.21);
    }
    const b = new THREE.Mesh(geo, mat); b.position.set(x, h / 2, z); b.rotation.y = Math.round(rnd() * 3) * (Math.PI / 2) + (rnd() - 0.5) * 0.15;
    b.castShadow = b.receiveShadow = false; scene.add(b);
    if (rnd() < 0.35) { const cap = new THREE.Mesh(new THREE.BoxGeometry(w * 0.4, 2.5, d * 0.4), M.aluDark); cap.position.set(x, h + 1.25, z); scene.add(cap); }
    if (h > 60) { const red = new THREE.Mesh(new THREE.SphereGeometry(0.4, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ff3030').multiplyScalar(3) })); red.position.set(x, h + 0.6, z); scene.add(red); }
    k++;
  }
}

/* ================= Edificio ================= */
const bld = new THREE.Group(); scene.add(bld);
// Zócalo y vestíbulo
{
  const podium = new THREE.Mesh(new THREE.BoxGeometry(W + 1.2, 0.5, D + 1.2), M.stone); podium.position.y = 0.5; podium.receiveShadow = true; bld.add(podium);
  // Escalones de entrada
  for (let k = 0; k < 3; k++) { const st = new THREE.Mesh(new THREE.BoxGeometry(10, 0.16, 0.45), M.stone); st.position.set(0, 0.33 + k * 0.16 - 0.08, D / 2 + 1.5 - k * 0.42); bld.add(st); }
  // Vestíbulo: suelo de piedra, techo cálido, mostrador y pared con el logotipo
  const lf = new THREE.Mesh(new THREE.BoxGeometry(W - 0.4, 0.1, D - 0.4), new THREE.MeshStandardMaterial({ color: '#cfc9bd', roughness: 0.25, metalness: 0.05, emissive: '#3a3328', emissiveIntensity: 0.6 })); lf.position.y = 0.8; bld.add(lf);
  const lc = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.4, D - 0.4), new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff1dc').multiplyScalar(0.95) })); lc.rotation.x = Math.PI / 2; lc.position.y = LOBBY - 0.2; bld.add(lc);
  const desk = new THREE.Mesh(new RoundedBoxGeometry(6, 1.1, 1.2, 3, 0.3), new THREE.MeshStandardMaterial({ color: '#e9e4da', roughness: 0.35, emissive: '#4a4236', emissiveIntensity: 0.5 })); desk.position.set(0, 1.4, -1.5); bld.add(desk);
  const wall = new THREE.Mesh(new THREE.BoxGeometry(10, LOBBY - 1.2, 0.3), new THREE.MeshStandardMaterial({ color: '#3a3430', roughness: 0.6, emissive: '#2a221c', emissiveIntensity: 0.6 })); wall.position.set(0, 0.8 + (LOBBY - 1.2) / 2, -4.4); bld.add(wall);
  // Plantas y bancos del vestíbulo
  for (const x of [-8, 8]) { const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.4, 0.8, 16), M.aluDark); pot.position.set(x, 1.25, 2); bld.add(pot); const f = new THREE.Mesh(new THREE.IcosahedronGeometry(0.9, 1), M.leaf2); f.position.set(x, 2.3, 2); bld.add(f); }
  // Muro cortina del vestíbulo
  const lg = glassExt(); lg.opacity = 0.22;
  const lglass = new THREE.Mesh(new THREE.BoxGeometry(W - 0.2, LOBBY - 0.8, D - 0.2), lg); lglass.position.y = 0.75 + (LOBBY - 0.8) / 2; lglass.renderOrder = 3; bld.add(lglass);
  // Marquesina
  const can = new THREE.Mesh(new THREE.BoxGeometry(12, 0.3, 4), M.alu); can.position.set(0, 4.1, D / 2 + 2); can.castShadow = true; bld.add(can);
  const canLight = new THREE.Mesh(new THREE.PlaneGeometry(11, 3.4), new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffe9c9').multiplyScalar(1.3) })); canLight.rotation.x = Math.PI / 2; canLight.position.set(0, 3.94, D / 2 + 2); bld.add(canLight);
  const entryPool = new THREE.Mesh(new THREE.PlaneGeometry(16, 10), new THREE.MeshBasicMaterial({ map: poolTex, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, opacity: 0.65 })); entryPool.rotation.x = -Math.PI / 2; entryPool.position.set(0, 0.27, D / 2 + 3); bld.add(entryPool);
}

// Montantes verticales de todo el edificio (aletas de aluminio)
{
  const H = TOP - LOBBY + 0.1, finGeo = new THREE.BoxGeometry(0.09, H, 0.32), step = 1.6;
  const pts = [];
  for (let x = -W / 2; x <= W / 2 + 0.01; x += step) { pts.push([x, D / 2 + 0.16, 0]); pts.push([x, -D / 2 - 0.16, 0]); }
  for (let z = -D / 2 + step; z < D / 2 - 0.01; z += step) { pts.push([W / 2 + 0.16, z, 1]); pts.push([-W / 2 - 0.16, z, 1]); }
  const fins = new THREE.InstancedMesh(finGeo, M.alu, pts.length); const m = new THREE.Matrix4(), q = new THREE.Quaternion();
  pts.forEach(([x, z, side], k) => { q.setFromAxisAngle(V3(0, 1, 0), side ? Math.PI / 2 : 0); m.compose(V3(x, LOBBY + H / 2, z), q, V3(1, 1, 1)); fins.setMatrixAt(k, m); });
  fins.castShadow = true; bld.add(fins);
  // Pilares de esquina
  for (const [x, z] of [[W / 2, D / 2], [-W / 2, D / 2], [W / 2, -D / 2], [-W / 2, -D / 2]]) { const c = new THREE.Mesh(new THREE.BoxGeometry(0.7, TOP + 0.5, 0.7), M.aluDark); c.position.set(x, (TOP + 0.5) / 2 + 0.5, z); c.castShadow = true; bld.add(c); }
}

/* ---------- Personas ---------- */
const skin = ['#e8c7a8', '#c99a76', '#8d5f43', '#f1d6bf', '#b07b58'];
const cloth = ['#2b3346', '#e9e8e4', '#5d6470', '#8a7458', '#3d4a3b', '#6b2f36', '#20242c', '#c9c3b6'];
const hairC = ['#1f1a17', '#2e2119', '#4a3222', '#6a4a2c', '#191919', '#8a6a48'];
const shoeC = ['#16171a', '#3a2a20', '#e8e6e0', '#2b2b30'];
const capsule = (r, l) => new THREE.CapsuleGeometry(r, l, 4, 10);
function person(seated) {
  // Mira hacia -z. Articulaciones con pivote para poder animar.
  const g = new THREE.Group();
  const top = cloth[Math.floor(rnd() * cloth.length)];
  const cm = new THREE.MeshStandardMaterial({ color: top, roughness: 0.85 });
  const pm = new THREE.MeshStandardMaterial({ color: ['#22252c', '#3d4250', '#5a4a3a', '#1b1d22', '#6f7480'][Math.floor(rnd() * 5)], roughness: 0.9 });
  const sm = new THREE.MeshStandardMaterial({ color: skin[Math.floor(rnd() * skin.length)], roughness: 0.65 });
  const hm = new THREE.MeshStandardMaterial({ color: hairC[Math.floor(rnd() * hairC.length)], roughness: 0.85 });
  const shm = new THREE.MeshStandardMaterial({ color: shoeC[Math.floor(rnd() * shoeC.length)], roughness: 0.6 });
  const eye = new THREE.MeshBasicMaterial({ color: '#141414' });
  const S = seated ? { hip: 0.5, torso: 0.84, sh: 1.05, head: 1.29 } : { hip: 0.93, torso: 1.22, sh: 1.43, head: 1.66 };
  // Tronco, cuello y cabeza
  const torso = new THREE.Mesh(capsule(0.17, 0.4), cm); torso.scale.set(1.05, 1, 0.66); torso.position.y = S.torso; g.add(torso);
  const hips = new THREE.Mesh(capsule(0.15, 0.12), pm); hips.scale.set(1.15, 1, 0.75); hips.position.y = S.hip + 0.04; g.add(hips);
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.05, 0.12, 10), sm); neck.position.y = S.sh + 0.07; g.add(neck);
  const head = new THREE.Group(); head.position.y = S.head; g.add(head);
  const skull = new THREE.Mesh(new THREE.SphereGeometry(0.105, 20, 16), sm); skull.scale.set(0.92, 1.08, 1); head.add(skull);
  for (const x of [-0.035, 0.035]) { const e = new THREE.Mesh(new THREE.SphereGeometry(0.011, 8, 6), eye); e.position.set(x, 0.012, -0.093); head.add(e); }
  const nose = new THREE.Mesh(new THREE.ConeGeometry(0.014, 0.035, 8), sm); nose.rotation.x = -Math.PI / 2; nose.position.set(0, -0.01, -0.105); head.add(nose);
  for (const x of [-0.098, 0.098]) { const ear = new THREE.Mesh(new THREE.SphereGeometry(0.02, 8, 6), sm); ear.scale.set(0.5, 1, 0.8); ear.position.set(x, 0, 0); head.add(ear); }
  const style = rnd() < 0.1 ? 3 : [0, 1, 2, 4][Math.floor(rnd() * 4)];
  if (style !== 3) {
    const cap = new THREE.Mesh(new THREE.SphereGeometry(0.113, 20, 14, 0, Math.PI * 2, 0, Math.PI * 0.52), hm); cap.scale.set(0.95, 1.1, 1.05); cap.position.set(0, 0.012, 0.008); cap.rotation.x = 0.18; head.add(cap);
    if (style === 1) { const long = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.26, 0.07), hm); long.position.set(0, -0.08, 0.075); head.add(long); }
    if (style === 2) { const bun = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 10), hm); bun.position.set(0, 0.07, 0.1); head.add(bun); }
    if (style === 4) cap.scale.set(1.08, 1.16, 1.12);
  }
  if (rnd() < 0.28) {
    const gl = new THREE.MeshStandardMaterial({ color: '#111', metalness: 0.6, roughness: 0.3 });
    for (const x of [-0.036, 0.036]) { const r = new THREE.Mesh(new THREE.TorusGeometry(0.024, 0.004, 6, 16), gl); r.position.set(x, 0.012, -0.104); head.add(r); }
    const br = new THREE.Mesh(new THREE.BoxGeometry(0.025, 0.004, 0.004), gl); br.position.set(0, 0.016, -0.106); head.add(br);
  }
  // Brazos (hombro → mano)
  const arms = [];
  for (const sx of [-1, 1]) {
    const sh = new THREE.Group(); sh.position.set(sx * 0.215, S.sh, 0.01); g.add(sh);
    const up = new THREE.Mesh(capsule(0.052, 0.27), cm); up.position.y = -0.17; sh.add(up);
    const fore = new THREE.Mesh(capsule(0.044, 0.24), seated ? cm : sm); fore.position.y = -0.44; sh.add(fore);
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.045, 10, 8), sm); hand.scale.set(0.8, 1.15, 0.6); hand.position.y = -0.6; sh.add(hand);
    arms.push(sh);
  }
  // Piernas (cadera → rodilla → pie)
  const legs = [];
  for (const sx of [-1, 1]) {
    const hip = new THREE.Group(); hip.position.set(sx * 0.095, S.hip, 0); g.add(hip);
    const th = new THREE.Mesh(capsule(0.07, 0.3), pm); th.position.y = -0.21; hip.add(th);
    const knee = new THREE.Group(); knee.position.y = -0.44; hip.add(knee);
    const sn = new THREE.Mesh(capsule(0.058, 0.3), pm); sn.position.y = -0.2; knee.add(sn);
    const shoe = new THREE.Mesh(new RoundedBoxGeometry(0.1, 0.07, 0.25, 2, 0.03), shm); shoe.position.set(0, -0.43, -0.06); knee.add(shoe);
    legs.push([hip, knee]);
  }
  if (seated) {
    legs.forEach(([hip, knee]) => { hip.rotation.x = Math.PI / 2; knee.rotation.x = -Math.PI / 2; });
    arms.forEach((a) => (a.rotation.x = 1.1));
  }
  g.traverse((o) => { if (o.isMesh) o.castShadow = !MOBILE; });
  return { g, head, arms, legs, torso };
}
function walkPose(p, t, sp = 5.2) {
  p.legs.forEach(([hip, knee], k) => { const sw = Math.sin(t * sp + k * Math.PI); hip.rotation.x = sw * 0.42; knee.rotation.x = -Math.max(0, -Math.cos(t * sp + k * Math.PI)) * 0.55; });
  p.arms.forEach((a, k) => (a.rotation.x = -Math.sin(t * sp + k * Math.PI) * 0.35));
  p.torso.position.y = 1.22 + Math.abs(Math.sin(t * sp)) * 0.015;
}

/* ---------- Pantallas con contenido ---------- */
const screens = [
  (g, w, h) => { g.fillStyle = '#1e1f26'; g.fillRect(0, 0, w, h); g.fillStyle = '#2b2d36'; g.fillRect(0, 0, 54, h); const cols = ['#c792ea', '#82aaff', '#c3e88d', '#f78c6c', '#89ddff', '#d0d0d0']; for (let y = 14; y < h; y += 11) { let x = 64 + Math.floor(rnd() * 3) * 14; for (let k = 0; k < 4; k++) { const l = 10 + rnd() * 50; g.fillStyle = cols[Math.floor(rnd() * cols.length)]; g.fillRect(x, y, l, 5); x += l + 6; if (x > w - 20) break; } } },
  (g, w, h) => { g.fillStyle = '#f4f5f8'; g.fillRect(0, 0, w, h); g.fillStyle = '#0fa3a0'; g.fillRect(0, 0, w, 22); g.fillStyle = '#fff'; for (let k = 0; k < 3; k++) { g.fillRect(12 + k * 100, 34, 90, 46); } g.fillStyle = '#0fa3a0'; for (let k = 0; k < 12; k++) { const bh = 20 + rnd() * 70; g.fillRect(16 + k * 24, h - 14 - bh, 14, bh); } g.strokeStyle = '#e0a54a'; g.lineWidth = 3; g.beginPath(); for (let k = 0; k <= 12; k++) g.lineTo(16 + k * 24, 120 + Math.sin(k * 0.8) * 20 - k * 3); g.stroke(); },
  (g, w, h) => { g.fillStyle = '#e9eaee'; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.fillRect(50, 8, w - 100, h - 8); g.fillStyle = '#20242c'; g.fillRect(70, 24, 120, 9); g.fillStyle = '#9aa0ab'; for (let y = 46; y < h - 10; y += 10) g.fillRect(70, y, (w - 140) * (0.6 + rnd() * 0.4), 4); },
  (g, w, h) => { g.fillStyle = '#ffffff'; g.fillRect(0, 0, w, h); g.fillStyle = '#1f7a4a'; g.fillRect(0, 0, w, 18); g.strokeStyle = '#d5d8de'; for (let x = 0; x < w; x += 46) { g.beginPath(); g.moveTo(x, 18); g.lineTo(x, h); g.stroke(); } for (let y = 18; y < h; y += 13) { g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke(); } g.fillStyle = '#3a3f4a'; for (let y = 22; y < h; y += 13) for (let x = 4; x < w; x += 46) if (rnd() < 0.7) g.fillRect(x + 10, y + 3, 14 + rnd() * 18, 5); },
  (g, w, h) => { g.fillStyle = '#f7f7fa'; g.fillRect(0, 0, w, h); g.fillStyle = '#e6e7ee'; g.fillRect(0, 0, 90, h); for (let y = 12; y < h - 10; y += 30) { g.fillStyle = ['#0fa3a0', '#e0a54a', '#5bb4ff', '#f27c8a'][Math.floor(rnd() * 4)]; g.beginPath(); g.arc(112, y + 10, 9, 0, 7); g.fill(); g.fillStyle = '#c9ccd6'; g.fillRect(130, y + 4, 120 + rnd() * 50, 6); g.fillRect(130, y + 14, 70 + rnd() * 60, 5); } },
  (g, w, h) => { g.fillStyle = '#f1f2f6'; g.fillRect(0, 0, w, h); for (let c = 0; c < 4; c++) { g.fillStyle = '#e2e4ec'; g.fillRect(8 + c * 78, 8, 70, h - 16); for (let k = 0; k < 2 + Math.floor(rnd() * 3); k++) { g.fillStyle = '#fff'; g.fillRect(13 + c * 78, 22 + k * 36, 60, 30); g.fillStyle = ['#0fa3a0', '#58d68d', '#e0a54a'][Math.floor(rnd() * 3)]; g.fillRect(13 + c * 78, 22 + k * 36, 4, 30); } } }
].map((d) => { const t = canvasTex(320, 200, d); t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping; return t; });
const blindTex = canvasTex(64, 64, (g, w, h) => { g.fillStyle = '#d8d2c6'; g.fillRect(0, 0, w, h); g.fillStyle = '#b9b2a4'; for (let y = 0; y < h; y += 4) g.fillRect(0, y, w, 1); }, [6, 10]);

/* ---------- Mobiliario compartido ---------- */
const deskTopGeo = new RoundedBoxGeometry(1.6, 0.04, 0.8, 2, 0.015);
const legGeo = new THREE.BoxGeometry(0.05, 0.72, 0.7);
const monGeo = new RoundedBoxGeometry(0.62, 0.38, 0.025, 2, 0.01);
const standGeo = new THREE.BoxGeometry(0.05, 0.22, 0.05);
const seatGeo = new RoundedBoxGeometry(0.5, 0.08, 0.48, 2, 0.03);
const backGeo = new RoundedBoxGeometry(0.48, 0.55, 0.06, 2, 0.03);
const chairLegGeo = new THREE.CylinderGeometry(0.03, 0.03, 0.42, 6);
const beaconGeo = new THREE.SphereGeometry(0.07, 14, 10);
const kbGeo = new RoundedBoxGeometry(0.44, 0.018, 0.14, 1, 0.006), mouseGeo = new THREE.CapsuleGeometry(0.022, 0.04, 4, 8).rotateX(Math.PI / 2).scale(1, 0.55, 1);
const mugGeo = new THREE.CylinderGeometry(0.04, 0.036, 0.1, 14), paperGeo = new THREE.BoxGeometry(0.21, 0.008, 0.297), phoneGeo = new RoundedBoxGeometry(0.075, 0.009, 0.15, 1, 0.004);
const MF = {
  deskTop: new THREE.MeshStandardMaterial({ color: '#efede8', roughness: 0.45 }),
  deskLeg: new THREE.MeshStandardMaterial({ color: '#2b2d33', metalness: 0.7, roughness: 0.35 }),
  monBack: new THREE.MeshStandardMaterial({ color: '#1a1b1f', metalness: 0.4, roughness: 0.4 }),
  chair: new THREE.MeshStandardMaterial({ color: '#25272d', roughness: 0.85 }),
  core: new THREE.MeshStandardMaterial({ color: '#9b9993', roughness: 0.85 }),
  wood: new THREE.MeshStandardMaterial({ color: '#8a6a4c', roughness: 0.6 }),
  sofa: new THREE.MeshStandardMaterial({ color: '#41506b', roughness: 0.95 }),
  pot: new THREE.MeshStandardMaterial({ color: '#e4e1da', roughness: 0.6 }),
  kb: new THREE.MeshStandardMaterial({ color: '#2a2b30', roughness: 0.5, metalness: 0.2 }),
  mug: new THREE.MeshStandardMaterial({ color: '#f2f0ea', roughness: 0.35 }),
  paper: new THREE.MeshStandardMaterial({ color: '#f7f6f2', roughness: 0.9, emissive: '#3a3a36', emissiveIntensity: 0.5 })
};

/* ---------- Plantas ---------- */
const floors = [], hitboxes = [];
function makeFloor(i) {
  const dep = DEP[i], col = new THREE.Color(dep.c), y0 = floorY(i);
  const g = new THREE.Group(); g.position.y = y0; bld.add(g);
  const lit = []; // materiales que "se encienden"
  const L = (o, k = 1) => { const m = new THREE.MeshStandardMaterial(o); m.userData.k = k; lit.push(m); return m; };
  // Forjado + antepecho opaco (spandrel) exterior
  const slab = new THREE.Mesh(new THREE.BoxGeometry(W, SLAB, D), M.concrete); slab.position.y = SLAB / 2; slab.receiveShadow = true; g.add(slab);
  for (const [w, d, x, z] of [[W + 0.2, 0.12, 0, D / 2 + 0.06], [W + 0.2, 0.12, 0, -D / 2 - 0.06], [0.12, D, W / 2 + 0.06, 0], [0.12, D, -W / 2 - 0.06, 0]]) {
    const sp = new THREE.Mesh(new THREE.BoxGeometry(w, SPANDREL, d), M.spandrel); sp.position.set(x, SPANDREL / 2 - 0.1, z); g.add(sp);
  }
  // Moqueta, techo con luminarias
  const carpet = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.4, D - 0.4), L({ map: carpetTex, roughness: 0.95, emissive: '#5a5246', emissiveIntensity: 1 }, 1));
  carpet.rotation.x = -Math.PI / 2; carpet.position.y = SLAB + 0.01; carpet.receiveShadow = true; g.add(carpet);
  const ceilMat = new THREE.MeshBasicMaterial({ color: '#efe9dd' }); ceilMat.userData.base = new THREE.Color('#efe9dd');
  const ceil = new THREE.Mesh(new THREE.PlaneGeometry(W - 0.4, D - 0.4), ceilMat); ceil.rotation.x = Math.PI / 2; ceil.position.y = FH - 0.02; g.add(ceil);
  const panelMat = new THREE.MeshBasicMaterial({ color: '#ffffff' });
  const panels = new THREE.InstancedMesh(new THREE.PlaneGeometry(1.2, 0.3), panelMat, 40); let pi = 0; const pm4 = new THREE.Matrix4(), pq = new THREE.Quaternion().setFromAxisAngle(V3(1, 0, 0), Math.PI / 2);
  for (let x = -W / 2 + 2.4; x <= W / 2 - 2.4; x += 2.6) for (let z = -D / 2 + 2; z <= D / 2 - 1.5; z += 2.4) { if (pi >= 40) break; pm4.compose(V3(x, FH - 0.04, z), pq, V3(1, 1, 1)); panels.setMatrixAt(pi++, pm4); }
  panels.count = pi; g.add(panels);
  // Núcleo de hormigón (ascensores y escaleras)
  const core = new THREE.Mesh(new THREE.BoxGeometry(7, FH - SLAB, 4.2), L({ color: '#9b9993', roughness: 0.85, emissive: '#26231e', emissiveIntensity: 1 }, 1)); core.position.set(0, SLAB + (FH - SLAB) / 2, -D / 2 + 3.4); g.add(core);
  // Rótulo del departamento en el núcleo
  const signTex = canvasTex(1024, 160, (c, w, h) => { c.fillStyle = '#ffffff'; c.font = '600 72px "Instrument Sans", Helvetica, Arial'; c.textBaseline = 'middle'; c.fillText(`${i + 1}  ·  ${dep.n}`, 24, h / 2 + 4); c.fillStyle = dep.c; c.fillRect(0, h - 14, 180, 8); });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(5.2, 0.8), new THREE.MeshBasicMaterial({ map: signTex, transparent: true })); sign.position.set(0, SLAB + 2.15, -D / 2 + 5.52); g.add(sign);
  // Sala de reuniones acristalada
  const mr = new THREE.Group(); mr.position.set(-W / 2 + 3.4, SLAB, D / 2 - 3.6); g.add(mr);
  const mrGlass = new THREE.Mesh(new THREE.BoxGeometry(5.2, FH - SLAB - 0.05, 4.6), new THREE.MeshPhysicalMaterial({ color: '#c8d2e0', transparent: true, opacity: 0.16, roughness: 0.05, depthWrite: false, side: THREE.DoubleSide })); mrGlass.position.y = (FH - SLAB) / 2; mr.add(mrGlass);
  const mrt = new THREE.Mesh(new RoundedBoxGeometry(3, 0.06, 1.3, 2, 0.02), L({ color: '#8a6a4c', roughness: 0.5, emissive: '#2a2016', emissiveIntensity: 1 }, 1)); mrt.position.y = 0.74; mr.add(mrt);
  const mrl = new THREE.Mesh(new THREE.BoxGeometry(0.12, 0.72, 0.6), MF.deskLeg); mrl.position.y = 0.36; mr.add(mrl);
  // Zona de descanso
  const sofaG = new THREE.Group(); sofaG.position.set(W / 2 - 3, SLAB, D / 2 - 2.3); g.add(sofaG);
  const sofa = new THREE.Mesh(new RoundedBoxGeometry(2.4, 0.45, 0.9, 2, 0.12), MF.sofa); sofa.position.set(0, 0.25, 0.1); sofaG.add(sofa);
  const sofaB = new THREE.Mesh(new RoundedBoxGeometry(2.4, 0.5, 0.25, 2, 0.1), MF.sofa); sofaB.position.set(0, 0.6, -0.3); sofaG.add(sofaB);
  const plantG = [];
  // Plantas de interior
  for (const [x, z] of [[-W / 2 + 1, -D / 2 + 1], [W / 2 - 1, -D / 2 + 1], [W / 2 - 1, D / 2 - 4.2], [3.8, -D / 2 + 3.4], [-3.8, -D / 2 + 3.4]]) {
    const pg = new THREE.Group(); pg.position.set(x, SLAB, z); g.add(pg); plantG.push(pg);
    const pot = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.22, 0.5, 14), MF.pot); pot.position.y = 0.25; pg.add(pot);
    const f = new THREE.Mesh(new THREE.IcosahedronGeometry(0.5, 1), M.leaf2); f.position.y = 0.95; f.scale.y = 1.4; pg.add(f);
  }
  // Puestos en "bench": parejas cara a cara
  const list = agents.filter((a) => a.dep === dep.id);
  const pairs = Math.ceil(list.length / 2), people = [];
  list.forEach((a, k) => {
    const pr = Math.floor(k / 2), side = k % 2 ? -1 : 1;
    const x = (pr - (pairs - 1) / 2) * 3.4 + 1.4, z0 = 1.2;
    const desk = new THREE.Group(); desk.position.set(x, SLAB, z0 + side * 0.42); desk.rotation.y = side > 0 ? 0 : Math.PI; g.add(desk);
    const top = new THREE.Mesh(deskTopGeo, L({ color: '#e9e6df', roughness: 0.5, emissive: '#3b3832', emissiveIntensity: 1 }, 0.55)); top.position.y = 0.74; top.castShadow = !MOBILE; desk.add(top);
    for (const s of [-0.76, 0.76]) { const l = new THREE.Mesh(legGeo, MF.deskLeg); l.position.set(s, 0.36, 0); desk.add(l); }
    const scr = new THREE.MeshBasicMaterial({ color: '#ffffff', map: screens[Math.floor(rnd() * screens.length)] });
    const mon = new THREE.Mesh(monGeo, [MF.monBack, MF.monBack, MF.monBack, MF.monBack, scr, MF.monBack]); mon.position.set(0, 1.0, -0.28); mon.castShadow = !MOBILE; desk.add(mon);
    const st = new THREE.Mesh(standGeo, MF.monBack); st.position.set(0, 0.86, -0.3); desk.add(st);
    const kb = new THREE.Mesh(kbGeo, MF.kb); kb.position.set(0, 0.77, -0.02); desk.add(kb);
    const mouse = new THREE.Mesh(mouseGeo, MF.kb); mouse.position.set(0.32, 0.772, -0.02); desk.add(mouse);
    if (rnd() < 0.45) { const mug = new THREE.Mesh(mugGeo, MF.mug); mug.position.set(-0.55, 0.81, -0.12); desk.add(mug); }
    if (rnd() < 0.5) { const pap = new THREE.Mesh(paperGeo, MF.paper); pap.position.set(0.52, 0.766, -0.18); pap.rotation.y = rnd() - 0.5; desk.add(pap); }
    if (rnd() < 0.3) { const ph = new THREE.Mesh(phoneGeo, MF.kb); ph.position.set(-0.32, 0.765, 0.05); ph.rotation.y = rnd(); desk.add(ph); }
    const chair = new THREE.Group(); chair.position.set(0, 0, 0.62); desk.add(chair);
    const seatM = new THREE.Mesh(seatGeo, MF.chair); seatM.position.y = 0.47; seatM.castShadow = !MOBILE; chair.add(seatM);
    const back = new THREE.Mesh(backGeo, MF.chair); back.position.set(0, 0.8, 0.24); back.rotation.x = -0.12; back.castShadow = !MOBILE; chair.add(back);
    const cl = new THREE.Mesh(chairLegGeo, MF.deskLeg); cl.position.y = 0.22; chair.add(cl);
    const sp = person(true); sp.g.position.set(0, 0, 0.62); desk.add(sp.g);
    const wp = person(false); wp.g.visible = false; g.add(wp.g);
    const beacon = new THREE.Mesh(beaconGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color('#ffc65a').multiplyScalar(1.35) })); beacon.visible = false; g.add(beacon);
    for (const o of [sp.g, wp.g]) o.traverse((m) => { if (m.isMesh) { m.userData.agent = a.id; if (m.material && m.material.isMeshStandardMaterial && !m.material.userData.k) { m.material.emissive = m.material.color.clone().multiplyScalar(0.4); m.material.userData.k = 0.45; lit.push(m.material); } } });
    people.push({ a, sp, wp, scr, beacon, chair, desk, phase: rnd() * 6.28, st: '', mode: 'seated', home: V3(x + 2.2 * (k % 2 ? -1 : 1), SLAB, z0 + 3.4 + rnd() * 0.6), glb: null });
  });
  // Persianas a distintas alturas (cada tramo de 3,25 m)
  const blindMat = L({ map: blindTex, roughness: 0.9, emissive: '#5a5040', emissiveIntensity: 1 }, 0.7); blindMat.side = THREE.DoubleSide;
  const glassTop = FH - 0.05;
  for (const zf of [1, -1]) for (let k = 0; k < 8; k++) {
    if (rnd() < 0.55) continue; const hgt = (0.15 + rnd() * 0.55) * (FH - SPANDREL);
    const bl = new THREE.Mesh(new THREE.PlaneGeometry(3.15, hgt), blindMat); bl.position.set(-W / 2 + 1.625 + k * 3.25, glassTop - hgt / 2, zf * (D / 2 - 0.08)); g.add(bl);
  }
  for (const xf of [1, -1]) for (let k = 0; k < 5; k++) {
    if (rnd() < 0.6) continue; const hgt = (0.15 + rnd() * 0.5) * (FH - SPANDREL);
    const bl = new THREE.Mesh(new THREE.PlaneGeometry(3.3, hgt), blindMat); bl.rotation.y = Math.PI / 2; bl.position.set(xf * (W / 2 - 0.08), glassTop - hgt / 2, -D / 2 + 1.7 + k * 3.4); g.add(bl);
  }
  // Pizarra y pantalla en la sala de reuniones
  const wb = new THREE.Mesh(new THREE.PlaneGeometry(2.2, 1.1), new THREE.MeshBasicMaterial({ map: canvasTex(256, 128, (c, w, h) => { c.fillStyle = '#f4f4f2'; c.fillRect(0, 0, w, h); c.strokeStyle = '#2b4cc4'; c.lineWidth = 2; c.strokeRect(20, 20, 60, 30); c.strokeRect(110, 20, 60, 30); c.strokeRect(190, 60, 50, 30); c.beginPath(); c.moveTo(80, 35); c.lineTo(110, 35); c.moveTo(170, 35); c.lineTo(205, 60); c.stroke(); c.strokeStyle = '#c43a3a'; c.beginPath(); c.moveTo(20, 100); c.lineTo(120, 100); c.stroke(); }), color: new THREE.Color(0.85, 0.85, 0.85) }));
  wb.position.set(-W / 2 + 3.4, SLAB + 1.5, D / 2 - 5.85); g.add(wb);
  // Vidrio exterior de la planta (cuatro paños)
  const gm = glassExt(); gm.opacity += (rnd() - 0.5) * 0.05; gm.color.offsetHSL((rnd() - 0.5) * 0.02, 0, (rnd() - 0.5) * 0.04); gm.userData.base = gm.opacity;
  const gh = FH - SPANDREL + 0.1, gy = SPANDREL - 0.1 + gh / 2;
  const glass = new THREE.Group(); g.add(glass);
  for (const [w, d, x, z] of [[W, 0.02, 0, D / 2 + 0.02], [W, 0.02, 0, -D / 2 - 0.02], [0.02, D, W / 2 + 0.02, 0], [0.02, D, -W / 2 - 0.02, 0]]) { const p = new THREE.Mesh(new THREE.BoxGeometry(w, gh, d), gm); p.position.set(x, gy, z); p.renderOrder = 4; glass.add(p); }
  // Línea LED del departamento (solo al pasar el ratón)
  const ledMat = new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0 });
  for (const [w, d, x, z] of [[W + 0.5, 0.06, 0, D / 2 + 0.33], [0.06, D + 0.5, W / 2 + 0.33, 0], [0.06, D + 0.5, -W / 2 - 0.33, 0]]) { const l = new THREE.Mesh(new THREE.BoxGeometry(w, 0.05, d), ledMat); l.position.set(x, 0.02, z); g.add(l); }
  // Caja de selección
  const hb = new THREE.Mesh(new THREE.BoxGeometry(W + 1, FH, D + 1), new THREE.MeshBasicMaterial({ visible: false })); hb.position.y = FH / 2; hb.userData.floor = i; g.add(hb); hitboxes.push(hb);
  const f = { i, dep, col, g, lit, ceilMat, panelMat, gm, ledMat, people, list, sofaG, plantG, hov: 0, light: 0.85 + rnd() * 0.15, cur: 0.9, counts: { work: 0, wait: 0, free: list.length } };
  floors.push(f); return f;
}
DEP.forEach((_, i) => makeFloor(i));

/* Peatones, parada de autobús, semáforo y banderas */
const walkers = [];
const flags = [];
let tlight;
function addWalkers() {
  const n = MOBILE ? 6 : 12;
  for (let k = 0; k < n; k++) {
    const p = person(false); scene.add(p.g);
    const lane = k % 3 === 2 ? { z: RZ - 7.2 + (rnd() - 0.5), dir: k % 2 ? 1 : -1 } : { z: RZ + 8.3 + (k % 2) * 1.3, dir: k % 2 ? 1 : -1 };
    walkers.push({ p, z: lane.z, dir: lane.dir, x: -80 + rnd() * 160, v: 1.1 + rnd() * 0.5, ph: rnd() * 6 });
  }
}
{
  // Parada de autobús
  const bx = -30, bz = RZ + 7.6, st = new THREE.Group(); st.position.set(bx, 0.2, bz); scene.add(st);
  const roof = new THREE.Mesh(new THREE.BoxGeometry(5, 0.1, 1.6), M.alu); roof.position.y = 2.6; st.add(roof);
  const backG = new THREE.Mesh(new THREE.BoxGeometry(4.8, 2.3, 0.03), new THREE.MeshPhysicalMaterial({ color: '#b8c4d6', transparent: true, opacity: 0.25, roughness: 0.05 })); backG.position.set(0, 1.35, 0.75); st.add(backG);
  for (const x of [-2.4, 2.4]) { const pst = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.6, 0.08), M.alu); pst.position.set(x, 1.3, 0.75); st.add(pst); }
  const adTex = canvasTex(256, 384, (g, w, h) => { const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, '#1d2b5a'); gr.addColorStop(1, '#0fa3a0'); g.fillStyle = gr; g.fillRect(0, 0, w, h); g.fillStyle = '#fff'; g.font = '600 34px "Instrument Sans", Helvetica, Arial'; g.fillText('Línea 27', 24, 60); g.font = '400 20px "Instrument Sans", Helvetica, Arial'; g.fillText('Castellana · Atocha', 24, 92); g.fillStyle = 'rgba(255,255,255,.2)'; for (let y = 140; y < 340; y += 34) g.fillRect(24, y, w - 48, 20); });
  const ad = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.8, 0.08), [M.alu, M.alu, M.alu, M.alu, new THREE.MeshBasicMaterial({ map: adTex, color: new THREE.Color(1.4, 1.4, 1.4) }), M.alu]); ad.position.set(2.95, 1.2, 0.2); ad.rotation.y = Math.PI; st.add(ad);
  const bench = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.08, 0.45), MF.wood); bench.position.set(-0.5, 0.48, 0.45); st.add(bench);
  // Semáforo del paso de cebra
  tlight = [];
  for (const [x, z, ry] of [[18.5, RZ - 6.1, 0], [25.5, RZ + 6.1, Math.PI]]) {
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.07, 3.2, 8), M.pole); pole.position.set(x, 1.6, z); scene.add(pole);
    const box = new THREE.Mesh(new THREE.BoxGeometry(0.3, 0.8, 0.22), M.pole); box.position.set(x, 3.2, z); scene.add(box);
    const lamps = ['#ff3a2a', '#ffb020', '#3cff7a'].map((c, k) => { const m = new THREE.MeshBasicMaterial({ color: c }); const l = new THREE.Mesh(new THREE.CircleGeometry(0.08, 14), m); l.position.set(x, 3.45 - k * 0.25, z + (ry ? -0.115 : 0.115)); l.rotation.y = ry; scene.add(l); return { m, c: new THREE.Color(c) }; });
    tlight.push(lamps);
  }
  // Banderas en la entrada
  const flagTex = [
    canvasTex(192, 128, (g, w, h) => { g.fillStyle = '#c60b1e'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffc400'; g.fillRect(0, h / 4, w, h / 2); }),
    canvasTex(192, 128, (g, w, h) => { g.fillStyle = '#003399'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffcc00'; for (let k = 0; k < 12; k++) { const a = (k / 12) * Math.PI * 2; g.beginPath(); g.arc(w / 2 + Math.cos(a) * 36, h / 2 + Math.sin(a) * 36, 5, 0, 7); g.fill(); } }),
    canvasTex(192, 128, (g, w, h) => { g.fillStyle = '#f4f4f6'; g.fillRect(0, 0, w, h); g.strokeStyle = '#0c0c10'; g.lineWidth = 5; g.beginPath(); g.arc(60, 64, 30, 0, 7); g.stroke(); g.fillStyle = '#0fa3a0'; g.beginPath(); g.arc(60, 64, 13, 0, 7); g.fill(); })
  ];
  flagTex.forEach((tx, k) => {
    const x = W / 2 - 1 + k * 1.6, z = D / 2 + 7.5;
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.05, 8, 8), M.alu); pole.position.set(x, 4.2, z); scene.add(pole);
    const geo = new THREE.PlaneGeometry(1.5, 1, 12, 6); geo.translate(0.75, 0, 0);
    const fl = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ map: tx, side: THREE.DoubleSide, roughness: 0.8 })); fl.position.set(x + 0.05, 7.4, z); fl.rotation.y = -0.4; scene.add(fl);
    flags.push({ geo, base: geo.attributes.position.array.slice(), ph: k });
  });
}
addWalkers();

/* Cubierta: sala de máquinas, climatizadores, antena */
let aviation;
{
  const roof = new THREE.Mesh(new THREE.BoxGeometry(W + 0.7, 0.5, D + 0.7), M.aluDark); roof.position.y = TOP + 0.25; bld.add(roof);
  const par = new THREE.Mesh(new THREE.BoxGeometry(W + 0.7, 1.1, 0.25), M.alu); for (const z of [D / 2 + 0.22, -D / 2 - 0.22]) { const p = par.clone(); p.position.set(0, TOP + 1.0, z); bld.add(p); }
  const pent = new THREE.Mesh(new THREE.BoxGeometry(11, 3.6, 7), M.aluDark); pent.position.set(2, TOP + 2.3, -3); pent.castShadow = true; bld.add(pent);
  const louv = new THREE.InstancedMesh(new THREE.BoxGeometry(10.6, 0.06, 0.12), M.alu, 18); const m = new THREE.Matrix4();
  for (let k = 0; k < 18; k++) louv.setMatrixAt(k, m.makeTranslation(2, TOP + 0.8 + k * 0.17, 0.56)); bld.add(louv);
  for (let k = 0; k < 3; k++) { const h = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.4, 1.8), M.alu); h.position.set(-8 + k * 2.8, TOP + 1.2, -4.5); bld.add(h); const fan = new THREE.Mesh(new THREE.CylinderGeometry(0.7, 0.7, 0.08, 20), M.aluDark); fan.position.set(-8 + k * 2.8, TOP + 1.95, -4.5); bld.add(fan); }
  const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.09, 7, 8), M.alu); mast.position.set(6, TOP + 7.6, -4); bld.add(mast);
  aviation = new THREE.Mesh(new THREE.SphereGeometry(0.16, 10, 8), new THREE.MeshBasicMaterial({ color: '#ff2a2a' })); aviation.position.set(6, TOP + 11.2, -4); bld.add(aviation);
}

/* Ascensor panorámico en la fachada lateral */
const lift3 = {};
{
  const x = W / 2 + 1.6, z = 2.5;
  const shaft = new THREE.Mesh(new THREE.BoxGeometry(2.4, TOP + 2, 2.6), new THREE.MeshPhysicalMaterial({ color: '#9fb0c8', transparent: true, opacity: 0.14, roughness: 0.05, metalness: 0.1, depthWrite: false, envMapIntensity: 1.5 }));
  shaft.position.set(x, (TOP + 2) / 2 + 0.5, z); shaft.renderOrder = 5; bld.add(shaft);
  for (const [dx, dz] of [[-1.2, -1.3], [1.2, -1.3], [-1.2, 1.3], [1.2, 1.3]]) { const r = new THREE.Mesh(new THREE.BoxGeometry(0.1, TOP + 2, 0.1), M.alu); r.position.set(x + dx, (TOP + 2) / 2 + 0.5, z + dz); bld.add(r); }
  const cab = new THREE.Group(); bld.add(cab);
  const cb = new THREE.Mesh(new THREE.BoxGeometry(2.0, 2.6, 2.2), new THREE.MeshPhysicalMaterial({ color: '#ffe8c8', transparent: true, opacity: 0.35, roughness: 0.1 })); cb.position.y = 1.3; cab.add(cb);
  const cl = new THREE.Mesh(new THREE.BoxGeometry(1.9, 0.05, 2.1), new THREE.MeshBasicMaterial({ color: new THREE.Color('#fff0d8').multiplyScalar(2) })); cl.position.y = 2.55; cab.add(cl);
  const cf = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.12, 2.2), M.aluDark); cf.position.y = 0.06; cab.add(cf);
  cab.position.set(x, LOBBY * 0.15, z);
  Object.assign(lift3, { cab, x, z, y: 0.8, target: 0.8, wait: 3 });
}

/* Letrero de la azotea: letras corpóreas de LED */
const neon = { mat: null, on: 0 };
async function makeSign() {
  try { await document.fonts.load('600 200px "Instrument Sans"'); } catch (e) { /* respaldo */ }
  const c = document.createElement('canvas'); c.width = 2048; c.height = 512; const g = c.getContext('2d');
  const draw = (blur, color, lw, alpha, fill) => {
    g.save(); g.globalAlpha = alpha; g.shadowColor = color; g.shadowBlur = blur; g.strokeStyle = color; g.fillStyle = color; g.lineWidth = lw; g.lineJoin = 'round';
    g.beginPath(); g.arc(300, 256, 150, 0, Math.PI * 2); g.stroke();
    g.beginPath(); g.arc(300, 256, 66, 0, Math.PI * 2); g.fill();
    g.font = '600 250px "Instrument Sans", -apple-system, Helvetica, Arial, sans-serif'; g.textBaseline = 'middle';
    if (fill) g.fillText('Esclusa', 520, 268); else g.strokeText('Esclusa', 520, 268); g.restore();
  };
  draw(70, '#0fa3a0', 34, 0.75, false);
  draw(26, '#8fe6dc', 10, 1, true);
  draw(0, '#f4fffd', 0, 1, true);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
  const mat = new THREE.MeshBasicMaterial({ map: t, transparent: true, depthWrite: false, toneMapped: false, color: new THREE.Color(0.06, 0.06, 0.08) });
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(16, 4), mat); sign.position.set(0, TOP + 4.0, D / 2 - 0.6); sign.renderOrder = 6; bld.add(sign);
  // Estructura de acero detrás
  const fm = new THREE.MeshStandardMaterial({ color: '#2a2c32', metalness: 0.8, roughness: 0.4 });
  for (const x of [-6.6, -2.2, 2.2, 6.6]) { const p = new THREE.Mesh(new THREE.BoxGeometry(0.12, 4.4, 0.12), fm); p.position.set(x, TOP + 2.7, D / 2 - 0.85); bld.add(p); }
  for (const yy of [1.6, 3.6]) { const b = new THREE.Mesh(new THREE.BoxGeometry(15, 0.1, 0.1), fm); b.position.set(0, TOP + yy, D / 2 - 0.85); bld.add(b); }
  const nl = new THREE.PointLight('#7fe0d6', 0, 30, 1.5); nl.position.set(0, TOP + 4, D / 2 + 3); bld.add(nl);
  neon.mat = mat; neon.light = nl;
  const logoTex = canvasTex(512, 128, (g) => { g.clearRect(0, 0, 512, 128); g.strokeStyle = '#fff'; g.lineWidth = 6; g.beginPath(); g.arc(64, 64, 44, 0, Math.PI * 2); g.stroke(); g.fillStyle = '#8fe6dc'; g.beginPath(); g.arc(64, 64, 20, 0, Math.PI * 2); g.fill(); g.fillStyle = '#fff'; g.font = '600 76px "Instrument Sans", Helvetica, Arial'; g.textBaseline = 'middle'; g.fillText('Esclusa', 130, 68); });
  const logo = new THREE.Mesh(new THREE.PlaneGeometry(4.6, 1.15), new THREE.MeshBasicMaterial({ map: logoTex, transparent: true, color: new THREE.Color(1.6, 1.6, 1.6) })); logo.position.set(0, 3.4, -4.24); bld.add(logo);
}

  /* ================= Interfaz dentro de la escena ================= */
  const ui = document.createElement('div'); ui.className = 'ed-ui'; host.appendChild(ui);
  ui.innerHTML = `<nav class="ed-lift ed-g" aria-label="Plantas"><h4>Plantas · estado real</h4></nav>
    <div class="ed-tip ed-g" aria-hidden="true"><div class="k"></div><div class="h"></div><div class="s"></div></div>
    <aside class="ed-pan ed-g" aria-live="polite"><div><div class="k"></div><h3></h3></div><p class="d"></p><div class="ed-st"></div><div class="ed-ags"></div>
      <div class="ed-act"><button class="ed-b g" data-a="down" aria-label="Planta de abajo">↓</button><button class="ed-b g" data-a="up" aria-label="Planta de arriba">↑</button><button class="ed-b p" data-a="out">Salir al edificio</button></div></aside>
    <div class="ed-sky ed-g"></div><div class="ed-load ed-g">Cargando personas y muebles…</div>`;
  const liftEl = ui.querySelector('.ed-lift'), tip = ui.querySelector('.ed-tip'), pan = ui.querySelector('.ed-pan'), skyEl = ui.querySelector('.ed-sky'), loadEl = ui.querySelector('.ed-load');
  const btns = [];
  for (let i = N - 1; i >= 0; i--) {
    const f = floors[i], b = document.createElement('button'); b.type = 'button'; b.className = 'ed-fl'; b.style.setProperty('--c', f.dep.c);
    b.innerHTML = `<span class="n">${i + 1}</span><span class="t">${esc(f.dep.n)}<small></small></span><span class="w"></span>`;
    b.addEventListener('mouseenter', () => { if (state.mode === 'out') setHover(i); });
    b.addEventListener('mouseleave', () => { if (state.mode === 'out') setHover(-1); });
    b.addEventListener('click', () => (state.mode === 'in' ? go(i) : enter(i)));
    liftEl.appendChild(b); btns[i] = b;
  }
  pan.addEventListener('click', (e) => { const b = e.target.closest('[data-a]'); if (!b) return; const a = b.dataset.a; if (a === 'out') exit(); else go(state.floor + (a === 'up' ? 1 : -1)); });

  /* ================= Estados reales ================= */
  const byId = {};
  floors.forEach((f) => f.people.forEach((p) => (byId[p.a.id] = { p, f })));
  function sync() {
    let st = {}; try { st = bridge.states() || {}; } catch (e) { st = {}; }
    floors.forEach((f) => {
      const c = { work: 0, wait: 0, free: 0 };
      f.people.forEach((p) => {
        const s = st[p.a.id] || 'free'; p.st = s;
        if (s === 'wait') c.wait++; else if (s === 'work' || s === 'talk') c.work++; else c.free++;
        setMode(p, s === 'free' ? 'walk' : 'seated');
      });
      f.counts = c;
      f.light = c.wait ? 1.15 : c.work ? 1 : 0.1; // sin trabajo: luces apagadas
      const b = btns[f.i];
      b.querySelector('small').textContent = c.work || c.wait ? `${c.work} trabajando` : 'Sin trabajo';
      b.querySelector('.w').textContent = c.wait ? c.wait : '';
      b.classList.toggle('off', !c.work && !c.wait);
      b.setAttribute('aria-label', `Planta ${f.i + 1}, ${f.dep.n}: ${c.work} trabajando, ${c.wait} esperan tu OK, ${c.free} libres`);
    });
    if (state.mode === 'in') panelFor(state.floor);
    if (state.hover >= 0) setHover(state.hover);
  }
  function setMode(p, mode) {
    if (p.mode === mode) return; p.mode = mode;
    const walk = mode === 'walk';
    p.chair.rotation.y = walk ? 0.5 : 0; p.chair.position.z = walk ? 0.85 : 0.62;
    if (p.glb) { placeGlb(p); return; }
    p.sp.g.visible = !walk; p.wp.g.visible = walk;
  }

  /* ================= Modelos CC0: personas (Quaternius) y muebles (Poly Haven) ================= */
  let lib = null;
  async function loadModels() {
    try {
      const [{ GLTFLoader }, SU] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), import('three/addons/utils/SkeletonUtils.js')]);
      const loader = new GLTFLoader();
      const get = (u) => new Promise((ok, ko) => loader.load(u, ok, undefined, ko));
      const ppl = await Promise.all(PERSONAS.map((n) => get(`assets/personas/${n}.glb`)));
      const [plant, sofa] = await Promise.all([get('assets/muebles/potted_plant_04.glb').catch(() => null), get('assets/muebles/sofa_03.glb').catch(() => null)]);
      lib = { SU, ppl: ppl.map(calibrate), plant, sofa };
      applyModels();
      loadEl.style.opacity = 0;
    } catch (e) { loadEl.textContent = 'Personas dibujadas por código (los modelos 3D están en la oficina local)'; setTimeout(() => (loadEl.style.opacity = 0), 2500); }
  }
  function calibrate(gltf) {
    // Medida de pie (Idle) para llevarla a 1,72 m, y altura de los pies sentado (final de SitDown)
    const clip = (n) => gltf.animations.find((a) => a.name === n);
    const probe = gltf.scene, mix = new THREE.AnimationMixer(probe);
    const measure = () => { probe.updateMatrixWorld(true); return new THREE.Box3().setFromObject(probe, true); };
    if (clip('Idle')) { mix.clipAction(clip('Idle')).play(); mix.update(0); }
    const b1 = measure(); const scale = 1.72 / Math.max(0.1, b1.max.y - b1.min.y);
    mix.stopAllAction();
    let seatY = 0;
    if (clip('SitDown')) { const a = mix.clipAction(clip('SitDown')); a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.play(); mix.setTime(clip('SitDown').duration); const b2 = measure(); seatY = b2.min.y; }
    mix.stopAllAction(); mix.uncacheRoot(probe);
    return { gltf, scale, seatY, clip };
  }
  function placeGlb(p) {
    const m = p.glb, walk = p.mode === 'walk';
    (walk ? p.wp.g.parent : p.desk).add(m.root);
    m.mixer.stopAllAction();
    const c = m.def.clip(walk ? 'Walk' : 'SitDown');
    if (c) { const a = m.mixer.clipAction(c); a.reset(); if (walk) { a.setLoop(THREE.LoopRepeat); a.play(); } else { a.setLoop(THREE.LoopOnce); a.clampWhenFinished = true; a.play(); m.mixer.setTime(c.duration); } }
    if (walk) m.root.position.copy(p.home); else m.root.position.set(0, -m.def.seatY * m.def.scale, 0.62);
    m.root.rotation.set(0, 0, 0);
    p.sp.g.visible = false; p.wp.g.visible = false;
  }
  function applyModels() {
    let k = 0;
    floors.forEach((f) => {
      f.people.forEach((p) => {
        const def = lib.ppl[(k++ * 5 + f.i) % lib.ppl.length];
        const root = new THREE.Group(), body = lib.SU.clone(def.gltf.scene);
        body.scale.setScalar(def.scale); body.rotation.y = Math.PI; root.add(body);
        body.traverse((o) => { if (o.isMesh) { o.castShadow = !MOBILE; o.userData.agent = p.a.id; o.frustumCulled = false; if (o.material) { const mm = o.material = o.material.clone(); mm.envMapIntensity = 0.4; mm.emissive = mm.color.clone(); mm.userData.k = 0.6; mm.roughness = 0.7; f.lit.push(mm); } } });
        const head = body.getObjectByName('Head') || null;
        p.glb = { root, body, head, def, mixer: new THREE.AnimationMixer(body) };
        placeGlb(p);
      });
      if (lib.sofa) { const s = lib.sofa.scene.clone(); f.sofaG.children.forEach((c) => (c.visible = false)); s.rotation.y = Math.PI; f.sofaG.add(s); }
      if (lib.plant) f.plantG.forEach((pg) => { pg.children.forEach((c) => (c.visible = false)); const pl = lib.plant.scene.clone(); pl.scale.setScalar(2.4); pg.add(pl); });
    });
  }

  /* ================= Cámara ================= */
  const state = { mode: 'out', floor: -1, hover: -1 };
  const orbit = { theta: 0.55, phi: 0.1, r: MOBILE ? 130 : 92, target: V3(0, TOP / 2 + 3, 0), auto: !RM };
  const cam = { pos: new THREE.Vector3(), look: new THREE.Vector3() };
  const orbitPos = (o = new THREE.Vector3()) => o.set(Math.sin(orbit.theta) * Math.cos(orbit.phi) * orbit.r, orbit.target.y + Math.sin(orbit.phi) * orbit.r, Math.cos(orbit.theta) * Math.cos(orbit.phi) * orbit.r);
  let W0 = 1, H0 = 1;
  const PORTRAIT = () => W0 / H0 < 0.8;
  function insidePose(i) {
    const y = floorY(i);
    if (PORTRAIT()) return { pos: V3(1, y + 4.5, D / 2 + 21), look: V3(1, y - 3.2, 0) };
    return { pos: V3(-8.2, y + 1.7, D / 2 - 1.1), look: V3(2.2, y + 1.0, 0.6) };
  }
  let tween = null;
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
  const flyTo = (pos, look, dur, via, done) => { tween = { t: 0, dur: RM ? 0.01 : dur, p0: cam.pos.clone(), l0: cam.look.clone(), p1: pos.clone(), l1: look.clone(), via: via ? via.clone() : null, done }; };
  cam.pos.set(Math.sin(orbit.theta) * 260, 140, Math.cos(orbit.theta) * 260); cam.look.copy(orbit.target);

  /* ================= Interacción ================= */
  const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
  let drag = null, lastMove = 0;
  const look = { yaw: 0, pitch: 0, cy: 0, cp: 0 };
  function setNdc(e) { const r = canvas.getBoundingClientRect(); ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(ndc, camera); return r; }
  function pickFloor(e) { setNdc(e); const h = ray.intersectObjects(hitboxes, false)[0]; return h ? h.object.userData.floor : -1; }
  function pickAgent(e) {
    setNdc(e); const f = floors[state.floor]; if (!f) return null;
    const hits = ray.intersectObject(f.g, true);
    for (const h of hits) { let o = h.object; while (o && !o.userData.agent) o = o.parent; if (o && o.userData.agent) { let vis = true; for (let q = h.object; q; q = q.parent) if (q.visible === false) vis = false; if (vis) return o.userData.agent; } }
    return null;
  }
  function setHover(i, e) {
    state.hover = i; btns.forEach((b, k) => b.classList.toggle('hov', k === i));
    canvas.style.cursor = i >= 0 ? 'pointer' : drag ? 'grabbing' : 'grab';
    if (i < 0 || MOBILE) { tip.classList.remove('on'); return; }
    const f = floors[i], hr = host.getBoundingClientRect();
    tip.querySelector('.k').textContent = `Planta ${i + 1}`; tip.querySelector('.h').textContent = f.dep.n;
    tip.querySelector('.s').innerHTML = `<span><b>${f.counts.work}</b> trabajando</span><span><b>${f.counts.wait}</b> esperan tu OK</span><span><b>${f.counts.free}</b> libres</span>`;
    let x, y; if (e) { x = e.clientX - hr.left; y = e.clientY - hr.top; } else { const r = btns[i].getBoundingClientRect(); x = r.left - hr.left - 250; y = r.top - hr.top + r.height / 2; }
    tip.style.left = Math.max(8, Math.min(x, hr.width - 470)) + 'px'; tip.style.top = y + 'px'; tip.classList.add('on');
  }
  const onDown = (e) => { drag = { x: e.clientX, y: e.clientY, t0: orbit.theta, p0: orbit.phi, moved: false }; canvas.setPointerCapture(e.pointerId); orbit.auto = false; lastMove = performance.now(); };
  const onMove = (e) => {
    lastMove = performance.now();
    if (drag) {
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 4) drag.moved = true;
      if (state.mode === 'out' && drag.moved && !tween) { orbit.theta = drag.t0 - dx * 0.005; orbit.phi = THREE.MathUtils.clamp(drag.p0 + dy * 0.003, 0.03, 0.55); tip.classList.remove('on'); }
      if (state.mode === 'in' && drag.moved) { look.yaw = THREE.MathUtils.clamp(-dx * 0.003, -0.9, 0.9); look.pitch = THREE.MathUtils.clamp(dy * 0.002, -0.3, 0.3); }
      return;
    }
    if (tween) return;
    if (state.mode === 'out' && e.pointerType === 'mouse') setHover(pickFloor(e), e);
    if (state.mode === 'in' && e.pointerType === 'mouse') { const id = pickAgent(e); canvas.style.cursor = id ? 'pointer' : 'grab'; floors[state.floor].people.forEach((p) => (p.hl = p.a.id === id)); }
  };
  const onUp = (e) => {
    const d = drag; drag = null;
    if (d && !d.moved && !tween) {
      if (state.mode === 'out') { const i = pickFloor(e); if (i >= 0) enter(i); }
      else { const id = pickAgent(e); if (id) bridge.openAgent(id); }
    }
    if (state.mode === 'in') { look.yaw = 0; look.pitch = 0; }
  };
  const onWheel = (e) => { if (state.mode !== 'out') return; e.preventDefault(); orbit.r = THREE.MathUtils.clamp(orbit.r * Math.exp(e.deltaY * 0.001), 60, 190); orbit.auto = false; lastMove = performance.now(); };
  const onKey = (e) => {
    if (!host.isConnected || host.offsetParent === null) return;
    const tag = (document.activeElement && document.activeElement.tagName) || '';
    if (/INPUT|TEXTAREA|SELECT/.test(tag)) return;
    if (e.key === 'Escape' && state.mode === 'in' && !document.querySelector('.drawer.on,.full.on')) { exit(); e.stopPropagation(); }
    else if ((e.key === 'ArrowUp' || e.key === 'ArrowDown') && document.activeElement === canvas) {
      const d = e.key === 'ArrowUp' ? 1 : -1;
      if (state.mode === 'in') go(state.floor + d); else setHover(THREE.MathUtils.clamp((state.hover < 0 ? (d > 0 ? -1 : N) : state.hover) + d, 0, N - 1));
      e.preventDefault();
    } else if (e.key === 'Enter' && state.mode === 'out' && state.hover >= 0 && document.activeElement === canvas) enter(state.hover);
  };
  canvas.addEventListener('pointerdown', onDown); canvas.addEventListener('pointermove', onMove); canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', () => (drag = null)); canvas.addEventListener('pointerleave', () => { if (state.mode === 'out') setHover(-1); });
  canvas.addEventListener('wheel', onWheel, { passive: false }); window.addEventListener('keydown', onKey, true);

  function panelFor(i) {
    const f = floors[i]; if (!f) return;
    pan.querySelector('.k').textContent = `Planta ${i + 1} de ${N}`; pan.querySelector('h3').textContent = f.dep.n; pan.querySelector('.d').textContent = f.dep.d || '';
    pan.querySelector('.ed-st').innerHTML = `<div><b>${f.counts.work}</b><span>trabajando</span></div><div><b>${f.counts.wait}</b><span>esperan tu OK</span></div><div><b>${f.counts.free}</b><span>libres</span></div>`;
    const box = pan.querySelector('.ed-ags'); box.innerHTML = '';
    f.people.forEach((p) => {
      const b = document.createElement('button'); b.type = 'button'; b.className = 'ed-ag'; b.style.setProperty('--c', f.dep.c);
      const s = p.st || 'free';
      b.innerHTML = `<span class="av">${esc(ini(p.a.n))}</span><span class="nm">${esc(p.a.n)}<small>${esc(curTaskTitle(p.a.id))}</small></span><span class="b ${s}">${LABEL[s] || 'Libre'}</span>`;
      b.onmouseenter = () => (p.hl = 1); b.onmouseleave = () => (p.hl = 0);
      b.onclick = () => { focusPerson(p); bridge.openAgent(p.a.id); };
      box.appendChild(b);
    });
    pan.querySelector('[data-a=up]').disabled = i >= N - 1; pan.querySelector('[data-a=down]').disabled = i <= 0;
  }
  function curTaskTitle(id) { try { const t = bridge.currentTask && bridge.currentTask(id); return t ? (t.title || 'Encargo en curso') : 'Sin encargo ahora'; } catch (e) { return ''; } }
  function focusPerson(p) {
    const w = new THREE.Vector3(); (p.glb ? p.glb.root : p.mode === 'walk' ? p.wp.g : p.sp.g).getWorldPosition(w); w.y += 1.1;
    const pos = w.clone().add(V3(-1.6, 0.6, 2.4)); pos.z = Math.min(pos.z, D / 2 - 0.5);
    flyTo(pos, w, 1.2);
  }
  function enter(i) {
    if (i < 0 || i >= N) return;
    setHover(-1); state.mode = 'in'; state.floor = i; host.classList.add('ed-in'); ui.classList.add('ed-in');
    btns.forEach((b, k) => b.classList.toggle('on', k === i)); panelFor(i); pan.classList.add('on');
    lift3.target = floorY(i) + SLAB; lift3.wait = 999;
    const pose = insidePose(i); flyTo(pose.pos, pose.look, 2.4, V3(pose.pos.x - 2, floorY(i) + 2.4, D / 2 + 16));
  }
  function go(i) {
    if (state.mode !== 'in' || i < 0 || i >= N || i === state.floor) return;
    const from = state.floor; state.floor = i; btns.forEach((b, k) => b.classList.toggle('on', k === i)); panelFor(i); lift3.target = floorY(i) + SLAB;
    const pose = insidePose(i); flyTo(pose.pos, pose.look, 1.6, V3(pose.pos.x, (floorY(from) + floorY(i)) / 2 + 1.6, D / 2 + 5));
  }
  function exit() {
    if (state.mode !== 'in') return;
    const from = state.floor; state.mode = 'out'; state.floor = -1; ui.classList.remove('ed-in');
    btns.forEach((b) => b.classList.remove('on')); pan.classList.remove('on'); lift3.wait = 2;
    flyTo(orbitPos(), orbit.target, 2.0, V3(Math.sin(orbit.theta) * 20, floorY(from) + 6, D / 2 + 30), () => (lastMove = performance.now()));
  }

  /* ================= Día y noche según la hora real ================= */
  const C = (h) => new THREE.Color(h);
  const PAL = [ // elevación del sol → cielo, luz y cuánto se ven las plantas encendidas
    { el: -14, top: C('#03050c'), mid: C('#080d1f'), hor: C('#11172e'), stars: 1, key: 0.18, keyC: C('#8ea2ff'), hemi: 0.3, night: 1 },
    { el: -4, top: C('#0a1230'), mid: C('#233063'), hor: C('#d98a6a'), stars: 0.45, key: 0.7, keyC: C('#ffb98a'), hemi: 0.55, night: 0.85 },
    { el: 6, top: C('#2a4f9a'), mid: C('#6a8fc8'), hor: C('#f2b27a'), stars: 0, key: 1.6, keyC: C('#ffc58f'), hemi: 0.85, night: 0.35 },
    { el: 22, top: C('#2f6fd1'), mid: C('#8cb9ea'), hor: C('#dce8f3'), stars: 0, key: 2.4, keyC: C('#fff4e2'), hemi: 1.1, night: 0.12 }
  ];
  const sky = { night: 1, phase: '' };
  let fakeNow = null; // solo para pruebas (api.setTime)
  function updateSky(force) {
    const now = fakeNow || new Date(), s = sunAt(now);
    let a = PAL[0], b = PAL[0], k = 0;
    if (s.el >= PAL[PAL.length - 1].el) a = b = PAL[PAL.length - 1];
    else for (let j = 0; j < PAL.length - 1; j++) if (s.el >= PAL[j].el && s.el < PAL[j + 1].el) { a = PAL[j]; b = PAL[j + 1]; k = (s.el - a.el) / (b.el - a.el); }
    const L = (x, y) => x + (y - x) * k;
    skyMat.uniforms.top.value.copy(a.top).lerp(b.top, k); skyMat.uniforms.mid.value.copy(a.mid).lerp(b.mid, k); skyMat.uniforms.hor.value.copy(a.hor).lerp(b.hor, k);
    skyMat.uniforms.stars.value = L(a.stars, b.stars); skyMat.uniforms.disc.value = s.el > -1 ? 1 : 0;
    const R = Math.PI / 180, dir = V3(Math.sin(s.az) * Math.cos(Math.max(s.el, 4) * R), Math.sin(Math.max(s.el, 4) * R), -Math.cos(s.az) * Math.cos(Math.max(s.el, 4) * R));
    if (s.el < -4) dir.set(0.55, 0.75, 0.35).normalize(); // de noche, la luz de la luna desde lo alto
    skyMat.uniforms.sun.value.copy(dir);
    key.position.copy(dir).multiplyScalar(180); key.target.position.set(0, 0, 0);
    key.intensity = L(a.key, b.key); key.color.copy(a.keyC).lerp(b.keyC, k);
    hemi.intensity = L(a.hemi, b.hemi); hemi.color.set(s.el > 6 ? '#bcd4ff' : '#7f8fd0');
    scene.fog.color.copy(skyMat.uniforms.mid.value).lerp(skyMat.uniforms.hor.value, 0.4);
    sky.night = L(a.night, b.night);
    const phase = s.el < -6 ? 'noche' : s.el < 6 ? 'atardecer' : 'día';
    if (force || phase !== sky.phase) { sky.phase = phase; buildEnv(phase !== 'día'); }
    const hh = now.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Madrid' });
    skyEl.textContent = `Madrid, ${hh} · ${phase === 'día' ? 'de día' : phase === 'noche' ? 'de noche' : 'hora azul'}`;
    // Ciudad, farolas y vidrio
    if (cityMat) cityMat.emissiveIntensity = 0.12 + sky.night * 0.8;
    pools.forEach((p) => (p.material.opacity = 0.55 * sky.night));
    M.lampHead.color.set('#ffd6a0').multiplyScalar(0.4 + 1.8 * sky.night);
    renderer.toneMappingExposure = 1.0 - (1 - sky.night) * 0.08;
  }
  updateSky(true);
  const skyTimer = setInterval(() => updateSky(false), 60000);

  /* ================= Bucle ================= */
  const clock = new THREE.Clock();
  let raf = 0, alive = true, t0 = -1, viewOff = 0, aoOff = false, fpsAcc = 0, fpsN = 0, quality = 0, syncT = 0;
  const up = V3(0, 1, 0), amber = new THREE.Color('#ffb020');
  function resize() {
    const w = Math.max(320, host.clientWidth), h = Math.max(240, host.clientHeight); if (w === W0 && h === H0) return; W0 = w; H0 = h;
    renderer.setSize(w, h, false); composer.setSize(w, h); bloom.setSize(w * 0.5, h * 0.5); if (gtao) gtao.setSize(w, h);
    camera.aspect = w / h; camera.fov = w / h < 0.8 ? 44 : 30; camera.updateProjectionMatrix();
    ui.classList.toggle('ed-narrow', w < 1300);
  }
  const ro = new ResizeObserver(resize); ro.observe(host); resize();
  function loop() {
    if (!alive) return; raf = requestAnimationFrame(loop);
    const dt = Math.min(clock.getDelta(), 0.05), t = clock.elapsedTime, inside = state.mode === 'in';
    syncT += dt; if (syncT > 1.5) { syncT = 0; sync(); }
    if (!inside && !tween) {
      if (!orbit.auto && !RM && performance.now() - lastMove > 7000) orbit.auto = true;
      if (orbit.auto && !drag && state.hover < 0) orbit.theta += dt * 0.035;
      cam.pos.lerp(orbitPos(), 1 - Math.pow(0.002, dt)); cam.look.lerp(orbit.target, 1 - Math.pow(0.002, dt));
    }
    if (tween) {
      tween.t += dt / tween.dur; const k = ease(Math.min(tween.t, 1));
      if (tween.via) { const a = tween.p0.clone().lerp(tween.via, k), b = tween.via.clone().lerp(tween.p1, k); cam.pos.copy(a.lerp(b, k)); } else cam.pos.lerpVectors(tween.p0, tween.p1, k);
      cam.look.lerpVectors(tween.l0, tween.l1, k);
      if (tween.t >= 1) { const d = tween.done; tween = null; d && d(); }
    }
    look.cy += (look.yaw - look.cy) * (1 - Math.pow(0.002, dt)); look.cp += (look.pitch - look.cp) * (1 - Math.pow(0.002, dt));
    camera.position.copy(cam.pos);
    const lk = cam.look.clone();
    if (inside) { const dir = lk.clone().sub(cam.pos); dir.applyAxisAngle(up, look.cy); dir.y += look.cp * dir.length(); lk.copy(cam.pos).add(dir); }
    camera.lookAt(lk);
    const narrow = W0 < 760, wantOff = narrow ? 0 : inside ? (W0 < 1000 ? -120 : -150) : (W0 < 1000 ? 70 : 110); viewOff += (wantOff - viewOff) * (1 - Math.pow(0.004, dt));
    camera.setViewOffset(W0, H0, viewOff, 0, W0, H0);

    // Plantas: encendidas si hay trabajo, apagadas si no; ámbar si algo espera tu OK
    floors.forEach((f) => {
      const wantHov = !inside && state.hover === f.i ? 1 : 0;
      f.hov += (wantHov - f.hov) * (1 - Math.pow(0.0008, dt));
      const dim = !inside && state.hover >= 0 && !wantHov ? 0.6 : 1;
      const here = inside && f.i === state.floor;
      const want = (here ? Math.max(f.light, 0.9) : f.light) * dim * (1 + f.hov * 0.5) * (here ? 1 : 0.45 + 0.55 * sky.night);
      f.cur += (want - f.cur) * (1 - Math.pow(0.003, dt));
      f.lit.forEach((m) => (m.emissiveIntensity = f.cur * m.userData.k));
      f.ceilMat.color.copy(f.ceilMat.userData.base).multiplyScalar(0.12 + f.cur * 0.6);
      f.panelMat.color.setScalar(0.15 + f.cur * 1.55 + f.hov * 0.5);
      const waitPulse = f.counts.wait ? 0.55 + Math.sin(t * 3) * 0.35 : 0;
      f.ledMat.color.copy(f.counts.wait ? amber : f.col); f.ledMat.opacity = Math.max(f.hov * 0.95, waitPulse);
      const near = here ? Math.max(0, 1 - Math.max(0, cam.pos.z - D / 2) / 6) : 0;
      const dayRefl = 1 + (1 - sky.night) * 0.9;
      f.gm.opacity = Math.min(0.75, f.gm.userData.base * dayRefl) * (1 - near * 0.92) * (1 - f.hov * 0.35);
      f.people.forEach((p) => {
        const s = p.st || 'free', work = s === 'work';
        if (p.glb) {
          const m = p.glb; m.mixer.update(p.mode === 'walk' ? dt : 0);
          if (p.mode === 'walk') { const q = t * 0.22 + p.phase, vx = Math.cos(q) * 0.7, vz = Math.cos(q * 2) * 0.53; m.root.position.set(p.home.x + Math.sin(q) * 3.2, SLAB, p.home.z + Math.sin(q * 2) * 1.2); m.root.rotation.y = Math.atan2(vx, vz) + Math.PI; }
          else if (m.head) { m.head.rotation.y = work ? Math.sin(t * 0.6 + p.phase) * 0.15 : Math.sin(t * 0.35 + p.phase) * 0.5; }
          m.root.scale.setScalar(p.hl ? 1.05 : 1);
        } else if (p.mode === 'seated') {
          const pp = p.sp; pp.head.rotation.y = work ? Math.sin(t * 0.6 + p.phase) * 0.15 : Math.sin(t * 0.35 + p.phase) * 0.55;
          pp.arms.forEach((a, k) => (a.rotation.x = 1.1 + (work ? Math.sin(t * 13 + p.phase + k * 1.9) * 0.035 : -0.25)));
          pp.g.scale.setScalar(p.hl ? 1.05 : 1);
        } else {
          const q = t * 0.22 + p.phase, vx = Math.cos(q) * 0.7, vz = Math.cos(q * 2) * 0.53;
          p.wp.g.position.set(p.home.x + Math.sin(q) * 3.2, p.home.y, p.home.z + Math.sin(q * 2) * 1.2); p.wp.g.rotation.y = Math.atan2(vx, vz) + Math.PI;
          walkPose(p.wp, t + p.phase); p.wp.g.scale.setScalar(p.hl ? 1.05 : 1);
        }
        p.scr.color.setScalar((work || s === 'talk' ? 0.95 + Math.sin(t * 2 + p.phase) * 0.05 : s === 'wait' ? 0.8 : 0.22) * (p.hl ? 1.5 : 1));
        // Baliza ámbar sobre quien espera tu OK
        p.beacon.visible = s === 'wait';
        if (p.beacon.visible) {
          const src = p.glb ? p.glb.root : p.mode === 'walk' ? p.wp.g : p.sp.g; const w = new THREE.Vector3(); src.getWorldPosition(w); f.g.worldToLocal(w);
          p.beacon.position.set(w.x, w.y + (p.mode === 'walk' ? 2.0 : 1.62), w.z); p.beacon.scale.setScalar(0.7 + Math.sin(t * 4 + p.phase) * 0.12);
        }
      });
    });
    // Luz de trabajo y oclusión dentro
    const fy = state.floor >= 0 ? floorY(state.floor) : -50;
    work.position.set(0, fy + FH - 0.4, 2.4); work.target.position.set(0, fy, 1.6);
    work.intensity += ((inside ? 6 : 0) - work.intensity) * (1 - Math.pow(0.01, dt));
    if (gtao) gtao.enabled = inside && !aoOff && !tween;
    fpsAcc += dt; fpsN++;
    if (fpsAcc > 2.5) { const fps = fpsN / fpsAcc; fpsAcc = 0; fpsN = 0; if (fps < 32 && inside && gtao && !aoOff) { aoOff = true; bridge.onQuality && bridge.onQuality(1); } else if (fps < 24 && quality < 2) { quality++; DPR = Math.max(1, DPR - 0.35); renderer.setPixelRatio(DPR); W0 = 0; resize(); if (quality === 2) renderer.shadowMap.enabled = false; } }
    walkers.forEach((w) => { w.x += w.dir * w.v * dt; if (w.x > 90) w.x = -90; if (w.x < -90) w.x = 90; w.p.g.position.set(w.x, 0.2, w.z); w.p.g.rotation.y = w.dir > 0 ? -Math.PI / 2 : Math.PI / 2; walkPose(w.p, t * (w.v / 1.3) + w.ph, 5.6); });
    flags.forEach((fl) => { const a = fl.geo.attributes.position; for (let v = 0; v < a.count; v++) { const x = fl.base[v * 3], y = fl.base[v * 3 + 1]; a.array[v * 3 + 2] = Math.sin(x * 3.2 - t * 4 + fl.ph) * 0.12 * x + Math.sin(y * 2 + t * 2) * 0.02 * x; } a.needsUpdate = true; fl.geo.computeVertexNormals(); });
    if (tlight) { const c = t % 14, ph = c < 8 ? 2 : c < 10 ? 1 : 0; tlight.forEach((lamps) => lamps.forEach((l, k) => l.m.color.copy(l.c).multiplyScalar(k === ph ? 2.2 : 0.12))); }
    if (!inside) { lift3.wait -= dt; if (lift3.wait < 0) { lift3.target = rnd() < 0.3 ? 0.8 : floorY(Math.floor(rnd() * N)) + SLAB; lift3.wait = 5 + rnd() * 6; } }
    lift3.y += (lift3.target - lift3.y) * (1 - Math.pow(0.25, dt)); lift3.cab.position.y = lift3.y;
    cars.forEach((c) => { c.c.position.x += c.dir * c.v * dt; if (c.c.position.x > 200) c.c.position.x = -200; if (c.c.position.x < -200) c.c.position.x = 200; });
    aviation.material.color.setRGB(Math.sin(t * 2.2) > 0.6 ? 4 : 0.25, 0.05, 0.05);
    if (neon.mat) {
      if (t0 < 0) t0 = t; const e = t - t0; let v;
      if (RM) v = 1; else if (e < 0.8) v = 0; else if (e < 1.8) v = [0, 1, 0.15, 1, 0, 0.85, 1][Math.floor((e - 0.8) * 7)] ?? 1; else v = 1;
      neon.on += (v - neon.on) * 0.5; const s = 0.06 + neon.on * (0.5 + 0.95 * sky.night); neon.mat.color.setRGB(s, s, s * 1.05); neon.light.intensity = neon.on * 90 * sky.night;
    }
    grade.uniforms.t.value = t % 10;
    composer.render();
  }

  sync();
  makeSign().finally(() => { flyTo(orbitPos(), orbit.target, RM ? 0.01 : 3.6, V3(150, 70, 140), () => (lastMove = performance.now() - 7000)); raf = requestAnimationFrame(loop); });
  loadModels();

  const api = {
    sync, message() {}, end() {}, refreshConversation() {}, openConversation() {},
    zoomIn: () => { orbit.r = Math.max(60, orbit.r / 1.2); orbit.auto = false; lastMove = performance.now(); },
    zoomOut: () => { orbit.r = Math.min(190, orbit.r * 1.2); orbit.auto = false; lastMove = performance.now(); },
    home: () => { if (state.mode === 'in') exit(); else { orbit.r = MOBILE ? 130 : 92; orbit.phi = 0.1; } },
    focus: (dep) => { const i = DEP.findIndex((d) => d.id === dep); if (i >= 0) enter(i); }, unfocus: exit, focused: () => (state.floor >= 0 ? DEP[state.floor].id : null),
    setNight() { /* la escena sigue la hora real de Madrid */ },
    quality: () => quality,
    project: () => null,
    enter, exit, go, state, busy: () => !!tween, setTime: (d) => { fakeNow = d ? new Date(d) : null; updateSky(true); },
    debug: () => ({ quality, mode: state.mode, floor: state.floor, modelos: !!lib, fase: sky.phase, plantas: floors.map((f) => ({ dep: f.dep.id, ...f.counts, luz: Math.round(f.light * 100) / 100 })), calls: renderer.info.render.calls }),
    destroy() { alive = false; cancelAnimationFrame(raf); clearInterval(skyTimer); ro.disconnect(); window.removeEventListener('keydown', onKey, true); renderer.dispose(); host.innerHTML = ''; if (window.__edificio === api) delete window.__edificio; }
  };
  window.__edificio = api; // para pruebas de humo
  return api;
}
