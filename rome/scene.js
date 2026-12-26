// Cassius in a Roman street. Made to be reused: load assets/cassius.js, then play "idle", "talk", "talk2" or "listen".
import * as THREE from 'three';
import { GLTFLoader } from './lib/loaders/GLTFLoader.js';
import { mergeGeometries } from './lib/utils/BufferGeometryUtils.js';
const { sin, cos, PI, min, max, random, exp } = Math, $ = id => document.getElementById(id), V = (x, y, z) => new THREE.Vector3(x, y, z);
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;
self.createImageBitmap = undefined; // plain <img> loading works in every browser frame

const renderer = new THREE.WebGLRenderer({ canvas: $('c'), antialias: true, powerPreference: 'high-performance' });
let quality = min(devicePixelRatio || 1, 2);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(50, 1, 0.05, 400);
scene.fog = new THREE.FogExp2(0xe0a878, 0.0062);
function resize() { const w = innerWidth, h = innerHeight; renderer.setPixelRatio(quality); renderer.setSize(w, h, false); camera.aspect = w / h; camera.fov = w < h ? 54 : 40; camera.updateProjectionMatrix(); }
addEventListener('resize', resize); resize();

// ---------- loading ----------
let done = 0; const TOTAL = 16, tick = v => { done++; $('bar').style.width = min(100, done / TOTAL * 100) + '%'; return v; };
const bytes = async n => { const t = atob((await import(`./assets/${n}.js`)).default), b = new Uint8Array(t.length); for (let i = 0; i < t.length; i++) b[i] = t.charCodeAt(i); return b.buffer; };
const gltf = new GLTFLoader(), model = async n => tick(await gltf.parseAsync(await bytes(n), ''));
const texl = new THREE.TextureLoader(), aniso = min(8, renderer.capabilities.getMaxAnisotropy());
const tex = async (n, srgb) => { const t = await texl.loadAsync(`tex/${n}.jpg`); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return tick(t); };
function readHDR(buf) { // small Radiance .hdr reader
  const b = new Uint8Array(buf); let p = 0; const line = () => { let s = ''; while (b[p] !== 10) s += String.fromCharCode(b[p++]); p++; return s; }; let l; do l = line(); while (!/^-Y/.test(l));
  const [, h, , w] = l.split(' ').map((v, i) => i % 2 ? +v : v), out = new Float32Array(w * h * 4), row = new Uint8Array(w * 4);
  for (let y = 0; y < h; y++) { p += 4; for (let c = 0; c < 4; c++) for (let x = 0; x < w;) { let n = b[p++]; if (n > 128) { n -= 128; const v = b[p++]; while (n--) row[x++ * 4 + c] = v; } else while (n--) row[x++ * 4 + c] = b[p++]; }
    for (let x = 0; x < w; x++) { const f = 2 ** (row[x * 4 + 3] - 136), o = ((h - 1 - y) * w + x) * 4; for (let c = 0; c < 3; c++) out[o + c] = min(60, row[x * 4 + c] * f); out[o + 3] = 1; } }
  const t = new THREE.DataTexture(out, w, h, THREE.RGBAFormat, THREE.FloatType); t.mapping = THREE.EquirectangularReflectionMapping; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

// ---------- light: low sun down the street behind him, soft warm bounce on his face ----------
const SUN = V(0.15, 0.37, -1).normalize(), sun = new THREE.DirectionalLight(0xffb468, 7);
sun.position.copy(SUN).multiplyScalar(40); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -11, right: 11, top: 13, bottom: -9, near: 1, far: 90 }); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.025; sun.shadow.radius = 3;
const key = new THREE.DirectionalLight(0xffd9b0, 1.75); key.position.set(-2.2, 2.6, 3.4);
const cool = new THREE.DirectionalLight(0x9db4e6, 0.55); cool.position.set(3, 2, 2); scene.add(sun, sun.target, key, cool);

