// Walks Tumult Peak, sets up every station in ORDER, returns to the helicopter.
({ORDER,MODE})=>{const g=window.game,K=g.keys;const D=.033;g.begin(MODE);
const go=(x,z,r=3.5,max=120)=>{let t=0;while(Math.hypot(g.G.x-x,g.G.z-z)>r&&t<max&&g.mode=="walk"){g.view(Math.atan2(x-g.G.x,-(z-g.G.z)),.3);K.add('KeyW');
 if(g.G.ridge!=null){K.delete('KeyA');K.delete('KeyD');const q=(g.G.ridge+g.G.rv*.5)*(g.G.rf||1);if(q>.05)K.add('KeyA');else if(q<-.05)K.add('KeyD');}else{K.delete('KeyA');K.delete('KeyD');}
 const b=g.G.bears.find(b=>b.m=='charge'&&Math.hypot(b.x-g.G.x,b.z-g.G.z)<13);if(b)dispatchEvent(new KeyboardEvent('keydown',{code:'KeyF'}));g.step(D);t+=D;}K.clear();if(t>60||g.mode!='walk')window.__l=(window.__l||'')+'STUCK '+[x,z,'at',g.G.x.toFixed(1),g.G.z.toFixed(1),'hp',g.G.hp|0,g.G.cause,'warm',g.G.warm|0,'wd',(g.G.wd||0).toFixed(2),g.mode,g.G.over].join(' ')+'; ';return +t.toFixed(1)};
const cv=document.getElementById('bc');const pe=(t,x,y)=>{const r=cv.getBoundingClientRect();cv.dispatchEvent(new PointerEvent(t,{clientX:r.left+x*r.width/600,clientY:r.top+y*r.height/400,pointerId:1}))};
const setup=i=>{const s=g.G.st[i];dispatchEvent(new KeyboardEvent('keydown',{code:'KeyE'}));if(g.mode!='setup')return 'noopen';let n=0,t=0;while((!s.ok||s.redo)&&n++<9000){const b=g.book;if(!b){g.openBook(s);continue;}
 if(s.step==0){const n=b.lq.indexOf(null);if(b.at<0){if(b.go==null&&n>=0)b.go=n;}else if(b.lq[b.at]==null&&b.kt<=0&&Math.abs(b.m-b.tg)<.05)dispatchEvent(new KeyboardEvent('keydown',{code:'Space'}));}
 else if(s.step==1){b.f=b.f.map(v=>v*.97);b.sx*=.97;b.sy*=.97;if(n%150==0)dispatchEvent(new KeyboardEvent('keydown',{code:'Enter'}));}
 else if(s.step==2){b.a=2;dispatchEvent(new KeyboardEvent('keydown',{code:'Enter'}));}
 else if(s.step==3){b.en='';const v=(b.h+(false?.1*(b.h>1.45?-1:1):0)).toFixed(3).slice(2);for(const c of v)dispatchEvent(new KeyboardEvent('keydown',{code:'Digit'+c}));dispatchEvent(new KeyboardEvent('keydown',{code:'Enter'}))}
 else if(s.step==4){const p=b.pl.find(p=>!p.d);if(p){const o=b.so[p.k];pe('pointerdown',p.x,p.y);pe('pointermove',o[0],o[1]);pe('pointerup',o[0],o[1]);}}
 else b.a=b.tg;g.step(D);t+=D;}return +t.toFixed(1)};
const _s=g.step,bf=()=>{};const out=[];const WP={MOSS:[],RIM1:[[-34,150],[-16,112],[-24,72]],RIDG:[[84,58],[100,31],[109,25,1.6]],SLMN:[],TLUS:[]};
for(const id of ORDER){const i=g.G.st.findIndex(s=>s.s.id==id),s=g.G.st[i].s;let w=0;const pre=WP[id].concat(id=='RIM1'&&g.G.st.length==5?[]:[]);if(id=='RIM1'&&ORDER.indexOf('TLUS')>=0)w+=go(-104,160);for(const p of pre)w+=go(...p);w+=go(s.x,s.z);const t=setup(i);out.push([id,+w.toFixed(1),t,'hp',g.G.hp|0,'T-',(g.G.T-g.G.t)|0,'E',+g.G.E.toFixed(2)]);if(id=='RIDG'){out.push(['ridge back',go(102,29.5,3.4),'hp',g.G.hp|0])}}
out.push(['heli',go(-13,250,3)+go(-8,264,2)+go(-5,266,2),g.G.done+'/'+g.G.st.length]);if(g.briefOn){out.push(document.getElementById('bh').textContent);g.setBrief(false);}dispatchEvent(new KeyboardEvent('keydown',{code:'KeyE'}));out.push(g.mode);let n=0;g.finish('home');out.push([g.G.over,'eng',g.G.f?.eng|0]);return out}
