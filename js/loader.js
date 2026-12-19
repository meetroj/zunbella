// The letters, star, and block are pieces of the supplied logo artwork.
// They remain separate DOM elements so each can bounce independently.
const logoURL = new URL('../assets/logo/zlogo-hd.webp', import.meta.url).href;
const root = document.querySelector('#loading');
const preview = document.body.hasAttribute('data-loader-preview');
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const duration = reduced ? 180 : 4200;
const letters = [
  ['Z',17,40,'#09a3eb','#e7f5ff'], ['u',57,39,'#ffca21','#fff4ce'],
  ['n',96,37,'#ff6249','#ffebe4'], ['b',133,41,'#14528c','#e8efff'],
  ['e',174,39,'#14528c','#e5f0fb'], ['l',213,16,'#08a5ef','#e5f7ff'],
  ['l',229,18,'#ff604b','#ffe9e0'], ['a',247,38,'#ff604b','#fff0d8']
];
const curtainColours=['#069fe8','#ffce36','#f46a50','#37bfa5','#8a7ae7','#33b6e7','#f591bd','#ff9c45'];
// One image per piece, all on the logo's 300x150 canvas, so a piece is never sliced by a neighbour's box.
const partURL = name => new URL(`../assets/logo/parts/${name}.webp`, import.meta.url).href;
const partNames = ['z','u','n','b','e','l1','l2','a','star','cube'];
function sprite(name,x,y,w,h) {
  return `<svg viewBox="${x} ${y} ${w} ${h}" xmlns="http://www.w3.org/2000/svg" aria-hidden="true" focusable="false"><image href="${partURL(name)}" width="300" height="150"/></svg>`;
}
root.setAttribute('role','status');
root.setAttribute('aria-live','polite');
root.setAttribute('aria-label','Loading Zunbella');
root.innerHTML = `<div class="loader-centre"><div class="loader-mark" aria-hidden="true"><div class="loader-strips">${letters.map((letter,i)=>`<div class="loader-strip" style="--strip-left:${i*100/letters.length}%;--strip-colour:${curtainColours[i]}"><div class="loader-strip-fill"></div></div>`).join('')}</div><div class="loader-art"><div class="loader-word">${letters.map(([letter,x,width],i)=>`<div class="loader-letter" data-letter="${letter}" style="--letter-width:${width/268*100}%;--letter-ratio:${width}/60">${sprite(partNames[i],x,65,width,60)}</div>`).join('')}</div><div class="loader-star">${sprite('star',140,0,90,83)}</div><div class="loader-cube">${sprite('cube',80,22,60,56)}</div></div><img class="loader-lockup" src="${logoURL}" width="300" height="150" alt=""></div></div><div class="loader-caption"><div class="loader-beats" aria-hidden="true">${letters.map(letter=>`<div class="loader-beat" style="--beat-colour:${letter[3]}"></div>`).join('')}</div><div class="loader-caption-text">A LITTLE WORLD OF WONDER</div><button class="loader-retry" type="button">Try again</button></div><div class="loader-status">Opening a little world of play.</div>`;
// The curtains belong to the viewport, independently of the centred logo.
root.prepend(root.querySelector('.loader-strips'));
// The supplied WebP has near-transparent ink pixels. Clamp solid ink to opaque,
// retaining a smooth alpha ramp at its silhouette; leave the source file intact.
root.insertAdjacentHTML('afterbegin','<svg class="loader-filter-defs" style="position:absolute;width:0;height:0;overflow:hidden" aria-hidden="true" focusable="false"><defs><filter id="loader-solid-ink" color-interpolation-filters="sRGB"><feComponentTransfer><feFuncA type="linear" slope="1.12"/></feComponentTransfer></filter></defs></svg>');