// ---------- street ----------
const M = {};
function weather(m, o = {}) { // paints the red base band, grime and stains onto plain plaster
  m.onBeforeCompile = s => {
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 wp;').replace('#include <project_vertex>', '#include <project_vertex>\nwp=(modelMatrix*vec4(transformed,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
varying vec3 wp;float h2(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}
float ns(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h2(i),h2(i+vec2(1,0)),f.x),mix(h2(i+vec2(0,1)),h2(i+1.),f.x),f.y);}
float fb(vec2 p){return ns(p)*.5+ns(p*2.1)*.25+ns(p*4.3)*.15+ns(p*9.)*.1;}`).replace('#include <map_fragment>', `#include <map_fragment>
vec2 q=vec2(wp.x+wp.z,wp.y);float a=fb(q*1.3),b=fb(q*vec2(5.,.7)+9.);
${o.dado ? `float e=1.32+(a-.5)*.05;float w=smoothstep(.62,.46,fb(q*3.1+4.)+ .10*wp.y);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.36,.075,.045)*(.75+.5*a),smoothstep(e,e-.02,wp.y)*(.35+.65*w));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.16,.08,.05),smoothstep(.022,.012,abs(wp.y-e-.05))*w);` : ''}
diffuseColor.rgb*=mix(.62,1.12,smoothstep(.25,.7,a));diffuseColor.rgb*=mix(1.,.7,smoothstep(.52,.75,b));diffuseColor.rgb*=mix(.5,1.,smoothstep(-.05,.65+a*.4,wp.y));`);
  }; return m;
}
const place = (g, m, x = 0, y = 0, z = 0, ry = 0, p = scene) => { const o = new THREE.Mesh(g, m); o.position.set(x, y, z); o.rotation.y = ry; o.castShadow = o.receiveShadow = true; p.add(o); return o; };
const uvbox = (w, h, d, s = 0.5) => { const g = new THREE.BoxGeometry(w, h, d), u = g.attributes.uv, n = g.attributes.normal; for (let i = 0; i < u.count; i++) { const nx = Math.abs(n.getX(i)) > .5, ny = Math.abs(n.getY(i)) > .5; u.setXY(i, u.getX(i) * (nx ? d : w) * s, u.getY(i) * (ny ? d : h) * s); } return g; };
function arch(shape, x, w, h, y0 = 0) { const r = w / 2, p = new THREE.Path(); p.moveTo(x - r, y0); p.lineTo(x + r, y0); p.lineTo(x + r, y0 + h - r); p.absarc(x, y0 + h - r, r, 0, PI); p.lineTo(x - r, y0); shape.holes.push(p); }
const rect = (s, x, y, w, h) => { const p = new THREE.Path(); p.moveTo(x - w / 2, y); p.lineTo(x + w / 2, y); p.lineTo(x + w / 2, y + h); p.lineTo(x - w / 2, y + h); s.holes.push(p); };
function house(side, z, len, h, tint, plan) { // side -1 left, 1 right; z = near end, running away from us
  const g = new THREE.Group(); g.position.set(side * 3.9, 0, side < 0 ? z : z - len); g.rotation.y = side < 0 ? PI / 2 : -PI / 2; scene.add(g); // local +z faces the street
  const s = new THREE.Shape([[0, 0], [len, 0], [len, h], [0, h]].map(p => new THREE.Vector2(...p)));
  for (const [k, u, a, b, c] of plan) k === 'arch' ? arch(s, u, a, b, .02) : k === 'door' ? rect(s, u, .02, a, b) : rect(s, u, c, a, b);
  const w = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .45, bevelEnabled: true, bevelSize: .015, bevelThickness: .015, bevelSegments: 1, curveSegments: 14 }), M['wall' + tint]); w.position.z = -.45; w.castShadow = w.receiveShadow = true; g.add(w);
  place(new THREE.PlaneGeometry(len, h), M.dark, len / 2, h / 2, -1.6, 0, g); place(uvbox(len, .1, 1.5), M.dark, len / 2, h * .48, -1.1, 0, g);
  for (const [k, u, a, b, c] of plan) {
    if (k === 'door') { place(uvbox(a, b, .06, .7), M.wood, u, b / 2, -.3, 0, g); place(uvbox(a + .5, .2, .16), M.stone, u, b + .12, .04, 0, g); place(uvbox(a + .3, .14, .4), M.stone, u, .07, .12, 0, g); }
    if (k === 'win') { place(uvbox(a + .24, .09, .2), M.stone, u, c - .04, .05, 0, g); for (const q of [-1, 1]) place(uvbox(a * .5, b, .045, .9), M.shut, u + q * a * .74, c + b / 2, .05, 0, g); }
    if (k === 'arch') { place(uvbox(a, .95, .4, .6), M.stone, u, .47, -.2, 0, g); place(uvbox(a + .12, .07, .56, .6), M.wood, u, .98, -.14, 0, g); awning(g, u, a + .7, b + .3, (u * 7 | 0) % 3); }
  }
  place(uvbox(len, .16, .14), M.stone, len / 2, h * .5, .05, 0, g);
  const roof = new THREE.PlaneGeometry(len + .3, 2.6); { const u = roof.attributes.uv; for (let i = 0; i < u.count; i++) u.setXY(i, u.getX(i) * len / 2.2, u.getY(i) * 1.2); }
  const r = place(roof, M.tiles, len / 2, h + .42, -.32, 0, g); r.rotation.x = -PI / 2 + .42; const under = place(uvbox(len + .3, .07, 2.6, .6), M.wood, len / 2, h + .36, -.34, 0, g); under.rotation.x = .42;
  for (let i = .3; i < len; i += .62) place(uvbox(.11, .13, 1), M.wood, i, h - .03, .32, 0, g);
}
const cloths = [];
function awning(g, u, w, y, k) {
  const q = new THREE.PlaneGeometry(w, 1.35, 14, 8), p = q.attributes.position; for (let i = 0; i < p.count; i++) { const t = .5 - p.getY(i) / 1.35, x = p.getX(i) / w; p.setXYZ(i, p.getX(i), -t * .52 - sin(t * PI) * .09 - (1 - 4 * x * x) * .05 * t, t * 1.25); } q.computeVertexNormals();
  const m = place(q, M.cloth[k], u, y, .05, 0, g); for (const e of [-1, 1]) { const c = place(new THREE.CylinderGeometry(.028, .034, y - .5, 7), M.wood, u + e * (w / 2 - .05), (y - .5) / 2, 1.24, 0, g); c.castShadow = true; }
}
function colosseum() {
  const G = new THREE.Group(); G.position.set(-6, -1, -190); scene.add(G); const N = 56, R = 46, W = 2 * PI * R / N, H = 10.5, s = new THREE.Shape([[-W / 2, 0], [W / 2, 0], [W / 2, H], [-W / 2, H]].map(p => new THREE.Vector2(...p))); arch(s, 0, W * .6, H * .74, .3);
  const wall = new THREE.ExtrudeGeometry(s, { depth: 2.4, bevelEnabled: false, curveSegments: 10 }), col = new THREE.CylinderGeometry(.42, .48, H * .86, 8, 1, true, 0, PI).rotateY(-PI / 2).translate(W / 2, H * .43, 2.4).toNonIndexed(), cor = uvbox(W + .1, .9, 3.2).translate(0, H - .45, 1.3).toNonIndexed();
  const geo = mergeGeometries([wall, col, cor].map(g => { for (const k in g.attributes) if (!['position', 'normal', 'uv'].includes(k)) g.deleteAttribute(k); return g; })); const im = new THREE.InstancedMesh(geo, M.trav, N * 3), o = new THREE.Object3D(); let n = 0;
  for (let t = 0; t < 3; t++) for (let i = 0; i < N; i++) { const a = i / N * 2 * PI; o.position.set(sin(a) * (R - 2.4), t * H, cos(a) * (R - 2.4)); o.rotation.y = a; o.updateMatrix(); im.setMatrixAt(n++, o.matrix); } im.frustumCulled = false; G.add(im);
  const at = new THREE.Mesh(new THREE.CylinderGeometry(R, R, 11, N, 1, true), M.trav2); at.position.y = H * 3 + 5.5; G.add(at); const inn = new THREE.Mesh(new THREE.CylinderGeometry(R - 5, R - 5, H * 3, 48, 1, true), new THREE.MeshBasicMaterial({ color: 0x3b2218, side: THREE.DoubleSide })); inn.position.y = H * 1.5; G.add(inn);
}
function build(T, P) {
  const std = (d, n, o = {}) => new THREE.MeshStandardMaterial({ map: d, normalMap: n, roughness: .92, ...o }), rep = (t, x, y = x) => { const c = t.clone(); c.repeat.set(x, y); c.needsUpdate = true; return c; };
  [0xf2d3a2, 0xe9b887, 0xf4e3c4, 0xd99d74].forEach((c, i) => M['wall' + i] = weather(std(rep(T.plaster_d, .4), rep(T.plaster_n, .4), { color: new THREE.Color(c).multiplyScalar(1.75) }), { dado: 1 }));
  M.stone = std(rep(T.stone_d, .8), rep(T.stone_n, .8), { color: 0xffe6c4 }); M.wood = std(T.wood_d, T.wood_n, { color: 0xb08a66 }); M.shut = std(T.wood_d, T.wood_n, { color: 0x7f9a86 }); M.tiles = std(T.tiles_d, T.tiles_n, { color: 0xe0b8a0, side: THREE.DoubleSide });
  M.dark = new THREE.MeshStandardMaterial({ color: 0x1c0f0a, roughness: 1 }); M.trav = std(rep(T.stone_d, .12), null, { color: 0xffe2bd }); M.trav2 = std(rep(T.stone_d, 40, 2), null, { color: 0xffe2bd });
  M.cloth = [0x9c3a22, 0xd8b06a, 0x54705f].map(c => new THREE.MeshStandardMaterial({ color: c, roughness: 1, side: THREE.DoubleSide, normalMap: rep(T.plaster_n, 1), emissive: c, emissiveIntensity: .12 }));
  const gd = rep(T.ground_d, 3, 30), gn = rep(T.ground_n, 3, 30), ground = new THREE.Mesh(new THREE.PlaneGeometry(9, 90), std(gd, gn, { color: 0xe6cfb4, normalScale: new THREE.Vector2(1.5, 1.5), roughness: .82 })); ground.rotation.x = -PI / 2; ground.position.set(0, -.013, -20); ground.receiveShadow = true; scene.add(ground);
  const plaza = new THREE.Mesh(new THREE.CircleGeometry(135, 40), new THREE.MeshStandardMaterial({ color: 0xb08a68, roughness: 1 })); plaza.rotation.x = -PI / 2; plaza.position.set(0, -.12, -150); scene.add(plaza);
  for (const s of [-1, 1]) for (let i = 0; i < 26; i++) place(uvbox(.95, .2, 1.96, .55), M.stone, s * 3.42, .07 + (i * 7 % 3) * .008, 12 - i * 2);
  const A = (u, w = 1.9, h = 2.7) => ['arch', u, w, h], D = (u, w = 1.15, h = 2.3) => ['door', u, w, h], Wn = (u, y, w = .8, h = 1.15) => ['win', u, w, h, y];
  const L = [[13, 9, 6.4, 0, [A(2), D(5), A(7.2), Wn(2, 4.2), Wn(4.6, 4.2), Wn(7.2, 4.2)]], [4, 8, 7.6, 1, [D(1.6), A(4.1, 2.1, 2.8), D(6.7), Wn(1.6, 4.5), Wn(4.1, 4.5), Wn(6.6, 4.5)]], [-4, 9.5, 6.1, 2, [A(1.9), A(4.7), D(7.8), Wn(1.9, 4), Wn(4.7, 4), Wn(7.8, 4)]], [-13.5, 8, 8, 3, [D(2), A(5), Wn(2, 4.8), Wn(5, 4.8)]], [-21.5, 12, 6.6, 0, [A(2), A(5), A(8), Wn(2, 4.2), Wn(6, 4.2), Wn(10, 4.2)]]];
  const Rr = [[13, 8, 7, 3, [D(2), A(5.4), Wn(2, 4.4), Wn(5.4, 4.4)]], [5, 9, 6.2, 2, [A(1.8), D(4.6), A(7.2), Wn(1.8, 4.1), Wn(4.6, 4.1), Wn(7.2, 4.1)]], [-4, 7.5, 7.4, 0, [A(2.1), D(5.6), Wn(2.1, 4.5), Wn(5.4, 4.5)]], [-11.5, 10, 6, 1, [A(2), A(5), D(8.2), Wn(3, 4), Wn(6.4, 4)]], [-21.5, 12, 7.4, 2, [A(2), A(5), A(8), Wn(2, 4.5), Wn(6, 4.5), Wn(10, 4.5)]]];
  for (const a of L) house(-1, ...a); for (const a of Rr) house(1, ...a);
  { const s = new THREE.Shape([[-5, 0], [5, 0], [5, 7], [-5, 7]].map(p => new THREE.Vector2(...p))); arch(s, 0, 3.4, 4.6, 0); const w = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: 1, bevelEnabled: false }), M.stone); w.position.set(0, 0, 13); w.receiveShadow = true; scene.add(w); place(new THREE.PlaneGeometry(12, 9), new THREE.MeshBasicMaterial({ color: 0x7a5038 }), 0, 4, 16, PI); }
  colosseum();
  const prop = (n, x, y, z, s, r = 0) => { const o = P[n].clone(), b = new THREE.Box3().setFromObject(P[n]), h = b.max.y - b.min.y; o.scale.multiplyScalar(s / h); o.position.set(x, y - b.min.y * s / h, z); o.rotation.y = r; o.traverse(m => { if (m.isMesh) m.castShadow = m.receiveShadow = true; }); scene.add(o); };
  const jar = new THREE.LatheGeometry([[0, 0], [.05, .02], [.1, .15], [.17, .4], [.19, .58], [.16, .74], [.08, .84], [.06, .98], [.085, 1.02], [.07, 1.03]].map(p => new THREE.Vector2(...p)), 18), clay = weather(new THREE.MeshStandardMaterial({ color: 0xb5633a, roughness: .9 }));
  const handle = new THREE.TorusGeometry(.12, .017, 6, 12, PI).rotateZ(-PI / 2).translate(.075, .84, 0), amph = (x, z, t = 0, r = 0) => { const g = new THREE.Group(); place(jar, clay, 0, 0, 0, 0, g); place(handle, clay, 0, 0, 0, 0, g); place(handle, clay, 0, 0, 0, PI, g); g.position.set(x, .16, z); g.rotation.set(0, r, t); scene.add(g); };
  amph(-3.35, -1.5, .12); amph(-3.3, -1.95, .1, 1); amph(-3.4, -2.35, .14, 2); amph(3.4, -5.6, -.12, 1); amph(3.35, -6, -.1); amph(3.3, 1.6, -.1, .4); amph(3.35, 2, -.12, 2);
  amph(-3.35, .5, .1, 2); amph(-3.3, .95, .13); prop('wicker_basket_01', -3.05, .17, -.5, .36, 1); amph(3.4, .55, -.1); prop('planter_pot_clay', 3.2, .17, -.7, .42); prop('wicker_basket_01', 3.15, .17, -3.1, .4, 2); prop('marble_bust_01', -3.35, 1.15, -4.7, .62, 1.1); place(uvbox(.5, 1, .5), M.stone, -3.35, .66, -4.7);
  const rope = new THREE.MeshStandardMaterial({ color: 0x4b3524 }); // washing hung across the street
  for (const [z, y] of []) { const c = new THREE.CatmullRomCurve3([V(-3.9, y + .4, z), V(0, y, z), V(3.9, y + .4, z)]); place(new THREE.TubeGeometry(c, 20, .012, 5), rope); for (let i = 0; i < 4; i++) { const w = .7 + i % 2 * .3, g = new THREE.PlaneGeometry(w, 1 + i % 3 * .2, 8, 8); g.translate(0, -.5 - i % 3 * .1, 0); const m = place(g, [M.cloth[0], M.cloth[1], M.wall2, M.cloth[2]][i] === M.wall2 ? M.cloth[1] : [M.cloth[0], M.cloth[1], 0, M.cloth[2]][i], -2.3 + i * 1.4, y + .06 + Math.abs(-2.3 + i * 1.4) * .03, z); cloths.push([m, g, g.attributes.position.array.slice(), i + z]); } }
}
const N = 260, dg = new THREE.BufferGeometry(), dp = new Float32Array(N * 3).map((_, i) => [(random() - .5) * 8, random() * 4, 3 - random() * 16][i % 3]); dg.setAttribute('position', new THREE.BufferAttribute(dp, 3));
const dust = new THREE.Points(dg, new THREE.PointsMaterial({ color: 0xffd9a0, size: .011, transparent: true, opacity: .4, depthWrite: false, blending: THREE.AdditiveBlending })); dust.frustumCulled = false; scene.add(dust);

// ---------- Cassius ----------
const LINES = [['talk', 'You there. Those are strange clothes. You are not from this city, are you?'], ['talk2', 'My name is Cassius. I served twenty years in the legions. I know a lost man when I see one.'], ['listen', 'That bracelet on your wrist... it was glowing a moment ago. Hide it.'], ['talk', 'The games open tomorrow, and the whole city is watching. Stay close to me if you want to live.']];
let mixer, acts = {}, cur, face, dict, head, neck, line = -1, speech = null, blink = 2, near = 0, nearT = 0;
function playAct(n, f = .5) { const a = acts[n]; if (cur === a) return; a.reset().play(); if (cur) a.crossFadeFrom(cur, f); cur = a; }
const VIS = { a: 'aa', e: 'E', i: 'I', o: 'O', u: 'U', p: 'PP', b: 'PP', m: 'PP', f: 'FF', v: 'FF', t: 'DD', d: 'DD', l: 'nn', n: 'nn', s: 'SS', z: 'SS', c: 'KK', k: 'KK', g: 'KK', r: 'RR', w: 'U', h: 'E', y: 'I', j: 'CH' }, vis = {};
function speak() { line = (line + 1) % LINES.length; const [a, t] = LINES[line]; $('say').innerHTML = '<b>Cassius</b>'; $('say').append(t); $('talk').textContent = 'Next'; speech = { t: 0, text: t.toLowerCase(), end: t.length / 14 }; playAct(a); }
function setup(g) {
  const m = g.scene; m.position.set(.12, .013, -.15); m.rotation.y = -.06; scene.add(m); mixer = new THREE.AnimationMixer(m); for (const c of g.animations) acts[c.name] = mixer.clipAction(c); playAct('idle', 0);
  m.traverse(o => {
    if (o.isMesh) {
      o.castShadow = o.receiveShadow = true; o.frustumCulled = false; const k = o.material; k.envMapIntensity = 1; k.vertexColors = !!o.geometry.attributes.color;
      if (/m009/.test(k.name)) { // warm up the hair and the inside of the mouth, which otherwise pick up blue from the sky
        k.onBeforeCompile = q => { q.fragmentShader = q.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
          float lum=dot(diffuseColor.rgb,vec3(.3,.6,.1)),dk=1.-smoothstep(.012,.075,lum);`).replace('#include <opaque_fragment>', `float gl=dot(outgoingLight,vec3(.3,.6,.1));outgoingLight=mix(outgoingLight,gl*vec3(1.35,.93,.78)*.6,dk);${/opacity/.test(k.name) ? 'outgoingLight=min(outgoingLight,vec3(.075,.055,.045));' : ''}
          #include <opaque_fragment>`); }; k.envMapIntensity = .7;
      }
      if (/opacity/.test(k.name)) { k.alphaTest = .32; k.transparent = false; k.depthWrite = true; k.side = THREE.DoubleSide; k.alphaToCoverage = true; k.vertexColors = false; }
      else if (/linen|clavi|wool|scarf/.test(k.name)) k.side = THREE.DoubleSide;
      if (o.morphTargetDictionary && Object.keys(o.morphTargetDictionary).length) { (face ||= []).push(o); dict = o.morphTargetDictionary; }
    }
    if (o.isBone && /Head$/.test(o.name)) head = o; if (o.isBone && /Neck$/.test(o.name)) neck = o;
  });
}
const morph = (n, v) => { if (dict && dict[n] !== undefined) for (const f of face) f.morphTargetInfluences[dict[n]] = v; };
const qa = new THREE.Quaternion(), qb = new THREE.Quaternion(), va = V(0, 0, 0), vb = V(0, 0, 0), fwd = V(0, 0, 1); let gaze = new THREE.Quaternion();
function lookAtYou(dt) { // turn neck and head gently toward the viewer
  head.getWorldPosition(va); vb.copy(camera.position).sub(va).normalize(); const yaw = max(-.6, min(.6, Math.atan2(vb.x, vb.z) + .06)), pit = max(-.3, min(.3, -Math.asin(vb.y))); qa.setFromEuler(new THREE.Euler(pit * .7, yaw * .7, 0, 'YXZ')); gaze.slerp(qa, 1 - exp(-3 * dt));
  for (const b of [neck, head]) { b.parent.updateWorldMatrix(true, false); b.parent.getWorldQuaternion(qb); const half = qa.identity().slerp(gaze, .5), inv = qb.clone().invert(); b.quaternion.premultiply(inv.multiply(half).multiply(qb)); b.updateMatrixWorld(true); }
}
function animate(dt, t) {
  mixer.update(dt); lookAtYou(dt); blink -= dt; const bl = blink < .16 ? sin(max(0, blink) / .16 * PI) : 0; if (blink < 0) blink = 1.8 + random() * 3.5; morph('AK_09_EyeBlinkLeft', bl); morph('AK_10_EyeBlinkRight', bl);
  let on = null; if (speech) { speech.t += dt; const c = speech.text[speech.t * 14 | 0]; on = VIS[c]; if (speech.t > speech.end) { speech = null; setTimeout(() => !speech && playAct('idle', .9), 900); } }
  for (const k of new Set(Object.values(VIS))) { vis[k] = (vis[k] || 0) + ((k === on ? .72 : 0) - (vis[k] || 0)) * (1 - exp(-16 * dt)); for (const n in dict) if (n.startsWith('AA_') && n.endsWith('_' + k)) morph(n, vis[k]); }
  const b = .16 + .1 * sin(t * .7); morph('AK_01_BrowDownLeft', b); morph('AK_02_BrowDownRight', b); morph('AK_19_EyeSquintLeft', .18); morph('AK_20_EyeSquintRight', .18);
  for (const [m, g, o, k] of cloths) if (!calm) { const p = g.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, sin(t * 1.6 + k + o[i * 3] * 3 + o[i * 3 + 1] * 2) * .09 * -o[i * 3 + 1]); p.needsUpdate = true; }
  const d = dg.attributes.position; for (let i = 0; i < N && !calm; i++) { let y = d.getY(i) + dt * .03 * sin(t + i); d.setXYZ(i, d.getX(i) + dt * .05 * sin(t * .3 + i * 2), y, d.getZ(i)); } d.needsUpdate = true;
}

