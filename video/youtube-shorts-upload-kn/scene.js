// Deterministic scene: seek(t) draws the frame at time t. Every entrance registers its own sound in SFX,
// so picture and sound share one clock.
const FPS=30,DUR=59, q=t=>Math.round(t*FPS)/FPS;
const SFX=[]; const snd=(t,id,g=0)=>SFX.push({t:q(t),id,g});
const flat=CAPS.flat(), w=(word,n=0,end)=>{const m=flat.filter(x=>x.w.replace(/[!,\u200c]/g,'')===word);if(!m[n])throw Error('word '+word+n);return end?m[n].e:m[n].s};
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), pr=(t,a,d)=>cl((t-a)/d), lerp=(a,b,k)=>a+(b-a)*k;
const eo=k=>1-(1-k)**3, ei=k=>k*k*k, spring=d=>d<=0?0:1-Math.exp(-11*d)*Math.cos(19*d);
const I=(n,s=60,c='',f='')=>`<svg class=i width=${s} height=${s} viewBox="0 0 24 24" style="flex:none;${c?'color:'+c+';':''}${f?'fill:'+f+';':''}">${ICONS[n]}</svg>`;
const $=(p,cls,css,html='')=>{const e=document.createElement('div');e.className=cls;e.style.cssText=css;e.innerHTML=html;p.appendChild(e);return e};
const world=document.getElementById('world'),over=document.getElementById('over'),bg=document.getElementById('bg');
const anim=[]; // functions of t
// pop element: in/out times, entrance style, rotation; idle wiggle keeps it alive
function pop(p,cls,css,html,o){const e=$(p,cls,css,html);const {a,b=99,from='pop',r=0,wig=1.2,s=null,g=0}=o,A=q(a),B=q(b);
  if(s)snd(A,s,g);
  anim.push(t=>{const on=t>=A-1e-6&&t<B+.16;e.style.visibility=on?'visible':'hidden';if(!on)return;
    const k=spring(t-A+1/FPS),x=ei(pr(t,B,.16)),i=Math.sin((t-A)*3.4)*wig;let T='';
    if(from==='left')T=`translateX(${(k-1)*700}px)`;if(from==='right')T=`translateX(${(1-k)*700}px)`;if(from==='up')T=`translateY(${(1-k)*500}px)`;if(from==='down')T=`translateY(${(k-1)*400}px)`;
    const sc=(from==='pop'?k:1)*(1-x)*(o.beat?1+.09*Math.exp(-7*((t-A)%o.beat)):1);
    e.style.transform=`${T} rotate(${r+i+(from==='pop'?(1-k)*-22:0)}deg) scale(${Math.max(sc,.001)})`;});
  return e}
const sticker=(x,y,sz,col,icon,o,ic='#fff',fill='')=>pop(world,'a st',`left:${x}px;top:${y}px;width:${sz}px;height:${sz}px;background:${col};border-radius:${o.round?'50%':sz*.28+'px'}`,I(icon,sz*.58,ic,fill),{s:'content_creator_soft_pop',...o});
const label=(cx,y,col,html,o,tc='var(--ink)')=>{const e=pop(world,'a st lab',`top:${y}px;background:${col};color:${tc}`,html,{s:'content_creator_bubble_pop',...o});e.style.left=cx-e.offsetWidth/2+'px';return e};
const card=(x,y,wd,h,html,o,css='')=>pop(world,'a card',`left:${x}px;top:${y}px;width:${wd}px;height:${h}px;${css}`,html,{s:'content_creator_round_pop_in',wig:.5,...o});
function tap(x,y,t,snd_='ui_tech_finger_tap'){const T=q(t);snd(T,snd_,3);
  const r=$(over,'a',`left:${x-90}px;top:${y-90}px;width:180px;height:180px;border-radius:50%;border:14px solid #fff;box-shadow:0 0 0 5px var(--ink)`);
  const h=$(over,'a',`left:${x-62}px;top:${y-12}px;filter:drop-shadow(0 8px 0 rgba(21,19,31,.35))`,I('pointer',170,'#15131F','#fff').replace('flex:none;','flex:none;stroke-width:1.7;'));
  h.style.transformOrigin='35% 10%';
  anim.push(z=>{const on=z>T-.42&&z<T+.42;h.style.visibility=on?'visible':'hidden';const k=eo(pr(z,T-.42,.34)),dn=Math.max(0,1-Math.abs(z-T)/.09),ex=ei(pr(z,T+.24,.18));
    h.style.transform=`translate(${(1-k)*170}px,${(1-k)*230+ex*200}px) scale(${1.05-.2*dn})`;h.style.opacity=Math.min(k*2,1-ex);
    const p=pr(z,T,.34);r.style.visibility=p>0&&p<1?'visible':'hidden';r.style.transform=`scale(${.25+eo(p)})`;r.style.opacity=1-p})}
