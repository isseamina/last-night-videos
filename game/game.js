// Sky Flag Heroes. Heroes: KayKit Adventurers (CC0). World, robots, sounds: Kenney Starter Kits (CC0).
import * as THREE from 'three';
import { GLTFLoader } from './lib/loaders/GLTFLoader.js';

const $ = id => document.getElementById(id);
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const { min, max, abs, sin, cos, hypot, atan2, PI, random } = Math;
const clamp = (v, a, b) => max(a, min(b, v));
const lerp = (a, b, t) => a + (b - a) * t;
const ease = (rate, dt) => 1 - Math.exp(-rate * dt);
const turn = (a, b, t) => a + atan2(sin(b - a), cos(b - a)) * t;
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches;

// ---------- Tuning: change these numbers to change how the game feels ----------
const GRAVITY = 26, JUMP = 10.2, RADIUS = 0.45, HEIGHT = 1.7;
const HEROES = {
  Knight:       { name: 'Knight',  hp: 5, speed: 7.2, dmg: 2,   range: 3.1, arc: 1.4, cool: 0.45, clip: '1H_Melee_Attack_Slice_Horizontal', rate: 2.0, tint: 0xffffff, gear: ['1H_Sword', 'Badge_Shield'], blurb: 'Balanced. Fast sword swings and plenty of health.' },
  Barbarian:    { name: 'Barbarian', hp: 6, speed: 6.7, dmg: 3.4, range: 3.8, arc: 9, cool: 0.8, clip: '2H_Melee_Attack_Slice', rate: 1.7, spin: 1, tint: 0xffb03a, gear: ['2H_Axe'], blurb: 'Toughest hero. A huge spinning axe hits everyone around you.' },
  Mage:         { name: 'Mage',    hp: 4, speed: 7.2, dmg: 2.2, shot: 'magic', cool: 0.55, clip: 'Spellcast_Shoot', rate: 1.9, tint: 0xc36bff, gear: ['2H_Staff', 'Spellbook'], blurb: 'Fires magic from far away. Keep your distance!' },
  Rogue:        { name: 'Rogue',   hp: 4, speed: 8.6, dmg: 1.4, range: 3.0, arc: 1.3, cool: 0.26, clip: '1H_Melee_Attack_Slice_Diagonal', rate: 3.2, tint: 0x8dffb0, gear: ['Knife', 'Knife_Offhand'], blurb: 'The fastest hero. Quick knives and quick feet.' },
  Rogue_Hooded: { name: 'Ranger',  hp: 4, speed: 7.8, dmg: 1.5, shot: 'bolt', cool: 0.36, clip: 'Throw', rate: 3.2, tint: 0xfff0a0, gear: ['1H_Crossbow'], blurb: 'Rapid crossbow shots from a safe distance.' },
};

// ---------- Renderer, sky and light ----------
const renderer = new THREE.WebGLRenderer({ canvas: $('view'), antialias: true, powerPreference: 'high-performance' });
let quality = min(devicePixelRatio || 1, 2);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
const scene = new THREE.Scene();
scene.fog = new THREE.Fog(0xbfe3f5, 45, 165);
const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 400);
function resize() {
  const w = innerWidth, h = innerHeight;
  renderer.setPixelRatio(quality); renderer.setSize(w, h, false);
  camera.aspect = w / h; camera.fov = w < h ? 68 : 54; camera.updateProjectionMatrix();
}
addEventListener('resize', resize); resize();

scene.add(new THREE.HemisphereLight(0xcfeaff, 0x8a6cc0, 1.15));
const sun = new THREE.DirectionalLight(0xffe2b0, 3.1);
sun.castShadow = true; sun.shadow.mapSize.set(1536, 1536); sun.shadow.bias = -0.0006; sun.shadow.normalBias = 0.04;
Object.assign(sun.shadow.camera, { left: -24, right: 24, top: 24, bottom: -24, near: 1, far: 110 });
scene.add(sun, sun.target);
const SUN = V(0.55, 0.8, 0.42).normalize(), MENU_SUN = V(0.5, 0.75, -0.8).normalize();

const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 24, 16), new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false,
  vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `varying vec3 p;void main(){float h=p.y;
    vec3 c=mix(vec3(1.,.86,.72),vec3(.55,.83,.97),smoothstep(-.12,.16,h));
    c=mix(c,vec3(.16,.50,.90),smoothstep(.12,.8,h));
    c=mix(c,vec3(.74,.80,.98),smoothstep(-.08,-.55,h));
    float s=max(dot(normalize(p),normalize(vec3(-.45,.30,-.85))),0.);
    c+=vec3(1.,.75,.4)*(pow(s,8.)*.28+pow(s,350.)*1.2);gl_FragColor=vec4(c,1.);}`,
}));
sky.renderOrder = -1; scene.add(sky);

// ---------- Sound ----------
const audio = { ctx: null, buf: {}, music: null };
const SOUNDS = ['break', 'coin', 'fall', 'jump', 'land', 'enemy_attack', 'enemy_destroy', 'enemy_hurt', 'cast', 'swing', 'ui', 'checkpoint', 'ambience'];
function startAudio() {
  if (audio.ctx) { audio.ctx.resume(); return; }
  const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return;
  audio.ctx = new AC(); audio.ctx.resume();
  for (const n of SOUNDS) fetch(`sounds/${n}.mp3`).then(r => r.arrayBuffer()).then(b => audio.ctx.decodeAudioData(b)).then(b => {
    audio.buf[n] = b; if (n === 'ambience') play(n, 0.35, 1, true);
  }).catch(() => {});
}
function play(n, vol = 0.6, rate = 1, loop = false) {
  const b = audio.buf[n]; if (!b) return;
  const s = audio.ctx.createBufferSource(), g = audio.ctx.createGain();
  s.buffer = b; s.playbackRate.value = rate; s.loop = loop; g.gain.value = vol; s.connect(g).connect(audio.ctx.destination); s.start();
}

// ---------- World building ----------
const props = {};               // name -> model from the asset packs
const solids = [];              // things you can stand on or bump into
const spinners = [];
const box = (x, top, z, hx, hz, h, extra) => { const s = { x, top, z, hx, hz, h, ...extra }; solids.push(s); return s; };
const disc = (x, top, z, r, h) => { const s = { x, top, z, r, h }; solids.push(s); return s; };

