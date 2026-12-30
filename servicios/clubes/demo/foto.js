// La vista de foto: una imagen aérea del club hace de fondo y encima se dibuja lo que se mueve.
// La cámara del 3D es la misma con la que se hizo la foto, así que cada jugador cae en su sitio.
import { THREE } from './escena.js';
export const FW = 2752, FH = 1536;
// Con qué cámara está hecha cada foto. Para la foto de un club de verdad se calcula una vez, marcando las esquinas de las pistas.
export const FOTOS = {
  padel: { x: 2.400894523021332, z: 7.555584615541833, d: 164.673084530667, az: -.24, po: .74 },
  tenis: { x: 2.494716849360757, z: 8.16850117756231, d: 207.94233046940457, az: -.24, po: .74 },
  mixto: { x: 2.2021316074586115, z: 7.589119380795342, d: 187.4537486569962, az: -.24, po: .74 },
  golf: { x: 0, z: 40.17595636051985, d: 1546.4697056741225, az: 0, po: .62 }
};
export const baja = id => new Promise((ok, mal) => new THREE.TextureLoader().load('./fotos/' + id + '.webp', t => { t.colorSpace = THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.MirroredRepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4; ok(t) }, undefined, mal));
const MAX = 12;
export function fondo() {
  const vec = (n, C) => Array.from({ length: n }, () => new C()), u = { f: { value: null }, rec: { value: new THREE.Vector4() }, inv: { value: new THREE.Matrix4() }, ojo: { value: new THREE.Vector3() }, n: { value: 0 }, dor: { value: 0 }, ts: { value: 0 }, esc: { value: 1 }, nub: { value: 60 }, luz: { value: vec(MAX, THREE.Vector4) }, col: { value: vec(MAX, THREE.Vector4) }, nl: { value: 0 } };
  const m = new THREE.ShaderMaterial({
    uniforms: u, depthTest: false, depthWrite: false, toneMapped: false,
    vertexShader: 'varying vec2 q;void main(){q=position.xy*.5+.5;gl_Position=vec4(position.xy,1.,1.);}',
    fragmentShader: `varying vec2 q;uniform sampler2D f;uniform vec4 rec;uniform mat4 inv;uniform vec3 ojo;uniform float n,dor,ts,esc,nub;uniform vec4 luz[${MAX}],col[${MAX}];uniform int nl;
    float az(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
    float ru(vec2 p){vec2 i=floor(p),g=fract(p);g=g*g*(3.-2.*g);return mix(mix(az(i),az(i+vec2(1,0)),g.x),mix(az(i+vec2(0,1)),az(i+vec2(1,1)),g.x),g.y);}
    void main(){
      vec2 px=rec.xy+vec2(q.x,1.-q.y)*rec.zw,uv=vec2(px.x/${FW}.,1.-px.y/${FH}.),e=vec2(1./${FW}.,1./${FH}.)*max(1.,.6*rec.z/${FW}.);
      vec3 c=texture2D(f,uv).rgb;vec3 b=(texture2D(f,uv+vec2(e.x,0.)).rgb+texture2D(f,uv-vec2(e.x,0.)).rgb+texture2D(f,uv+vec2(0.,e.y)).rgb+texture2D(f,uv-vec2(0.,e.y)).rgb)*.25;c=clamp(c+(c-b)*.45,0.,1.);
      c=pow(c,vec3(2.2));
      vec4 w=inv*vec4(uv*2.-1.,.5,1.);vec3 r=normalize(w.xyz/w.w-ojo);vec2 s=(ojo+r*(-ojo.y/min(r.y,-.02))).xz;
      float dia=1.-n,cl=smoothstep(.5,.78,ru(s/nub+vec2(ts*.012,ts*.005))*.65+ru(s/nub*2.3+vec2(ts*.02,0.))*.35);
      vec3 l=vec3(1.)*(1.-.24*cl*dia);l*=mix(vec3(1.),vec3(1.12,.76,.5),dor*.85);l=mix(l,vec3(.03,.045,.088),n);
      float g=dot(c,vec3(.3,.59,.11));c=mix(c,vec3(g),n*.3);
      vec3 foc=vec3(0.);for(int i=0;i<${MAX};i++){if(i>=nl)break;vec2 d=abs(s-luz[i].xy),h=luz[i].zw;float o=length(max(d-h,0.)),k=exp(-o*o/(col[i].a*col[i].a));vec2 z=d-h*vec2(1.,.5);k*=.82+.3*exp(-dot(z,z)/40.);k*=mix(.62,1.,step(o,.01));foc=max(foc,col[i].rgb*k)+min(foc,col[i].rgb*k)*.18;}l+=foc*n;
      c*=l;c=c*(1.+c*.05);c=pow(clamp(c,0.,1.),vec3(1./2.2));
      vec2 v=q-.5;c*=1.-dot(v,v)*.28;c+=(az(gl_FragCoord.xy+fract(ts))-.5)*.016*esc;
      gl_FragColor=vec4(c,1.);}`
  });
  const o = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3)), m); o.frustumCulled = false; o.renderOrder = -1000; o.visible = false; return { o, u };
}
// Deja en la foto solo lo vivo. Lo demás no se pinta, pero sigue tapando: un jugador pasa por detrás de un poste.
const hueco = new THREE.MeshBasicMaterial({ colorWrite: false });
export function vacia(g) {
  const L = []; (function mira(o) {
    const k = o.userData.foto; if (k === 'si') return; if (k === 'no') { L.push([o, 'visible', o.visible]); o.visible = false; return }
    if (o.isMesh) { L.push([o, 'material', o.material], [o, 'castShadow', o.castShadow]); o.castShadow = false; if (o.material.transparent || o.material.visible === false) { if (o.material.visible !== false) { L.push([o, 'visible', o.visible]); o.visible = false } } else { o.material = hueco; L.push([o, 'renderOrder', o.renderOrder]); o.renderOrder = -500 } }
    o.children.forEach(mira);
  })(g); return () => L.reverse().forEach(([o, k, v]) => o[k] = v);
}
