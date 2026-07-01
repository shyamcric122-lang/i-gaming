const RM=matchMedia('(prefers-reduced-motion:reduce)').matches;

/* preloader */
(function(){
  const pre=document.getElementById('pre');if(!pre){start();return;}
  const bar=document.getElementById('preBar'),num=document.getElementById('preNum');
  const g=['7','♦','★','♠','♥','♣','◆'],rs=[document.getElementById('pr0'),document.getElementById('pr1'),document.getElementById('pr2')];
  if(RM){pre.remove();start();return;}
  let p=0;const shuffle=setInterval(()=>rs.forEach(r=>r&&(r.textContent=g[Math.floor(Math.random()*g.length)])),80);
  const t=setInterval(()=>{
    p+=Math.random()*16+7;
    if(p>=100){p=100;clearInterval(t);clearInterval(shuffle);rs.forEach(r=>r&&(r.textContent='7'));
      setTimeout(()=>{pre.classList.add('done');start();setTimeout(()=>pre.remove(),1000);},380);}
    if(bar)bar.style.width=p+'%';if(num)num.textContent=Math.floor(p);
  },120);
  setTimeout(()=>{if(document.body.contains(pre)){clearInterval(t);clearInterval(shuffle);pre.classList.add('done');start();setTimeout(()=>pre.remove(),1000);}},3600);
})();

function start(){
  document.body.classList.add('boot');
  const live=document.getElementById('live');if(live)setTimeout(()=>live.classList.add('show'),1600);
}

/* lenis + progress + marquee skew */
let velocity=0;
addEventListener('load',()=>{
  const prog=document.querySelector('.progress'),cssDriven=window.CSS&&CSS.supports&&CSS.supports('animation-timeline:scroll()');
  function setProg(){if(prog&&!cssDriven){const h=document.documentElement;prog.style.transform='scaleX('+((h.scrollTop)/(h.scrollHeight-h.clientHeight)||0)+')';}}
  if(window.Lenis && !RM){
    const lenis=new Lenis({lerp:.1});
    function raf(t){lenis.raf(t);requestAnimationFrame(raf);}requestAnimationFrame(raf);
    lenis.on('scroll',e=>{velocity=e.velocity||0;setProg();});
    document.querySelectorAll('a[href^="#"]').forEach(a=>a.addEventListener('click',ev=>{
      const id=a.getAttribute('href');if(id.length>1&&document.querySelector(id)){ev.preventDefault();lenis.scrollTo(id,{offset:-70});}
    }));
  }else{addEventListener('scroll',setProg);}
  setProg();
  const tracks=document.querySelectorAll('.marquee-track');
  if(tracks.length&&!RM)(function tick(){velocity*=.9;const sk=Math.max(-10,Math.min(10,velocity*1.4));tracks.forEach(t=>t.style.transform=`skewX(${sk}deg)`);requestAnimationFrame(tick);})();
});

/* sticky-stack offsets */
document.querySelectorAll('.stk').forEach((s,i)=>{s.style.top=(110+i*22)+'px';});

/* cursor + aurora */
(function(){
  const c=document.querySelector('.cursor'),d=document.querySelector('.cursor-dot'),au=document.getElementById('aurora');
  if(!matchMedia('(hover:hover)').matches){if(c)c.style.display='none';if(d)d.style.display='none';return;}
  let mx=innerWidth/2,my=innerHeight/2,cx=mx,cy=my,ax=mx,ay=my;
  addEventListener('mousemove',e=>{mx=e.clientX;my=e.clientY;if(d)d.style.transform=`translate(${mx}px,${my}px) translate(-50%,-50%)`;});
  (function loop(){cx+=(mx-cx)*.18;cy+=(my-cy)*.18;ax+=(mx-ax)*.06;ay+=(my-ay)*.06;
    if(c)c.style.transform=`translate(${cx}px,${cy}px) translate(-50%,-50%)`;
    if(au)au.style.transform=`translate(${ax}px,${ay}px) translate(-50%,-50%)`;requestAnimationFrame(loop);})();
  document.querySelectorAll('a,button,.card,.tile,.lever,input,select,textarea,details summary').forEach(el=>{
    el.addEventListener('mouseenter',()=>c&&c.classList.add('grow'));
    el.addEventListener('mouseleave',()=>c&&c.classList.remove('grow'));
  });
})();

/* nav scroll + mobile drawer */
const nav=document.getElementById('nav');
if(nav)addEventListener('scroll',()=>nav.classList.toggle('scrolled',scrollY>30));
const tgl=document.getElementById('navToggle'),drawer=document.getElementById('drawer'),dClose=document.getElementById('drawerClose');
if(tgl&&drawer){tgl.addEventListener('click',()=>drawer.classList.add('open'));
  if(dClose)dClose.addEventListener('click',()=>drawer.classList.remove('open'));
  drawer.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>drawer.classList.remove('open')));}

/* reveal */
const io=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target);}}),{threshold:.14});
document.querySelectorAll('.reveal').forEach(el=>io.observe(el));

