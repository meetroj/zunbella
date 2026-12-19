import Lenis from '../vendor/lenis/lenis.js';

// The showroom calls raf() from its own frame loop, keeping scroll and 3D in sync.
const scroll = new Lenis({
  autoRaf: false,
  lerp: .16,
  smoothWheel: true,
  syncTouch: false,
  wheelMultiplier: 1,
  respectReducedMotion: true,
  anchors: true
});

if (window.ZunbellaLoader && window.ZunbellaLoader.state !== 'complete') {
  scroll.stop();
  window.addEventListener('zunbella:intro-complete', () => {
    scroll.start();
    scroll.resize();
  }, { once: true });
}

window.lenis = scroll;
export default scroll;