function put(name, x, y, z, scale = 1, rot = 0, parent = scene) {
  const o = props[name].clone(); o.position.set(x, y, z); o.rotation.y = rot;
  Array.isArray(scale) ? o.scale.set(...scale) : o.scale.setScalar(scale);
  parent.add(o); return o;
}
const rockMat = new THREE.MeshStandardMaterial({ color: 0x8a6bc0, flatShading: true, roughness: 1 });
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
function rock(x, y, z, r, depth) {      // the rocky underside of a floating island
  const g = new THREE.CylinderGeometry(r * 0.97, r * 0.12, depth, 18, 5), p = g.attributes.position;
  const seen = {};
  for (let i = 0; i < p.count; i++) {
    const k = [p.getX(i), p.getY(i), p.getZ(i)].map(v => v.toFixed(2)).join(); const j = seen[k] ??= [rnd(), rnd()];
    const t = (depth / 2 - p.getY(i)) / depth; if (t < 0.01) continue;
    const f = 0.8 + j[0] * 0.5; p.setX(i, p.getX(i) * f); p.setZ(i, p.getZ(i) * f); p.setY(i, p.getY(i) + (j[1] - 0.5) * depth * 0.16);
  }
  g.computeVertexNormals();
  const m = new THREE.Mesh(g, rockMat); m.position.set(x, y - depth / 2, z); m.receiveShadow = true; scene.add(m);
}
function island(x, y, z, r) {
  put('platform-grass-large-round', x, y - 1, z, [r / 2.5, 2, r / 2.5]);
  rock(x, y - 0.95, z, r, r * 0.95); disc(x, y, z, r, 2);
  for (let i = 0; i < r * 1.6; i++) { const a = rnd() * 7, d = r * (0.35 + rnd() * 0.58); put(rnd() > 0.5 ? 'grass' : 'grass-small', x + sin(a) * d, y, z + cos(a) * d, 1.3 + rnd(), rnd() * 6); }
}
const house = (n, x, y, z, rot, h) => { put(n, x, y - 0.2, z, 4, rot); box(x, y + h * 4 - 0.2, z, 1.95, 1.95, h * 4); };
const trees = (n, x, y, z, s, rot = 0) => { put(n, x, y - 0.065 * s, z, s, rot); box(x, y + s * 0.6, z, s * 0.36, s * 0.36, s * 0.6); };
const wall = (n, x, y, z, side) => { const [w, h] = n === 'wall-high' ? [0.75, 1.7] : [1.1, 0.8]; put(n, x, y, z, 1.4, side ? PI / 2 : 0); box(x, y + h * 1.4, z, (side ? 0.35 : w) * 1.4, (side ? w : 0.35) * 1.4, h * 1.4); };
const slab = (x, y, z, big) => { put(big ? 'platform-large' : 'platform-medium', x, y - 0.55, z, 1.2); const w = big ? 3 : 1.8; box(x, y, z, w, w, 0.66); };

const coins = [], blocks = [], falling = [], movers = [], pickups = [];
const coinAt = (x, y, z) => coins.push({ x, y: y + 0.7, z, got: false });
const coinRing = (x, y, z, r, n) => { for (let i = 0; i < n; i++) coinAt(x + sin(i / n * 2 * PI) * r, y, z + cos(i / n * 2 * PI) * r); };
function coinBlock(x, y, z) { const m = put('block-coin', x, y, z, 1.1); blocks.push({ m, x, y, z, left: 5, bump: 0, solid: box(x, y + 1.1, z, 0.6, 0.6, 1.1, { block: blocks.length }) }); }
function fallPad(x, y, z) { const m = put('platform-falling', x, y - 0.6, z, 1.2); const s = box(x, y, z, 1.4, 1.4, 0.6, { pad: falling.length }); falling.push({ m, s, y, t: -1 }); }
function mover(x, y, z, dx, dy, dz, speed, phase = 0) { const m = put('platform-medium', x, y - 0.55, z, 1.2); movers.push({ m, s: box(x, y, z, 1.8, 1.8, 0.66, { move: V() }), x, y, z, dx, dy, dz, speed, phase }); }

// Checkpoints: where you come back, which way the camera looks, and the hint shown
const STAGES = [
  { x: 0, y: 0, z: 5, r: 13, yaw: 0, text: 'Robots stole the sky flag. Follow the coins!' },
  { x: 0, y: 3, z: -37, r: 9, yaw: 0, text: 'Robots! Tap the red button to attack' },
  { x: 25, y: 5.5, z: -74, r: 9.5, yaw: 0.25, text: 'Camp ambush! Beat them or run past' },
  { x: 10, y: 11, z: -117, r: 8, yaw: 0.5, text: 'Almost there. Climb to the summit!' },
  { x: -15, y: 17, z: -146, r: 12, yaw: 1.2, text: 'Defeat the King Robot!' },
];
const robots = [];
function buildWorld() {
  // 1. Home village
  island(0, 0, 0, 15);
  put('pavement-fountain', 0, -0.24, -2, 4.5); box(0, 1.0, -2, 1.25, 1.25, 1);
  for (const [x, z] of [[4.5, -2], [-4.5, -2], [0, 2.5]]) put('pavement', x, -0.24, z, 4.5);
  house('building-small-a', -9, 0, -3, PI / 2, 0.95); house('building-small-c', -8, 0, -8.6, 0.0, 1.75);
  house('building-small-d', 9, 0, -3, -PI / 2, 1.0); house('building-small-b', 8, 0, -8.6, 0, 1.63); house('building-garage', 8.8, 0, 3, -PI / 2, 0.55);
  trees('grass-trees-tall', -9.5, 0, 4, 4.2); trees('grass-trees', -4.5, 0, 11, 4); trees('grass-trees-tall', 5.5, 0, 10.5, 4.2, 2);
  put('vehicle-truck-red', 5.2, 0, 4.4, 1.25, -2.5); box(5.2, 1.3, 4.4, 1.2, 1.4, 1.3);
  put('vehicle-motorcycle', -5.6, 0, 1.2, 1.1, 0.9); box(-5.6, 1, 1.2, 0.8, 0.9, 1);
  coinRing(0, 0, -2, 3.4, 8); for (let i = 0; i < 3; i++) coinAt(0, 0, -8 - i * 2);
  coinBlock(-3.6, 2.7, -8);

  // 2. First hops
  slab(0, 0.8, -19); slab(3, 1.8, -24.5); slab(-1, 2.6, -30);
  coinAt(0, 0.8, -19); coinAt(3, 1.8, -24.5); coinAt(-1, 2.6, -30);

  // 3. Robot meadow
  island(0, 3, -43, 10);
  trees('grass-trees-tall', -7, 3, -40, 4); trees('grass-trees', 7, 3, -39, 3.6, 1); trees('grass-trees', -5.5, 3, -49, 3.6, 3);
  wall('wall-low', -2.5, 3, -44); wall('wall-high', 1.4, 3, -47); coinBlock(5.6, 5.7, -45);
  coinRing(0, 3, -41, 2.5, 6);
  robots.push([3, 3, -44], [-3, 3, -47]);

  // 4. Falling pads
  for (let i = 0; i < 4; i++) { const x = 5 + i * 5, y = 3.6 + i * 0.5, z = -56 - i * 4; fallPad(x, y, z); coinAt(x, y, z); }

  // 5. Camp
  island(29, 5.5, -79, 11);
  put('decoration-tents', 31, 5.5 - 0.12, -80, 1, 0.2);
  trees('grass-trees-tall', 37, 5.5, -76, 4, 1); trees('grass-trees', 33, 5.5, -87.5, 3.6); trees('grass-trees-tall', 21, 5.5, -83, 3.6, 2);
  put('vehicle-truck-yellow', 24, 5.5, -72.5, 1.25, 0.7); box(24, 6.9, -72.5, 1.2, 1.4, 1.4);
  coinRing(27, 5.5, -79, 4, 8); coinBlock(29.5, 8.2, -72.6);
  robots.push([31, 5.5, -76], [25, 5.5, -81], [30, 5.5, -86], [34, 5.5, -82]);

  // 6. Moving platforms
  mover(24, 6.5, -95, 3.2, 0, 0, 0.9); mover(20, 8, -102, 0, 1.4, 0, 1.1); mover(15.5, 9.8, -108.5, 3, 0, 0, 1, 2);
  coinAt(24, 6.5, -95); coinAt(20, 9.4, -102); coinAt(15.5, 9.8, -108.5);

  // 7. Ruins and the climb
  island(10, 11, -121, 9);
  wall('wall-high', 5, 11, -119, true); wall('wall-high', 14, 11, -124); wall('wall-low', 11, 11, -126.5); trees('grass-trees', 15.5, 11, -118, 3.4);
  coinRing(9, 11, -121, 2.6, 6); coinBlock(10, 13.7, -123);
  robots.push([7, 11, -124], [12, 11, -122], [10, 11, -118]);
  slab(2, 12.4, -131); slab(-3.5, 13.9, -135); slab(-9.5, 15.4, -139.5);
  coinAt(2, 12.4, -131); coinAt(-3.5, 13.9, -135); coinAt(-9.5, 15.4, -139.5);

  // 8. Summit
  island(-24, 17, -150, 14);
  for (let i = 0; i < 7; i++) { const a = 2.4 + i * 0.62; wall(i % 2 ? 'wall-low' : 'wall-high', -24 + sin(a) * 11.5, 17, -150 + cos(a) * 11.5, abs(sin(a)) > 0.7); }
  coinRing(-24, 17, -150, 6, 10);

  // Scenery you can't reach
  for (const [x, y, z, r, n] of [[-38, -6, -28, 9, 1], [40, -3, -30, 8, 0], [-30, 3, -88, 8, 1], [62, 6, -100, 10, 1], [40, 14, -150, 9, 0], [-66, 10, -135, 10, 1], [-10, 20, -200, 12, 1], [34, -9, 14, 7, 0]]) {
    put('platform-grass-large-round', x, y - 1, z, [r / 2.5, 2, r / 2.5]); rock(x, y - 0.95, z, r, r * 1.3);
    n ? put('decoration-forest', x, y - 0.1, z, r / 8.5, rnd() * 6) : put('grass-trees-tall', x, y - 0.4, z, r * 0.75, rnd() * 6);
  }
  const puff = props.cloud; let mesh; puff.traverse(o => o.isMesh && (mesh = o));
  const N = 150, im = new THREE.InstancedMesh(mesh.geometry, new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 1, emissive: 0x9fb8e8, emissiveIntensity: 0.35 }), N), d = new THREE.Object3D();
  for (let i = 0; i < N; i += 5) { const cx = (rnd() - 0.5) * 190, cy = -16 + rnd() * 14, cz = 30 - rnd() * 230; for (let k = 0; k < 5; k++) { const s = 3 + rnd() * 6; d.position.set(cx + (k - 2) * 4.2, cy + rnd() * 2 - s / 3, cz + rnd() * 5); d.scale.set(s * 1.4, s * 0.75, s); d.rotation.y = rnd(); d.updateMatrix(); im.setMatrixAt(i + k, d.matrix); } }
  im.frustumCulled = false; scene.add(im);
}

