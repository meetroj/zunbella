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

Visit http://127.0.0.1:8796/loading.html for an isolated preview with a replay button. Edit `css/loader.css` for layout and `js/loader.js` for timing, colour, and movement. The loader draws `assets/logo/zlogo-hd.webp`, a 1200x600 copy rebuilt from the original 300x150 `zlogo.webp`; replace it with the designer's vector or high-resolution file when available. The moving letters, star and cube are separate images in `assets/logo/parts/`, so they need regenerating whenever the logo changes. The preview is also included in `npm.cmd run build`.


## Smooth scrolling

Lenis 1.3.30 is bundled locally in `vendor/lenis/` and initialized in `js/scroll.js`. It runs inside the showroom animation loop. Scene navigation uses Lenis and scene progress follows the same scroll position directly, avoiding stacked scroll easing. Touch scrolling remains native and reduced-motion preferences are respected. The scroll controller waits for the loading screen to finish before allowing page scroll.

The loading screen now uses deeper strip colours over a yellow base. It exits by sliding upward with a rounded yellow lower edge. The isolated preview includes the exit transition and can be replayed.

The current loader starts on white, uses coordinated light-blue curtains for clearer logo contrast, settles on sky blue, and exits upward through a scalloped cloud silhouette. The multicoloured logo keeps its original colours without the white outline.

The current sequence opens white, introduces eight colourful curtains, and finishes on dark blue (#153c63). The upward exit carries a white cloud bank made from overlapping puffs of varied sizes, with fewer larger visible clouds on small screens.

## Current home page

The loading animation plays, then slides up to reveal the hero: a header and headline (`index.html`, `css/hero.css`) over the photo `assets/bg/hero-bg-clear.webp` (the original without the plant at the bottom left) with four toy cars on thin, glossy cream stands drawn in 3D on top (`js/hero.js`, `css/hero.css`). Every few seconds the blocks glide one place on (front, left, back, right), each carrying its own car; they sink low in front and rise at the back. Every car shows its front, turned the same way. Hovering a toy turns it slowly and swings its doors open; dragging turns it by hand (a sideways swipe on touch screens). Move away and it turns back to the front with its doors shut. The set waits while a toy is hovered.

Scrolling brings the toy in front closer: the header and headline fade, its base sinks to the floor, the toy drives down to fresh floor below the photo with its wheels rolling while the view travels along, a new base lifts it there, the other toys blur and fade away, and its details (the matching `toy-details` panel in `index.html`) fill in on the right. Scrolling on, the base sinks again, the toy drives off to the left on its wheels, its details leave with it, and "Shop by age" (`.ages` in `index.html`) follows it in from the right; then the six age cards fill in one by one. After that the same toy comes back from the right and follows a winding road, past a scene for trains, remote control and construction (`.kinds` in `index.html`, `ROAD` in `js/hero.js`). After the last stop the view glides on to where the road bends down; the toy follows it out of the picture and comes back out of it with a flag on its back that shows the text of `.about` in `index.html` (`ABOUT` in `js/hero.js`). Scrolling back reverses it. Whichever toy is in front when the scroll starts is the one shown. Timing: `STORY`, `FEATURE` and `BLUR` in `js/hero.js`; the page height follows `STORY.length`.

Lenis (`vendor/lenis/`) smooths the wheel and is stepped by the same loop that draws the 3D. To stay fast, everything that stands still is drawn once into a saved picture (`still`, with softer copies in `soft`) and reused; only the moving toy, its shadow and the smoke are drawn every frame. All four toys are redrawn only while the set changes places.

- Timing and handling: `HOLD`, `MOVE`, `SPIN`, `DOORS`, `FACING` and `DRAG` at the top of `js/hero.js`. Starting places, colours and open doors: the `BLOCKS` table. Path: `WIDE` and `TALL` (portrait). Heights: `FRONT` and `BACK`. Keep the blocks from touching if you change the path or `RADIUS`.
- The 3D camera is matched to the photo's perspective and crop, so a new photo needs new `PHOTO` numbers.
- Roadside scenes: `assets/road/<data-scene>.webp` (1500x860, transparent, the floor line 169 px above the bottom edge), also rendered for this page. To add a stop, add an `<article data-scene="name">` and its picture; the scroll length follows by itself. The `#kind-...` links have no shop pages yet.
- The toy pictures on the age cards (`assets/ages/*.webp`, 520x600, transparent) are placeholders rendered for this page; replace them with product photos of the same size. The card links (`#age-...`) have no shop pages yet.
- The hero uses lighter copies of the cars in `assets/models/hero/`. After changing a car, run `npm run hero-models` (see the install line in `scripts/hero-models.mjs`).

The previous showroom (header, hero, category cards and their scripts) is kept in `old-site/`, which the build does not copy. Sections above that describe the showroom, scrolling and clouds refer to that older version.

## 3D toy cars

Original models generated by the scripts in `scripts/car/`; nothing is copied from the photos. They use real-world toy size (1:24), face +Z, and keep doors, wheels, glass, interior and accessories as separately named nodes.

| File in `assets/models/` | Script | Moving parts |
| --- | --- | --- |
| `luxury-suv.glb` | `luxury_suv.py` | coach doors: front pair hinged at the front, rear pair at the back |
| `offroad-suv.glb` | `offroad_suv.py` | four front-hinged doors |
| `sports-car.glb` | `sports_car.py` | scissor doors and engine cover (`EngineLid`) |
| `rock-crawler.glb` | `rock_crawler.py` | none; has green lights and a smoke outlet |

The files are about 4 to 6.5 MB each: positions and normals are stored in 16 bits (`KHR_mesh_quantization`, which the bundled GLTFLoader and current Blender read), wheels share one mesh, and contact shading is baked in as an occlusion map on UV set 1.

Every moving part has its own opening animation named after its node (`Door_FL`, `Door_FR`, ...), plus `AllDoors`. Files load closed.

`car.html` shows all four: pick a car, drag to turn, click a door to open or close it. On the rock crawler, the Smoke button or a click on the smoke module switches the blue smoke. The smoke is drawn by `js/car.js` at the model's `SmokeOutlet` node, so other viewers show the car without it. Link to one car with `car.html?car=crawler` (`luxury`, `offroad`, `sports`, `crawler`); add `&doors=closed` or `&smoke=off` to change how it starts.

Rebuild after editing with, for example, `py -3.12 scripts/car/sports_car.py` (needs numpy, scipy and pillow). `meshkit.py` holds the shared mesh tools and `textures.py` the textures. The designs, names and emblems belong to their trademark owners.
