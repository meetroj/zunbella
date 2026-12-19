import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/loaders/GLTFLoader.js';

// photo: start from the camera recovered from the product photo; az: starting angle otherwise.
const MODELS = { luxury: { url: 'assets/models/luxury-suv.glb', photo: true }, offroad: { url: 'assets/models/offroad-suv.glb', az: .82 }, sports: { url: 'assets/models/sports-car.glb', az: .78 }, crawler: { url: 'assets/models/rock-crawler.glb', az: -1.12, r: .74, y: .052, z: -.092, contact: .35 } };
const query = new URLSearchParams(location.search);   // ?car=crawler&doors=closed&smoke=off&view=rear&bare=1
const $ = id => document.getElementById(id);
const canvas = $('view');
if (query.has('bare')) document.body.className = 'bare';

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: query.has('bare') });
renderer.setPixelRatio(Math.min(2, Math.max(1.5, devicePixelRatio)));   // a little supersampling keeps thin panel gaps smooth
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
scene.background = new THREE.Color('#e4dfd9');

// The room the paint and chrome reflect: pale walls, neutral table, window light.
function room() {
  const s = new THREE.Scene();
  const add = (color, power, size, at) => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(...size), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power) }));
    m.position.set(...at); s.add(m); m.lookAt(0, 0, 0); return m;
  };
  const shell = new THREE.Mesh(new THREE.SphereGeometry(30, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, vertexShader: 'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: 'varying vec3 p;void main(){float a=atan(p.x,p.z);vec3 table=mix(vec3(.085,.080,.076),vec3(.26,.240,.222),smoothstep(-.03,-.75,p.y));float panes=.55+.45*smoothstep(-.2,.2,sin(a*2.+.9));float band=1.-smoothstep(.16,.50,p.y);vec3 wall=mix(vec3(.13,.125,.12),vec3(1.05,1.0,.94)*panes,band);gl_FragColor=vec4(mix(table,wall,smoothstep(-.02,.03,p.y)),1.);}' }));
  s.add(shell);
  add('#fff4e6', 10, [9, 5, .1], [-13, 13, 5]);     // window, camera left
  add('#fff8f0', 9, [1.6, 16, .1], [5, 20, 0]);     // overhead strips draw clean lines along the shoulders
  add('#fff8f0', 7, [1.2, 16, .1], [-7, 19, -2]);
  add('#fff6ec', 6, [1.2, 9, .1], [-9, 5, 17]);     // tall slits for the flanks and chrome
  add('#fff6ec', 5, [1.4, 8, .1], [13, 5, 14]);
  add('#fff6ec', 4, [7, 1.2, .1], [-18, 7, -7]);
  add('#fff3e4', 4, [9, 2, .1], [2, 10, -17]);
  for (const x of [-18, 18]) { add('#ffffff', 3.2, [22, 1.5, .1], [x, 4.6, 1]); add('#f2f6ff', 1.5, [20, .5, .1], [x, 1.5, -1]); }   // long side panels: one clean line down each flank
  return s;
}
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(room(), .012).texture;

const sun = new THREE.DirectionalLight('#fff3e4', 2.5);
sun.position.set(-.35, .7, .12);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048); sun.shadow.radius = 9; sun.shadow.bias = -.0004; sun.shadow.normalBias = .0006;
Object.assign(sun.shadow.camera, { left: -.22, right: .22, top: .22, bottom: -.22, near: .1, far: 1.6 });
sun.target.position.set(0, 0, -.07);
scene.add(sun, sun.target, new THREE.HemisphereLight('#fffaf4', '#a79a8e', .6));
const table = new THREE.Mesh(new THREE.CircleGeometry(3, 64).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ color: '#8c8178', roughness: .62, envMapIntensity: .9 }));
table.receiveShadow = true; scene.add(table);
scene.fog = new THREE.Fog('#e4dfd9', .55, 1.6);
// Contact shadow under the body.
const cs = document.createElement('canvas'); cs.width = cs.height = 128;
const cg = cs.getContext('2d'), gr = cg.createRadialGradient(64, 64, 8, 64, 64, 64); gr.addColorStop(0, 'rgba(14,12,11,.80)'); gr.addColorStop(.55, 'rgba(14,12,11,.48)'); gr.addColorStop(1, 'rgba(14,12,11,0)'); cg.fillStyle = gr; cg.fillRect(0, 0, 128, 128);
const contact = new THREE.Mesh(new THREE.PlaneGeometry(.112, .25).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cs), transparent: true, depthWrite: false })); contact.position.y = .0003; scene.add(contact);