// ---------- Effects ----------
const dot = new THREE.Object3D();
const FX = 180, fxMesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.5, 1), new THREE.MeshBasicMaterial({ toneMapped: false }), FX), fx = [];
for (let i = 0; i < FX; i++) { fx.push({ t: 0, life: 1, p: V(), v: V(), s: 0, g: 0 }); fxMesh.setColorAt(i, new THREE.Color(1, 1, 1)); }
fxMesh.frustumCulled = false; scene.add(fxMesh); let fxI = 0; const col = new THREE.Color();
function burst(x, y, z, n, color, { speed = 4, size = 0.3, life = 0.5, up = 1.5, g = 8 } = {}) {
  for (let i = 0; i < n; i++) {
    const k = fxI++ % FX, f = fx[k], a = random() * 2 * PI, s = speed * (0.4 + random() * 0.8);
    f.p.set(x, y, z); f.v.set(sin(a) * s, up + (random() - 0.3) * s, cos(a) * s); f.t = f.life = life * (0.7 + random() * 0.6); f.s = size * (0.6 + random() * 0.8); f.g = g;
    fxMesh.setColorAt(k, col.set(Array.isArray(color) ? color[i % color.length] : color));
  }
  fxMesh.instanceColor.needsUpdate = true;
}
function updateFx(dt) {
  fx.forEach((f, i) => { f.t = max(0, f.t - dt); f.v.y -= f.g * dt; f.p.addScaledVector(f.v, dt); dot.position.copy(f.p); dot.rotation.set(0, 0, 0); dot.scale.setScalar(f.t > 0 ? f.s * (f.t / f.life) : 0); dot.updateMatrix(); fxMesh.setMatrixAt(i, dot.matrix); });
  fxMesh.instanceMatrix.needsUpdate = true;
}
const slash = new THREE.Mesh(new THREE.RingGeometry(0.55, 1, 40, 1, 0, PI), new THREE.MeshBasicMaterial({ transparent: true, side: THREE.DoubleSide, depthWrite: false, toneMapped: false }));
slash.visible = false; slash.rotation.order = 'YXZ'; scene.add(slash);
const blob = new THREE.Mesh(new THREE.CircleGeometry(0.6, 24), new THREE.MeshBasicMaterial({ color: 0x1b1038, transparent: true, opacity: 0.28, depthWrite: false })); blob.rotation.x = -PI / 2; scene.add(blob);
const shotGeo = new THREE.IcosahedronGeometry(0.3, 1), boltGeo = new THREE.ConeGeometry(0.1, 0.9, 6).rotateX(PI / 2);
const shots = [];
function shoot(pos, dir, speed, kind, dmg) {
  const colr = { magic: 0xd18cff, bolt: 0xffe27a, foe: 0xff5a3c }[kind];
  const m = new THREE.Mesh(kind === 'bolt' ? boltGeo : shotGeo, new THREE.MeshBasicMaterial({ color: colr, toneMapped: false })); m.position.copy(pos); m.lookAt(pos.x + dir.x, pos.y + dir.y, pos.z + dir.z);
  scene.add(m); shots.push({ m, v: dir.clone().multiplyScalar(speed), kind, dmg, t: kind === 'foe' ? 3.2 : 1.1, colr });
}
const heartShape = new THREE.Shape(); heartShape.moveTo(0, -0.5); heartShape.bezierCurveTo(-1, 0.2, -0.5, 0.8, 0, 0.35); heartShape.bezierCurveTo(0.5, 0.8, 1, 0.2, 0, -0.5);
const heartGeo = new THREE.ExtrudeGeometry(heartShape, { depth: 0.2, bevelSize: 0.06, bevelThickness: 0.06, bevelSegments: 2 }).center(), heartMat = new THREE.MeshStandardMaterial({ color: 0xff4b4b, emissive: 0xaa1010, roughness: 0.4 });
function dropHeart(x, y, z) { const m = new THREE.Mesh(heartGeo, heartMat); m.position.set(x, y, z); scene.add(m); pickups.push(m); }

// ---------- Hero: legs and upper body animate separately, so you can run and attack ----------
const loader = new GLTFLoader(), heroCache = {};
// Models are stored as text modules (see tools/pack.mjs) so they load on any host.
async function loadModel(name) {
  const text = atob((await import(`./assets/${name}.js`)).default), bytes = new Uint8Array(text.length);
  for (let i = 0; i < text.length; i++) bytes[i] = text.charCodeAt(i);
  return loader.parseAsync(bytes.buffer, '');
}
const UPPER = /^(spine|chest|head|upperarm|lowerarm|wrist|hand|elbow)/i;
function loadHero(id) {
  return heroCache[id] ??= loadModel(id).then(g => {
    const def = HEROES[id], model = g.scene, mixer = new THREE.AnimationMixer(model), act = { up: {}, low: {} };
    const gear = new Set(def.gear);
    model.traverse(o => {
      if (o.isMesh) { o.castShadow = true; o.frustumCulled = false; o.material.metalness = 0; o.material.roughness = 0.8; }
      if (/^(1H_|2H_|Mug|Spellbook|Knife|Throwable|\w+_Shield)/.test(o.name) && !o.isBone) o.visible = gear.has(o.name);
    });
    for (const c of g.animations) for (const [part, want] of [['up', true], ['low', false]]) {
      const k = new THREE.AnimationClip(c.name + part, c.duration, c.tracks.filter(t => UPPER.test(t.name) === want));
      act[part][c.name] = mixer.clipAction(k);
    }
    model.scale.setScalar(0.78);
    return { id, def, model, mixer, act, cur: {} };
  }).catch(e => { delete heroCache[id]; throw e; });
}
function anim(h, part, name, { rate = 1, once = false, fade = 0.12, again = false } = {}) {
  const a = h.act[part][name]; if (!a) return;
  if (h.cur[part] === a && !again) { a.timeScale = rate; return; }
  const old = h.cur[part]; a.reset(); a.timeScale = rate; a.setLoop(once ? THREE.LoopOnce : THREE.LoopRepeat); a.clampWhenFinished = once;
  if (old && old !== a) { a.play(); a.crossFadeFrom(old, fade); } else a.play();
  h.cur[part] = a;
}
const both = (h, n, o) => { anim(h, 'up', n, o); anim(h, 'low', n, o); };