// ---------- looking around ----------
let yaw = 0, pitch = 0, ty = 0, tp = 0, held = null;
const cv = $('c'); cv.addEventListener('pointerdown', e => { held = [e.clientX, e.clientY]; cv.setPointerCapture?.(e.pointerId); }); cv.addEventListener('pointermove', e => { if (!held) return; const k = .0042 * (camera.fov / 50); ty += (e.clientX - held[0]) * k; tp = max(-1, min(.9, tp + (e.clientY - held[1]) * k)); held = [e.clientX, e.clientY]; }); for (const k of ['pointerup', 'pointercancel']) cv.addEventListener(k, () => held = null);
addEventListener('keydown', e => { const s = .12; if (e.code === 'ArrowLeft') ty += s; if (e.code === 'ArrowRight') ty -= s; if (e.code === 'ArrowUp') tp = min(.9, tp + s); if (e.code === 'ArrowDown') tp = max(-1, tp - s); });
$('talk').onclick = speak; $('near').onclick = () => { nearT = nearT ? 0 : 1; ty = Math.round(ty / (2 * PI)) * 2 * PI; tp = 0; $('near').textContent = nearT ? 'Step back' : 'Step closer'; };
let last = performance.now(), time = 0, fr = 0, sum = 0;
function step(dt) {
  time += dt; animate(dt, time); const e = 1 - exp(-10 * dt); yaw += (ty - yaw) * e; pitch += (tp - pitch) * e; near += (nearT - near) * (1 - exp(-3 * dt));
  const tall = innerWidth < innerHeight, z0 = tall ? 2.55 : 2.9; camera.position.set(.05 + .09 * near, 1.58 + (calm ? 0 : sin(time * 1.3) * .004) + near * .03, z0 + (.98 - z0) * near); camera.rotation.set(pitch - .13 * (1 - near) + (tall ? -.05 : -.02) * near, yaw, 0, 'YXZ');
}
function loop(now) { requestAnimationFrame(loop); const real = (now - last) / 1000; last = now; step(min(.05, real)); renderer.render(scene, camera); if (real < .4 && !document.hidden) { sum += real; if (++fr === 60) { if (sum / 60 > .028 && quality > .9) { quality = max(.9, quality * .82); resize(); } fr = sum = 0; } } }
async function boot() {
  const names = ['ground', 'plaster', 'tiles', 'wood', 'stone'], T = {}, P = {}, pn = ['wicker_basket_01', 'marble_bust_01', 'planter_pot_clay'];
  const [man, light, sky] = await Promise.all([model('cassius'), bytes('light').then(readHDR).then(tick), tex('sky', 1), ...names.flatMap(n => [tex(n + '_d', 1).then(t => T[n + '_d'] = t), tex(n + '_n').then(t => T[n + '_n'] = t)]), ...pn.map(n => model(n).then(g => P[n] = g.scene))]);
  const pm = new THREE.PMREMGenerator(renderer); scene.environment = pm.fromEquirectangular(light).texture; scene.environmentIntensity = .95; scene.environmentRotation.y = 1.99;
  const dome = new THREE.Mesh(new THREE.SphereGeometry(300, 40, 20, 0, 2 * PI, 0, PI * 880 / 1536), new THREE.MeshBasicMaterial({ map: sky, side: THREE.BackSide, fog: false, color: 0xffe2c8, depthWrite: false })); dome.renderOrder = -1; dome.scale.x = -1; dome.rotation.y = -1.39; // lines the painted sun up with the real light
  dome.position.y = -6; sky.wrapS = sky.wrapT = THREE.ClampToEdgeWrapping; scene.add(dome);
  build(T, P); setup(man); step(.016); renderer.compile(scene, camera); renderer.render(scene, camera); $('ui').hidden = false; $('load').classList.add('off'); window.rome = { step, scene, camera, renderer, speak, set yaw(v) { ty = yaw = v; }, set near(v) { near = nearT = v; }, dome, ready: 1 }; requestAnimationFrame(t => { last = t; loop(t); });
}
boot().catch(e => { console.error(e); $('msg').textContent = 'The scene could not load. Check your connection and reload the page.'; });