// Orbit camera. The default framing is the camera recovered from the product photo.
const camera = new THREE.PerspectiveCamera(20.3456, 1, .02, 8);
const PHOTO = { pos: [-.34387, .13915, .45801], x: [.82704, -.03337, .56115], y: [.12503, .98415, -.12574], z: [-.54806, .17416, .81811] };
const target = new THREE.Vector3(0, .036, -.072);
const VIEWS = { front: [0, .10], rear: [180, .12], left: [90, .06], right: [-90, .06], top: [180, 1.5], frontleft: [38, .2], rearleft: [142, .2], rearright: [-142, .2], detail: [-30, .12] };
const orbit = { az: -.6, el: .24, r: .56 };
let name = query.get('car') in MODELS ? query.get('car') : 'luxury';
let exact = !query.get('view');
function home() { exact = !!MODELS[name].photo; Object.assign(orbit, { az: MODELS[name].az ?? -.6, el: .24, r: MODELS[name].r ?? .62 }); target.y = MODELS[name].y ?? .036; target.z = MODELS[name].z ?? -.072; }
const still = !exact; home(); exact = exact && !still;
if (!exact) { const [a, e] = VIEWS[query.get('view')] || VIEWS.front; orbit.az = a * Math.PI / 180; orbit.el = e; }
for (const k of ['az', 'el', 'r']) if (query.has(k)) { orbit[k] = +query.get(k); exact = false; }

function place() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false); camera.aspect = w / h;
  camera.fov = w < h ? 2 * Math.atan(Math.tan(Math.PI * 20.3456 / 360) * h / w) * 180 / Math.PI : 20.3456;   // keep the car's width in frame on phones
  if (exact) {
    const b = new THREE.Matrix4().makeBasis(...['x', 'y', 'z'].map(k => new THREE.Vector3(...PHOTO[k])));
    camera.position.set(...PHOTO.pos); camera.quaternion.setFromRotationMatrix(b);
  } else {
    const c = Math.cos(orbit.el);
    camera.position.set(Math.sin(orbit.az) * c, Math.sin(orbit.el), Math.cos(orbit.az) * c).multiplyScalar(orbit.r).add(target); camera.lookAt(target);
  }
  camera.updateProjectionMatrix();
  scene.fog.near = camera.position.distanceTo(target) + .05; scene.fog.far = scene.fog.near + 1.05;      // haze only beyond the toy
}
function takeOver() {                                  // continue smoothly from the photo framing
  if (!exact) return;
  exact = false; const d = camera.position.clone().sub(target); orbit.r = d.length(); orbit.el = Math.asin(d.y / orbit.r); orbit.az = Math.atan2(d.x, d.z);
}
const turn = (dx, dy) => { takeOver(); orbit.az -= dx; orbit.el = Math.min(1.52, Math.max(.02, orbit.el + dy)); draw(); };
const zoom = k => { takeOver(); orbit.r = Math.min(1.1, Math.max(.2, orbit.r * k)); draw(); };

let queued = false, spinning = false, last = 0;
function draw() { if (!queued) { queued = true; requestAnimationFrame(frame); } }
function frame(t) {
  queued = false;
  const dt = Math.min(.05, (t - last) / 1000);
  if (spinning) { takeOver(); orbit.az += dt * .5; draw(); }
  if (car?.outlet) { smoke.update(t / 1000); if (smoke.alive(t / 1000)) draw(); }
  if (car) { car.mixer.update(dt); if (Object.values(car.doors).some(d => d.isRunning())) draw(); }
  last = t; place(); renderer.render(scene, camera);
}

const pointers = new Map(); let pinch = 0;
canvas.addEventListener('pointerdown', e => { canvas.setPointerCapture(e.pointerId); pointers.set(e.pointerId, e); pinch = 0; });
canvas.addEventListener('pointermove', e => {
  const was = pointers.get(e.pointerId); if (!was) return; pointers.set(e.pointerId, e);
  if (pointers.size === 1) turn((e.clientX - was.clientX) * .008, (e.clientY - was.clientY) * .006);
  else { const [a, b] = [...pointers.values()], d = Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY); if (pinch) zoom(pinch / d); pinch = d; }
});
for (const k of ['pointerup', 'pointercancel']) canvas.addEventListener(k, e => { pointers.delete(e.pointerId); pinch = 0; });
canvas.addEventListener('wheel', e => { e.preventDefault(); zoom(Math.exp(e.deltaY * .001)); }, { passive: false });
canvas.addEventListener('keydown', e => {
  const act = { ArrowLeft: () => turn(-.12, 0), ArrowRight: () => turn(.12, 0), ArrowUp: () => turn(0, .08), ArrowDown: () => turn(0, -.08), '+': () => zoom(.9), '=': () => zoom(.9), '-': () => zoom(1.1) }[e.key];
  if (act) { e.preventDefault(); act(); }
});