// ---------- Game state ----------
let hero = null, mode = 'load', yaw = 0, pitch = 0.36, shake = 0, freeze = 0, time = 0, runTime = 0, stage = 0, boss = null, flag = null, toastT = 0;
const P = { p: V(), v: V(), face: PI, ground: null, coyote: 0, buffer: 0, jumps: 0, hp: 5, max: 5, safe: 0, cool: 0, swing: 0, swingLen: 1, hitDone: true, dead: 0, coins: 0, falls: 0, won: 0, spin: 0 };
const input = { x: 0, y: 0, jump: false, attack: false, look: 0 };
const camP = V(), camT = V();

function toast(t, s = 3) { $('toast').textContent = t; $('toast').classList.add('on'); toastT = s; }
const HEART = 'M12 21C2 14 1 9 3.5 5.8 6 3 10 3.5 12 7c2-3.5 6-4 8.500-1.200C23 9 22 14 12 21z';
function drawHud() {
  $('hearts').innerHTML = Array.from({ length: P.max }, (_, i) => `<svg viewBox="0 0 24 24" class="${i < P.hp ? '' : 'off'}"><path d="${HEART}"/></svg>`).join('');
  $('coinN').textContent = P.coins;
  $('boss').hidden = !(boss && boss.awake && boss.hp > 0); if (boss) $('bossHp').style.width = max(0, boss.hp / boss.full * 100) + '%';
}

function makeRobot(x, y, z, big) {
  const m = put('enemy-flying', x, y + 1, z, big ? 3.6 : 1.35), mats = [];
  m.traverse(o => { if (o.isMesh) { o.material = o.material.clone(); mats.push(o.material); } });
  const hp = big ? 46 : 4;
  return { m, mats, home: V(x, y, z), p: V(x, y + 1, z), v: V(), hp, full: hp, big, st: 'idle', t: random() * 2, r: big ? 1.9 : 0.75, flash: 0, face: 0, n: 0, awake: false, phase: random() * 6 };
}
let foes = [];
let coinMesh;
function resetWorld() {
  foes.forEach(f => scene.remove(f.m)); foes = robots.map(r => makeRobot(...r)); boss = makeRobot(-26, 17.4, -151, true); foes.push(boss);
  coins.forEach(c => c.got = false); shots.splice(0).forEach(s => scene.remove(s.m)); pickups.splice(0).forEach(m => scene.remove(m));
  blocks.forEach(b => { b.left = 5; b.m.visible = true; b.solid.off = false; });
  falling.forEach(f => { f.t = -1; f.s.off = false; f.m.position.y = f.y - 0.6; });
  if (flag) scene.remove(flag); flag = null;
  Object.assign(P, { coins: 0, falls: 0, won: 0, max: hero.def.hp, hp: hero.def.hp }); stage = 0; runTime = 0;
}
function spawn() {
  const s = STAGES[stage]; P.p.set(s.x, s.y + 0.05, s.z); P.v.set(0, 0, 0); yaw = s.yaw; P.face = yaw + PI; P.safe = 1.5; P.dead = 0; P.swing = 0; P.ground = null; P.jumps = 0; P.spin = 0;
  if (stage === 0) P.p.z = 7;
  both(hero, 'Idle', { fade: 0 }); camT.copy(P.p); camP.set(P.p.x + sin(yaw) * 8, P.p.y + 5, P.p.z + cos(yaw) * 8);
}

// ---------- Collision ----------
const inside = (s, x, z, pad) => s.r ? hypot(x - s.x, z - s.z) < s.r + pad : abs(x - s.x) < s.hx + pad && abs(z - s.z) < s.hz + pad;
function groundBelow(x, y, z) { let g = null; for (const s of solids) if (!s.off && s.top <= y + 0.4 && inside(s, x, z, 0.12) && (!g || s.top > g.top)) g = s; return g; }
function movePlayer(dt) {
  const p = P.p, v = P.v;
  if (P.ground?.move) p.add(P.ground.move);
  p.x += v.x * dt; p.z += v.z * dt;
  for (const s of solids) {
    if (s.off || p.y >= s.top - 0.35 || p.y + HEIGHT <= s.top - s.h || !inside(s, p.x, p.z, RADIUS)) continue;
    if (s.r) { const d = hypot(p.x - s.x, p.z - s.z) || 1; p.x = s.x + (p.x - s.x) / d * (s.r + RADIUS); p.z = s.z + (p.z - s.z) / d * (s.r + RADIUS); }
    else {
      const ox = s.hx + RADIUS - abs(p.x - s.x), oz = s.hz + RADIUS - abs(p.z - s.z);
      const under = p.y + HEIGHT - (s.top - s.h);
      if (v.y > 0 && under < 0.55) { p.y = s.top - s.h - HEIGHT; v.y = -1; if (s.block != null) hitBlock(blocks[s.block]); continue; }
      if (ox < oz) p.x += ox * (p.x > s.x ? 1 : -1); else p.z += oz * (p.z > s.z ? 1 : -1);
    }
  }
  const before = p.y; p.y += v.y * dt;
  const g = v.y <= 0 ? groundBelow(p.x, before, p.z) : null;
  if (g && p.y <= g.top + (P.ground ? 0.3 : 0)) {
    if (!P.ground) { if (v.y < -6) { play('land', 0.5); burst(p.x, g.top + 0.1, p.z, 8, 0xffffff, { speed: 3, up: 0.5, size: 0.28, g: 0 }); } P.squash = 0.8; }
    p.y = g.top; v.y = 0; P.ground = g; P.coyote = 0.12; P.jumps = 0;
    if (g.pad != null && falling[g.pad].t < 0) falling[g.pad].t = 0;
  } else P.ground = null;
}
function hitBlock(b) {
  if (b.left <= 0) return; b.left--; b.bump = 1; gainCoin(b.x, b.y + 1.6, b.z);
  if (!b.left) { b.m.visible = false; b.solid.off = true; play('break'); burst(b.x, b.y + 0.5, b.z, 18, [0xffd23f, 0xff8a3c], { speed: 6 }); }
}
function gainCoin(x, y, z) {
  P.coins++; play('coin', 0.55, 1 + (P.coins % 6) * 0.05); burst(x, y, z, 7, [0xffd23f, 0xfff3b0], { speed: 3, size: 0.2 });
  if (P.coins % 25 === 0 && P.hp < P.max) { P.hp++; toast('25 coins: one heart back!', 2); } drawHud();
}
function hurt(from) {
  if (P.safe > 0 || P.dead || P.won) return;
  P.hp--; P.safe = 1.4; shake = 0.5; freeze = 0.07; play('enemy_attack', 0.8); $('vignette').classList.add('hurt'); setTimeout(() => $('vignette').classList.remove('hurt'), 120);
  if (from) { const a = atan2(P.p.x - from.x, P.p.z - from.z); P.v.set(sin(a) * 9, 5, cos(a) * 9); P.ground = null; }
  burst(P.p.x, P.p.y + 1, P.p.z, 10, 0xff5a3c); if (P.hp <= 0) die(); else anim(hero, 'up', 'Hit_A', { rate: 1.8, once: true, again: true }), P.swing = 0, P.hold = 0.3; drawHud();
}
function die() { P.dead = 1.9; P.falls++; both(hero, 'Death_A', { once: true }); toast('Try again!', 1.8); }

