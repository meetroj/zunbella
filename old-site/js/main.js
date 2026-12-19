// 3D toy scenes and scroll animation. GSAP is loaded as a classic script before this module.
import * as THREE from '../vendor/three.module.min.js';
import { GLTFLoader } from '../vendor/loaders/GLTFLoader.js';
import scroll from './scroll.js';

const { gsap, ScrollTrigger } = window;
gsap.registerPlugin(ScrollTrigger);
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const COLOURS = { accent: '#FFC928', glow: '#56CCFF', red: '#FF6B6B', purple: '#8B6CE8', green: '#4FD1A5', white: '#EAF2FF', dark: '#0B1020' };

// ---- toys ----
const paint = color => new THREE.MeshPhysicalMaterial({ color, roughness: .3, clearcoat: 1, clearcoatRoughness: .15 });
function mesh(geometry, color, position = [0, 0, 0], rotation = [0, 0, 0], scale = [1, 1, 1]) {
  const part = new THREE.Mesh(geometry, paint(color));
  part.position.set(...position); part.rotation.set(...rotation); part.scale.set(...scale);
  return part;
}
const group = (...parts) => new THREE.Group().add(...parts);
const ball = r => new THREE.SphereGeometry(r, 32, 24);
const tube = (r, length) => new THREE.CapsuleGeometry(r, length, 8, 24);
const cylinder = (r, height) => new THREE.CylinderGeometry(r, r, height, 32);
const cone = (r, height) => new THREE.ConeGeometry(r, height, 24);
function extruded(points, depth, bevel = .08) {
  const geometry = new THREE.ExtrudeGeometry(new THREE.Shape(points.map(p => new THREE.Vector2(...p))),
    { depth, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 5 });
  return geometry.center();
}
const slab = (w, h, d) => extruded([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]], d);

function brick(color, columns = 2) {
  const toy = group(mesh(slab(columns * .5, .45, .8), color));
  for (let x = 0; x < columns; x++) for (const z of [-.22, .22])
    toy.add(mesh(cylinder(.15, .14), color, [(x - (columns - 1) / 2) * .5, .33, z]));
  return toy;
}
function star() {
  const points = Array.from({ length: 10 }, (_, i) => {
    const radius = i % 2 ? .34 : .72, angle = i * Math.PI / 5 + Math.PI / 2;
    return [Math.cos(angle) * radius, Math.sin(angle) * radius];
  });
  return group(mesh(extruded(points, .18, .1), COLOURS.accent));
}
function dinosaur() {
  const toy = group(
    mesh(ball(.55), COLOURS.green, [0, 0, 0], [0, 0, 0], [1.35, 1, .95]),
    mesh(tube(.2, .55), COLOURS.green, [.6, .45, 0], [0, 0, -.6]),
    mesh(ball(.3), COLOURS.green, [.92, .88, 0], [0, 0, 0], [1.25, 1, 1]),
    mesh(cone(.3, 1.1), COLOURS.green, [-1.05, -.05, 0], [0, 0, Math.PI / 2 + .25]));
  for (const x of [-.4, .35]) for (const z of [-.3, .3]) toy.add(mesh(tube(.15, .3), COLOURS.green, [x, -.52, z]));
  [[-.5, .5], [-.15, .6], [.2, .56]].forEach(([x, y]) => toy.add(mesh(cone(.13, .3), COLOURS.accent, [x, y, 0])));
  for (const z of [-.27, .27]) toy.add(mesh(ball(.065), COLOURS.dark, [1.07, .98, z]));
  return toy;
}
function gamepad() {
  const toy = group(
    mesh(slab(1.5, .7, .25), COLOURS.purple),
    mesh(tube(.3, .5), COLOURS.purple, [-.72, -.28, 0], [0, 0, -.45]),
    mesh(tube(.3, .5), COLOURS.purple, [.72, -.28, 0], [0, 0, .45]),
    mesh(slab(.38, .08, .06), COLOURS.dark, [-.48, .03, .36]),
    mesh(slab(.08, .38, .06), COLOURS.dark, [-.48, .03, .36]));
  [[0, .17, COLOURS.accent], [-.15, 0, COLOURS.glow], [.15, 0, COLOURS.red], [0, -.17, COLOURS.green]]
    .forEach(([x, y, color]) => toy.add(mesh(ball(.085), color, [.5 + x, .03 + y, .31])));
  return toy;
}
// Only used if the car model cannot be downloaded.
function simpleCar() {
  const car = group(mesh(slab(.45, .2, .9), COLOURS.red, [0, .2, 0]), mesh(slab(.3, .14, .35), COLOURS.glow, [0, .42, -.05]));
  for (const x of [-.3, .3]) for (const z of [-.33, .33]) car.add(mesh(cylinder(.14, .12), COLOURS.dark, [x, .14, z], [0, 0, Math.PI / 2]));
  return car;
}
async function loadCar() {
  try {
    const { scene } = await new GLTFLoader().loadAsync(new URL('../assets/models/ToyCar.glb', import.meta.url).href);
    const car = group(scene.getObjectByName('ToyCar'));
    const box = new THREE.Box3().setFromObject(car), size = box.getSize(new THREE.Vector3()), centre = box.getCenter(new THREE.Vector3());
    const scale = 1 / Math.max(size.x, size.y, size.z);
    car.scale.setScalar(scale);
    car.position.set(-centre.x * scale, -box.min.y * scale, -centre.z * scale); // wheels on y = 0, length 1
    return group(car);
  } catch (error) {
    console.warn('Toy car model failed to load, using the simple car.', error);
    return simpleCar();
  }
}