// arrow that bounces towards its target
function arrow(x,y,dir,a,b,sz=170){const e=pop(world,'a',`left:${x}px;top:${y}px;filter:drop-shadow(0 9px 0 var(--ink))`,I('arrow-big-'+dir,sz,'#15131F','#FF3040').replace('flex:none;','flex:none;stroke-width:1.5;'),{a,b,wig:0,s:'content_creator_pluck_pop'});
  const n=e.firstChild;anim.push(t=>{const d=Math.abs(Math.sin((t-a)*7))*26;n.style.transform=dir==='down'?`translateY(${d}px)`:`translateX(${dir==='right'?d:-d}px)`})}

/* ---------- background colour wipes ---------- */
const S={hook:0,right:6.72,s1:12.03,s2:17.1,s3:19.86,s4:25.15,s5:30.95,s5b:37.4,s6:40.1,s7:44.85,chk:50.12,win:52.7,cta:56.35};
const cols={hook:'#FF6B5E',right:'#3DDC97',s1:'#FFD023',s2:'#59C3FF',s3:'#FF9D4D',s4:'#B79CFF',s5:'#FFD023',s5b:'#59C3FF',s6:'#FF8FB8',s7:'#3DDC97',chk:'#FF9D4D',win:'#59C3FF',cta:'#FFD023'};
Object.keys(S).forEach((k,i)=>{const d=$(bg,'dots',`background-color:${cols[k]}`),T=q(S[k]);
  if(i)snd(T,i%2?'content_creator_tight_whoosh':'content_creator_airy_whoosh',-2);
  anim.push(t=>{const p=i?eo(pr(t,T-1/FPS,.45)):1;d.style.visibility=p>0?'visible':'hidden';d.style.clipPath=p<1?`circle(${p*1150}px at 540px 805px)`:'none';d.style.backgroundPosition=`${t*22}px ${t*14}px`})});

/* ---------- phone ---------- */
const phone=$(world,'a','');phone.id='phone';const scr=$(phone,'','');scr.id='scr';$(scr,'','').id='notch';
const kicks=Object.values(S);
anim.push(t=>{const e=spring(t+.12);let k=0;for(const s of kicks)if(t>=s&&s>0)k=Math.exp(-6*(t-s))*Math.sin((t-s)*22);
  phone.style.transform=`translateY(${(1-e)*300+Math.sin(t*1.7)*6}px) rotate(${k*3+Math.sin(t*1.1)*.5}deg) scale(${1+Math.abs(k)*.03})`});
// screens slide over each other
function screen(a,b,mode='push',html='',css=''){const e=$(scr,'sc',css,html);anim.push(t=>{const on=t>=a&&t<b+.3;e.style.display=on?'block':'none';if(!on)return;const k=a<=0?1:eo(pr(t,a-1/FPS,.28));
  e.style.transform=mode==='push'?`translateX(${(1-k)*588}px)`:mode==='zoom'?`scale(${lerp(.15,1,k)})`:mode==='sheet'?`translateY(${(1-k)*978}px)`:'';if(mode==='zoom')e.style.borderRadius=(1-k)*200+'px'});return e}
const inP=(p,cls,css,html,o)=>pop(p,cls,css,html,{wig:0,...o});
// little illustrated "vertical video" used as the user's clip everywhere
const clip=(wd,h)=>`<svg width=${wd} height=${h} viewBox="0 0 90 160" preserveAspectRatio="xMidYMid slice" style="display:block"><rect width=90 height=160 fill="#1E2A78"/><rect width=90 height=95 fill="#FF7A59"/><circle cx=60 cy=62 r=19 fill="#FFD023"/><path d="M0 100 26 62 48 92 66 74 90 104V160H0Z" fill="#5B3FA8"/><path d="M0 116Q28 98 52 114T90 112V160H0Z" fill="#1E2A78"/><path d="M36 160 43 114H48L62 160Z" fill="#FFB199"/><circle cx=34 cy=104 r=6 fill="#15131F"/><path d="M26 136Q26 112 34 112T42 136Z" fill="#FF3040"/></svg>`;
const ytlogo=(s)=>`<svg width=${s} height=${s*.7} viewBox="0 0 100 70" style="flex:none"><rect width=100 height=70 rx=19 fill="#FF0033"/><path d="M39 20 68 35 39 50Z" fill="#fff"/></svg>`;
const player=(a,b,views,mode)=>{const e=screen(a,b,mode,clip(588,978)+`<div class=a style="right:24px;bottom:150px;color:#fff;display:grid;gap:44px">${I('heart',66,'#fff','#fff')}${I('message-circle',66,'#fff')}${I('share-2',66,'#fff')}</div><div class=a style="left:30px;bottom:60px;color:#fff;font-size:34px;display:flex;gap:16px;align-items:center"><div style="width:62px;height:62px;border-radius:50%;background:#FFD023;color:#15131F;display:grid;place-items:center">${I('user',42)}</div>${views}</div>`);return e};
const next=(e,txt='Next',col='#15131F')=>$(e,'btn',`left:24px;right:24px;bottom:40px;height:92px;background:${col};color:#fff`,txt);

