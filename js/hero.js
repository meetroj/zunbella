// Hero: four toy cars on round blocks, standing inside the hero photo. The blocks swap places every few seconds.
// Hovering a toy turns it slowly and opens its doors; dragging turns it by hand. Let go and it turns back to face the front, doors shut.
// Scrolling takes the toy in front somewhere else: its base sinks to the floor, the toy drives down to fresh floor below the photo with
// the view travelling along, a new base lifts it there, the rest of the set blurs and slides away upwards,
// and that toy's details fill in on the right. Scroll on: the base sinks again, the toy drives off to the left and "Shop by age" follows it in.
// Then the same toy comes back from the right and follows a winding road past a little scene for each of three kinds of toy.
// After the last one the road winds off the left edge of the picture in an S; the toy follows it, and comes back in along it with the "About us" flag on its back.
// The 3D view stays pinned while the page scrolls underneath.
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/loaders/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/libs/meshopt_decoder.module.js';
import Lenis from '../vendor/lenis/lenis.js';

const hero = document.querySelector('.hero'), pin = hero.querySelector('.hero-pin'), stage = pin.querySelector('.hero-stage');   // the 3D fills the stage; text sits on top
const ages = pin.querySelector('.ages'), kinds = [...pin.querySelectorAll('.kinds article')];   // one article per stop on the road, in order
const panels = Object.fromEntries([...pin.querySelectorAll('.toy-details')].map(el => [el.dataset.model, el]));
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;

// ---- timing (seconds) ----
const HOLD = 3.5, MOVE = 2.8;                                // rest in place, then glide to the next place
const SPIN = .6;                                             // hover spin, radians per second
const DOORS = .5;                                            // door speed: 1 is the speed the model was animated at
const FACING = -32;                                          // every car shows its front, turned this many degrees to show a side too
const DRAG = .011;                                           // radians per pixel dragged

// ---- the scroll story, measured in screen heights scrolled ----
// The front toy comes forward from `start`, over `enter`. From `leave`, over `exit`, it drives off and the age heading follows; the cards
// fill in between `cards` and `filled`. `length` (set below) is the total scroll. The gaps are time to read.
const STORY = { start: .05, enter: .9, leave: 1.35, exit: .95, cards: 2.1, filled: 2.85, };
// The road: the first scene, the road and the toy arrive together from `start`, over `enter` (already `from` a stop away), then takes `step` to reach each next stop (there are as many as articles in .kinds).
// view: how far down the view stays (share of `pan`). Metres: gap between stops, z of the road and how far it bends, its width, and z of the scenes.
// size, scenes: how big the toy and the scenes are.
const ROAD = { start: 3.2, enter: .7, from: -.3, step: .98, view: .47, gap: 1.4, z: .93, bend: 0, width: .17, side: 1.3, size: .62, scenes: .88 };
// "About us": `turn` after the last stop the view glides on (over `glide`) to where the road bends down, the toy drives out of the picture (over
// `out`), and then comes back out of the bend with the flag (over `back`).
const END = kinds.length - 1, LAST = ROAD.start + ROAD.enter + ROAD.step * END, ABOUT = { turn: .1, glide: .75, out: .95, back: 1 };
STORY.length = LAST + ABOUT.turn + ABOUT.out + ABOUT.back + .5;
// Where it ends up. x: share of the screen width; z: distance from the camera; pan: how far the view travels down, in photo pixels.
const FEATURE = { wide: { x: .27, z: .7, size: .86, h: .014, pan: 385 }, tall: { x: .5, z: .72, size: .86, h: .012, pan: 385 } };
const BLUR = 7;                                              // how soft the rest of the set gets, in screen pixels

// ---- the photo's camera, in photo pixels ----
const PHOTO = { w: 1668, h: 943, x: 834, horizon: 320, focal: 2500 };
const EYE = .245;                                            // camera height above the photo's floor, metres
const degrees = Math.PI / 180;

// Each block keeps its own car. `place` is where it starts: 0 front, 1 left, 2 back, 3 right; they come to the front in the order 0, 3, 2, 1. scale: car size on its stand.
const BLOCKS = [
  { model: 'offroad-suv', place: 2, color: '#efe4d8' },
  { model: 'luxury-suv', place: 0, color: '#efe4d8' },
  { model: 'rock-crawler', place: 1, scale: .84, color: '#efe4d8' },
  { model: 'sports-car', place: 3, color: '#efe4d8' },
];
const RADIUS = .118, DEPTH = .22;                            // block radius, and how much of it can rise out of the floor
// The oval the blocks travel on, metres: centre x/z, half width/depth, and the angle of the front place.
const WIDE = { x: .075, z: 1.39, a: .285, b: .235, from: -15 }, TALL = { x: 0, z: 1.365, a: 0, b: .275, from: -45 };
const FRONT = { z: 1.16, h: .011 }, BACK = { z: 1.62, h: .040 };   // thin disc in front, a little taller at the back

// ---- renderer ----
let renderer;
try { renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); }
catch (error) {                                              // no WebGL: show the plain photo and stop here
  console.warn('3D is unavailable, showing the photo only.', error);
  for (const el of [ages, pin.querySelector('.kinds'), pin.querySelector('.about')]) { el.classList.add('plain'); el.inert = false; hero.append(el); } kinds.forEach(el => { el.inert = false; });   // without the scroll story it is a normal section below
  window.ZunbellaLoader?.ready(); await new Promise(() => {});
}
hero.style.height = `calc(100svh * ${1 + STORY.length})`;     // the page is as long as the story
history.scrollRestoration = 'manual'; scrollTo(0, 0);        // always start at the top, behind the loading screen
const lenis = new Lenis({ autoRaf: false, lerp: .1, smoothWheel: true, syncTouch: false, anchors: true });   // stepped by frame(), so page and 3D move together
lenis.stop();
let quality = Math.min(devicePixelRatio, 1.5);
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;                // the filtered type that honours shadow.radius
renderer.shadowMap.autoUpdate = false;                       // redrawn only while something moves
renderer.localClippingEnabled = true;
const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera();
camera.position.y = EYE;