/* scramble eyebrows */
function scramble(el){const fin=el.dataset.final,chars='!<>-_\\/[]{}—=+*^?#________';let frame=0;const len=fin.length;
  const q=[...fin].map(()=>({s:Math.floor(Math.random()*18),e:Math.floor(Math.random()*18)+18}));
  (function up(){let out='',done=0;for(let i=0;i<len;i++){if(frame>=q[i].e){done++;out+=fin[i];}else if(frame>=q[i].s){out+=chars[Math.floor(Math.random()*chars.length)];}}el.textContent=out;if(done<len){frame++;requestAnimationFrame(up);}else el.textContent=fin;})();}
if(!RM){const sio=new IntersectionObserver(es=>es.forEach(e=>{if(e.isIntersecting){const el=e.target;el.dataset.final=el.textContent;scramble(el);sio.unobserve(el);}}),{threshold:.6});
document.querySelectorAll('.eyebrow').forEach(el=>sio.observe(el));}

/* counters */
const cio=new IntersectionObserver(es=>es.forEach(e=>{
  if(!e.isIntersecting)return;cio.unobserve(e.target);
  const el=e.target,end=parseFloat(el.dataset.count),suf=el.dataset.suffix||'',dec=(end%1!==0)?2:0;let s=null;
  function step(t){if(!s)s=t;const p=Math.min((t-s)/1400,1),val=end*(1-Math.pow(1-p,3));el.textContent=val.toFixed(dec)+(p>=1?suf:'');if(p<1)requestAnimationFrame(step);}
  requestAnimationFrame(step);
}),{threshold:.5});
document.querySelectorAll('[data-count]').forEach(el=>cio.observe(el));

/* card tilt + spotlight */
document.querySelectorAll('.tilt').forEach(card=>{
  card.addEventListener('mousemove',e=>{const r=card.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
    card.style.setProperty('--mx',x+'px');card.style.setProperty('--my',y+'px');
    const rx=((y/r.height)-.5)*-6,ry=((x/r.width)-.5)*6;card.style.transform=`translateY(-6px) perspective(900px) rotateX(${rx}deg) rotateY(${ry}deg)`;});
  card.addEventListener('mouseleave',()=>card.style.transform='');
});

/* magnetic */
if(matchMedia('(hover:hover)').matches)document.querySelectorAll('.magnetic').forEach(b=>{
  b.addEventListener('mousemove',e=>{const r=b.getBoundingClientRect();b.style.transform=`translate(${(e.clientX-r.left-r.width/2)*.3}px,${(e.clientY-r.top-r.height/2)*.4}px)`;});
  b.addEventListener('mouseleave',()=>b.style.transform='');
});

/* slot lever */
const lever=document.getElementById('lever');
if(lever)lever.addEventListener('click',()=>document.querySelectorAll('.reel-track').forEach((t,i)=>{t.style.animation='none';t.offsetHeight;t.style.animation=`roll ${1+i*.25}s cubic-bezier(.15,.7,.2,1) 2`;setTimeout(()=>{t.style.animation='';},10);}));

/* FAQ single-open + lenis resize */
document.querySelectorAll('.faq details').forEach(d=>d.addEventListener('toggle',()=>{if(d.open)d.parentElement.querySelectorAll('details').forEach(o=>{if(o!==d)o.open=false;});}));

/* lead form */
const lf=document.getElementById('leadForm');
if(lf)lf.addEventListener('submit',e=>{e.preventDefault();const f=e.target;if(!f.name.value.trim()||!f.email.value.trim()){f.reportValidity&&f.reportValidity();return;}
  const ok=document.getElementById('okMsg');if(ok)ok.classList.add('show');f.querySelector('button').textContent='Sent ✓';});

/* live ticker */
(function(){
  const feed=document.getElementById('liveFeed'),live=document.getElementById('live');if(!feed)return;
  const x=document.getElementById('liveX');if(x)x.addEventListener('click',()=>live.classList.remove('show'));
  const names=['Lucas M.','Priya S.','Diego R.','Anna K.','Yuki T.','Omar A.','Sofia L.','Chen W.','Ravi P.','Mia H.'];
  const flags=['🇧🇷','🇮🇳','🇪🇸','🇩🇪','🇯🇵','🇦🇪','🇮🇹','🇸🇬','🇿🇦','🇨🇦'];
  const games=['Aviator · Crash','Lightning Roulette · Live','Sweet Bonanza · Slots','Blackjack VIP · Live','Mega Moolah · Jackpot','Texas Hold\'em · Poker','Plinko · Crash','Gonzo\'s Quest · Slots'];
  const rnd=a=>a[Math.floor(Math.random()*a.length)];
  const tw=e=>`<img class="emoji" alt="" src="https://cdn.jsdelivr.net/gh/jdecked/twemoji@15.1.0/assets/svg/${[...e].map(c=>c.codePointAt(0).toString(16)).filter(h=>h!=='fe0f').join('-')}.svg">`;
  setInterval(()=>{const amt=(Math.random()*9000+180).toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g,',');
    feed.classList.add('swap');
    setTimeout(()=>{feed.innerHTML=`<div style="display:flex;align-items:center;gap:11px"><span class="flag">${tw(rnd(flags))}</span><div class="info"><b>${rnd(names)}</b> won <span class="win">$${amt}</span><br><small>${rnd(games)}</small></div></div>`;feed.classList.remove('swap');},360);
  },4200);
})();