/* step header */
function step(n,txt,a,b){const e=pop(world,'a st lab',`top:104px;background:#fff;padding:8px 38px 12px 12px;border-radius:70px;font-size:58px`,`<div style="background:var(--ink);color:#fff;border-radius:60px;padding:4px 32px 9px;margin-right:8px">ಹಂತ ${n}</div>${txt}`,{a,b,wig:.4,from:'down',s:'content_creator_step_pop',g:-2});e.style.left=540-e.offsetWidth/2+'px'}
const head=(txt,col,a,b,o={},tc)=>label(540,122,col,`<span style="font-size:72px;line-height:1.35">${txt}</span>`,{a,b,wig:.6,...o},tc);

/* 0 hook */
player(0,S.right,'<span>@my_channel</span>','none');player(S.right,S.s1,'<span>@my_channel</span>','none');
{const e=label(540,120,'#fff',ytlogo(100)+'<span style="font-size:68px">YouTube Shorts</span>',{a:w('ಯೂಟ್ಯೂಬ್')-.36,b:2.2,s:'content_creator_pop_notification',g:-1});}
sticker(60,560,190,'#2F7BFF','clapperboard',{a:w('ಶಾರ್ಟ್ಸ್'),b:3.92,r:-9});
sticker(815,420,200,'#17B978','upload',{a:w('ಅಪ್‌ಲೋಡ್'.replace('\u200c','')),b:3.92,r:8,s:'content_creator_send_swoosh'});
head('1 ಸಣ್ಣ ತಪ್ಪು!','#15131F',w('ಒಂದು'),6.6,{s:'content_creator_double_pop'},'#FFD023');
sticker(800,760,230,'#FFD023','triangle-alert',{a:w('ಸಣ್ಣ'),b:3.92,r:7},'#15131F');
sticker(385,640,310,'#FF3040','x',{a:w('ತಪ್ಪು'),b:3.92,r:-6,round:1,s:'ui_tech_error_buzz',g:-3,wig:4});
{const a=w('ವಿಡಿಯೋಗೆ'),z=w('ಬರೋದಿಲ್ಲ');const e=card(130,640,820,270,`${I('eye',150,'#2F7BFF')}<div><div class=n style="font-size:140px;line-height:1.05">10</div></div><div style="font-size:78px">Views</div>`,{a,b:6.6},'justify-content:center;gap:34px');
 const n=e.querySelector('.n');anim.push(t=>{n.textContent=t<w('ಹತ್ತು')?Math.floor(cl(pr(t,a,.55))*10):t<z?10:0;n.style.color=t>=z?'#FF3040':'#15131F'});
 const bar=$(e,'a','left:40px;right:40px;top:122px;height:18px;border-radius:9px;background:#FF3040;transform-origin:0 50%');anim.push(t=>bar.style.transform=`rotate(-6deg) scaleX(${eo(pr(t,z,.18))})`);
 sticker(790,900,220,'#FF3040','trending-down',{a:z,b:6.6,r:6,s:'ui_tech_error_fall'});}
sticker(70,480,170,'#fff','eye',{a:w('ವ್ಯೂಸ್'),b:6.6,r:-8},'#15131F');
/* 1 promise */
head('ಸರಿಯಾದ ರೀತಿ','#fff',w('ಸರಿಯಾದ'),11.9,{s:'content_creator_like_pop'});
sticker(385,600,310,'#17B978','badge-check',{a:w('ರೀತಿಯಲ್ಲಿ'),b:9.85,round:1,s:'content_creator_glockenspiel_ding',beat:.8});
sticker(55,470,190,'#FF3040','play',{a:w('ಶಾರ್ಟ್ಸ್',1),b:9.85,r:-8},'#fff','#fff');
sticker(825,820,200,'#2F7BFF','upload',{a:w('ಅಪ್ಲೋಡ್',1)||0,b:9.85,r:8});
{const a=w('ಅರವತ್ತು')-.1,b=11.9;const e=pop(world,'a',`left:280px;top:530px;width:520px;height:520px`,`<svg width=520 height=520 viewBox="0 0 200 200"><rect x=88 y=0 width=24 height=22 rx=5 fill="#15131F"/><circle cx=100 cy=106 r=88 fill="#fff" stroke="#15131F" stroke-width=7 /><circle class=r cx=100 cy=106 r=72 fill=none stroke="#FF3040" stroke-width=14 stroke-linecap=round pathLength=100 stroke-dasharray="100 100" transform="rotate(-90 100 106)"/></svg><div class=a style="inset:70px 0 0;display:grid;place-content:center;text-align:center;line-height:1.05"><div class=n style="font-size:170px">60</div><div style="font-size:48px">ಸೆಕೆಂಡ್</div></div>`,{a,b,wig:1.5,s:'content_creator_round_pop_in'});
 const r=e.querySelector('.r'),n=e.querySelector('.n');anim.push(t=>{const k=eo(pr(t,a+.1,.7));r.setAttribute('stroke-dasharray',`${k*100} 100`);n.textContent=Math.round(k*60)});
 for(let i=0;i<4;i++)snd(a+.17+i*.2,'ui_tech_dial_click',-6);}
sticker(70,980,180,'#FFD023','lightbulb',{a:w('ತಿಳ್ಕೊಳ್ಳಿ'),b:11.9,r:-7,s:'content_creator_sparkle_burst'},'#15131F');