function damage(f, n, dir) {
  if (f.hp <= 0) return; f.hp -= n; f.flash = 1; shake = max(shake, 0.18); freeze = 0.045; f.awake = true;
  f.v.x += dir.x * (f.big ? 2 : 9); f.v.z += dir.z * (f.big ? 2 : 9); play('enemy_hurt', 0.6, f.big ? 0.7 : 1);
  if (!f.big && f.st !== 'stun') { f.st = 'stun'; f.t = 0.35; }
  burst(f.p.x, f.p.y + f.r * 0.6, f.p.z, 7, [0xffffff, 0xffd23f], { speed: 5, size: 0.22 });
  if (f.hp <= 0) {
    scene.remove(f.m); play('enemy_destroy', 0.8, f.big ? 0.6 : 1); shake = f.big ? 1.2 : 0.4;
    burst(f.p.x, f.p.y + f.r * 0.6, f.p.z, f.big ? 70 : 22, [0xff5a3c, 0xffb03a, 0xffffff, 0x555566], { speed: f.big ? 12 : 6, size: f.big ? 0.8 : 0.4, life: f.big ? 1.1 : 0.6 });
    for (let i = 0; i < (f.big ? 20 : 3); i++) gainCoin(f.p.x, f.p.y + 0.6, f.p.z);
    if (f.big) { flag = put('flag', -24, 17, -150, 3); toast('The flag is free. Go grab it!', 6); }
    else if (random() < 0.45 || P.hp <= 2) dropHeart(f.p.x, (groundBelow(f.p.x, f.p.y + 1, f.p.z)?.top ?? f.p.y) + 0.8, f.p.z);
  }
  drawHud();
}
function nearestFoe(range, facing) {
  let best = null, bd = 1e9;
  for (const f of foes) { if (f.hp <= 0) continue; const dx = f.p.x - P.p.x, dz = f.p.z - P.p.z, d = hypot(dx, dz) - f.r; if (d > range || abs(f.p.y - P.p.y) > 5) continue; const off = abs(atan2(sin(atan2(dx, dz) - P.face), cos(atan2(dx, dz) - P.face))); const s = d + off * facing; if (s < bd) { bd = s; best = f; } }
  return best;
}
function attack() {
  const d = hero.def; P.cool = d.cool; P.hitDone = false; const c = hero.act.up[d.clip].getClip().duration / d.rate; P.swing = P.swingLen = c;
  const f = nearestFoe(d.shot ? 17 : d.range + 1.5, d.shot ? 3 : 1); if (f) P.face = atan2(f.p.x - P.p.x, f.p.z - P.p.z); P.aim = f;
  anim(hero, 'up', d.clip, { rate: d.rate, once: true, again: true, fade: 0.05 }); if (d.spin) P.spin = 1;
}
function strike() {
  const d = hero.def, dir = V(sin(P.face), 0, cos(P.face)); P.hitDone = true;
  if (d.shot) {
    const o = V(P.p.x + dir.x * 0.9, P.p.y + 1.05, P.p.z + dir.z * 0.9); let a = dir;
    if (P.aim && P.aim.hp > 0) a = P.aim.p.clone().add(V(0, P.aim.r * 0.6, 0)).sub(o).normalize();
    shoot(o, a, d.shot === 'bolt' ? 32 : 24, d.shot, d.dmg); play('cast', 0.4, d.shot === 'bolt' ? 1.7 : 1.1); burst(o.x, o.y, o.z, 4, d.tint, { speed: 2, size: 0.2, life: 0.25 }); return;
  }
  play('swing', 0.5, d.spin ? 0.8 : 1.4); slash.visible = true; slash.t = 1; slash.material.color.set(d.tint);
  for (const f of foes) { if (f.hp <= 0) continue; const dx = f.p.x - P.p.x, dz = f.p.z - P.p.z, h = hypot(dx, dz); const off = abs(atan2(sin(atan2(dx, dz) - P.face), cos(atan2(dx, dz) - P.face))); if (h - f.r < d.range && (off < d.arc || h < 1.2) && f.p.y - P.p.y < 3 && f.p.y - P.p.y > -2.5) damage(f, d.dmg, V(dx / h, 0, dz / h)); }
  for (const b of blocks) if (b.left > 0 && hypot(b.x - P.p.x, b.z - P.p.z) < d.range && abs(b.y - P.p.y) < 2.2) hitBlock(b);
}