// Coloured smoke for cars whose GLB has a `SmokeOutlet` node. Each puff's whole path is a function of its age, so the
// shader needs no per-frame data: switching off simply stops new puffs and lets the existing ones drift away.
const smoke = (() => {
  const COUNT = 420, LIFE = 2.4, seed = new Float32Array(COUNT * 4);
  for (let i = 0; i < COUNT; i++) { seed[i * 4] = i / COUNT; for (let j = 1; j < 4; j++) seed[i * 4 + j] = Math.random(); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(COUNT * 3), 3));
  geometry.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
  // on/off times of the current burst (x, y) and the one before it (z, w)
  const uniforms = { now: { value: 0 }, burst: { value: new THREE.Vector4(1e9, 1e9, 1e9, 1e9) }, scale: { value: 1 } };
  const material = new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false,
    vertexShader: `attribute vec4 seed; uniform float now, scale; uniform vec4 burst; varying float age, spin, show;
      void main() {
        float clock = now / ${LIFE.toFixed(1)} + seed.x; age = fract(clock); float born = now - age * ${LIFE.toFixed(1)}; float n = floor(clock);
        show = (born > burst.x && born < burst.y) || (born > burst.z && born < burst.w) ? 1. : 0.;
        float a = fract(seed.y + n * .618) * 6.2832, s = sqrt(fract(seed.z + n * .414)), far = 1. - pow(1. - age, 1.5), w = .0012 + .019 * pow(far, 1.15);
        vec3 p = vec3(.004, .014, -.168) * far + vec3(0., .062, 0.) * far * far;      // a jet out of the back that lifts as it slows
        p += vec3(cos(a), sin(a), .6 * sin(a + 2.)) * s * w + vec3(sin(now * 2.1 + far * 11.), sin(now * 1.7 + far * 9. + 2.), cos(now * 1.9 + far * 10.)) * .0062 * far * far;
        spin = a + age * (seed.w - .5) * 4.; vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v;
        gl_PointSize = show * scale * (.0042 + .030 * pow(far, .95)) * (.65 + .7 * seed.w) / -v.z;
      }`,
    fragmentShader: `varying float age, spin, show;
      float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        if (show < .5) discard; vec2 q = gl_PointCoord - .5; float r = length(q) * 2.; q = mat2(cos(spin), -sin(spin), sin(spin), cos(spin)) * q;
        float puff = smoothstep(1., .15, r + (noise(q * 6. + spin * 3.) - .5) * .7 + (noise(q * 13. + spin) - .5) * .35);
        float a = puff * smoothstep(0., .03, age) * pow(1. - age, 1.25) * mix(.62, .20, smoothstep(.10, .85, age)); if (a < .004) discard;
        // bright blue core, deeper blue as it thins, then plain grey-white vapour curling off the edges
        float curl = smoothstep(.45, 1., r) * smoothstep(.12, .45, age); vec3 blue = mix(vec3(.0, .36, 1.), vec3(.03, .20, .62), smoothstep(.25, .7, age));
        gl_FragColor = vec4(mix(blue, vec3(.56, .60, .66), max(curl * .8, smoothstep(.38, .74, age))) * (.80 + .34 * noise(q * 5. + 7.)), a);
        #include <colorspace_fragment>
      }` });
  const points = new THREE.Points(geometry, material); points.frustumCulled = false; points.renderOrder = 10; points.visible = false; scene.add(points);
  let on = false, stopped = -1e9; const b = uniforms.burst.value;
  return {
    points, get on() { return on; },
    set(value, now, settled) {                          // settled: show a full plume at once instead of building up
      if (value === on) return; on = value;
      if (on) { b.set(settled ? now - LIFE * 2 : now, 1e9, b.x, b.y); } else { b.y = now; stopped = now; }
    },
    update(now) { uniforms.now.value = now; uniforms.scale.value = renderer.domElement.height / (2 * Math.tan(camera.fov * Math.PI / 360)); },
    alive: now => on || now - stopped < LIFE,
  };
})();
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
function puff(on, settled) { smoke.set(on, performance.now() / 1000, settled); label(); draw(); }