// ---- rendering ----
// ponytail: one WebGL context per stage (5). Switch to one canvas with scissor views if more are added.
const views = [];
function createView(element, { position, fov = 35, target = [0, 0, 0], fit = 1 }) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  element.append(renderer.domElement);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(fov, 1, .1, 100);

  // A few glowing panels give the glossy toys something to reflect.
  const room = new THREE.Scene(); room.background = new THREE.Color('#33415f');
  [['#ffffff', 0, 6, 2], [COLOURS.glow, -6, 1, 1], [COLOURS.red, 6, 0, -2], ['#fff3d0', 2, 2, 6]].forEach(([color, ...at]) => {
    const panel = new THREE.Mesh(new THREE.PlaneGeometry(4, 4), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(3), side: THREE.DoubleSide }));
    panel.position.set(...at); panel.lookAt(0, 0, 0); room.add(panel);
  });
  scene.environment = new THREE.PMREMGenerator(renderer).fromScene(room, .04).texture;
  const key = new THREE.DirectionalLight('#ffffff', 1.6); key.position.set(4, 7, 5); scene.add(key);

  const view = { element, renderer, scene, camera, visible: false, updates: [], pointer: { x: 0 } };
  new ResizeObserver(() => {
    const { clientWidth: width, clientHeight: height } = element;
    if (!width || !height) return;
    renderer.setSize(width, height);
    camera.aspect = width / height;
    // Pull the camera back on narrow stages so the whole scene stays in frame.
    camera.position.set(...position).multiplyScalar(Math.max(1, fit / camera.aspect));
    camera.lookAt(...target);
    camera.updateProjectionMatrix();
    renderer.render(scene, camera);
  }).observe(element);
  new IntersectionObserver(([entry]) => { view.visible = entry.isIntersecting; }).observe(element);
  views.push(view);
  return view;
}

