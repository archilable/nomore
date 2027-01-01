{
const root=document.documentElement,app=document.getElementById('app'),q=(s,e=document)=>e.querySelector(s),qa=(s,e=document)=>[...e.querySelectorAll(s)];
let hero,timer,list=[],at=0,back=null;
const light=(n,user)=>{if(user){held=true;clearTimeout(timer);root.classList.add('quick')}root.classList.toggle('night',n);qa('.sw button').forEach(b=>b.setAttribute('aria-pressed',(b.dataset.t==='night')===n))};
// 낮과 밤이 천천히 오간다. 밤에 더 오래 머물고, 낮·밤을 누르거나 화면 밖이면 멈춘다
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;let held=still,seen=true;
const turn=ms=>{clearTimeout(timer);if(held||!seen||document.hidden)return;timer=setTimeout(()=>{const n=!root.classList.contains('night');light(n);turn(n?13500:8500)},ms)};
// 스크롤: 머리줄, 하루의 시간, 아래 막대
let hour='',label='';
const scene=h=>{if(h===hour)return;hour=h;if(h)root.dataset.h=h;else delete root.dataset.h;if(!h)return;
 const a=qa('.rl a'),i=a.findIndex(x=>x.hash==='#h'+h),im=qa('.si');a.forEach((x,k)=>k===i?x.setAttribute('aria-current','true'):x.removeAttribute('aria-current'));
 const on=()=>{if(hour===h)im.forEach((x,k)=>x.classList.toggle('on',k===i))},g=q('img',im[i]);g.complete&&g.naturalWidth?on():g.addEventListener('load',on,{once:true})};
const say=t=>{if(t===label)return;label=t;const b=q('.bar'),[x,y]=t.split('|');b.classList.add('sw1');setTimeout(()=>{if(label!==t)return;q('b',b).textContent=x;q('em',b).textContent=y;b.classList.remove('sw1')},still?0:200)};
let tick=0;
const onScroll=()=>{tick=0;if(!hero)return;peek();const h=hero.offsetHeight-70,vh=innerHeight,y=scrollY,c=(s,v)=>root.classList.toggle(s,v);
 c('solid',y>h);c('mid',y>h*.45&&y<=h);c('gone',y>60);c('ends',q('#book').getBoundingClientRect().top<vh-40);
 const v=y<h+70;if(v!==seen){seen=v;turn(root.classList.contains('night')?6000:3000)}
 const d=q('#day').getBoundingClientRect(),line=vh*(innerWidth>760?.5:.74);let s=null;
 if(d.top<line&&d.bottom>80)for(const e of qa('.sc'))if(e.getBoundingClientRect().top<line)s=e;
 scene(s?s.id.slice(1):'');
 const r=s||qa('.room').find(e=>{const b=e.getBoundingClientRect();return b.top<vh*.6&&b.bottom>vh*.4});say((r||q('.bar')).dataset.bar)};
// 객실 사진: 몇 번째인지와 남은 사진을 선과 숫자로. 처음 보일 때 한 번 살짝 밀려 옆에 더 있음을 알린다
const count=l=>{const p=l.nextElementSibling,a=[...l.children],max=l.scrollWidth-l.clientWidth;if(max<2)return;const f=Math.min(1,Math.max(0,l.scrollLeft/max)),o=l.getBoundingClientRect(),x=o.left+20+f*(o.width-41);let i=a.findIndex(e=>e.getBoundingClientRect().right+8>x);if(i<0)i=a.length-1;
 p.style.setProperty('--p',f);p.style.setProperty('--w',100*l.clientWidth/l.scrollWidth+'%');q('b',p).textContent=q('img',a[i]).alt;q('span',p).textContent=i+2+' / '+(a.length+1)};
const peek=()=>qa('.gal:not([data-seen])').forEach(l=>{const b=l.getBoundingClientRect();if(b.top<innerHeight*.72&&b.bottom>0&&l.scrollWidth>l.clientWidth+2){l.dataset.seen=1;if(!still&&!l.scrollLeft)l.classList.add('hint')}});
document.addEventListener('scroll',e=>{const l=e.target;if(l.classList&&l.classList.contains('gal')){l.classList.remove('hint');count(l)}},{passive:true,capture:true});
const menu=o=>{q('#menu').hidden=!o;root.classList.toggle('open',o);q('.mb').setAttribute('aria-expanded',o)};
// 사진 크게 보기
const show=i=>{at=(i+list.length)%list.length;const a=list[at],m=q('#lb img');m.src=a.getAttribute('href');m.alt=q('img',a).alt;q('#lb p').textContent=m.alt+'  '+(at+1)+' / '+list.length};
const open=f=>{const a=q('.ph[data-f="'+f+'"]');back=document.activeElement;list=qa('.ph[data-g="'+a.dataset.g+'"]');show(list.indexOf(a));q('#lb').hidden=false;q('#lb .x').focus()};
const shut=()=>{q('#lb').hidden=true;q('#lb img').removeAttribute('src');back&&back.focus({preventScroll:true})};
const start=()=>{hero=q('.hero');hour=label='\0';qa('.gal').forEach(count);onScroll()};
document.addEventListener('click',e=>{
 const c=s=>e.target.closest(s);let a;
 if(a=c('[data-t]'))return light(a.dataset.t==='night',true);
 if(c('.mb'))return menu(q('#menu').hidden);
 if(c('#menu a'))menu(false);
 if(a=c('.sp')){e.preventDefault();return open(a.dataset.ph)}
 if(a=c('.ph')){e.preventDefault();return open(a.dataset.f)}
 if(c('.pv'))return show(at-1);if(c('.nx'))return show(at+1);if(c('.x')||e.target.id==='lb')return shut();
 if((a=c('[data-lang]'))&&app){e.preventDefault();menu(false);const y=scrollY/root.scrollHeight;app.innerHTML=q('#t-'+a.dataset.lang).innerHTML;root.lang=a.dataset.lang;light(root.classList.contains('night'));start();scrollTo({top:y*root.scrollHeight,behavior:'instant'})}
});
addEventListener('keydown',e=>{if(!q('#lb').hidden){if(e.key==='Escape')shut();if(e.key==='ArrowLeft')show(at-1);if(e.key==='ArrowRight')show(at+1);if(e.key==='Tab'){e.preventDefault();q('#lb .x').focus()}}else if(e.key==='Escape')menu(false)});
// 손으로 밀기: 첫 화면은 손가락을 따라 낮과 밤이 섞이고, 하루는 앞뒤 시간으로, 크게 보기는 앞뒤 사진으로. 화면 가장자리는 뒤로 가기에 남겨 둔다
let g=null;
addEventListener('touchstart',e=>{g=null;const t=e.touches[0],c=s=>e.target.closest(s);if(e.touches.length>1||t.clientX<24||t.clientX>innerWidth-24)return;
 const k=c('#lb')?'lb':c('.frame')?'sky':c('.sf')?'day':'';if(k)g={k,x:t.clientX,y:t.clientY,d:0,on:0,n:root.classList.contains('night')}},{passive:true});
addEventListener('touchmove',e=>{if(!g)return;const t=e.touches[0],dx=t.clientX-g.x,dy=t.clientY-g.y;
 if(!g.on){if(Math.abs(dx)<8&&Math.abs(dy)<8)return;if(Math.abs(dy)>=Math.abs(dx)){g=null;return}g.on=1}
 g.d=dx;if(g.k!=='sky')return;clearTimeout(timer);const m=Math.min(1,Math.abs(dx)/(innerWidth*.6)),n=q('.stage .n');n.style.transition='none';n.style.opacity=g.n?1-m:m},{passive:true});
const done=()=>{if(!g)return;const {k,d,on,n}=g;g=null;if(!on)return;const far=Math.abs(d)>45;
 if(k==='lb'&&far)show(at+(d<0?1:-1));
 if(k==='day'&&far){const a=qa('.sc'),i=a.findIndex(x=>x.id==='h'+hour),t=a[i+(d<0?1:-1)];t&&t.scrollIntoView({behavior:still?'auto':'smooth'})}
 if(k==='sky'){const go=Math.abs(d)>innerWidth*.18,im=q('.stage .n');root.classList.add('quick');im.offsetWidth;im.style.transition=im.style.opacity='';light(go?!n:n);setTimeout(()=>root.classList.remove('quick'),1300);turn(12000)}};
addEventListener('touchend',done,{passive:true});addEventListener('touchcancel',done,{passive:true});
const ask=()=>{tick||(tick=requestAnimationFrame(onScroll))};addEventListener('scroll',ask,{passive:true});addEventListener('resize',()=>{qa('.gal').forEach(count);ask()});document.addEventListener('visibilitychange',()=>turn(3000));
start();
// 낮으로 열리고, 잠시 뒤 해가 지며 창에 불이 켜진다
light(still);const n=q('.stage .n');if(!still){if(n.complete)turn(1600);else n.onload=n.onerror=()=>turn(1600)}
}
