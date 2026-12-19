# Zunbella

An interactive toy showroom built with HTML, CSS, vanilla JavaScript, and a locally bundled Three.js module. This project starts from the original showroom concept you selected.

## Run locally

Requires Node.js 18 or newer. No package installation, API keys, or external services are needed.

Open a terminal in this folder:

```powershell
cd C:\Users\meetr\Desktop\zunbella
npm.cmd run dev
```

Visit http://127.0.0.1:8796. You can also double-click `start-preview.cmd`. Stop the server with Ctrl+C. On terminals that support it, `npm run dev` works too. Refresh your browser after editing files.

## Project structure

```text
zunbella/
  index.html                  Page content and navigation
  css/styles.css              Styling, responsive layout, transitions
  js/main.js                  Three.js scene, scroll animation, interactions
  assets/favicon.svg          Site icon
  assets/models/              Toy car model and credits
  vendor/                     Local Three.js, GLTFLoader, and license
  scripts/server.cjs          Local development / preview server
  scripts/build.cjs           Static deployment build
  package.json                Development and build commands
```

## Build for hosting

```powershell
npm.cmd run build
npm.cmd run preview
```

The build copies the website files into `dist/`. The production preview runs at http://127.0.0.1:4173. Upload the contents of `dist/` to a static web host, preserving the folder structure. No video recordings or development scripts are included in the build. Open the website through an HTTP server so browser module imports and model loading work.

## Interactions

Scroll or use the navigation to explore the collection. Drag to rotate a toy, spin the car, tip the truck, and twist the puzzle. Shopping buttons use a sample bag; they are not connected to checkout. The closing store link opens the existing Zunbella shop.

## Models and licenses

The green car is the CC0 ToyCar asset from Khronos glTF Sample Assets, initially modeled by Guido Odendahl with extensions and composition by Eric Chadwick. See `assets/models/README.md` and `assets/models/ToyCar-LICENSE.md`. Three.js is distributed under its retained MIT license in `vendor/THREE-LICENSE.txt`. The truck and puzzle use procedural geometry. Models are illustrative category displays, not verified replicas of the store's products.


## Loading animation

The homepage begins with a letter-by-letter logo animation inspired by the supplied Star Juggler reference. Eight full-height coloured curtain panels rise one by one and cover the entire viewport while the letters arrive, the star bounces in, and the block makes a juggling arc before the full supplied logo settles. The introduction finishes before revealing the ready showroom. If the 3D assets take longer, the loader stays visible until they are ready. Reduced motion preferences use a static logo and a short fade.

Visit http://127.0.0.1:8796/loading.html for an isolated preview with a replay button. Edit `css/loader.css` for layout and `js/loader.js` for timing, colour, and movement. All artwork uses `assets/logo/zlogo.webp`. The preview is also included in `npm.cmd run build`.


## Smooth scrolling

Lenis 1.3.30 is bundled locally in `vendor/lenis/` and initialized in `js/scroll.js`. It runs inside the showroom animation loop. Scene navigation uses Lenis and scene progress follows the same scroll position directly, avoiding stacked scroll easing. Touch scrolling remains native and reduced-motion preferences are respected. The scroll controller waits for the loading screen to finish before allowing page scroll.

The loading screen now uses deeper strip colours over a yellow base. It exits by sliding upward with a rounded yellow lower edge. The isolated preview includes the exit transition and can be replayed.

The current loader starts on white, uses coordinated light-blue curtains for clearer logo contrast, settles on sky blue, and exits upward through a scalloped cloud silhouette. The multicoloured logo keeps its original colours without the white outline.

The current sequence opens white, introduces eight colourful curtains, and finishes on dark blue (#153c63). The upward exit carries a white cloud bank made from overlapping puffs of varied sizes, with fewer larger visible clouds on small screens.

## Colour palette

Defined as CSS variables in `css/styles.css`: `--background` #0B1020, `--section-alt` #111B2E, `--card` #16243A, `--accent` #FFC928, `--glow` #56CCFF, `--red` #FF6B6B, `--purple` #8B6CE8, `--text` #EAF2FF. Dark backgrounds, colourful toys.

## 3D and scroll animation

`js/main.js` builds the hero scene (floating toys, cars on glowing tracks) and the four draggable category toys with Three.js. GSAP 3.15.1 and ScrollTrigger (`vendor/gsap/`, [standard licence](https://gsap.com/standard-license)) drive the scroll animation, with Lenis for smooth scrolling. The car is the CC0 `ToyCar.glb`; the other toys are built from simple shapes and can be replaced with real models.

## 3D toy cars

Original models generated by the scripts in `scripts/car/`; nothing is copied from the photos. They use real-world toy size (1:24), face +Z, and keep doors, wheels, glass, interior and accessories as separately named nodes.

| File in `assets/models/` | Script | Moving parts |
| --- | --- | --- |
| `luxury-suv.glb` | `luxury_suv.py` | coach doors: front pair hinged at the front, rear pair at the back |
| `offroad-suv.glb` | `offroad_suv.py` | four front-hinged doors |
| `sports-car.glb` | `sports_car.py` | scissor doors and engine cover (`EngineLid`) |
| `rock-crawler.glb` | `rock_crawler.py` | none; has green lights and a smoke outlet |

The files are 4 to 6 MB each: positions and normals are stored in 16 bits (`KHR_mesh_quantization`, which the bundled GLTFLoader and current Blender read), wheels share one mesh, and contact shading is baked in as an occlusion map on UV set 1.

Every moving part has its own opening animation named after its node (`Door_FL`, `Door_FR`, ...), plus `AllDoors`. Files load closed.

`car.html` shows all four: pick a car, drag to turn, click a door to open or close it. On the rock crawler, the Smoke button or a click on the smoke module switches the blue smoke. The smoke is drawn by `js/car.js` at the model's `SmokeOutlet` node, so other viewers show the car without it. Link to one car with `car.html?car=crawler` (`luxury`, `offroad`, `sports`, `crawler`); add `&doors=closed` or `&smoke=off` to change how it starts.

Rebuild after editing with, for example, `py -3.12 scripts/car/sports_car.py` (needs numpy, scipy and pillow). `meshkit.py` holds the shared mesh tools and `textures.py` the textures. The designs, names and emblems belong to their trademark owners.