function buildHero(car) {
  const view = createView(document.querySelector('[data-scene="hero"]'), { position: [0, 4.6, 11.5], target: [0, .2, 0], fit: 1.35 });
  const world = new THREE.Group(), turntable = group(world);
  view.scene.add(turntable);

  const track = (color, radiusX, radiusZ, lift, phase) => {
    const curve = new THREE.CatmullRomCurve3(Array.from({ length: 12 }, (_, i) => {
      const a = i / 12 * Math.PI * 2;
      return new THREE.Vector3(Math.cos(a) * radiusX, -1.3 + Math.sin(a * 2 + phase) * lift, Math.sin(a) * radiusZ);
    }), true);
    for (const [radius, opacity] of [[.035, 1], [.11, .22], [.24, .07]])
      world.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 200, radius, 10, true),
        new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending })));
    return curve;
  };
  const lanes = [track(COLOURS.glow, 4.3, 2.7, .3, 0), track(COLOURS.purple, 2.7, 1.5, .18, 2)];
  [{ lane: 0, start: 0, speed: .065 }, { lane: 0, start: .5, speed: .065 }, { lane: 1, start: .25, speed: -.09 }].forEach(({ lane, start, speed }) => {
    const runner = car.clone(true); runner.scale.setScalar(1.15); world.add(runner);
    const ahead = new THREE.Vector3();
    view.updates.push(time => {
      const t = ((start + time * speed) % 1 + 1) % 1;
      lanes[lane].getPointAt(t, runner.position);
      lanes[lane].getTangentAt(t, ahead).multiplyScalar(Math.sign(speed)).add(runner.position);
      runner.lookAt(world.localToWorld(ahead));
      runner.position.y += .04;
    });
  });

  [[star(), [0, 1.6, -.6], 1.15], [brick(COLOURS.red), [-3, 1.1, -.4], .9], [brick(COLOURS.accent, 3), [-1.7, .1, .4], .75],
    [brick(COLOURS.glow), [2.9, 1.7, -1], .7], [dinosaur(), [2.4, .3, .2], .85], [gamepad(), [-1.3, 2, -1.2], .75]]
    .forEach(([toy, [x, y, z], size], i) => {
      toy.position.set(x, y, z); toy.scale.setScalar(size); world.add(toy);
      view.updates.push(time => {
        toy.position.y = y + Math.sin(time * 1.3 + i * 1.7) * .16;
        toy.rotation.set(.25 + Math.sin(time * .6 + i) * .12, Math.sin(time * .5 + i * 2) * .5, Math.sin(time * .8 + i) * .1);
      });
    });

  addEventListener('pointermove', event => { view.pointer.x = event.clientX / innerWidth - .5; }, { passive: true });
  view.updates.push(() => { world.rotation.y += (view.pointer.x * .35 - world.rotation.y) * .05; });

  if (!reduced) {
    const whileLeaving = { trigger: '.hero', start: 'top top', end: 'bottom top', scrub: true };
    gsap.to(turntable.rotation, { y: 1.3, ease: 'none', scrollTrigger: whileLeaving });
    gsap.to(turntable.position, { y: -1, ease: 'none', scrollTrigger: whileLeaving });
    gsap.to('.hero-copy', { y: -70, opacity: .15, ease: 'none', scrollTrigger: whileLeaving });
  }
}

function buildCard(element, toy) {
  const view = createView(element, { position: [0, 1.1, 5.6], fov: 30 });
  const box = new THREE.Box3().setFromObject(toy), size = box.getSize(new THREE.Vector3());
  toy.position.sub(box.getCenter(new THREE.Vector3()));
  const spin = group(toy), turn = group(spin);
  turn.scale.setScalar(2.1 / Math.max(size.x, size.y, size.z));
  spin.rotation.y = -.6;
  view.scene.add(turn);

  let lastX = null;
  element.addEventListener('pointerdown', event => { lastX = event.clientX; element.setPointerCapture(event.pointerId); });
  element.addEventListener('pointermove', event => {
    if (lastX === null) return;
    spin.rotation.y += (event.clientX - lastX) * .012; lastX = event.clientX;
    view.renderer.render(view.scene, view.camera);
  });
  for (const type of ['pointerup', 'pointercancel']) element.addEventListener(type, () => { lastX = null; });
  view.updates.push((time, delta) => { if (lastX === null) spin.rotation.y += delta * .35; });

  if (!reduced) gsap.to(turn.rotation, { y: Math.PI * 2, ease: 'none', scrollTrigger: { trigger: element, start: 'top bottom', end: 'bottom top', scrub: 1 } });
}

// ---- start ----
try {
  const car = await loadCar();
  buildHero(car);
  const toys = { car: () => car.clone(true), bricks: () => group(...[[COLOURS.red, 0, -.25], [COLOURS.glow, .25, .22], [COLOURS.accent, -.1, .69]].map(([color, x, y]) => { const b = brick(color); b.position.set(x, y, 0); return b; })), dino: dinosaur, game: gamepad };
  document.querySelectorAll('.card-stage').forEach(element => buildCard(element, toys[element.dataset.scene]()));
  if (!reduced) gsap.from('.card', { y: 70, opacity: 0, duration: .8, stagger: .12, ease: 'power3.out', scrollTrigger: { trigger: '.cards', start: 'top 85%' } });
} catch (error) {
  // No WebGL: the page still works, only the 3D stages stay empty.
  console.warn('3D scenes are unavailable.', error);
}

let clock = 0;
for (const view of views) { view.updates.forEach(update => update(0, 0)); view.renderer.render(view.scene, view.camera); }
gsap.ticker.add((time, milliseconds) => {
  scroll.raf(time * 1000);
  if (reduced) return; // still frames only; dragging re-renders its own card
  const delta = Math.min(milliseconds / 1000, .05);
  clock += delta;
  for (const view of views) if (view.visible) {
    view.updates.forEach(update => update(clock, delta));
    view.renderer.render(view.scene, view.camera);
  }
});
scroll.on('scroll', ScrollTrigger.update);
window.ZunbellaLoader?.ready();