/* step 1: open app, plus */
step(1,'ಪ್ಲಸ್ ಬಟನ್',w('ಮೊದಲನೆಯದಾಗಿ'),17);
{const op=w('ಓಪನ್')+.1;const e=screen(S.s1,op+.3,'push','','background:#DCE9FF');
 $(e,'a','left:0;right:0;top:110px;text-align:center;font-size:96px;line-height:1','9:41');
 [['#17B978','message-circle'],['#FF9D4D','images'],['#8E5BFF','music'],['#15131F','film'],null,['#2F7BFF','globe'],['#FF5E9C','heart'],['#5D6275','search'],['#FFD023','sparkles']].forEach((c,i)=>{
  inP(e,'a',`left:${48+i%3*174}px;top:${300+(i/3|0)*190}px;width:144px;height:144px;border-radius:36px;display:grid;place-items:center;color:#fff;background:${c?c[0]:'#fff'}`,c?I(c[1],82):ytlogo(104),{a:S.s1+.12+i*.055})});
 [0,3,6].forEach(i=>snd(S.s1+.12+i*.055,'ui_tech_snap_click',-3));
 const c=pop(world,'a',`left:405px;top:775px;width:270px;height:270px;border-radius:64px;background:#fff;border:8px solid var(--ink);box-shadow:0 14px 0 var(--ink);display:grid;place-items:center`,ytlogo(196),{a:w('ಯೂಟ್ಯೂಬ್',1),b:op+.05,beat:.5,s:'content_creator_like_pop'});
 tap(540,930,w('ಓಪನ್'));
 const h=screen(op,S.s2,'zoom');$(h,'bar','',ytlogo(70)+'<span>YouTube</span><span style="flex:1"></span>'+I('bell',46)+I('search',46));
 [0,1].forEach(i=>$(h,'a',`left:24px;right:24px;top:${166+i*350}px;height:330px`,`<div style="height:230px;border-radius:26px;background:${['#59C3FF','#FF9D4D'][i]};display:grid;place-items:center">${I('play',100,'#fff','#fff')}</div><div style="margin-top:18px;height:22px;width:78%;border-radius:12px;background:#D9D7E2"></div><div style="margin-top:14px;height:22px;width:46%;border-radius:12px;background:#ECEBF1"></div>`));
 $(h,'a','left:0;right:0;bottom:0;height:140px;background:#fff;border-top:3px solid #ECEBF1;display:flex;justify-content:space-around;align-items:center;padding:0 14px 14px',I('house',58)+I('zap',58)+`<div style="width:96px;height:96px;border-radius:50%;background:#ECEBF1;display:grid;place-items:center">${I('plus',66)}</div>`+I('film',58)+I('user',58));
 snd(op,'content_creator_swoosh_in',-3);
 arrow(455,830,'down',w('ಕೆಳಗಿರುವ'),16.95);
 pop(world,'a st',`left:430px;top:1080px;width:220px;height:220px;border-radius:50%;background:#FF3040`,I('plus',150,'#fff'),{a:w('ಪ್ಲಸ್'),b:16.95,wig:0,beat:.55,s:'content_creator_like_pop'});
 label(540,640,'#fff','ಇಲ್ಲಿ ಒತ್ತಿ',{a:w('ಮೇಲೆ'),b:16.95,r:-3});tap(540,1190,w('ಕ್ಲಿಕ್'));}

/* step 2: create short */
step(2,'Create a Short',S.s2+.12,19.8);
{const e=screen(S.s2,S.s3,'none','','background:#5D6275');$(e,'a','left:24px;right:24px;top:166px;height:230px;border-radius:26px;background:#737889');
 const s=inP(e,'a','left:0;right:0;bottom:0;height:640px;border-radius:46px 46px 0 0;background:#fff','<div style="margin:26px 36px;font-size:44px">Create</div>',{a:w('ಅಲ್ಲಿ'),from:'up',s:'content_creator_swoosh_in',g:-2});
 [['zap','Create a Short'],['upload','Upload a video'],['radio','Go live']].forEach((r,i)=>{inP(s,'row',`top:${120+i*150}px;height:126px`,I(r[0],58)+r[1],{a:w('ಅಲ್ಲಿ')+.16+i*.08})});
 const a=w('ಕ್ರಿಯೇಟ್');card(90,755,900,190,`<div style="width:130px;height:130px;border-radius:36px;background:#FF3040;display:grid;place-items:center">${I('zap',88,'#fff','#fff')}</div><span style="font-size:72px">Create a Short</span>`,{a,b:19.75,beat:.65,s:'content_creator_pop_notification'});
 arrow(60,520,'down',w('ಶಾರ್ಟ್'),19.75,150);
 pop(world,'a st',`left:850px;top:690px;width:140px;height:140px;border-radius:50%;background:#17B978`,I('check',90,'#fff'),{a:w('ಸೆಲೆಕ್ಟ್')+.1,b:19.75,s:'ui_tech_success_two_notes',g:-5});tap(610,850,w('ಸೆಲೆಕ್ಟ್'));}

