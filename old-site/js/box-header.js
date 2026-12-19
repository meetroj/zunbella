const header = document.querySelector('.toy-box-header');
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
let previous = window.scrollY, travel = 0, direction = 0;
let hideTimer, openTimer, ready = false, visible = false;

function show() {
  clearTimeout(hideTimer);
  clearTimeout(openTimer);
  visible = true;
  header.inert = false;
  header.removeAttribute('aria-hidden');
  const wasAway = header.classList.contains('is-away');
  header.classList.remove('is-away');
  // Bring the closed box back before unfolding the lids and lifting the text.
  openTimer = setTimeout(() => header.classList.add('is-open'), reduced ? 0 : wasAway ? 180 : 40);
  header.dataset.boxState = 'open';
}

function hide() {
  clearTimeout(openTimer);
  clearTimeout(hideTimer);
  visible = false;
  header.classList.remove('is-open');
  header.inert = true;
  header.setAttribute('aria-hidden', 'true');
  header.dataset.boxState = 'closing';
  // The sides tuck in, then the front folds over them before the box leaves.
  hideTimer = setTimeout(() => {
    header.classList.add('is-away');
    header.dataset.boxState = 'hidden';
  }, reduced ? 0 : 720);
}

function onScroll() {
  const current = Math.max(0, window.scrollY);
  const delta = current - previous;
  previous = current;
  if (!ready || Math.abs(delta) < .5) return;
  if (current < 35) {
    if (!visible) show();
    travel = 0;
    return;
  }
  const nextDirection = Math.sign(delta);
  if (nextDirection !== direction) travel = 0;
  direction = nextDirection;
  travel += Math.abs(delta);
  if (travel < 14) return;
  if (direction > 0 && visible && !header.querySelector(':focus-visible')) hide();
  if (direction < 0 && !visible) show();
}

function start() {
  ready = true;
  previous = window.scrollY;
  show();
}
header.classList.add('is-away');
header.inert = true;
header.setAttribute('aria-hidden', 'true');
window.addEventListener('scroll', onScroll, { passive: true });
header.addEventListener('focusin', () => { if (ready && !visible) show(); });
// Keyboard users can recover the navigation even while it is off-screen.
window.addEventListener('keydown', event => {
  if (ready && event.key === 'Tab' && !visible) show();
});
if (!window.ZunbellaLoader || window.ZunbellaLoader.state === 'complete') start();
else window.addEventListener('zunbella:intro-complete', start, { once: true });