// ---------- Update ----------
function updatePlayer(dt) {
  P.safe = max(0, P.safe - dt); P.cool -= dt; P.coyote -= dt; P.buffer -= dt; P.hold = max(0, (P.hold || 0) - dt);
  if (P.dead) { P.dead -= dt; P.v.x *= 0.9; P.v.z *= 0.9; P.v.y -= GRAVITY * dt; movePlayer(dt); if (P.dead <= 0) { P.hp = P.max; spawn(); drawHud(); } return; }
  const d = hero.def; let ix = P.won ? 0 : input.x, iy = P.won ? 0 : input.y; const m = min(1, hypot(ix, iy));
  const wx = -sin(yaw) * -iy + cos(yaw) * ix, wz = -cos(yaw) * -iy - sin(yaw) * ix, k = ease(P.ground ? 14 : 6, dt);
  const sp = d.speed * (P.swing > 0 && !d.shot && P.ground ? 0.6 : 1);
  P.v.x = lerp(P.v.x, wx * sp, k); P.v.z = lerp(P.v.z, wz * sp, k);
  if (m > 0.15 && P.swing <= 0) P.face = turn(P.face, atan2(wx, wz), ease(14, dt));
  if (!input.look) yaw -= ix * m * 1.25 * dt;
  P.v.y = max(-24, P.v.y - GRAVITY * dt * (P.v.y > 0 && !input.jump ? 1.7 : 1));
  if (P.buffer > 0 && !P.won && (P.coyote > 0 || P.jumps < 2)) {
    const second = P.coyote <= 0; P.jumps = second ? 2 : 1; P.v.y = JUMP * (second ? 0.95 : 1); P.buffer = 0; P.coyote = 0; P.ground = null; P.squash = 1.22; play('jump', 0.5, second ? 1.25 : 1);
    burst(P.p.x, P.p.y + 0.1, P.p.z, 8, 0xffffff, { speed: 2.5, up: 0, size: 0.3, g: 0 }); if (second) P.flip = 1;
  }
  movePlayer(dt);
  const run = hypot(P.v.x, P.v.z);
  if (input.attack && P.cool <= 0 && !P.won) attack();
  if (P.swing > 0) { P.swing -= dt; if (!P.hitDone && P.swing < P.swingLen * 0.62) strike(); }
  const base = P.won ? 'Cheer' : !P.ground && P.coyote <= 0 ? 'Jump_Idle' : m > 0.15 && run > 0.6 ? 'Running_A' : 'Idle', o = { rate: base === 'Running_A' ? clamp(run / 6, 0.5, 1.5) : 1 };
  anim(hero, 'low', base, o); if (P.swing <= 0 && !P.hold) anim(hero, 'up', base, o);
  if (P.ground && base === 'Running_A' && random() < dt * 14) burst(P.p.x, P.p.y + 0.1, P.p.z, 1, 0xf4fff0, { speed: 0.6, up: 0.8, size: 0.26, g: 0 });

  if (P.p.y < min(STAGES[stage].y, P.ground?.top ?? 99) - 13) { play('fall'); P.hp--; P.falls++; if (P.hp <= 0) P.hp = P.max; spawn(); toast('Careful up there!', 1.6); drawHud(); }
  STAGES.forEach((s, i) => { if (i > stage && hypot(P.p.x - s.x, P.p.z - s.z) < s.r && abs(P.p.y - s.y) < 2 && P.ground) { stage = i; P.hp = min(P.max, P.hp + 1); toast(s.text); play('checkpoint'); burst(P.p.x, P.p.y + 1, P.p.z, 20, [0xffd23f, 0x8dffb0, 0xffffff], { speed: 5 }); drawHud(); } });
  for (const c of coins) if (!c.got && abs(c.x - P.p.x) < 1.1 && abs(c.z - P.p.z) < 1.1 && abs(c.y - P.p.y - 0.8) < 1.4) { c.got = true; gainCoin(c.x, c.y, c.z); }
  for (let i = pickups.length; i--;) { const q = pickups[i]; q.rotation.y += dt * 3; if (P.hp < P.max && q.position.distanceTo(P.p) < 1.7) { P.hp++; play('checkpoint'); burst(q.position.x, q.position.y, q.position.z, 12, 0xff7a7a); scene.remove(q); pickups.splice(i, 1); drawHud(); } }
  if (flag && !P.won && hypot(flag.position.x - P.p.x, flag.position.z - P.p.z) < 1.8) win();
}
function updateFoes(dt) {
  for (const f of foes) {
    if (f.hp <= 0) continue;
    const dx = P.p.x - f.p.x, dz = P.p.z - f.p.z, d = hypot(dx, dz) || 1, near = f.big ? stage === 4 : d < 11 && abs(P.p.y - f.home.y) < 4 && hypot(P.p.x - f.home.x, P.p.z - f.home.z) < 14;
    f.t -= dt; f.flash = max(0, f.flash - dt * 5); const live = near && !P.dead && !P.won;
    if (live && !f.awake) { f.awake = true; drawHud(); if (f.big) { f.st = 'chase'; f.t = 2; } }
    let tx = 0, tz = 0; const rage = f.big && f.hp < f.full / 2;
    if (f.st === 'idle') { tx = (f.home.x + sin(time * 0.6 + f.phase) * 2 - f.p.x); tz = (f.home.z + cos(time * 0.5 + f.phase) * 2 - f.p.z); if (live) { f.st = 'chase'; f.t = 0.8 + random(); } }
    else if (f.st === 'chase') {
      if (!live) f.st = 'idle'; const want = f.big ? 6 : 3.2, s = (f.big ? 3.4 : 3.8) * clamp((d - want), -1, 1); tx = dx / d * s + dz / d * 1.2; tz = dz / d * s - dx / d * 1.2;
      if (f.t <= 0 && d < (f.big ? 20 : 6)) { f.n++; f.st = f.big && f.n % 2 ? 'cast' : 'wind'; f.t = f.st === 'cast' ? 0.8 : f.big ? 0.75 : 0.55; }
    } else if (f.st === 'wind') { tx = -dx / d * 1.5; tz = -dz / d * 1.5; f.flash = 0.35 + 0.35 * sin(time * 40); if (f.t <= 0) { f.st = 'dash'; f.t = f.big ? 0.75 : 0.42; f.dx = dx / d; f.dz = dz / d; play('enemy_attack', 0.35, 1.5); } }
    else if (f.st === 'dash') { const s = f.big ? 15 : 12; f.v.x = f.dx * s; f.v.z = f.dz * s; if (f.t <= 0) { f.st = 'chase'; f.t = f.big ? (rage ? 0.9 : 1.6) : 1.3 + random(); } }
    else if (f.st === 'cast') { f.flash = 0.5; if (f.t <= 0) { const n = rage ? 14 : 9, a0 = random(); for (let i = 0; i < n; i++) { const a = a0 + i / n * 2 * PI; shoot(V(f.p.x + sin(a) * 1.8, f.home.y + 0.55, f.p.z + cos(a) * 1.8), V(sin(a), 0, cos(a)), 7.5, 'foe', 1); } play('cast', 0.6, 0.6); f.st = 'chase'; f.t = rage ? 1 : 1.7; } }
    else if (f.st === 'stun') { if (f.t <= 0) { f.st = 'chase'; f.t = 0.5; } }
    if (f.st !== 'dash') { const k = ease(f.st === 'stun' ? 3 : 5, dt); f.v.x = lerp(f.v.x, tx, k); f.v.z = lerp(f.v.z, tz, k); }
    f.p.x += f.v.x * dt; f.p.z += f.v.z * dt;
    if (f.big) { const hx = f.p.x + 24, hz = f.p.z + 150, h = hypot(hx, hz); if (h > 11) { f.p.x = -24 + hx / h * 11; f.p.z = -150 + hz / h * 11; } }
    const hover = f.big ? 0.35 : f.st === 'dash' ? 0.35 : 0.8; f.p.y = lerp(f.p.y, f.home.y + hover + sin(time * 3 + f.phase) * 0.18, ease(6, dt));
    f.face = turn(f.face, live ? atan2(dx, dz) : atan2(f.v.x, f.v.z), ease(8, dt));
    f.m.position.copy(f.p); f.m.rotation.set(f.st === 'dash' ? 0.5 : f.st === 'wind' ? -0.35 : 0, f.face, sin(time * 2 + f.phase) * 0.06);
    for (const q of f.mats) { q.emissive.setRGB(1, 0.75, 0.6); q.emissiveMap = null; q.emissiveIntensity = f.flash * 0.9; }
    if (d < f.r + 0.4 && P.p.y < f.p.y + f.r * 1.2 && P.p.y + HEIGHT > f.p.y) {
      if (P.v.y < -2 && P.p.y > f.p.y + f.r * 0.45 && !f.big) { P.v.y = 8.5; P.jumps = 1; damage(f, 2, V()); } else if (f.st === 'dash' || f.big) hurt(f.p);
    }
  }
}
function updateWorld(dt) {
  for (const b of blocks) { b.bump = max(0, b.bump - dt * 5); b.m.position.y = b.y + sin(b.bump * PI) * 0.35; }
  for (const f of falling) if (f.t >= 0) {
    f.t += dt; const y = f.y - 0.6; f.m.position.y = y; f.m.rotation.z = 0;
    if (f.t < 0.65) f.m.rotation.z = sin(f.t * 60) * 0.03; else if (f.t < 3.4) { f.s.off = true; f.m.position.y = y - (f.t - 0.65) ** 2 * 14; } else { f.t = -1; f.s.off = false; }
  }
  for (const m of movers) { const a = sin(time * m.speed + m.phase), x = m.x + m.dx * a, y = m.y + m.dy * a, z = m.z + m.dz * a; m.s.move.set(x - m.s.x, y - m.s.top, z - m.s.z); m.s.x = x; m.s.top = y; m.s.z = z; m.m.position.set(x, y - 0.55, z); }
  for (let i = shots.length; i--;) {
    const s = shots[i]; s.t -= dt; s.m.position.addScaledVector(s.v, dt); const p = s.m.position; let gone = s.t <= 0;
    if (s.kind === 'foe') { if (hypot(p.x - P.p.x, p.z - P.p.z) < 0.7 && p.y > P.p.y - 0.15 && p.y < P.p.y + HEIGHT) { hurt(p); gone = true; } }
    else { for (const f of foes) if (f.hp > 0 && hypot(p.x - f.p.x, p.z - f.p.z) < f.r + 0.3 && abs(p.y - f.p.y - f.r * 0.6) < f.r + 0.7) { damage(f, s.dmg, s.v.clone().normalize()); gone = true; break; }
      if (!gone) for (const b of blocks) if (b.left && abs(p.x - b.x) < 0.9 && abs(p.z - b.z) < 0.9 && abs(p.y - b.y - 0.5) < 0.9) { hitBlock(b); gone = true; break; }
      if (!gone && s.kind === 'magic' && random() < dt * 40) burst(p.x, p.y, p.z, 1, 0xc36bff, { speed: 0.5, up: 0, size: 0.35, g: 0, life: 0.3 }); }
    if (gone) { burst(p.x, p.y, p.z, 5, s.colr, { speed: 3, size: 0.2 }); scene.remove(s.m); s.m.material.dispose(); shots.splice(i, 1); }
  }
  if (flag) { flag.rotation.y = sin(time * 2) * 0.3; if (random() < dt * 6) burst(-24 + (random() - 0.5) * 3, 18, -150 + (random() - 0.5) * 3, 1, 0xffd23f, { speed: 0.5, up: 3, g: 0, life: 1 }); }
  if (P.won) { P.won += dt; if (random() < dt * 7) burst(P.p.x + (random() - 0.5) * 9, P.p.y + 3 + random() * 4, P.p.z + (random() - 0.5) * 9, 18, [[0xffd23f, 0xffffff], [0xff5a3c, 0xffb03a], [0xc36bff, 0x8dffb0]][random() * 3 | 0], { speed: 6, g: 5, life: 0.9 }); if (P.won > 3.4 && mode === 'play') results(); }
}
function drawCoins() {
  coins.forEach((c, i) => { dot.position.set(c.x, c.y - 0.35 + sin(time * 3 + i) * 0.08, c.z); dot.rotation.set(0, time * 3 + i * 0.4, 0); dot.scale.setScalar(c.got ? 0 : 1.7); dot.updateMatrix(); coinMesh.setMatrixAt(i, dot.matrix); });
  coinMesh.instanceMatrix.needsUpdate = true;
}
function drawHero(dt) {
  const m = hero.model; P.squash = lerp(P.squash ?? 1, 1, ease(11, dt)); const s = 0.78; m.scale.set(s * (2 - P.squash), s * P.squash, s * (2 - P.squash));
  P.spin = max(0, P.spin - dt * 2.4); P.flip = max(0, (P.flip || 0) - dt * 2.3);
  m.position.copy(P.p); m.rotation.set(0, P.face + P.spin * 2 * PI + (P.flip || 0) * 2 * PI, 0);
  m.visible = P.dead || P.safe <= 0 || mode !== 'play' || sin(time * 32) > -0.4; hero.mixer.update(dt);
  const g = groundBelow(P.p.x, P.p.y, P.p.z); blob.visible = !!g; if (g) { blob.position.set(P.p.x, g.top + 0.03, P.p.z); blob.scale.setScalar(clamp(1.1 - (P.p.y - g.top) * 0.08, 0.45, 1.1)); }
  if (slash.visible) { slash.t -= dt * 5.5; const r = hero.def.range * (1.05 - slash.t * 0.25); slash.scale.set(r, r, r); slash.position.set(P.p.x, P.p.y + 0.95, P.p.z); slash.rotation.set(-PI / 2, P.face + PI + (hero.def.spin ? slash.t * 7 : (slash.t - 0.5) * 1.3), 0); slash.material.opacity = max(0, slash.t) * 0.75; slash.visible = slash.t > 0; }
}
function updateCamera(dt) {
  const tall = innerWidth < innerHeight;
  if (mode === 'menu' || mode === 'load') {
    const a = calm ? 0.3 : 0.3 + sin(time * 0.35) * 0.3, r = tall ? 5.4 : 4.6; camT.set(P.p.x, P.p.y + (tall ? 0.75 : 0.8), P.p.z); camP.set(P.p.x + sin(a + PI) * r, P.p.y + 1.7, P.p.z + cos(a + PI) * r);
    if (!hero) { camT.set(0, 3, -6); camP.set(-14, 11, 24); }
  } else {
    pitch = clamp(pitch, 0.08, 1.1); let dist = (tall ? 8.8 : 8) + (stage === 4 && boss?.hp > 0 ? 2.5 : 0); if (P.won) { dist = 5; yaw += dt * 0.5; }
    camT.x = lerp(camT.x, P.p.x, ease(12, dt)); camT.z = lerp(camT.z, P.p.z, ease(12, dt)); camT.y = lerp(camT.y, P.p.y + 1.35, ease(P.ground ? 8 : 5, dt));
    const dx = sin(yaw) * cos(pitch), dy = sin(pitch), dz = cos(yaw) * cos(pitch); let free = dist;
    for (let t = 1.2; t < dist; t += 0.35) { const x = camT.x + dx * t, y = camT.y + dy * t, z = camT.z + dz * t; if (solids.some(s => !s.off && !s.r && s.h > 1.2 && y < s.top + 0.1 && y > s.top - s.h && inside(s, x, z, 0.25))) { free = max(1.6, t - 0.4); break; } }
    P.zoom = lerp(P.zoom ?? dist, free, ease(free < (P.zoom ?? dist) ? 16 : 4, dt)); camP.set(camT.x + dx * P.zoom, camT.y + dy * P.zoom, camT.z + dz * P.zoom);
  }
  camera.position.copy(camP); shake = max(0, shake - dt * 2); if (shake && !calm) { camera.position.x += (random() - 0.5) * shake * 0.5; camera.position.y += (random() - 0.5) * shake * 0.5; }
  camera.lookAt(camT); sky.position.copy(camera.position);
  sun.target.position.copy(P.p); sun.position.copy(P.p).addScaledVector(mode === 'menu' ? MENU_SUN : SUN, 55);
}