/* step 3: gallery */
step(3,'ವಿಡಿಯೋ ಆರಿಸಿ',w('ಈಗ'),25.05);
{const e=screen(S.s3,S.s4,'push');$(e,'bar','',I('images',50)+'Gallery');const cs=['#59C3FF','#FFD023','#FF8FB8','#17B978',0,'#B79CFF','#FF9D4D','#5D6275','#2F7BFF'],ics=['smile','star','heart','music',0,'film','sparkles','user','globe'];
 cs.forEach((c,i)=>{const a=w('ಗ್ಯಾಲರಿಯಿಂದ')-.5+i*.05;const d=inP(e,'a',`left:${16+i%3*188}px;top:${162+(i/3|0)*232}px;width:180px;height:224px;border-radius:20px;overflow:hidden;display:grid;place-items:center;background:${c||'#1E2A78'}`,c?I(ics[i],80,'#fff'):clip(180,224),{a});if(i%2==0)snd(a,'ui_tech_soft_click',-3)});
 $(e,'btn','right:24px;bottom:30px;width:200px;height:80px;background:#FF3040;color:#fff','Done');
 sticker(50,430,190,'#fff','images',{a:w('ಗ್ಯಾಲರಿಯಿಂದ'),b:25,r:-8},'#15131F');
 sticker(840,470,190,'#8E5BFF','scissors',{a:w('ಎಡಿಟ್'),b:25,r:8,s:'content_creator_pluck_pop'});
 const v=w('ವರ್ಟಿಕಲ್');const p=pop(world,'a',`left:375px;top:500px;width:330px;height:587px;border-radius:40px;overflow:hidden;border:9px solid var(--ink);box-shadow:0 16px 0 var(--ink)`,clip(330,587),{a:v,b:25,wig:.8,s:'content_creator_round_pop_in'});
 label(150,760,'#FFD023','<span style="font-size:76px;line-height:1.3">9:16</span>',{a:w('ವಿಡಿಯೋನ'),b:25,r:-5});
 const s=w('ಆರಿಸಿಕೊಂಡು');pop(world,'a st',`left:625px;top:440px;width:150px;height:150px;border-radius:50%;background:#17B978`,I('check',98,'#fff'),{a:s+.2,b:25,s:'ui_tech_success_click'.replace('success_click','toggle_on')});tap(540,800,s+.16);
 const d=w('ಡನ್');pop(world,'a st',`left:640px;top:1130px;width:330px;height:140px;border-radius:80px;background:#FF3040;color:#fff;font-size:76px`,'Done',{a:d-.12,b:25,s:'content_creator_like_pop'});tap(805,1200,w('ಕೊಡಿ'));}

/* step 4: editor */
step(4,'Next · ಮ್ಯೂಸಿಕ್ · ಟೆಕ್ಸ್ಟ್',S.s4+.15,30.85);
{const mk=(a,b,m)=>{const e=screen(a,b,m,'','background:#15131F');$(e,'a','left:24px;right:24px;top:66px;height:752px;border-radius:36px;overflow:hidden',clip(540,752));next(e,'Next','#FF3040');return e};
 const o=w('ಒತ್ತಿ');mk(S.s4,o+.12,'push');const e=mk(o+.12,S.s5,'push');snd(o+.14,'content_creator_swoosh_in',-4);
 const nb=(a,b,t)=>{pop(world,'a st',`left:330px;top:1110px;width:420px;height:150px;border-radius:80px;background:#FF3040;color:#fff;font-size:82px;gap:12px`,'Next'+I('chevron-right',90),{a,b,s:'content_creator_like_pop'});tap(560,1195,t)};
 nb(w('ನೆಕ್ಸ್ಟ್'),o+.3,o);arrow(90,1100,'right',w('ಬಟನ್',1),o+.3);
 const m=w('ಮ್ಯೂಸಿಕ್'),x=w('ಟೆಕ್ಸ್ಟ್');
 label(540,470,'#fff','<span style="font-size:46px">ಬೇಕಿದ್ದರೆ ಮಾತ್ರ</span>',{a:w('ಬೇಕಿದ್ದರೆ'),b:m-.1,r:-2});
 sticker(45,500,210,'#8E5BFF','music',{a:m,b:30.8,r:-8,beat:.5});
 {const c=card(215,440,650,130,I('music',74,'#8E5BFF')+'<div class=b style="display:flex;gap:11px;align-items:center;height:90px"></div>',{a:m+.14,b:30.8,s:'content_creator_pluck_pop'});const b=c.querySelector('.b');const bs=[...Array(20)].map(()=>$(b,'','width:12px;border-radius:6px;background:#8E5BFF'));anim.push(t=>bs.forEach((d,i)=>d.style.height=16+66*Math.abs(Math.sin(t*6+i*1.3)*Math.cos(i*.7+t*2))+'px'))}
 sticker(830,690,210,'#2F7BFF','type',{a:x,b:30.8,r:8});
 label(480,800,'#FFD023','<span style="font-size:84px;line-height:1.3">ನಮಸ್ಕಾರ!</span>',{a:x+.16,b:30.8,r:-4,s:'content_creator_double_pop'});
 nb(w('ಮತ್ತೆ'),30.8,w('ನೆಕ್ಸ್ಟ್',1));}