// Every door (and the sports car's engine cover) has its own opening clip in the GLB, named after its node.
const cars = {}; let car;                               // loaded cars by name, and the one on show
const isOpen = d => d.timeScale > 0;
function swing(d, open) { d.timeScale = open ? 1 : -1; d.paused = false; d.enabled = true; d.play(); draw(); }
function label() {
  const any = !!car && Object.values(car.doors).some(isOpen);
  $('door').hidden = !!car && !Object.keys(car.doors).length; $('smoke').hidden = !car?.outlet;
  $('smoke').setAttribute('aria-pressed', smoke.on); $('smoke').textContent = smoke.on ? 'Smoke on' : 'Smoke off';
  $('door').disabled = !car; $('door').setAttribute('aria-pressed', any); $('door').textContent = any ? 'Close all' : 'Open all';
  for (const b of document.querySelectorAll('[data-car]')) b.setAttribute('aria-pressed', b.dataset.car === name);
}
async function load(which) {
  const g = await new GLTFLoader().loadAsync(MODELS[which].url);
  const it = { scene: g.scene, mixer: new THREE.AnimationMixer(g.scene), doors: {} };
  g.scene.traverse(o => { if (o.isMesh) { o.castShadow = !o.material.transparent; o.receiveShadow = true; for (const k of ['map', 'normalMap', 'roughnessMap']) if (o.material[k]) o.material[k].anisotropy = 8; } });
  const open = query.get('doors') !== 'closed';
  for (const clip of g.animations) if (clip.name !== 'AllDoors') {
    const d = it.doors[clip.name] = it.mixer.clipAction(clip); d.loop = THREE.LoopOnce; d.clampWhenFinished = true; d.timeScale = open ? 1 : -1; d.play();
    d.time = open ? clip.duration : 0;                  // start settled, not mid-swing
  }
  it.outlet = g.scene.getObjectByName('SmokeOutlet');
  const box = new THREE.Box3().setFromObject(g.scene.getObjectByName('Body'));
  it.length = box.max.z - box.min.z; it.middle = (box.max.z + box.min.z) / 2;
  it.mixer.update(0); g.scene.visible = false; scene.add(g.scene); return it;
}
async function show(which) {
  name = which; smoke.points.visible = false; if (car) car.scene.visible = false; car = null; label(); delete document.documentElement.dataset.ready;
  if (!cars[which]) $('note').textContent = 'Loading the toy…';
  draw();
  try {
    const it = await (cars[which] ??= load(which));
    if (name !== which) return;                         // another car was picked while this one loaded
    car = it; car.scene.visible = true; contact.scale.z = it.length / .22; contact.material.opacity = MODELS[which].contact ?? 1; contact.position.z = it.middle;
    if (car.outlet) { car.outlet.getWorldPosition(smoke.points.position); smoke.points.visible = true; if (!smoke.on && car.puffed === undefined) puff(query.get('smoke') !== 'off' && !calm, true); car.puffed = true; } $('note').textContent = ''; document.documentElement.dataset.ready = which;
  } catch (err) { delete cars[which]; console.error(err); if (name === which) $('note').textContent = 'The 3D model could not be loaded. Check your connection and refresh.'; }
  label(); draw();
}
for (const b of document.querySelectorAll('[data-car]')) b.onclick = () => { if (b.dataset.car !== name) { name = b.dataset.car; home(); show(name); } };
$('door').onclick = () => { const all = Object.values(car.doors), open = !all.some(isOpen); for (const d of all) swing(d, open); label(); };
// Click or tap a single door or cover to swing just that one.
let press;
canvas.addEventListener('pointerdown', e => { press = [e.clientX, e.clientY]; });
canvas.addEventListener('click', e => {
  if (!car || !press || Math.hypot(e.clientX - press[0], e.clientY - press[1]) > 6) return;
  const ray = new THREE.Raycaster(); ray.setFromCamera(new THREE.Vector2(e.clientX / innerWidth * 2 - 1, 1 - e.clientY / innerHeight * 2), camera);
  let o = ray.intersectObject(car.scene, true)[0]?.object;
  for (let p = o; p; p = p.parent) if (p.name.startsWith('Smoke')) { puff(!smoke.on); return; }      // the module on the toy is a switch too
  while (o && !car.doors[o.name]) o = o.parent;
  if (o) { const d = car.doors[o.name]; swing(d, !isOpen(d)); label(); }
});
$('smoke').onclick = () => puff(!smoke.on);
$('spin').onclick = () => { spinning = !spinning; $('spin').setAttribute('aria-pressed', spinning); draw(); };
$('reset').onclick = () => { home(); spinning = false; $('spin').setAttribute('aria-pressed', false); draw(); };
addEventListener('resize', draw);
show(name);