document.body.classList.add('loader-active');
let animations=[], sceneReady=false, sequenceDone=false, exiting=false, failed=false, run=0;
function animate(element,keyframes,options) {
  const animation=element.animate(keyframes,{fill:'both',...options});
  animations.push(animation); return animation;
}
// Slide up once both the animation has played and the page behind has called ready().
async function leave() {
  if(!sceneReady || !sequenceDone || exiting || failed) return;
  exiting=true; root.dataset.state='leaving';
  const exit=animate(root,reduced?[{opacity:1},{opacity:0}]:[{transform:'translate3d(0,0,0)'},{transform:'translate3d(0,-100%,0)'}],
    {duration:reduced?120:1000,easing:reduced?'ease-out':'cubic-bezier(.76,0,.24,1)'});
  await exit.finished.catch(()=>{});
  root.hidden=true;root.dataset.state='complete';document.body.classList.remove('loader-active');
  window.dispatchEvent(new CustomEvent('zunbella:intro-complete'));
}
async function start() {
  if(failed) return;
  const current=++run; animations.forEach(animation=>animation.cancel());animations=[];
  root.hidden=false;root.style.opacity='1';root.style.transform='translate3d(0,0,0)';document.body.classList.add('loader-active');root.dataset.state='playing';
  if(reduced) {
    root.style.background='#ffffff';root.querySelector('.loader-art').style.opacity='0';root.querySelector('.loader-lockup').style.opacity='1';
  } else {
    root.style.background='#ffffff';root.querySelector('.loader-art').style.opacity='1';root.querySelector('.loader-lockup').style.opacity='0';
    animate(root,[
      {backgroundColor:'#ffffff',offset:0},
      {backgroundColor:'#ffffff',offset:.6},
      {backgroundColor:'#00c6e3',offset:.8},
      {backgroundColor:'#00c6e3',offset:1}
    ],{duration,easing:'linear'});
    animate(root.querySelector('.loader-caption-text'),[
      {color:'#173e5f85',offset:0},{color:'#173e5f85',offset:.6},
      {color:'#245675',offset:.8},{color:'#245675',offset:1}
    ],{duration,easing:'linear'});
    root.querySelectorAll('.loader-strip-fill').forEach((strip,i)=>{
      const delay=40+i*180, total=3600-delay;
      animate(strip,[
        {transform:'scaleY(0)',opacity:1,offset:0,easing:'cubic-bezier(.22,.68,.35,1)'},
        {transform:'scaleY(1)',opacity:1,offset:450/total},
        {transform:'scaleY(1)',opacity:1,offset:(2950-delay)/total,easing:'cubic-bezier(.22,.68,.35,1)'},
        {transform:'scaleY(0)',opacity:1,offset:1}
      ],{duration:total,delay,easing:'linear'});
    });
    root.querySelectorAll('.loader-letter').forEach((letter,i)=>{
      const direction=i%2?1:-1;
      animate(letter,[
        {opacity:0,transform:`translateY(-85%) rotate(${direction*18}deg) scale(.7)`,offset:0},
        {opacity:1,transform:`translateY(8%) rotate(${-direction*5}deg) scale(1.04,.92)`,offset:.54},
        {opacity:1,transform:`translateY(-13%) rotate(${direction*3}deg) scale(.98,1.04)`,offset:.76},
        {opacity:1,transform:'translateY(0) rotate(0) scale(1)',offset:1}
      ],{duration:700,delay:120+i*180,easing:'cubic-bezier(.22,.68,.35,1)'});
    });
    animate(root.querySelector('.loader-star'),[
      {opacity:0,transform:'translateY(-100%) rotate(-28deg) scale(.35)',offset:0},
      {opacity:1,transform:'translateY(7%) rotate(10deg) scale(1.08,.92)',offset:.45},
      {opacity:1,transform:'translateY(-15%) rotate(-8deg) scale(.98,1.03)',offset:.66},
      {opacity:1,transform:'translateY(0) rotate(5deg) scale(1)',offset:.82},
      {opacity:1,transform:'translateY(0) rotate(0) scale(1)',offset:1}
    ],{duration:1000,delay:1550,easing:'ease-out'});
    animate(root.querySelector('.loader-cube'),[
      {opacity:0,transform:'translate(160%,-70%) rotate(-100deg) scale(.5)',offset:0},
      {opacity:1,transform:'translate(180%,-160%) rotate(40deg) scale(.95)',offset:.2},
      {opacity:1,transform:'translate(155%,-15%) rotate(145deg) scale(1)',offset:.38},
      {opacity:1,transform:'translate(100%,-155%) rotate(230deg) scale(.98)',offset:.6},
      {opacity:1,transform:'translate(-4%,10%) rotate(355deg) scale(1.04,.93)',offset:.87},
      {opacity:1,transform:'translate(0,0) rotate(360deg) scale(1)',offset:1}
    ],{duration:1550,delay:2100,easing:'ease-in-out'});
    animate(root.querySelector('.loader-lockup'),[{opacity:0},{opacity:1}],{duration:1,delay:3900});
    animate(root.querySelector('.loader-art'),[{opacity:1},{opacity:0}],{duration:1,delay:3900});
    root.querySelectorAll('.loader-beat').forEach((beat,i)=>animate(beat,[{opacity:.2,transform:'scale(.8)'},{opacity:1,transform:'scale(1)'}],{duration:250,delay:120+i*180}));
  }
  const timer=animate(root.querySelector('.loader-status'),[{opacity:1},{opacity:1}],{duration});
  await timer.finished.catch(()=>{});
  if(current!==run || failed) return;
  sequenceDone=true;root.dataset.state='waiting';root.setAttribute('aria-label','Zunbella');
  leave();
}
function fail() {
  if(root.hidden || preview || failed) return;
  failed=true;root.dataset.state='error';
  animations.forEach(animation=>animation.finish());
  root.style.opacity='1';
  root.querySelector('.loader-caption-text').textContent='We couldn’t open the showroom. Please try again.';
  root.querySelector('.loader-status').textContent='The showroom could not load.';
}
root.querySelector('.loader-retry').onclick=()=>location.reload();
window.ZunbellaLoader={ready(){sceneReady=true;leave()},fail,replay(){if(preview)start()},get state(){return root.dataset.state}};
if(preview) document.querySelector('[data-replay]').onclick=()=>start();
else {window.addEventListener('error',fail,{once:true});window.addEventListener('unhandledrejection',fail,{once:true});}
Promise.all([logoURL, ...partNames.map(partURL)].map(src => { const image = new Image(); image.src = src; return image.decode(); }))
  .then(() => start()).catch(fail);