// ---------- Menus ----------
function show(id) { for (const k of ['menu', 'hud', 'panel']) $(k).hidden = k !== id && !(id === 'panel' && k === 'hud'); }
function menu() { mode = 'menu'; show('menu'); stage = 0; P.safe = 0; P.won = 0; P.p.set(0, 0, 7); P.face = PI; P.v.set(0, 0, 0); P.zoom = undefined; $('toast').classList.remove('on'); both(hero, 'Idle'); }
let picking = 0;
async function choose(id) {
  const my = ++picking; [...$('heroes').children].forEach(b => b.setAttribute('aria-pressed', b.dataset.id === id)); $('blurb').textContent = HEROES[id].blurb;
  $('play').disabled = true; let h; try { h = await loadHero(id); } catch { $('blurb').textContent = 'That hero did not load. Check your connection and tap again.'; $('play').disabled = !hero; return; }
  if (my !== picking) return;
  if (hero) scene.remove(hero.model); hero = h; scene.add(h.model); h.mixer.stopAllAction(); h.cur = {}; both(h, 'Idle', { fade: 0 });
  if (mode === 'menu') { anim(h, 'up', h.def.clip, { rate: 1.1, once: true }); clearTimeout(choose.t); choose.t = setTimeout(() => mode === 'menu' && hero === h && both(h, 'Idle', { fade: 0.25 }), 900); }
  $('play').disabled = false;
}
function begin() { startAudio(); clearTimeout(choose.t); resetWorld(); mode = 'play'; show('hud'); spawn(); drawHud(); toast(STAGES[0].text, 4); }
function panel(title, text, main, onMain) { show('panel'); $('pTitle').textContent = title; $('pText').textContent = text; $('pMain').textContent = main; $('pMain').onclick = onMain; }
function pause() { if (mode !== 'play' || P.won) return; mode = 'pause'; release(); panel('Paused', 'Left side: move. Drag on the right: look around.\nTap jump twice for a double jump.\n\nKeyboard: WASD, Space, J to attack, Q and E to turn.', 'Keep playing', () => { mode = 'play'; show('hud'); startAudio(); }); }
function win() { P.won = 0.01; runTime = runTime | 0; P.face = yaw; both(hero, 'Cheer'); toast('You raised the sky flag!', 3); play('checkpoint', 0.9, 0.8); }
function results() {
  mode = 'done'; const total = coins.length, fmt = t => `${t / 60 | 0}:${String(t % 60).padStart(2, '0')}`; let best = runTime, fresh = true;
  try { const b = +localStorage.getItem('skyflag-best'); if (b && b <= runTime) { best = b; fresh = false; } else localStorage.setItem('skyflag-best', runTime); } catch {}
  panel('You did it!', `Time ${fmt(runTime)}${fresh ? ' (new best!)' : `, best ${fmt(best)}`}\nCoins ${P.coins}\nIsland coins found ${coins.filter(c => c.got).length} of ${total}\nFalls ${P.falls}`, 'Play again', begin);
}