/* step 5: title */
step(5,'ಟೈಟಲ್',w('ಈಗ',1),37.3);step(5,'#Shorts ಸೇರಿಸಿ',w('ಜೊತೆಗೆ'),40);
{const e=screen(S.s5,S.s6,'push');$(e,'bar','','Add details');$(e,'a','left:194px;top:180px;width:200px;height:300px;border-radius:26px;overflow:hidden',clip(200,300));
 $(e,'row','top:520px;height:120px;background:#fff;border:4px solid #C9C6D6;color:#8A8796','Title');[['globe','Visibility'],['users','Audience']].forEach((r,i)=>$(e,'row',`top:${664+i*102}px;height:88px`,I(r[0],44)+r[1]));next(e,'Upload');
 pop(world,'a',`left:330px;top:540px;filter:drop-shadow(0 14px 0 var(--ink))`,I('star',420,'#15131F','#FFD023').replace('flex:none;','flex:none;stroke-width:1.2;')+'<div class=a style="inset:26px 0 0;display:grid;place-items:center;font-size:58px">ಮುಖ್ಯ!</div>',{a:w('ಮುಖ್ಯವಾದ'),b:32.85,beat:.6,s:'content_creator_sparkle_burst'});
 const T=w('ಟೈಟಲ್'),txt=['ಈ ','ತಪ್ಪು ','ಮಾಡ','್ಬೇಡಿ','!'];
 const c=card(70,770,940,230,`<div style="width:100%"><div style="font-size:42px;color:#77738A;line-height:1.3;display:flex;gap:12px;align-items:center">${I('pencil',42)}Title</div><div style="font-size:68px;line-height:1.5;height:104px"><span class=x></span><span class=h style="color:#2F7BFF"></span><span class=c style="display:inline-block;width:7px;height:66px;background:#FF3040;vertical-align:-14px;margin-left:8px"></span></div></div>`,{a:T,b:40});
 const X=c.querySelector('.x'),H=c.querySelector('.h'),C=c.querySelector('.c'),t0=w('ಬರೆಯುವಾಗ'),h0=w('ಹ್ಯಾಶ್ಟ್ಯಾಗ್'),hs='#Shorts';
 txt.forEach((_,i)=>snd(t0+i*.13,'ui_tech_clicky_key',-4));[...hs].forEach((_,i)=>snd(h0+i*.1,'ui_tech_clicky_key',-4));
 anim.push(t=>{X.textContent=txt.slice(0,t<q(t0)?0:Math.floor((t-q(t0))/.13+1e-6)+1).join('');H.textContent=t<q(h0)?'':' '+hs.slice(0,Math.floor((t-q(h0))/.1+1e-6)+1);C.style.opacity=(t*2.2%1)<.6?1:0});
 sticker(60,470,190,'#17B978','ruler',{a:w('ಚಿಕ್ಕದಾಗಿ'),b:37.3,r:-8});label(400,520,'#fff','ಚಿಕ್ಕದು',{a:w('ಚಿಕ್ಕದಾಗಿ')+.16,b:37.3,r:-2,s:'content_creator_pluck_pop'});
 sticker(850,480,170,'#FF3040','users',{a:w('ಜನರ'),b:37.3,r:8});
 label(400,1060,'#8E5BFF','ಕುತೂಹಲ ???',{a:w('ಕುತೂಹಲ'),b:37.3,r:3,s:'content_creator_double_pop'},'#fff');sticker(800,1040,200,'#FFD023','lightbulb',{a:w('ಕೆರಳಿಸುವಂತೆ'),b:37.3,r:8,s:'content_creator_glockenspiel_ding'},'#15131F');
 sticker(415,450,250,'#2F7BFF','hash',{a:h0-.05,b:40,r:-6,beat:.6});
 pop(world,'a st',`left:900px;top:700px;width:140px;height:140px;border-radius:50%;background:#17B978`,I('check',90,'#fff'),{a:w('ಸೇರಿಸಿ',1),b:40,s:'ui_tech_success_two_notes',g:-5});}

/* step 6: audience */
step(6,'Audience',w('ನಂತರ'),44.75);
{const sel=w('ಸೆಲೆಕ್ಟ್',1),e=screen(S.s6,S.s7,'push');$(e,'bar','',I('users',50)+'Audience');$(e,'a','left:28px;right:28px;top:176px;font-size:36px;line-height:1.35','Is this video made for kids?');
 [['Yes, it’s made for kids',320],["No, it’s not made for kids",470]].forEach(r=>$(e,'row',`top:${r[1]}px;height:126px;font-size:31px;gap:16px`,'<div class=radio></div>'+r[0]));next(e,'Upload','#C9C6D6');
 sticker(60,450,200,'#8E5BFF','users',{a:w('ಆಡಿಯನ್ಸ್'),b:w('ನಾಟ್')-.18,r:-8});
 const c=card(50,770,980,190,`<div class=radio style="width:90px;height:90px;border-width:10px;border-color:var(--ink)"><div class=d style="width:48px;height:48px;border-radius:50%;background:#17B978"></div></div><span style="font-size:59px">No, it’s not made for kids</span>`,{a:w('ನೋ'),b:44.7,s:'content_creator_pop_notification'});
 const d=c.querySelector('.d');anim.push(t=>{d.style.transform=`scale(${spring(t-sel)})`;c.style.background=t>=sel?'#D6FBE8':'#fff'});
 const k=sticker(810,470,220,'#FFD023','baby',{a:w('ಕಿಡ್ಸ್'),b:44.7,r:7},'#15131F');$(k,'a','left:-10px;right:-10px;top:90px;height:20px;background:#FF3040;border-radius:10px;rotate:-42deg');
 arrow(110,560+40,'down',w('ನಾಟ್'),44.7,150);tap(150,865,sel);snd(sel+.12,'ui_tech_success_two_notes',-5);}