// What the paint and chrome reflect: this set. Cream walls, sand floor, window light on the left, the orange and green arches on the right.
function surroundings() {
  const s = new THREE.Scene();
  s.add(new THREE.Mesh(new THREE.SphereGeometry(30, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide,
    vertexShader: 'varying vec3 p; void main() { p = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: `varying vec3 p; void main() {
      float a = atan(p.x, p.z), panes = .5 + .5 * smoothstep(-.2, .2, sin(a * 2. + .9));
      vec3 ground = mix(vec3(.15, .135, .122), vec3(.36, .31, .27), smoothstep(-.03, -.75, p.y));
      vec3 wall = mix(vec3(.14, .135, .13), vec3(1.08, 1.02, .95) * panes, 1. - smoothstep(.16, .55, p.y));
      gl_FragColor = vec4(mix(ground, wall, smoothstep(-.02, .03, p.y)), 1.); }` })));
  const panel = (color, power, size, at) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(...size), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide, color: new THREE.Color(color).multiplyScalar(power) }));
    m.position.set(...at); m.lookAt(0, 0, 0); s.add(m);
  };
  panel('#fff1de', 10, [9, 5], [-14, 13, 5]);                // window, left
  panel('#fff8f0', 8, [1.6, 16], [5, 20, 0]); panel('#fff8f0', 6, [1.2, 16], [-7, 19, -2]);   // overhead strips
  panel('#fff6ec', 5, [1.2, 9], [-9, 5, 17]); panel('#fff6ec', 5, [1.4, 8], [13, 5, 14]);     // tall slits for flanks and chrome
  panel('#ff8a2e', 1.1, [6, 11], [13, 5, -15]); panel('#7f9c69', .9, [6, 9], [4, 4, -20]);    // the arches
  for (const x of [-18, 18]) panel('#fffaf2', 2, [22, 1.1], [x, 4.8, 1]);
  return s;
}
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(surroundings(), .012).texture;
scene.add(new THREE.HemisphereLight('#fffaf2', '#c9a98d', .55));

const sun = new THREE.DirectionalLight('#fff0dc', 2.6);      // from the upper left, like the light rays in the photo
const SUN = new THREE.Vector3(-.75, 1.35, .80); sun.target.position.set(0, 0, -1.37); sun.position.copy(sun.target.position).add(SUN);
sun.castShadow = true; sun.shadow.mapSize.set(2048, 1200); sun.shadow.radius = 3;
sun.shadow.bias = -.0005; sun.shadow.normalBias = .0008;
Object.assign(sun.shadow.camera, { left: -.72, right: .72, top: .42, bottom: -.42, near: .4, far: 2.6 });
scene.add(sun, sun.target);

const floor = new THREE.Mesh(new THREE.PlaneGeometry(6, 2.1).rotateX(-Math.PI / 2), new THREE.ShadowMaterial({ color: '#6b4128', opacity: .30, depthWrite: false }));
floor.position.z = -1.0; floor.receiveShadow = true; scene.add(floor);
// The same floor, only as big as the shadow of one toy: soft shadows are costly, so a moving toy does not redo the whole floor.
const patch = new THREE.Mesh(new THREE.PlaneGeometry(.62, .46).rotateX(-Math.PI / 2), floor.material); patch.receiveShadow = true; patch.layers.set(1); patch.visible = false; scene.add(patch);

// ---- small painted textures ----
function paint(w, h, draw, color = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h; draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c); if (color) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
}
const radial = (stops, inner = 0) => paint(512, 512, g => {
  const r = g.createRadialGradient(256, 256, inner * 256, 256, 256, 256); for (const [at, c] of stops) r.addColorStop(at, c);
  g.fillStyle = r; g.fillRect(0, 0, 512, 512);
});
// Fine plaster grain, so the blocks do not look like flat plastic and their tops visibly turn.
const grain = paint(1024, 1024, (g, w, h) => {
  g.fillStyle = '#f3f3f3'; g.fillRect(0, 0, w, h);
  for (let i = 0; i < 240; i++) { const x = Math.random() * w, y = Math.random() * h, r = 40 + Math.random() * 150, q = g.createRadialGradient(x, y, 0, x, y, r), v = Math.random() < .5 ? '255,255,255' : '196,190,184'; q.addColorStop(0, `rgba(${v},.07)`); q.addColorStop(1, `rgba(${v},0)`); g.fillStyle = q; g.fillRect(0, 0, w, h); }
  const d = g.getImageData(0, 0, w, h); for (let i = 0; i < d.data.length; i += 4) { const n = (Math.random() - .5) * 9; for (let k = 0; k < 3; k++) d.data[i + k] += n; } g.putImageData(d, 0, 0);
});
grain.wrapS = grain.wrapT = THREE.RepeatWrapping;
const contactShade = radial([[0, 'rgba(34,20,12,.85)'], [.5, 'rgba(34,20,12,.5)'], [1, 'rgba(34,20,12,0)']]);
const decal = (map, w, d, extra) => new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, ...extra }));

// ---- blocks ----
const aboveFloor = [new THREE.Plane(new THREE.Vector3(0, 1, 0), 0)];
function buildBlock({ color }) {
  // `lift` rides up and down; its origin is the top of the block, and whatever is below the floor is clipped away.
  const block = new THREE.Group(), lift = new THREE.Group(), turntable = new THREE.Group(), r = RADIUS, bevel = .0045;
  const line = [[r, -DEPTH], [r, -bevel]];
  for (let i = 1; i <= 8; i++) { const a = i / 8 * Math.PI / 2; line.push([r - bevel + Math.cos(a) * bevel, -bevel + Math.sin(a) * bevel]); }
  const material = new THREE.MeshPhysicalMaterial({ color, roughness: .5, clearcoat: .45, clearcoatRoughness: .55, envMapIntensity: .8, map: grain, clippingPlanes: aboveFloor });   // glossy pearl
  const wall = material;
  const side = new THREE.Mesh(new THREE.LatheGeometry(line.map(p => new THREE.Vector2(...p)), 160), wall);
  const top = new THREE.Mesh(new THREE.CircleGeometry(r - bevel, 160).rotateX(-Math.PI / 2), material);
  const groove = new THREE.Mesh(new THREE.RingGeometry(r * .925, r * .931, 160).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#3a2618', transparent: true, opacity: .22, depthWrite: false, clippingPlanes: aboveFloor })); groove.position.y = .0002;
  for (const m of [side, top]) m.castShadow = m.receiveShadow = true;
  turntable.add(top, groove); lift.add(side, turntable);
  const shade = decal(contactShade, r * 2.45, r * 2.45, { opacity: .55 }); shade.position.set(r * .04, .0004, r * .03);
  // Simple shape for the pointer to hit, instead of testing 100,000 triangles. Never drawn.
  const hit = new THREE.Mesh(new THREE.CylinderGeometry(r, r, .13, 24)); hit.position.y = .045; hit.visible = false; lift.add(hit);
  block.add(shade, lift);
  return { block, lift, turntable, hit, shade, spin: 0, feat: 0, away: 0 };
}

// ---- cars ----
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);   // lighter copies made by scripts/hero-models.mjs
const HIDDEN = /leather|carpet|headliner|dash|lens|mirror|reflector|disc|tail|lamp|led_|glow|marker|monogram|wordmark/;   // inside or tiny: no visible shadow
const lamps = [];                                           // the crawler's green lights
async function addCar(b) {
  const { spec: { model, scale = 1 }, turntable } = b;
  const gltf = await loader.loadAsync(new URL(`../assets/models/hero/${model}.glb`, import.meta.url).href);
  const car = gltf.scene, mixer = new THREE.AnimationMixer(car);
  const box = new THREE.Box3().setFromObject(car), middle = (box.max.z + box.min.z) / 2, length = box.max.z - box.min.z;   // measured with the doors shut
  car.traverse(o => {
    if (!o.isMesh) return;
    o.castShadow = !o.material.transparent && !HIDDEN.test(o.material.name); o.receiveShadow = true;
    for (const k of ['map', 'normalMap', 'roughnessMap']) if (o.material[k]) o.material[k].anisotropy = 8;
  });
  // Every door has its own opening clip in the model (Door_FL, Door_FR, ...). They start shut and swing on hover.
  b.mixer = mixer; b.doors = gltf.animations.filter(clip => clip.name.startsWith('Door_')).map(clip => {
    const action = mixer.clipAction(clip); action.loop = THREE.LoopOnce; action.clampWhenFinished = true; return action;
  });
  b.open = false; b.half = length / 2 * scale * .96;
  car.traverse(o => { if (o.isLight) lamps.push({ light: o, power: o.intensity }); });
  const holder = b.holder = new THREE.Group(); holder.position.y = .0003; holder.scale.setScalar(scale);
  car.position.z = -middle;                                  // turn about the car's own centre
  const shade = decal(contactShade, .115, length * 1.14, { opacity: model === 'rock-crawler' ? .35 : .9 }); shade.position.y = .0004;
  // Wheels: each axle turns by the distance driven. Its height above the ground is the wheel radius.
  car.updateWorldMatrix(true, true); b.axles = ['Axle_F', 'Axle_R'].map(name => car.getObjectByName(name)).filter(Boolean).map(node => ({ node, radius: node.getWorldPosition(new THREE.Vector3()).y * scale }));
  holder.add(shade, car); turntable.add(holder);
  const outlet = car.getObjectByName('SmokeOutlet'); if (outlet && !calm) { car.updateWorldMatrix(true, true); addSmoke(holder, holder.worldToLocal(outlet.getWorldPosition(new THREE.Vector3())), turntable, scale); }
}

// Blue smoke from the rock crawler (same idea as js/car.js): each puff's path depends only on its age, so nothing is uploaded per frame.
let smoke = null;
function addSmoke(holder, at, turntable, scale) {
  const COUNT = 420, seed = new Float32Array(COUNT * 4).map((_, i) => i % 4 ? Math.random() : i / 4 / COUNT), geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(new Float32Array(COUNT * 3), 3)); geometry.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
  const material = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { now: { value: 0 }, scale: { value: 1 }, fade: { value: 1 }, gas: { value: 0 } },
    vertexShader: `attribute vec4 seed; uniform float now, scale; varying float age, spin;
      void main() {
        float clock = now / 2.4 + seed.x, n = floor(clock); age = fract(clock);
        float a = fract(seed.y + n * .618) * 6.2832, s = sqrt(fract(seed.z + n * .414)), far = 1. - pow(1. - age, 1.5), w = .0012 + .015 * pow(far, 1.15);
        vec3 p = vec3(.004, .010, -.125) * far + vec3(0., .050, 0.) * far * far;
        p += vec3(cos(a), sin(a), .6 * sin(a + 2.)) * s * w + vec3(sin(now * 2.1 + far * 11.), sin(now * 1.7 + far * 9. + 2.), cos(now * 1.9 + far * 10.)) * .005 * far * far;
        spin = a + age * (seed.w - .5) * 4.; vec4 v = modelViewMatrix * vec4(p, 1.); gl_Position = projectionMatrix * v;
        gl_PointSize = scale * (.0042 + .026 * pow(far, .95)) * (.65 + .7 * seed.w) / -v.z;
      }`,
    fragmentShader: `varying float age, spin; uniform float fade, gas;
      float h(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
      float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return mix(mix(h(i), h(i + vec2(1, 0)), f.x), mix(h(i + vec2(0, 1)), h(i + vec2(1, 1)), f.x), f.y); }
      void main() {
        vec2 q = gl_PointCoord - .5; float r = length(q) * 2.; q = mat2(cos(spin), -sin(spin), sin(spin), cos(spin)) * q;
        float puff = smoothstep(1., .15, r + (noise(q * 6. + spin * 3.) - .5) * .7 + (noise(q * 13. + spin) - .5) * .35);
        float a = puff * smoothstep(0., .03, age) * pow(1. - age, 1.25) * mix(.62, .22, smoothstep(.10, .85, age)) * fade * gas; if (a < .004) discard;
        vec3 blue = mix(vec3(.0, .36, 1.), vec3(.10, .34, .86), smoothstep(.25, .8, age));
        gl_FragColor = vec4(mix(blue, vec3(.50, .64, .86), smoothstep(.5, 1., r) * .5) * (.82 + .34 * noise(q * 5. + 7.)), a);
        #include <colorspace_fragment>
      }` });
  const points = new THREE.Points(geometry, material); points.frustumCulled = false; points.renderOrder = 10;
  points.position.copy(at); holder.add(points); smoke = { material, turntable, scale, points };
}

// ---- the set: green steps and a cream ball on the right ----
const props = new THREE.Group(); scene.add(props);
function buildProps() {
  const green = new THREE.MeshStandardMaterial({ color: '#8b9f72', roughness: .75, envMapIntensity: .6, map: grain });
  const add = (geometry, material, x, y, z) => { const m = new THREE.Mesh(geometry, material); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; props.add(m); };
  add(new THREE.BoxGeometry(.13, .036, .09), green, .058, .018, 0);
  add(new THREE.BoxGeometry(.08, .034, .09), green, .083, .053, 0);
  add(new THREE.SphereGeometry(.019, 48, 32), new THREE.MeshPhysicalMaterial({ color: '#f0dcc8', roughness: .35, clearcoat: .4, envMapIntensity: .7 }), .028, .019, .078);
  for (const [x, z, s] of [[.06, 0, .2], [.03, .079, .06]]) { const d = decal(contactShade, s, s * .8, { opacity: .5 }); d.position.set(x, .0005, z); props.add(d); }
}
buildProps();
const toWorld = (px, z) => (px - PHOTO.x) * z / PHOTO.focal; // photo pixel -> metres at distance z

// ---- the road and the scenes beside it: one flat mesh, and pictures standing at their distance ----
const town = new THREE.Group(), TRACK = 2.3; town.visible = false; scene.add(town);   // TRACK: where the road starts, far to the right
const bendAt = x => ROAD.z + ROAD.bend * Math.sin(x * 6.8), leanAt = x => Math.atan(ROAD.bend * 6.8 * Math.cos(x * 6.8));   // lean: the road's direction, 0 = straight left, 90 degrees = straight towards the viewer
const facingOf = lean => Math.atan2(-Math.cos(lean), Math.sin(lean));
const bend = { x: -99, z: 0, lean: 0, R: .15, key: '' };     // where the road leaves its waves and bends down towards the viewer
const DIVE = { len: 1, step: .004, turn: 55, end: 12 }, dive = [];   // the road's S off the left edge: swings away from the viewer (turn degrees), then back towards it (end degrees)
function bendDown(d) {                                       // the place `d` metres into the S (filled in by layRoad)
  const i = Math.min(dive.length - 1, Math.max(0, d / DIVE.step)), a = dive[Math.floor(i)], b = dive[Math.ceil(i)], t = i % 1, far = Math.max(0, d - DIVE.len);
  const lean = mix(a.lean, b.lean, t); return { x: mix(a.x, b.x, t) - far * Math.cos(lean), z: mix(a.z, b.z, t) - far * Math.sin(lean), lean };
}
function strip(...lines) {                                   // flat ribbons along lines of points { x, z, lean, width }, in one mesh
  const at = [], uv = [], index = [];
  for (const points of lines) { const base = at.length / 3; let v = 0;
    points.forEach((p, i) => {
      if (i) { v += Math.hypot(p.x - points[i - 1].x, p.z - points[i - 1].z) / points[0].width * 1.55; const a = base + i * 2 - 2; index.push(a, a + 2, a + 1, a + 1, a + 2, a + 3); }
      for (const side of [-1, 1]) { at.push(p.x + Math.sin(p.lean) * side * p.width / 2, 0, -p.z + Math.cos(p.lean) * side * p.width / 2); uv.push(side < 0 ? 0 : 1, v); }
    });
  }
  return new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute(at, 3)).setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)).setIndex(index);
}
const asphalt = paint(256, 256, (g, w, h) => {
  g.fillStyle = 'rgba(92,62,42,.16)'; g.fillRect(2, 0, w - 4, h); g.fillStyle = '#f9efe3'; g.fillRect(8, 0, w - 16, h); g.fillStyle = '#d9c6b4'; g.fillRect(19, 0, w - 38, h); g.fillStyle = '#6f6864'; g.fillRect(22, 0, w - 44, h);
  for (let i = 0; i < 2600; i++) { g.fillStyle = `rgba(${Math.random() < .5 ? '255,246,236' : '40,34,30'},.05)`; g.fillRect(22 + Math.random() * (w - 46), Math.random() * h, 2, 2); }
  g.fillStyle = '#f9efe3'; g.beginPath(); g.roundRect(w / 2 - 5, h * .22, 10, h * .56, 5); g.fill();
}); asphalt.wrapT = THREE.RepeatWrapping;
const road = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshBasicMaterial({ map: asphalt, transparent: true, depthWrite: false, toneMapped: false, side: THREE.DoubleSide })); road.renderOrder = -5; road.layers.set(1); town.add(road);
// The road and the flag depend on the shape of the screen.
function layRoad({ left, w, top, h, portrait }) {
  const key = [left, w, top, h].join(); if (key === bend.key) return; bend.key = key;
  const wide = ROAD.width * (portrait ? .67 : 1), lead = -toWorld(left + w * (portrait ? .66 : .55), ROAD.z), wave = Math.PI * 2 / 6.8; let x = -2.866 - wave / 2;   // a spot where the waves already lead away, so the S carries on from them; lead: where it starts on screen
  while (-x - lead - END * spot.gap < .85) x -= wave;
  Object.assign(bend, { x, z: bendAt(x), lean: leanAt(x), R: wide * .88, stop: (-x - lead) / spot.gap, rest: spot.mid + spot.roam * Math.cos(END * 2.2) - END * spot.gap }); bend.way = bend.rest - x + DIVE.len * .98;   // stop: where the view ends up, counted in stops; rest: the toy's place at the last scene; way: from there until well out of the picture
  dive.length = 0; for (let d = 0, p = { x: bend.x, z: bend.z }; d <= DIVE.len + DIVE.step; d += DIVE.step) {
    const k = d / DIVE.len, lean = mix(mix(bend.lean, -DIVE.turn * degrees, smooth(ramp(k, 0, .3))), DIVE.end * degrees, smooth(ramp(k, .35, .8)));
    dive.push({ x: p.x, z: p.z, lean }); p = { x: p.x - Math.cos(lean) * DIVE.step, z: p.z - Math.sin(lean) * DIVE.step };   // lean < 0: heading away from the viewer
  }
  const line = [], thin = Math.min(300, w * .4) / PHOTO.focal;
  for (let at = TRACK; at > x + .002; at -= at - x < .12 ? .004 : .02) line.push({ x: at, z: bendAt(at), lean: leanAt(at), width: wide });
  for (let d = 0; d < DIVE.len; d += .003) { const p = bendDown(d); line.push({ ...p, width: mix(wide, thin * p.z, smooth(ramp(Math.sin(p.lean), .3, 1))) }); }   // a little narrower towards the viewer, or it would fill the corner
  road.geometry.dispose(); road.geometry = strip(line);
  let to = x; while ((to + bend.stop * spot.gap) * PHOTO.focal / bendAt(to) + PHOTO.x - left < w * (portrait ? .90 : .83)) to += .002;   // where the toy stops with the flag
  bend.back = bend.rest - to; const z = bendAt(to), high = t => EYE - (top + h * t - PHOTO.horizon + spot.panPx * ROAD.view) * z / PHOTO.focal, pole = to + bend.stop * spot.gap - spot.roadSize * .1;   // high: height above the floor of a screen row
  sewFlag(pole - toWorld(left + w * (portrait ? .04 : .05), z), high(portrait ? .14 : .155) - high(portrait ? .62 : .665), high(portrait ? .14 : .155));
}
function wayAt(e) {                                          // `e` metres on from the last scene
  const x = bend.rest - e; return x > bend.x ? { x, z: bendAt(x), lean: leanAt(x) } : bendDown(bend.x - x);
}

// ---- "About us": the flag on the toy's back. The flag shows the text of .about in index.html. ----
const flag = new THREE.Group(), wind = { value: 0 }; flag.visible = false; scene.add(flag);
const pole = new THREE.Mesh(new THREE.CylinderGeometry(.0022, .0028, 1, 20).translate(0, .5, 0), new THREE.MeshStandardMaterial({ color: '#c99a63', roughness: .5 })), knob = new THREE.Mesh(new THREE.SphereGeometry(.0062, 24, 16), new THREE.MeshStandardMaterial({ color: '#f2b23e', roughness: .25, metalness: .4 }));
const cloth = new THREE.Mesh(new THREE.PlaneGeometry(), new THREE.ShaderMaterial({ transparent: true, side: THREE.DoubleSide, uniforms: { wind, map: { value: null }, notch: { value: .05 } },
  vertexShader: `uniform float wind; varying vec2 at; varying float light;
    void main() {
      at = uv; float u = 1. - uv.x, a = u * 10. - wind * 2.6 + uv.y * .8, far = smoothstep(0., .5, u);   // the pole is at the right edge   // still at the pole, waving more towards the free end
      vec3 p = position + vec3(0., .0022 * sin(u * 6. - wind * 2.) * far, .006 * sin(a) * far); light = 1. + .13 * cos(a) * far - .10 * (1. - smoothstep(0., .05, u));
      gl_Position = projectionMatrix * modelViewMatrix * vec4(p, 1.);
    }`,
  fragmentShader: `uniform sampler2D map; uniform float notch; varying vec2 at; varying float light;
    void main() {
      float edge = 1. - notch * (1. - abs(at.y * 2. - 1.)), a = 1. - smoothstep(edge - fwidth(at.x) * 1.5, edge, 1. - at.x); if (a < .01) discard;   // swallowtail
      gl_FragColor = vec4(texture2D(map, at).rgb * light, a);
      #include <colorspace_fragment>
    }` }));
for (const part of [pole, knob, cloth]) { part.castShadow = true; part.layers.set(1); flag.add(part); } knob.castShadow = false;
function sewFlag(w, h, top) {                                // size in metres, and how high its top edge hangs
  pole.position.y = .012; pole.scale.y = top - .008; knob.position.y = top + .009;
  cloth.geometry.dispose(); cloth.geometry = new THREE.PlaneGeometry(w, h, 64, 12).translate(-w / 2, top - h / 2, 0);
  const ratio = Math.round(w / h * 50) / 50; if (cloth.ratio === ratio) return; cloth.ratio = ratio;
  const text = s => pin.querySelector(`.about ${s}`)?.textContent.trim() ?? '', font = getComputedStyle(document.body).fontFamily, tall = ratio < 1.2, W = tall ? 1000 : 2000, H = Math.round(W / ratio);
  cloth.material.uniforms.map.value?.dispose(); cloth.material.uniforms.notch.value = tall ? .07 : .05;
  cloth.material.uniforms.map.value = paint(W, H, g => {
    g.fillStyle = '#1f4d3a'; g.fillRect(0, 0, W, H); const band = H * (tall ? .028 : .045); g.fillStyle = '#f2b23e'; g.fillRect(0, 0, W, band); g.fillStyle = '#e07a3a'; g.fillRect(0, H - band, W, band);
    g.strokeStyle = 'rgba(255,246,232,.4)'; g.lineWidth = 3; g.setLineDash([16, 12]); for (const y of [band * 1.45, H - band * 1.45]) { g.beginPath(); g.moveTo(0, y); g.lineTo(W - 34, y); g.stroke(); } g.beginPath(); g.moveTo(W - 34, 0); g.lineTo(W - 34, H); g.stroke();
    const left = tall ? 135 : 190, room = W * (tall ? .80 : .84), parts = [['.eyebrow', 600, .34, .2, '#f2b23e', '.3em'], ['h2', 700, 1, 1.08, '#fff6e8', '-.02em'], ['.lead', 400, tall ? .54 : .44, 1.42, '#e9dfcf', '0em'], ['.motto', 700, tall ? .54 : .46, 1.2, '#f2b23e', '0em']];   // selector, weight, size, line height, colour, spacing
    const lay = unit => {                                    // break the text into lines at this size
      let y = 0; const lines = []; for (const [s, weight, size, lead, color, spacing] of parts) {
        const px = unit * size; g.font = `${weight} ${px}px ${font}`; g.letterSpacing = `${parseFloat(spacing) * px}px`; let line = ''; const put = () => { lines.push({ line, y: y + px * .82, font: g.font, spacing: g.letterSpacing, color }); y += px * Math.max(1, lead); };
        for (const word of text(s).split(/\s+/)) { if (line && g.measureText(`${line} ${word}`).width > room) { put(); line = word; } else line = line ? `${line} ${word}` : word; } put(); y += unit * .36;
      } return { lines, height: y - unit * .36 };
    };
    let unit = tall ? 124 : 150, set = lay(unit); while (set.height > H - band * 4.4 && unit > 40) set = lay(unit *= .96);   // as large as fits
    for (const { line, y, font, spacing, color } of set.lines) { g.font = font; g.letterSpacing = spacing; g.fillStyle = color; g.fillText(line, left, (H - set.height) / 2 + y); }
  });
}
function standScene(m) {                                     // a scene per stop, trees in between
  if (m === road) return; const { stop, trees } = m.userData, z = trees ? 1.5 : ROAD.side, k = spot.scene.size;
  m.position.set(toWorld(spot.scene.x, z) - (stop + (trees ? .61 : 0)) * spot.gap, .1045 * k, -z); m.scale.setScalar(k);   // .1045: the pictures' floor line sits that much below their middle
}
async function addScenes() {                                  // loaded after the hero is up; nothing waits for them
  const show = async (file, stops, trees) => {
    const map = await texture(`../road/${file}.webp`); map.anisotropy = 4; renderer.initTexture(map);
    for (const stop of stops) { const m = new THREE.Mesh(new THREE.PlaneGeometry(.6, .344), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false, toneMapped: false })); m.renderOrder = trees ? -4 : -3; m.layers.set(1); m.userData = { stop, trees }; town.add(m); standScene(m); }
    dirty = true;
  };
  const jobs = [...kinds.map((el, i) => () => show(el.dataset.scene, [i])), () => show('trees', [-1, ...kinds.keys()].slice(0, -1), true)];
  for (const job of jobs) await job().catch(error => console.warn('A roadside scene could not be loaded.', error));   // its text still shows
}

const blocks = BLOCKS.map(spec => { const b = { spec, ...buildBlock(spec) }; scene.add(b.block); return b; });

// ---- fit: crop the photo like CSS `cover` (bottom aligned) and give the camera exactly that crop ----
let level = 0, travel = 0;                                  // the camera's normal tilt, and how far the view has travelled down (0 to 1)
let width = 0, height = 0, shrink = 1, pixels = 1, path = WIDE, turns = 0, spot = FEATURE.wide;   // turns: how far the set has moved on, in quarter laps
const ramp = (v, a, b) => Math.min(1, Math.max(0, (v - a) / (b - a))), smooth = t => t * t * (3 - 2 * t), mix = (a, b, t) => a + (b - a) * t;
// The way out: from where the toy stands, first straight ahead, then curving off the left edge. Returns place, direction and distance driven.
function wayOut(t, facing) {
  const { x, z, out } = spot, bx = x + Math.sin(facing) * .09, bz = z - Math.cos(facing) * .09, at = t => [(1 - t) ** 2 * x + 2 * t * (1 - t) * bx + t * t * out, (1 - t) ** 2 * z + 2 * t * (1 - t) * bz + t * t * (z - .03)];
  let driven = 0, last = at(0); for (let i = 1; i <= 24; i++) { const next = at(t * i / 24); driven += Math.hypot(next[0] - last[0], next[1] - last[1]); last = next; }
  return { x: last[0], z: last[1], driven, facing: Math.atan2((1 - t) * (bx - x) + t * (out - bx), -(1 - t) * (bz - z) - t * (z - .03 - bz)) };
}
// On the road: the toy comes in from the right, then wanders a little across the screen while the world slides past.
const roadIn = () => smooth(ramp(shown, ROAD.start + .08, ROAD.start + .28));
const roadX = () => mix(spot.right + .06, spot.mid + spot.roam * Math.cos(Math.min(tour, END) * 2.2), 1 - (1 - ramp(shown, ROAD.start + .04, ROAD.start + ROAD.enter)) ** 2);
function onRoad() {
  const shift = tour * spot.gap, leaving = ramp(shown, LAST + ABOUT.turn, LAST + ABOUT.turn + ABOUT.out), rolled = x => (TRACK - x) * 1.05;   // 1.05: the bends make the road about that much longer
  if (leaving > 0) {
    const home = 1 - (1 - ramp(shown, LAST + ABOUT.turn + ABOUT.out, LAST + ABOUT.turn + ABOUT.out + ABOUT.back)) ** 2, e = leaving < 1 ? bend.way * smooth(leaving) : mix(bend.way, bend.back, home), p = wayAt(e);
    return { x: p.x + shift, z: p.z, facing: facingOf(p.lean) + (leaving < 1 ? 0 : Math.PI), driven: rolled(bend.rest - (leaving < 1 ? e : bend.way * 2 - e)), size: spot.roadSize };   // it turns round out of sight, off the left edge
  }
  const x = roadX(), along = x - shift;
  return { x, z: bendAt(along), facing: facingOf(leanAt(along)), driven: rolled(along), size: spot.roadSize };
}
// Put every block where it belongs on the oval: position, size and height all follow from the angle.
function arrange() {
  travel = 0; town.visible = tour > -1;
  if (town.visible) {
    town.position.x = tour * spot.gap;                       // the view follows the toy: the world slides past
    const seen = roadIn(); for (const m of town.children) m.material.opacity = seen;   // road, scene and toy arrive together
  }
  flag.visible = shown > LAST + ABOUT.turn + ABOUT.out;
  for (const { spec, block, lift, turntable, half, spin, holder, feat, away, shade, axles } of blocks) {
    const a = (path.from + (spec.place + turns) * 90) * degrees, zs = path.z - path.b * Math.cos(a), xs = path.x - path.a * Math.sin(a), ss = (.36 + .58 * zs) * shrink;
    const up = (zs - FRONT.z) / (BACK.z - FRONT.z), hs = Math.max(.012, FRONT.h + (BACK.h - FRONT.h) * up) * Math.max(shrink, .5);
    // feat 0 = on the oval, 1 = featured in front. The base sinks with the toy on it, the toy drives across the floor, then a base lifts it.
    const go = smooth(ramp(feat, .22, .78)), leave = away ? tour > -1 ? onRoad() : wayOut(ramp(away, .2, 1) ** 1.4, Math.atan2(-spot.x, spot.z) + FACING * degrees) : null, x = leave?.x ?? mix(xs, spot.x, go), z = leave?.z ?? mix(zs, spot.z, go), size = leave?.size ?? mix(ss, spot.size, go);
    const top = away ? mix(spot.h, -.001, smooth(ramp(away, 0, .2))) : feat < .5 ? mix(hs, -.001, smooth(ramp(feat, 0, .22))) : mix(-.001, spot.h, smooth(ramp(feat, .78, 1))), ride = Math.max(0, top);   // never below or above the ground it stands on
    if (feat > 0) travel = mix(go, ROAD.view, smooth(ramp(shown, ROAD.start, ROAD.start + ROAD.enter * .8)));
    if (flag.visible && feat > 0) flag.position.set(x - Math.sin(leave.facing) * half * size, 0, -z - Math.cos(leave.facing) * half * size);   // on the rear bumper
    block.position.set(x, 0, -z); block.scale.setScalar(size); lift.position.y = top / size; turntable.rotation.y = away ? (spin - Math.round(spin / LAP) * LAP) * (1 - ramp(away, 0, .2)) : spin;   // drives off straight, however it was turned
    shade.material.opacity = .55 * Math.min(1, Math.max(0, top / .006));
    if (holder) {
      holder.position.y = (ride - top) / size + .0003;
      const rest = Math.atan2(-x, z) + FACING * degrees, dx = spot.x - xs, dz = zs - spot.z;   // at rest: front towards the viewer, wherever it is
      holder.rotation.y = leave?.facing ?? mix(rest, Math.atan2(dx, dz), smooth(ramp(feat, .10, .34)) * (1 - smooth(ramp(feat, .62, .88))));   // driving: nose in the direction of travel
      for (const { node, radius } of axles) node.rotation.x = Math.hypot(dx, dz) * go / (radius * (ss + spot.size) / 2) + (leave?.driven ?? 0) / (radius * size);
    }
    if (smoke?.turntable === turntable) {
      smoke.material.uniforms.scale.value = pixels * size * smoke.scale;
      for (const { light, power } of lamps) light.intensity = power * (size * smoke.scale) ** 2;          // a smaller toy needs less light for the same glow
    }
  }
}
// Slide the view down by a share of the full trip. A lens shift, like the photo's own perspective, so floor and toys stay in line.
function look(share) {
  camera.projectionMatrix.elements[9] = level - 2 * spot.pan * share; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}
function fit() {
  width = pin.clientWidth; height = pin.clientHeight; if (!width || !height) return;
  const s = Math.max(width / PHOTO.w, height / PHOTO.h), w = width / s, h = height / s, left = (PHOTO.w - w) / 2, top = PHOTO.h - h;
  renderer.setPixelRatio(quality); renderer.setSize(width, height, false);
  const near = .1, far = 6, k = near / PHOTO.focal;
  camera.projectionMatrix.makePerspective((left - PHOTO.x) * k, (left + w - PHOTO.x) * k, (PHOTO.horizon - top) * k, (PHOTO.horizon - PHOTO.h) * k, near, far);
  camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  if (scene.background) { scene.background.repeat.set(w / PHOTO.w, h / PHOTO.h); scene.background.offset.set(left / PHOTO.w, 0); }
  const portrait = width < height * .95; shrink = portrait ? Math.min(1, w / 1430) : Math.min(1, w / PHOTO.w);
  path = portrait ? { ...TALL, a: toWorld(PHOTO.x + w * .235, TALL.z) / Math.SQRT1_2 } : { ...WIDE, x: WIDE.x * shrink, a: WIDE.a * shrink };
  const f = portrait ? FEATURE.tall : FEATURE.wide, grow = portrait ? Math.min(1, w / 650) : Math.min(1, w / PHOTO.w);
  spot = { x: toWorld(left + w * f.x, f.z), z: f.z, size: f.size * grow, h: f.h, pan: f.pan / h, out: toWorld(left, f.z) - .28,
    gap: ROAD.gap * (portrait ? .69 : 1), right: toWorld(left + w, ROAD.z) + .08, mid: toWorld(left + w * (portrait ? .58 : .46), ROAD.z), roam: w * .08 * ROAD.z / PHOTO.focal, roadSize: ROAD.size * grow };
  spot.stepPx = spot.gap * PHOTO.focal / ROAD.side * s; spot.slide = spot.gap * PHOTO.focal / 4 / w;   // text moves with its scene; the far wall, about 4 m away, moves less
  spot.scene = { x: left + w * (portrait ? .5 : .66), size: ROAD.scenes * (portrait ? Math.min(1, w / 940) : Math.min(1, w / PHOTO.w)) }; town.children.forEach(standScene);
  spot.panPx = f.pan; layRoad({ left, w, top, h, portrait }); level = camera.projectionMatrix.elements[9];
  still.setSize(Math.floor(width * quality), Math.floor(height * quality)); soft.forEach(t => t.setSize(Math.ceil(width * quality / 2), Math.ceil(height * quality / 2))); stillKey = softKey = '';
  pixels = PHOTO.focal * s * quality;
  props.visible = !portrait; props.scale.setScalar(shrink); props.position.set(toWorld(PHOTO.x + 705 * shrink, 1.05), 0, -1.05);
  arrange();
  renderer.shadowMap.needsUpdate = true; dirty = true;
}

// ---- moving ----
const ease = t => t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2, CYCLE = HOLD + MOVE, LAP = Math.PI * 2;
const turnsAt = time => Math.floor(time / CYCLE) + ease(Math.max(0, time % CYCLE - HOLD) / MOVE);
let running = false, started = false, dirty = true, clock = 0, schedule = 0, last = 0, slow = 0, seen = true, odd = false, hovered = null, held = null;   // held: the toy being dragged

// Which toy is under the pointer? Tapping a toy on a touch screen works like hovering; tapping elsewhere lets go.
const ray = new THREE.Raycaster(), point = new THREE.Vector2(), mouse = { x: 0, y: 0, inside: false };
ray.layers.enableAll();                                      // featured toys live on layer 1
function pick() {
  if (!mouse.inside) { hovered = null; return; }
  const box = pin.getBoundingClientRect();
  ray.setFromCamera(point.set((mouse.x - box.left) / box.width * 2 - 1, 1 - (mouse.y - box.top) / box.height * 2), camera);
  const found = ray.intersectObjects((leaving ? [] : shown > .02 ? [front] : blocks).map(b => b.hit), false)[0]?.object, now = held ?? blocks.find(b => b.hit === found) ?? null;
  if (now !== hovered && hovered) hovered.byHand = false;    // a toy that was turned by hand starts spinning on its own again next time
  hovered = now; hero.style.cursor = held ? 'grabbing' : hovered ? 'grab' : '';
}
function swing(b, open) {                                    // doors swing slowly open or shut from wherever they are
  b.open = open;
  for (const d of b.doors ?? []) { d.timeScale = open ? DOORS : -DOORS; d.paused = false; d.enabled = true; d.play(); }
}
for (const type of ['pointermove', 'pointerdown']) hero.addEventListener(type, e => { if (type === 'pointermove' && e.pointerType === 'touch') return; Object.assign(mouse, { x: e.clientX, y: e.clientY, inside: true }); });
hero.addEventListener('pointerleave', e => { if (e.pointerType !== 'touch') mouse.inside = false; });
// Drag a toy to turn it. On touch screens a sideways drag turns it and an up-down drag still scrolls the page.
let dragX = 0;
stage.addEventListener('pointerdown', e => {
  Object.assign(mouse, { x: e.clientX, y: e.clientY, inside: true }); pick(); if (!hovered || !running) return;
  held = hovered; held.byHand = true; held.speed = 0; dragX = e.clientX; stage.setPointerCapture(e.pointerId); pick();
});
stage.addEventListener('pointermove', e => { if (!held) return; held.spin += (e.clientX - dragX) * DRAG; dragX = e.clientX; arrange(); dirty = shadowDue = true; });
for (const type of ['pointerup', 'pointercancel']) stage.addEventListener(type, () => { held = null; pick(); });

function advance(dt) {                                       // returns whether a block or toy moved
  pick();
  let moved = false;
  for (const b of blocks) {
    if ((b === hovered) !== b.open) swing(b, !b.open);
    if (b.mixer && b.doors.some(d => d.isRunning())) { b.mixer.update(dt); moved = true; }
    const before = b.spin;
    if (b === held) continue;                                // the pointer is turning it
    if (b === hovered) { if (!b.byHand) b.speed = Math.min(SPIN, (b.speed ?? 0) + dt * 1.5); else b.speed = 0; }
    else if (b.spin) {                                       // let go: settle back to the resting angle, the short way round
      const left = Math.round(b.spin / LAP) * LAP - b.spin; b.speed = Math.sign(left) * Math.min(SPIN * 1.4, Math.abs(left) * 3);
      if (Math.abs(left) < .002) { b.spin = b.speed = 0; moved = true; continue; }
    }
    b.spin += (b.speed ?? 0) * dt; moved ||= b.spin !== before;
  }
  // While a toy is hovered the set waits (a move already under way finishes). Once the page is scrolled it stops where it is.
  if (shown <= .02 && (!hovered || schedule % CYCLE > HOLD)) { schedule += dt; if (hovered && schedule % CYCLE < dt) schedule -= schedule % CYCLE; }
  const now = turnsAt(schedule); if (now !== turns) { turns = now; moved = true; }
  return moved;
}

// ---- the scroll story ----
let shown = 0, front = blocks[0], blur = 0, gone = 0, leaving = 0, tour = -1;   // tour: which stop on the road the view is at; -1 before the first        // shown: how far the page is scrolled, in screen heights; blur, gone (other toys faded out): 0 to 1
const place = b => (((b.spec.place + Math.round(turns)) % 4) + 4) % 4;
function story() {                                           // returns whether anything changed
  if (shown <= .02) front = blocks.find(b => place(b) === 0);   // whichever toy is in front when the scroll starts
  const now = Math.min(STORY.length, Math.max(0, lenis.scroll / height)); if (now === shown) return false;
  shown = now;
  const fill = ramp(shown, STORY.start + STORY.enter * .45, STORY.start + STORY.enter), intro = 1 - smooth(ramp(shown, 0, .35));
  leaving = ramp(shown, STORY.leave, STORY.leave + STORY.exit);
  const follow = smooth(ramp(leaving, .2, 1)), cards = ramp(shown, STORY.cards, STORY.filled);   // old text out and new heading in, at the pace of the toy
  const u = (shown - ROAD.start - ROAD.enter) / ROAD.step, whole = Math.floor(u), part = u - whole, last = kinds.length - 1;   // the toy lingers at every stop, but never quite stands still
  tour = shown <= ROAD.start ? -1 : u <= 0 ? ROAD.from * (1 - smooth(ramp(shown, ROAD.start, ROAD.start + ROAD.enter))) : Math.min(last, whole + mix(part, smooth(ramp(part, .16, .84)), .88)) + (bend.stop - END) * smooth(ramp(shown, LAST + ABOUT.turn, LAST + ABOUT.turn + ABOUT.glide));
  const past = smooth(ramp(shown, ROAD.start, ROAD.start + .32));   // the ages leave ahead of the toy
  kinds.forEach((el, i) => {
    const n = (1 - ramp(Math.abs(tour - i), .12, .4)) * roadIn(); if (el.n === n && (n === 0 || el.at === tour)) return;
    el.n = n; el.at = tour; el.style.opacity = n.toFixed(3); el.style.transform = `translateX(${((tour - i) * spot.stepPx).toFixed(1)}px)`; el.classList.toggle('shown', n > 0); el.inert = n < .5;
  });
  for (const b of blocks) {
    b.feat = b === front ? ramp(shown, STORY.start, STORY.start + STORY.enter) : 0; b.away = b === front ? leaving : 0;
    const el = panels[b.spec.model], p = b === front ? fill : 0, off = p < .5 || follow > .3; if (!el || el.p === p && el.follow === follow) continue;
    el.p = p; el.follow = follow; el.style.setProperty('--p', p.toFixed(3)); el.style.setProperty('--away', follow.toFixed(3)); el.classList.toggle('shown', p > 0 && follow < .5); el.inert = off; el.setAttribute('aria-hidden', off);
  }
  if (ages.key !== follow + cards + past) { ages.key = follow + cards + past; ages.style.setProperty('--gone', past.toFixed(3)); ages.style.setProperty('--come', follow.toFixed(3)); ages.style.setProperty('--p', cards.toFixed(3)); ages.classList.toggle('shown', follow > 0 && past < 1); ages.inert = cards < .5 || past > .3; }
  const head = Math.max(intro, smooth(ramp(shown, .6, .95))); if (pin.head !== head) { pin.head = head; pin.style.setProperty('--head', head.toFixed(3)); pin.classList.toggle('no-head', head === 0); }
  if (pin.intro !== intro) { pin.intro = intro; pin.style.setProperty('--intro', intro.toFixed(3)); pin.style.setProperty('--slide', `${(-height * .12 * (1 - intro)).toFixed(1)}px`); pin.classList.toggle('past-intro', intro === 0); }
  blur = smooth(ramp(shown, .03, .6)); gone = smooth(ramp(shown, .35, .8));
  if (smoke) smoke.material.uniforms.fade.value = smoke.turntable === front.turntable ? 1 - ramp(shown, LAST + ABOUT.turn + ABOUT.out - .35, LAST + ABOUT.turn + ABOUT.out - .05) : 1 - ramp(shown, 0, .25);   // no smoke over the flag's text
  return true;
}

// ---- drawing ----
// Most of the time only one toy moves. Everything that stands still is drawn once into `still` (colour and depth) and reused; each
// frame then costs that one picture plus the toy that moves. `soft` holds three ever softer copies, so blurring is only a blend.
// isXRRenderTarget makes three.js treat the picture like the screen: same tone mapping and colours, and no second set of shaders.
const still = new THREE.WebGLRenderTarget(1, 1, { samples: 4, depthTexture: new THREE.DepthTexture(1, 1, THREE.UnsignedIntType), colorSpace: THREE.SRGBColorSpace, internalFormat: 'RGBA8', generateMipmaps: false });
still.isXRRenderTarget = true;
const soft = [0, 1, 2, 3, 4].map(() => new THREE.WebGLRenderTarget(1, 1, { depthBuffer: false }));   // three levels, the bare photo without toys, and one for working in
const quad = (uniforms, fragmentShader, extra) => {
  const material = new THREE.ShaderMaterial({ toneMapped: false, depthTest: false, depthWrite: false, uniforms, fragmentShader, vertexShader: 'varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 0., 1.); }', ...extra });
  const mesh = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material); mesh.frustumCulled = false; return { u: uniforms, scene: new THREE.Scene().add(mesh) };
};
const soften = quad({ source: { value: null }, reach: { value: new THREE.Vector2() } }, `uniform sampler2D source; uniform vec2 reach; varying vec2 at;
  void main() {
    gl_FragColor = texture2D(source, at) * .2270 + (texture2D(source, at + reach * 1.3846) + texture2D(source, at - reach * 1.3846)) * .3162
      + (texture2D(source, at + reach * 3.2308) + texture2D(source, at - reach * 3.2308)) * .0703;
  }`);
const photoOnly = quad({ photo: { value: null }, crop: { value: new THREE.Matrix3() } }, `uniform sampler2D photo; uniform mat3 crop; varying vec2 at;
  void main() { gl_FragColor = sRGBTransferOETF(texture2D(photo, (crop * vec3(at, 1.)).xy)); }`);
soft[3].texture.wrapS = THREE.MirroredRepeatWrapping;        // the bare photo goes on sideways along the road
const backdrop = quad({ down: { value: 0 }, slide: { value: 0 }, sharp: { value: still.texture }, depth: { value: still.depthTexture }, a: { value: soft[0].texture }, b: { value: soft[1].texture }, c: { value: soft[2].texture }, bare: { value: soft[3].texture }, gone: { value: 0 }, level: { value: 0 }, wash: { value: 0 } },
  `uniform sampler2D sharp, depth, a, b, c, bare; uniform float level, wash, gone, down, slide; varying vec2 at;
  // Below the photo's bottom edge the floor simply goes on.
  vec4 paintOver(vec3 c, float v) { float edge = max(1e-4, min(.2, down * 1.5)); return vec4(mix(mix(vec3(.949, .851, .769), c, smoothstep(0., edge, v)), vec3(.967, .906, .855), wash), 1.); }
  void main() {
    vec2 at0 = vec2(at.x, at.y - down), at = max(at0, 0.), far = vec2(at.x - slide, at.y);
    if (gone == 1. || at0.y <= 0.) { gl_FragColor = paintOver(texture2D(bare, far).rgb, at0.y); gl_FragDepth = 1.; return; }
    vec4 s = level < 1. ? mix(texture2D(sharp, at), texture2D(a, at), level) : level < 2. ? mix(texture2D(a, at), texture2D(b, at), level - 1.) : mix(texture2D(b, at), texture2D(c, at), level - 2.);
    if (gone > 0.) s = mix(s, texture2D(bare, at), gone);
    gl_FragColor = paintOver(s.rgb, at0.y);   // wash: fade towards the cream wall, so the details stay easy to read
    gl_FragDepth = gone > 0. ? 1. : texture2D(depth, at).r;
  }`, { depthTest: true, depthWrite: true, depthFunc: THREE.AlwaysDepth });
const flat = new THREE.OrthographicCamera();
let stillKey = '', softKey = '';
const paintQuad = (q, target) => { renderer.setRenderTarget(target); renderer.render(q.scene, flat); };
function softenStill() {
  const work = soft[4], soften1 = (from, to, px) => {
    const k = px * quality / 2; soften.u.source.value = from.texture; soften.u.reach.value.set(k / work.width, 0); paintQuad(soften, work);
    soften.u.source.value = work.texture; soften.u.reach.value.set(0, k / work.height); paintQuad(soften, to);
  };
  [BLUR * .18, BLUR * .3, BLUR * .5].forEach((px, i) => soften1(i ? soft[i - 1] : still, soft[i], px));
  scene.background.updateMatrix(); photoOnly.u.photo.value = scene.background; photoOnly.u.crop.value.copy(scene.background.matrix); paintQuad(photoOnly, soft[3]);
  for (const px of [BLUR * .18, BLUR * .3, BLUR * .5]) soften1(soft[3], soft[3], px);
}
const restless = b => b === hovered || b.spin !== 0 || !!b.doors?.some(d => d.isRunning());
const busy = b => b === front && shown > 0 || shown <= .02 && restless(b);   // once the page scrolls, the other toys belong to the picture that blurs and fades
let shadowDue = true;                                        // the moving toy's shadow is only redrawn when it moved
// The sun only throws shadows inside a box; move that box along with the toy. The light itself stays the same.
const aimSun = p => { sun.target.position.set((p?.x ?? 0) + (p && flag.visible ? -.2 : 0), 0, p?.z ?? -1.37); sun.position.copy(sun.target.position).add(SUN); };
const shadowsOf = layer => { const l = sun.shadow.camera.layers; layer === null ? l.enableAll() : l.set(layer); renderer.shadowMap.needsUpdate = true; aimSun(); };
let wasWhole = null;
function draw(whole) {                                       // whole: every block is moving, so there is nothing to reuse
  patch.visible = false;
  if (whole) {
    if (!wasWhole) shadowsOf(null); wasWhole = true; stillKey = '';
    look(0); camera.layers.enableAll(); renderer.setRenderTarget(null); renderer.render(scene, camera); return;
  }
  const live = blocks.filter(busy), key = turns + live.map(b => b.spec.model).join() + blocks.some(b => !live.includes(b) && restless(b));   // drawn again once the others have settled
  wasWhole = false;
  if (key !== stillKey) {
    stillKey = key; softKey = ''; shadowDue = true;
    for (const b of blocks) b.block.traverse(o => { if (!o.isLight) o.layers.set(live.includes(b) ? 1 : 0); });   // layer 1: drawn every frame
    look(0); smoke?.points.layers.set(1); camera.layers.set(0); shadowsOf(0); renderer.setRenderTarget(still); renderer.render(scene, camera);
  }
  if (blur > 0 && softKey !== key) { softKey = key; softenStill(); }
  backdrop.u.level.value = blur * 3; backdrop.u.wash.value = blur * .32; backdrop.u.gone.value = gone; backdrop.u.down.value = spot.pan * travel; backdrop.u.slide.value = Math.max(0, tour - ROAD.from) * spot.slide; paintQuad(backdrop, null);
  look(travel);
  const photo = scene.background; scene.background = null; camera.layers.set(1); renderer.autoClear = false;
  if (live.length) { patch.visible = true; patch.scale.set(flag.visible ? 2.3 : 1, 1, flag.visible ? 1.4 : 1); patch.position.set(live[0].block.position.x + (flag.visible ? -.25 : .05), 0, live[0].block.position.z - (flag.visible ? .08 : .02)); }   // the flag throws a longer shadow
  if (shadowDue) { shadowDue = false; shadowsOf(1); aimSun(live[0]?.block.position); }
  renderer.render(scene, camera);
  renderer.autoClear = true; scene.background = photo;
}
function frame(now) {
  const gap = now - last; last = now;
  if (started) lenis.raf(now);
  if (!seen) return;
  let whole = false;
  if (started) {
    const dt = Math.min(.05, gap / 1000), before = turns; clock += dt;
    let moved = running && advance(dt); whole = turns !== before;
    const scrolled = story(); if (scrolled) moved = true;
    if (moved) { arrange(); dirty = shadowDue = true; if (whole) renderer.shadowMap.needsUpdate = odd = !odd; }   // shadows of a moving set follow at half rate
    // The smoke only comes while the crawler is hovered or on the move (the set turning, the page scrolling it along); a toy standing still is quiet.
    if (smoke) {
      const own = blocks.find(b => b.turntable === smoke.turntable), gas = smoke.material.uniforms.gas;
      if (running && (whole || scrolled || own === hovered || own?.spin !== 0)) smoke.until = clock + .5;
      const goal = clock < smoke.until ? 1 : 0, was = gas.value;
      gas.value += Math.sign(goal - was) * Math.min(Math.abs(goal - was), dt * (goal ? 2 : 1));
      if (gas.value !== was) dirty = true;
      if (running && gas.value > 0 && (leaving < 1 || tour > -1) && smoke.material.uniforms.fade.value > 0) { smoke.material.uniforms.now.value = clock + 10; dirty = true; }
    }
    if (flag.visible && running) { wind.value = clock; dirty = true; }
    // Slow graphics: step the resolution down instead of stuttering (after the first seconds, which are always slower).
    slow = gap > 22 && gap < 400 ? slow + 1 : Math.max(0, slow - 1);
    if (clock > 4 && slow > 24 && quality > 1) { quality = Math.max(1, quality * .8); slow = 0; fit(); }
  }
  if (dirty) { dirty = false; draw(whole); }
}

// ---- start ----
const texture = async file => { const t = await new THREE.TextureLoader().loadAsync(new URL(`../assets/bg/${file}`, import.meta.url).href); t.colorSpace = THREE.SRGBColorSpace; return t; };
const background = await texture('hero-bg-clear.webp');
scene.background = background;

const results = await Promise.allSettled(blocks.map(addCar));
for (const r of results) if (r.status === 'rejected') console.warn('A toy car could not be loaded.', r.reason);   // its block stays empty
stage.append(renderer.domElement); fit();
scene.traverse(o => { if (o.isLight) o.layers.enableAll(); });   // the same lights in every pass, or three.js would need a second set of shaders
camera.layers.enableAll(); await renderer.compileAsync(scene, camera);
softenStill(); draw(true); draw(false);                      // compile and upload everything behind the loading screen
new ResizeObserver(fit).observe(pin);
new IntersectionObserver(([e]) => { seen = e.isIntersecting; }).observe(pin);
renderer.setAnimationLoop(frame);

const begin = () => { addScenes(); started = true; running = !calm; lenis.start(); lenis.resize(); };
if (window.ZunbellaLoader && window.ZunbellaLoader.state !== 'complete') addEventListener('zunbella:intro-complete', begin, { once: true }); else begin();
// Debug hook for tests: freeze the scene at a moment of the cycle.
window.ZunbellaHero = { blocks, get held() { return held?.spec.model; }, screenOf(model) { const b = blocks.find(b => b.spec.model === model), p = b.hit.getWorldPosition(new THREE.Vector3()).project(camera), r = pin.getBoundingClientRect(); return [r.left + (p.x + 1) / 2 * r.width, r.top + (1 - p.y) / 2 * r.height]; }, CYCLE, RADIUS, info: renderer.info, get hovered() { return hovered?.spec.model; }, get story() { return { shown: +shown.toFixed(3), front: front.spec.model, feat: +front.feat.toFixed(2), away: +leaving.toFixed(2), tour: +tour.toFixed(3), about: flag.visible, turns: +turns.toFixed(2), quality }; }, draw, lenis, poseAt(time) { running = false; turns = turnsAt(time); arrange(); if (smoke) smoke.material.uniforms.now.value = time + 10; renderer.shadowMap.needsUpdate = dirty = true; } };
window.ZunbellaLoader?.ready();