// ---------- Controls ----------
const stick = $('stick'), nub = stick.firstElementChild, touches = new Map(), keys = new Set();
function release() { input.x = input.y = 0; input.jump = input.attack = false; input.look = 0; touches.clear(); keys.clear(); nub.style.transform = ''; stick.style.cssText = ''; for (const b of ['jump', 'attack']) $(b).classList.remove('on'); }
const view = $('view');
view.addEventListener('pointerdown', e => {
  if (mode !== 'play') return; view.setPointerCapture?.(e.pointerId);
  const move = e.pointerType !== 'mouse' && e.clientX < innerWidth * 0.5 && ![...touches.values()].some(t => t.move);
  touches.set(e.pointerId, { move, x: e.clientX, y: e.clientY }); if (move) stick.style.cssText = `left:${e.clientX - 62}px;top:${e.clientY - 62}px;bottom:auto`; else input.look++;
});
view.addEventListener('pointermove', e => {
  const t = touches.get(e.pointerId); if (!t) return;
  if (t.move) { let x = e.clientX - t.x, y = e.clientY - t.y; const l = hypot(x, y), k = l > 50 ? 50 / l : 1; x *= k; y *= k; nub.style.transform = `translate(${x}px,${y}px)`; const f = hypot(x, y) < 7 ? 0 : 1 / 50; input.x = x * f; input.y = y * f; }
  else { yaw -= (e.clientX - t.x) * 0.0065; pitch += (e.clientY - t.y) * 0.004; t.x = e.clientX; t.y = e.clientY; }
});
const lift = e => { const t = touches.get(e.pointerId); if (!t) return; touches.delete(e.pointerId); if (t.move) { input.x = input.y = 0; nub.style.transform = ''; stick.style.cssText = ''; } else input.look = max(0, input.look - 1); };
view.addEventListener('pointerup', lift); view.addEventListener('pointercancel', lift);
for (const id of ['jump', 'attack']) {
  const b = $(id), up = () => { input[id] = false; b.classList.remove('on'); };
  b.addEventListener('pointerdown', e => { e.preventDefault(); b.setPointerCapture?.(e.pointerId); input[id] = true; b.classList.add('on'); if (id === 'jump') P.buffer = 0.14; });
  b.addEventListener('pointerup', up); b.addEventListener('pointercancel', up);
}
function readKeys() { const k = (...c) => c.some(x => keys.has(x)) ? 1 : 0; if ([...touches.values()].some(t => t.move)) return; const x = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'), y = k('KeyS', 'ArrowDown') - k('KeyW', 'ArrowUp'), l = hypot(x, y) || 1; input.x = x / l; input.y = y / l; }
addEventListener('keydown', e => {
  if (e.code === 'Escape') { mode === 'play' ? pause() : mode === 'pause' && $('pMain').click(); return; }
  if (mode !== 'play') return; if (/Space|Arrow/.test(e.code)) e.preventDefault(); if (e.repeat) return;
  keys.add(e.code); if (e.code === 'Space') { P.buffer = 0.14; input.jump = true; } if (/KeyJ|Enter/.test(e.code)) input.attack = true; readKeys();
});
addEventListener('keyup', e => { if (mode !== 'play') return; keys.delete(e.code); if (e.code === 'Space') input.jump = false; if (/KeyJ|Enter/.test(e.code)) input.attack = false; readKeys(); });
addEventListener('contextmenu', e => e.preventDefault());
document.addEventListener('visibilitychange', () => { if (document.hidden) { pause(); audio.ctx?.suspend(); } else if (mode !== 'pause') audio.ctx?.resume(); });
$('pause').onclick = pause; $('play').onclick = begin; $('pAlt').onclick = menu;

// ---------- Main loop ----------
let last = performance.now(), slow = 0, frames = 0;
function step(dt) {
  time += dt;
  if (mode === 'play') {
    if (!P.won) runTime += dt; if (keys.has('KeyQ')) yaw += dt * 2; if (keys.has('KeyE')) yaw -= dt * 2;
    if (toastT > 0 && (toastT -= dt) <= 0) $('toast').classList.remove('on');
    if (freeze > 0) freeze -= dt; else { updateWorld(dt); updatePlayer(dt); updateFoes(dt); drawHero(dt); }
  } else if (hero && mode === 'menu') { drawHero(dt); }
  updateFx(dt); if (coinMesh) drawCoins(); updateCamera(dt);
}
function frame(now) {
  requestAnimationFrame(frame); const real = (now - last) / 1000; last = now; if (mode === 'pause' || mode === 'done') return;
  const dt = min(real, 0.05), n = Math.ceil(dt / 0.0175) || 1; for (let i = 0; i < n; i++) step(dt / n); renderer.render(scene, camera);
  if (mode === 'play' && real < 0.5) { frames++; slow += real; if (frames === 60) { if (slow / 60 > 0.027 && quality > 0.8) { quality = max(0.8, quality * 0.8); resize(); } frames = slow = 0; } } // keep it smooth on weaker phones
}

async function boot() {
  self.createImageBitmap = undefined; // makes the loader use plain <img>, which works in every browser frame
  let part = { w: 0, h: 0 }; const bar = () => $('bar').style.width = 4 + (part.w + part.h) * 48 + '%';
  const file = await loadModel('world'); part.w = 1; bar();
  file.scene.traverse(o => { if (o.isMesh) { o.castShadow = o.receiveShadow = true; o.material.metalness = 0; o.material.roughness = 0.85; } });
  for (const c of [...file.scene.children]) { const n = c.name.replace(/^prop:?/, ''); c.position.set(0, 0, 0); props[n] = c; }
  buildWorld();
  let g; props.coin.traverse(o => o.isMesh && (g = o)); coinMesh = new THREE.InstancedMesh(g.geometry, g.material, coins.length); coinMesh.frustumCulled = false; coinMesh.castShadow = true; scene.add(coinMesh);
  $('heroes').innerHTML = Object.entries(HEROES).map(([id, h]) => `<button data-id="${id}" aria-pressed="false">${h.name}</button>`).join('');
  $('heroes').onclick = e => { const b = e.target.closest('button'); if (b) { startAudio(); play('ui', 0.5); choose(b.dataset.id); } };
  await choose('Knight'); part.h = 1; bar(); if (!hero) throw Error('hero');
  $('loading').hidden = true; $('pick').hidden = false; menu();
  (async () => { for (const id in HEROES) await loadHero(id).catch(() => {}); })();
}
window.game = { P, input, STAGES, solids, foes: () => foes, step, warp: i => { stage = i; spawn(); }, get mode() { return mode; }, get yaw() { return yaw; }, set yaw(v) { yaw = v; } };
requestAnimationFrame(frame);
boot().catch(e => { console.error(e); $('loadTxt').textContent = 'The game could not load. Check your connection and reload the page.'; });