/* step 7: visibility, checklist, public */
step(7,'Visibility',w('ವಿಸಿಬಿಲಿಟಿಯಲ್ಲಿ'),50);
{const e=screen(S.s7,S.win,'push'),U=w('ಅನ್ಲಿಸ್ಟೆಡ್'),D=w('ಪಬ್ಲಿಕ್'),up=w('ಅಪ್ಲೋಡ್',2),P=w('ಪಬ್ಲಿಕ್',1);$(e,'bar','',I('eye',50)+'Visibility');
 [['globe','Public'],['link','Unlisted'],['lock','Private']].forEach((r,i)=>inP(e,'row',`top:${190+i*170}px;height:146px;font-size:44px`,I(r[0],64)+r[1],{a:S.s7+.2+i*.1,s:'ui_tech_soft_click',g:-2}));next(e,'Upload','#FF3040');
 sticker(50,430,190,'#2F7BFF','eye',{a:w('ವಿಸಿಬಿಲಿಟಿಯಲ್ಲಿ')+.3,b:D-.16,r:-8});
 card(150,480,780,180,`<div style="width:120px;height:120px;border-radius:34px;background:#5D6275;display:grid;place-items:center">${I('globe',80,'#fff')}</div><span style="font-size:80px">Public</span>`,{a:D,b:50,s:'content_creator_round_pop_in'},'background:#FFE3E0');
 pop(world,'a st',`left:800px;top:420px;width:170px;height:170px;border-radius:50%;background:#FF3040`,I('x',116,'#fff'),{a:w('ಮಾಡೋದಕ್ಕಿಂತ'),b:50,s:'ui_tech_error_buzz',g:-5});
 label(800,690,'#fff','ಈಗಲೇ ಬೇಡ',{a:w('ಮೊದಲು'),b:50,r:4});
 card(90,820,900,220,`<div style="width:150px;height:150px;border-radius:40px;background:#17B978;display:grid;place-items:center">${I('link',100,'#fff')}</div><span style="font-size:96px">Unlisted</span>`,{a:U,b:50,beat:.6,s:'content_creator_like_pop'},'background:#D6FBE8');
 pop(world,'a st',`left:870px;top:770px;width:150px;height:150px;border-radius:50%;background:#17B978`,I('check',100,'#fff'),{a:U+.4,b:50,s:'content_creator_glockenspiel_ding'});
 pop(world,'a st',`left:300px;top:1110px;width:480px;height:150px;border-radius:80px;background:#FF3040;color:#fff;font-size:76px;gap:18px`,I('upload',80)+'Upload',{a:up-.1,b:50,s:'content_creator_round_pop_in'});tap(560,1195,w('ಮಾಡಿ',5));
 {const c=screen(S.chk,S.win,'none');$(c,'bar','',I('list-checks',50)+'Final check')}
 head('ಎಲ್ಲಾ ಚೆಕ್ ಮಾಡಿ','#fff',S.chk+.12,52.6,{s:null});
 [['Title','pencil'],['Audience','users'],['Video','film']].forEach((r,i)=>{const a=[w('ಎಲ್ಲಾ'),w('ಚೆಕ್'),w('ಮಾಡಿದ')][i];
  card(150,470+i*168,780,150,I(r[1],78)+`<span style="font-size:66px;flex:1">${r[0]}</span>`,{a,b:52.6,from:i%2?'right':'left',s:'content_creator_fast_whoosh',g:-5});
  pop(world,'a st',`left:795px;top:${488+i*168}px;width:112px;height:112px;border-width:6px;box-shadow:none;border-radius:50%;background:#17B978`,I('check',72,'#fff'),{a:a+.2,b:52.6,s:'content_creator_step_pop'})});
 card(90,990,900,220,`<div style="width:150px;height:150px;border-radius:40px;background:#2F7BFF;display:grid;place-items:center">${I('globe',100,'#fff')}</div><span style="font-size:96px">Public</span>`,{a:P,b:52.6,s:'content_creator_like_pop'});
 pop(world,'a st',`left:850px;top:1025px;width:150px;height:150px;border-radius:50%;background:#17B978`,I('check',100,'#fff'),{a:P+.34,b:52.6,s:'ui_tech_success_done',g:-5});tap(700,1110,P+.3);}

/* win */
player(S.win,99,'<span>@my_channel</span>','push');
{const L=w('ಸರಿಯಾಗಿ'),A=w('ಆಗುತ್ತೆ')-.1;
 sticker(60,450,200,'#FFD023','list-checks',{a:w('ಇಷ್ಟು'),b:56.25,r:-8},'#15131F');
 sticker(815,460,210,'#FF3040','rocket',{a:w('ಶಾರ್ಟ್ಸ್',3),b:56.25,r:8,s:'content_creator_send_swoosh'});
 sticker(385,560,310,'#17B978','check',{a:L,b:56.25,round:1,s:'ui_tech_success_rise',g:-3,beat:.7});
 label(540,930,'#fff','<span style="font-size:84px;line-height:1.35">Uploaded!</span>',{a:w('ಅಪ್ಲೋಡ್',3),b:56.25,r:-3});
 head('ಪರ್ಫೆಕ್ಟ್!','#15131F',w('ಮಾಡಿದರೆ',1),56.25,{},'#FFD023');
 snd(A,'content_creator_party_popper',-1);
 const cs=['#FF3040','#FFD023','#17B978','#8E5BFF','#fff','#FF8FB8'];for(let i=0;i<70;i++){const R=n=>{const x=Math.sin(i*127.1+n*311.7)*43758.5;return x-Math.floor(x)};const e=$(over,'a',`left:${i%2?0:1060}px;top:1120px;width:${18+R(1)*18}px;height:${26+R(2)*22}px;background:${cs[i%6]};border-radius:${i%3?6:20}px`);
  const vx=(i%2?1:-1)*(200+R(3)*1000),vy=-900-R(4)*1500;anim.push(t=>{const d=t-q(A);e.style.visibility=d>=0&&d<2.4?'visible':'hidden';const k=(1-Math.exp(-1.6*d))/1.6;e.style.transform=`translate(${vx*k}px,${vy*k+650*d*d}px) rotate(${R(5)*360+d*500*(R(6)-.5)}deg) scaleY(${Math.cos(d*9+i)})`})}}
/* cta */
{head('ಈಗ ನಿಮ್ಮ ಸರದಿ!','#15131F',w('ಈಗಲೇ'),99,{s:'content_creator_double_pop'},'#FFD023');
 const T=w('ನೋಡಿ')+.12;const e=pop(world,'a st',`left:170px;top:700px;width:740px;height:240px;border-radius:130px;background:#FF3040;color:#fff;font-size:120px;gap:26px`,I('upload',130)+'Upload',{a:w('ಟ್ರೈ'),b:99,wig:.8,beat:.6,s:'content_creator_like_pop'});tap(560,850,T);snd(T+.1,'ui_tech_checkpoint_chime',-3);
 sticker(60,450,190,'#17B978','thumbs-up',{a:w('ಮಾಡಿ',7),b:99,r:-8});sticker(830,450,190,'#8E5BFF','sparkles',{a:w('ನೋಡಿ'),b:99,r:8});}

/* ---------- step progress ---------- */
{const st=[S.s1,S.s2,S.s3,S.s4,S.s5,S.s6,S.s7,S.win];const b=$(world,'a','left:190px;top:266px;width:700px;height:16px;display:flex;gap:12px');const f=st.slice(0,7).map(()=>$($(b,'','flex:1;background:rgba(21,19,31,.2);border-radius:8px;overflow:hidden'),'','height:100%;background:var(--ink)'));
 anim.push(t=>{b.style.visibility=t>=S.s1&&t<S.chk?'visible':'hidden';f.forEach((e,i)=>e.style.width=pr(t,st[i],st[i+1]-st[i])*100+'%')})}

/* ---------- captions: each word pops in on its own dark pill, the spoken word glows yellow ---------- */
const cap=$(over,'a','');cap.id='cap';
const chunks=CAPS.map((c,i)=>{const d=$(cap,'','position:absolute');d.id='capi';d.style.maxWidth='1000px';const sp=c.map(x=>$(d,'tile','',x.w));const n=CAPS[i+1];return{c,d,sp,a:c[0].s-.04,b:n?Math.min(n[0].s-.05,c.at(-1).e+.55):DUR-.25}});
anim.push(t=>chunks.forEach(({c,d,sp,a,b})=>{const on=t>=a-.001&&t<b;d.style.display=on?'block':'none';if(!on)return;const x=ei(pr(t,b-.1,.1));d.style.transform=`scale(${1-x*.25})`;d.style.opacity=1-x;
  c.forEach((k,i)=>{const e=sp[i],s=k.s-.04,nx=c[i+1]?c[i+1].s-.04:Math.max(k.e,b-.35),act=t>=s&&t<nx,g=spring((t-s+1/FPS)*1.15);e.style.visibility=t>=s-.001?'visible':'hidden';
   e.style.transform=`translateY(${(1-g)*46}px) scale(${Math.max(.01,g)*(act?1.06:1)}) rotate(${(1-g)*(i%2?7:-7)}deg)`;e.style.color=act?'#FFD923':'#fff';e.style.zIndex=act?2:1;e.style.position='relative';e.style.textShadow=act?'0 0 22px rgba(255,217,35,.65)':'none'})}));
window.seek=t=>{for(const f of anim)f(t)};seek(0);window.SFX=SFX;
