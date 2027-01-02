/* Pilot Qwen | Musik und Geräusche aus Text. Rechnet alles selbst aus, ohne fremde Aufnahmen und ohne Internet.
   Läuft in der Oberfläche (KLANGBAU) und für Spiele auch ohne Fenster: node klangbau.js < auftrag.json > klang.wav */
'use strict'
const KLANGBAU=(()=>{
const RATE=32000,TAU=Math.PI*2
/* Zufall, der bei gleichem Text immer gleich klingt */
const wuerfel=s=>{let a=2166136261;for(const c of String(s))a=Math.imul(a^c.charCodeAt(0),16777619);return()=>{a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
const TON={c:0,d:2,e:4,f:5,g:7,a:9,h:11,b:11}
function hoehe(s){const m=/^([a-h])(#|b|♯|♭|is|es)?(-?\d)$/i.exec(s);if(!m)return null;const n=12*(+m[3]+1)+TON[m[1].toLowerCase()]+(/#|♯|is/i.test(m[2]||'')?1:/b|♭|es/i.test(m[2]||'')?-1:0);return n>=12&&n<=120?n:null}
const hz=n=>440*2**((n-69)/12)
const begrenzt=(x,a,b)=>Math.min(b,Math.max(a,x))
/* ---------------------------------------------------------------- Instrumente: (Frequenz, Dauer in s, Zufall) -> Samples */
const neu=s=>new Float32Array(Math.max(1,Math.ceil(s*RATE)))
function teilt(f,d,aus,teile,an=.004){/* Obertöne mit eigenem Ausklingen: [Vielfaches, Stärke, Abklingzeit] */
 const w=neu(d+aus);for(const[v,s,t]of teile){const q=f*v;if(q>RATE*.45)continue;const c=2*Math.cos(TAU*q/RATE),k=Math.exp(-1/(t*RATE));let y1=-Math.sin(TAU*q/RATE),y2=-Math.sin(2*TAU*q/RATE),e=s;for(let i=0;i<w.length;i++){const y=c*y1-y2;y2=y1;y1=y;w[i]+=y*e;e*=k}}
 return huelle(w,d,an,aus)}
function huelle(w,d,an,aus){const a=an*RATE,e=d*RATE,n=aus*RATE;for(let i=0;i<w.length;i++){let h=1;if(i<a)h=i/a;if(i>e)h*=Math.max(0,1-(i-e)/n)**2;w[i]*=h}return w}
function anhaltend(f,d,an,aus,form,{zittern=0,tempo=5,stimmen=1,breit=0,filter=0,rnd}={}){
 const w=neu(d+aus);for(let v=0;v<stimmen;v++){let p=rnd();const g=2**((stimmen>1?(v/(stimmen-1)-.5)*breit:0)/1200),ph=rnd()*TAU;for(let i=0;i<w.length;i++){const t=i/RATE;p+=f*g*(1+zittern*Math.min(1,t*2)*Math.sin(TAU*tempo*t+ph))/RATE;p-=Math.floor(p);w[i]+=form(p,t)}}
 if(filter)tief(w,t=>filter);for(let i=0;i<w.length;i++)w[i]/=Math.sqrt(stimmen);return huelle(w,d,an,aus)}
const dt=f=>f/RATE,saege=p=>2*p-1,eck=(p,b=.5)=>p<b?1:-1
function tief(w,f,q=.5){let a=0,b=0;for(let i=0;i<w.length;i++){const g=2*Math.sin(Math.PI*Math.min(.16,f(i/RATE)/RATE)),h=w[i]-a-q*2*b;b+=g*h;a+=g*b;w[i]=a}return w}
function hoch(w,f){const k=Math.exp(-TAU*f/RATE);let a=0;for(let i=0;i<w.length;i++){a=a*k+w[i]*(1-k);w[i]-=a}return w}
function zupf(f,d,hell,rnd){const n=RATE/f,g=Math.max(2,Math.floor(n-.5)),c=n-.5-g,b=new Float32Array(g+2);for(let i=0;i<b.length;i++)b[i]=rnd()*2-1;for(let k=0;k<(1-hell)*6;k++)for(let i=1;i<b.length;i++)b[i]=(b[i]+b[i-1])/2;const w=neu(d+.25),L=b.length;let p=0,l=0;const v=.9985-(f>500?.0025:0);for(let i=0;i<w.length;i++){const a=b[(p-g+L)%L],z=b[(p-g-1+2*L)%L],y=a*(1-c)+z*c,n_=(y+l)*.5*v;l=y;w[i]=i<g?b[i]:n_;b[p]=w[i];p=(p+1)%L}return huelle(w,d,.001,.25)}
const INSTRUMENT={
 klavier:(f,d,r)=>{const t=2.6*(262/f)**.45,b=.00035;return teilt(f,d,.18,[1,2,3,4,5,6,7,8].map(n=>[n*Math.sqrt(1+b*n*n),.55/n**1.25*(n===7?.3:1),t/(1+.35*n)]).concat([[1.002,.18,t*1.3]]),.003)},
 spieluhr:(f,d,r)=>teilt(f,Math.max(d,.6),.9,[[1,.5,1.1],[2.01,.1,.5],[3.93,.16,.35],[7.1,.06,.12],[1+(r()-.5)*.012,.16,1.2]],.001),
 glocke:(f,d)=>teilt(f,Math.max(d,1.5),2.5,[[.5,.25,4],[1,.35,3],[1.19,.25,2.2],[1.5,.15,1.8],[2,.3,1.6],[2.74,.14,.9],[3.76,.1,.6],[5.4,.06,.3]],.002),
 glockenspiel:(f,d)=>teilt(f,Math.max(d,.3),.6,[[1,.5,.9],[2.76,.18,.3],[5.4,.1,.12]],.001),
 marimba:(f,d)=>teilt(f,d,.15,[[1,.6,.35],[3.93,.16,.08],[9.2,.05,.03]],.002),
 gitarre:(f,d,r)=>zupf(f,d,.55,r),harfe:(f,d,r)=>zupf(f,Math.max(d,.9),.35,r),
 bass:(f,d,r)=>{const w=zupf(f,d,.15,r);return tief(w,()=>900)},
 orgel:(f,d,r)=>anhaltend(f,d,.03,.09,p=>.26*(Math.sin(TAU*p)+.6*Math.sin(TAU*2*p)+.35*Math.sin(TAU*3*p)+.3*Math.sin(TAU*4*p)+.12*Math.sin(TAU*6*p)+.1*Math.sin(TAU*8*p)),{zittern:.0015,tempo:6,rnd:r}),
 streicher:(f,d,r)=>anhaltend(f,d,Math.min(.25,d*.4),.35,saege,{zittern:.004,tempo:5.2,stimmen:4,breit:22,filter:Math.min(5200,900+f*3),rnd:r}).map(x=>x*.42),
 chor:(f,d,r)=>{const w=anhaltend(f,d,Math.min(.35,d*.4),.5,p=>p<.3?1-p/.15:-1,{zittern:.006,tempo:5,stimmen:4,breit:26,rnd:r}),o=neu(w.length/RATE);for(const[q,b,s]of[[620,90,1],[1150,110,.5],[2600,160,.25]]){const R=Math.exp(-Math.PI*b/RATE),c=2*R*Math.cos(TAU*q/RATE);let a=0,e=0;for(let i=0;i<w.length;i++){const y=w[i]*(1-R)+c*a-R*R*e;e=a;a=y;o[i]+=y*s*3}}return o.map(x=>x*.55)},
 floete:(f,d,r)=>{const w=anhaltend(f,d,.06,.12,p=>.5*Math.sin(TAU*p)+.1*Math.sin(TAU*2*p)+.05*Math.sin(TAU*3*p),{zittern:.005,tempo:5,rnd:r});for(let i=0,l=0;i<w.length;i++){l+=(r()*2-1-l)*.25;w[i]+=l*.03*Math.min(1,i/900)*(i<d*RATE?1:0)}return w},
 blech:(f,d,r)=>{const w=anhaltend(f,d,.04,.12,saege,{zittern:.003,tempo:5,stimmen:2,breit:8,rnd:r});return tief(w,t=>600+f*(1+5*Math.min(1,t/.09)*Math.exp(-t*.7))).map(x=>x*.5)},
 synth:(f,d,r)=>{const w=anhaltend(f,d,.006,.12,saege,{stimmen:3,breit:16,rnd:r});return tief(w,t=>500+5500*Math.exp(-t*5),.25).map(x=>x*.42)},
 flaeche:(f,d,r)=>anhaltend(f,d,Math.min(1.2,d*.45),1.4,p=>saege(p)*.6+.4*Math.sin(TAU*p),{zittern:.002,tempo:.4,stimmen:5,breit:34,filter:1100,rnd:r}).map(x=>x*.45),
 chip:(f,d,r)=>anhaltend(f,d,.002,.02,(p,t)=>.28*eck(p,.25),{zittern:.003,tempo:6,rnd:r}),
 theremin:(f,d,r)=>anhaltend(f,d,.12,.25,p=>.45*Math.sin(TAU*p)+.06*Math.sin(TAU*2*p),{zittern:.018,tempo:6,rnd:r})}
const AUCH={piano:'klavier',flügel:'klavier',music_box:'spieluhr',bell:'glocke',glocken:'glocke',guitar:'gitarre',harp:'harfe',organ:'orgel',strings:'streicher',geige:'streicher',violine:'streicher',cello:'streicher',choir:'chor',stimme:'chor',flöte:'floete',flute:'floete',trompete:'blech',brass:'blech',horn:'blech',lead:'synth',pad:'flaeche',fläche:'flaeche',square:'chip','8bit':'chip',xylophon:'marimba',drums:'schlagzeug',trommel:'schlagzeug'}
/* ---------------------------------------------------------------- Geräusche: (Länge, Höhe als Faktor, Zufall) -> Samples */
const rausch=(s,r)=>neu(s).map(()=>r()*2-1),ab=(w,t,an=.002)=>{const n=w.length,f=Math.min(n,RATE*.008);for(let i=0;i<n;i++)w[i]*=Math.min(1,i/(an*RATE),(n-1-i)/f)*Math.exp(-i/(t*RATE));return w}
const rutsch=(s,a,b,t,laut=1)=>{const w=neu(s);let p=0;for(let i=0;i<w.length;i++){const x=i/RATE;p+=TAU*(b+(a-b)*Math.exp(-x/t))/RATE;w[i]=Math.sin(p)*laut}return w}
const leg=(z,w,wo=0,g=1)=>{const o=Math.round(wo*RATE);for(let i=Math.max(0,-o);i<w.length&&i+o<z.length;i++)z[i+o]+=w[i]*g;return z}
const mitte=(w,f,q)=>{/* Bandpass */let a=0,b=0;const o=new Float32Array(w.length);for(let i=0;i<w.length;i++){const g=2*Math.sin(Math.PI*Math.min(.16,(typeof f==='function'?f(i/RATE):f)/RATE)),h=w[i]-a-b/q;b+=g*h;a+=g*b;o[i]=b/Math.sqrt(q)*1.4}return o}
const DING={
 schritt:(s,h,r)=>{const w=neu(s||.28);leg(w,ab(rutsch(.16,150*h,55*h,.03),.05));leg(w,ab(tief(rausch(.1,r),()=>1600*h),.018),0,.8);return leg(w,ab(tief(rausch(.1,r),()=>2400*h),.02),.085,.35)},
 knarren:(s,h,r)=>{s=s||1.6;const w=neu(s);let t=0;while(t<s-.03){const x=t/s,f=(13+24*Math.sin(Math.PI*x)**2)*(1+(r()-.5)*.35);leg(w,ab(mitte(rausch(.03,r),(520+700*x)*h,9),.007),t,(.5+.5*Math.sin(Math.PI*x))*3);t+=1/f}return w},
 tuer_zu:(s,h,r)=>{const w=neu(s||.9);leg(w,ab(rutsch(.5,120*h,42*h,.05),.13),0,1.2);leg(w,ab(tief(rausch(.3,r),()=>900*h),.06),0,1.1);leg(w,ab(mitte(rausch(.1,r),2400*h,6),.015),.07,.9);return leg(w,ab(tief(rausch(.3,r),()=>500*h),.09),.11,.4)},
 schlag:(s,h,r)=>{const w=neu(s||1.1);leg(w,ab(rutsch(1,95*h,32*h,.07),.32),0,1.2);return leg(w,ab(tief(rausch(.5,r),()=>700*h),.08),0,1.2)},
 klopfen:(s,h,r)=>{const w=neu(s||1.1);for(const[i,t]of[[0,0],[1,.24],[2,.5]]){leg(w,ab(rutsch(.15,260*h,150*h,.02),.035),t,1);leg(w,ab(mitte(rausch(.08,r),900*h,3),.012),t,.9)}return w},
 herzschlag:(s,h,r)=>{s=s||3.2;const w=neu(s),a=60/(62*h);for(let t=0;t<s-.4;t+=a){leg(w,ab(rutsch(.25,75,38,.03),.07,.006),t,1.2);leg(w,ab(rutsch(.25,62,34,.03),.055,.006),t+.27*a,.85)}return w},
 atmen:(s,h,r)=>{s=s||4;const w=mitte(rausch(s,r),t=>(700+500*Math.sin(TAU*t/2))*h,1.6);for(let i=0;i<w.length;i++){const t=(i/RATE)%2;w[i]*=(t<.8?Math.sin(Math.PI*t/.8)**2:t>1&&t<1.95?.7*Math.sin(Math.PI*(t-1)/.95)**2:0)*1.5}return w},
 wind:(s,h,r)=>{s=s||8;const a=r()*6,w=mitte(rausch(s,r),t=>(330+190*Math.sin(.9*t+a)+90*Math.sin(2.3*t))*h,3.2);for(let i=0;i<w.length;i++){const t=i/RATE;w[i]*=.75+.35*Math.sin(.7*t+a)}return w},
 regen:(s,h,r)=>{s=s||8;const w=hoch(tief(rausch(s,r),()=>5200*h),900);for(let i=0;i<w.length;i++)w[i]*=.3;for(let k=0;k<s*70;k++)leg(w,ab(rutsch(.03,(1800+r()*2600)*h,(1200+r()*900)*h,.01),.006),r()*s,r()*.35);return w},
 donner:(s,h,r)=>{s=s||5;const w=neu(s);for(let k=0;k<9;k++)leg(w,ab(tief(rausch(s*.8,r),()=>(90+r()*12+220/(k+1))*h),.3+r()*.9,.02+r()*.15),k*r()*.32,1.6/(1+k*.25));return w},
 funkrauschen:(s,h,r)=>{s=s||2.5;const w=mitte(rausch(s,r),2100*h,.7);let g=1;for(let i=0;i<w.length;i++){if(i%640===0)g=r()<.12?.15:.55+r()*.5;w[i]=w[i]*g+(r()<.0006?(r()-.5)*1.6:0)}return w},
 summen:(s,h,r)=>{s=s||4;const w=neu(s),f=50*Math.round(h*2)/2||50;for(let i=0;i<w.length;i++){const t=i/RATE;w[i]=.4*Math.sin(TAU*f*t)+.3*Math.sin(TAU*2*f*t)+.16*Math.sin(TAU*4*f*t)+.1*Math.sin(TAU*6*f*t)}return leg(w,hoch(rausch(s,r),4000),0,.015)},
 flackern:(s,h,r)=>{s=s||1.6;const w=neu(s);let t=0;while(t<s-.1){const d=.02+r()*.12,x=neu(d);for(let i=0;i<x.length;i++)x[i]=(.5*eck(i/RATE*100*h%1)+.5*(r()*2-1))*.6;leg(w,huelle(x,d-.004,.001,.004),t);t+=d+r()*.16}return tief(w,()=>4200)},
 strom_aus:(s,h)=>{s=s||2.4;const w=neu(s);let p=0;for(let i=0;i<w.length;i++){const t=i/RATE;p+=(220*Math.exp(-t*1.7)+18)*h/RATE;w[i]=saege(p%1)*Math.exp(-t*1.1)}return tief(w,t=>1800*Math.exp(-t*1.6)+90)},
 sirene:(s,h)=>{s=s||4;const w=neu(s);let p=0;for(let i=0;i<w.length;i++){const t=i/RATE;p+=(620+260*Math.sin(TAU*.5*t))*h/RATE;w[i]=.5*Math.sin(TAU*p)+.2*Math.sin(TAU*3*p)}return w},
 alarm:(s,h)=>{s=s||1.6;const w=neu(s);for(let t=0;t<s-.15;t+=.4)leg(w,huelle(neu(.22).map((_,i)=>.5*eck(i/RATE*880*h%1)),.2,.004,.02),t);return tief(w,()=>3800)},
 kreischen:(s,h,r)=>{s=s||1.3;const w=neu(s);for(const[m,g]of[[1,1],[1.07,.8],[1.51,.6],[2.13,.4]]){let p=0;for(let i=0;i<w.length;i++){const t=i/RATE;p+=(760+420*Math.min(1,t*9)+150*Math.sin(TAU*31*t))*m*h/RATE;w[i]+=saege(p%1)*g}}leg(w,mitte(rausch(s,r),2900*h,1.2),0,1.6);for(let i=0;i<w.length;i++)w[i]=Math.tanh(w[i]*1.3);return huelle(w,s*.72,.008,s*.28)},
 schaben:(s,h,r)=>{s=s||2;const w=mitte(rausch(s,r),t=>(1500+700*Math.sin(3.1*t)+300*Math.sin(11*t))*h,14);for(let i=0;i<w.length;i++)w[i]*=2.2*(.35+.65*Math.abs(Math.sin(TAU*1.1*i/RATE)));return huelle(w,s*.9,.05,s*.1)},
 kichern:(s,h,r)=>{s=s||1.5;const w=neu(s);for(let t=0,k=0;t<s-.15;t+=.135+r()*.03,k++)leg(w,INSTRUMENT.chor((620-k*22)*h*(1+(r()-.5)*.08),.07,r),t,1.6);return w},
 klick:(s,h,r)=>{const w=neu(s||.08);leg(w,ab(mitte(rausch(.03,r),2600*h,3),.004),0,1.6);return leg(w,ab(mitte(rausch(.03,r),1700*h,3),.004),.032,1)},
 glas:(s,h,r)=>{s=s||1.3;const w=neu(s);leg(w,ab(hoch(rausch(.3,r),3000),.05),0,.9);for(let k=0;k<34;k++){const f=(2400+r()*7000)*h;leg(w,ab(rutsch(.3,f,f,1),.02+r()*.09,.0005),r()**2*s*.65,.1+r()*.22)}return w},
 explosion:(s,h,r)=>{s=s||2.6;const w=tief(rausch(s,r),t=>(2600*Math.exp(-t*3.2)+110)*h);ab(w,.6,.003);leg(w,ab(rutsch(1,110*h,28*h,.12),.4),0,1.1);for(let i=0;i<w.length;i++)w[i]=Math.tanh(w[i]*2.2);return w},
 schuss:(s,h,r)=>{const w=neu(s||.7);leg(w,ab(tief(rausch(.6,r),t=>(5200*Math.exp(-t*16)+500)*h),.08),0,1.5);leg(w,ab(rutsch(.3,210*h,50*h,.03),.06),0,1);for(let i=0;i<w.length;i++)w[i]=Math.tanh(w[i]*2);return w},
 laser:(s,h)=>{s=s||.35;const w=neu(s);let p=0;for(let i=0;i<w.length;i++){p+=(1900*Math.exp(-i/RATE*9)+160)*h/RATE;w[i]=.5*eck(p%1,.3)}return huelle(w,s*.6,.002,s*.4)},
 treffer:(s,h,r)=>{const w=neu(s||.3);leg(w,ab(rutsch(.25,320*h,80*h,.04),.06));return leg(w,ab(tief(rausch(.2,r),()=>3000*h),.03),0,.9)},
 muenze:(s,h)=>{const w=neu(s||.5);leg(w,INSTRUMENT.chip(988*h,.07,()=>0));return leg(w,ab(INSTRUMENT.chip(1319*h,.36,()=>0),.14),.08)},
 sprung:(s,h)=>{s=s||.22;const w=neu(s);let p=0;for(let i=0;i<w.length;i++){p+=(260+900*i/w.length)*h/RATE;w[i]=.35*eck(p%1,.3)}return huelle(w,s*.5,.003,s*.5)},
 gewonnen:(s,h,r)=>{const w=neu(s||1.6);[60,64,67,72,76].forEach((n,i)=>leg(w,INSTRUMENT.glockenspiel(hz(n+12)*h,i===4?.7:.14),i*.13,.8));return w},
 verloren:(s,h,r)=>{const w=neu(s||2.2);[64,62,60,55].forEach((n,i)=>leg(w,INSTRUMENT.blech(hz(n-12)*h,i===3?.9:.3,r),i*.34,1));return w},
 motor:(s,h,r)=>{s=s||4;const w=neu(s),f=Math.round(34*h);let p=0;for(let i=0;i<w.length;i++){p+=f/RATE;w[i]=Math.exp(-7*(p%1))*(1+.25*Math.sin(TAU*p/2))-.14+.2*(r()-.5)}return tief(w,()=>1300)},
 propeller:(s,h,r)=>{s=s||4;const w=rausch(s,r),f=Math.round(78*h);for(let i=0;i<w.length;i++){const t=i/RATE;w[i]=w[i]*.35*(.5+.5*Math.sin(TAU*f*t)**2)+.5*Math.sin(TAU*f*t)+.3*Math.sin(TAU*2*f*t)+.16*Math.sin(TAU*3*f*t)}return tief(w,()=>1900)}}
const SCHLEIFE=new Set(['wind','regen','summen','motor','propeller','funkrauschen','atmen','herzschlag','sirene'])
const TROMMEL={
 k:r=>ab(leg(rutsch(.4,150,46,.035,1.1),ab(rausch(.02,r),.003),0,.25),.13),s:r=>leg(ab(rutsch(.25,230,170,.03,.55),.06),ab(hoch(rausch(.25,r),900),.075),0,.55),
 h:r=>ab(hoch(rausch(.08,r),7000),.018).map(x=>x*.45),o:r=>ab(hoch(rausch(.4,r),6500),.12).map(x=>x*.4),c:r=>ab(hoch(rausch(1.8,r),4200),.5).map(x=>x*.45),t:r=>ab(rutsch(.45,165,95,.08,.9),.15),
 p:r=>{const w=neu(.25);for(const t of[0,.011,.023])leg(w,ab(mitte(rausch(.2,r),1300,1.4),t>.02?.06:.008),t,1.1);return w},r:r=>ab(mitte(rausch(.06,r),1900,7),.012).map(x=>x*2.2)}
/* ---------------------------------------------------------------- Notentext lesen */
class Fehler extends Error{}
function spur(t,schlag,name){/* C4:1 [C4 E4 G4]:2 -:1, Wiederholung (…)x3, Taktstriche sind erlaubt. Liefert [Beginn, Dauer, Noten, Stärke] in Schlägen */
 const z=t.replace(/\|/g,' ').match(/\[[^\]]*\](?:[:/*][\d./]+)?[!?]?|\(|\)(?:\s*[x*]\s*\d+)?|[^\s()[\]]+/gi)||[],stapel=[[]],einh=s=>{const m=/^(\d+(?:\.\d+)?)(?:\/(\d+))?$/.exec(s);if(!m||m[2]==='0')throw new Fehler('Die Dauer „'+s+'“ in '+name+' verstehe ich nicht.');return m[1]/(m[2]||1)}
 for(const w of z){
  if(w==='('){if(stapel.length>6)throw new Fehler('Zu viele Klammern in '+name+'.');stapel.push([]);continue}
  if(w[0]===')'){if(stapel.length<2)throw new Fehler('Eine Klammer zu viel in '+name+'.');const n=begrenzt(+(/\d+/.exec(w)||[2])[0],1,64),a=stapel.pop();if(a.length*n>6000)throw new Fehler('Die Spur '+name+' ist zu lang.');for(let i=0;i<n;i++)stapel.at(-1).push(...a);continue}
  const m=/^(\[[^\]]*\]|[^:*!?]+)(?:[:*]([\d./]+))?([!?])?$/.exec(w);if(!m)throw new Fehler('„'+w.slice(0,30)+'“ in '+name+' verstehe ich nicht.')
  const d=m[2]?einh(m[2]):1,g=m[3]==='!'?1.3:m[3]==='?'?.6:1,l=m[1][0]==='['?m[1].slice(1,-1).split(/[\s,+]+/).filter(Boolean):[m[1]]
  if(!(d>0&&d<=64))throw new Fehler('Die Dauer bei „'+w.slice(0,30)+'“ in '+name+' geht nicht.')
  const n=[];for(const x of l){if(/^[-_.r~]$/i.test(x)||/^(pause|rest)$/i.test(x))continue;const h=schlag?(TROMMEL[x.toLowerCase()]?x.toLowerCase():null):hoehe(x);if(h==null)throw new Fehler('„'+x.slice(0,20)+'“ in '+name+(schlag?' ist kein Schlag. Es gibt k (große Trommel), s (kleine), h und o (Hi-Hat zu und offen), c (Becken), t (Tom), p (Klatschen), r (Rand).':' ist keine Note. Schreib sie wie C4, F#3 oder Bb5.'));n.push(h)}
  stapel.at(-1).push([d,n,g])}
 if(stapel.length>1)throw new Fehler('In '+name+' fehlt eine Klammer zu.')
 let b=0;const o=[];for(const[d,n,g]of stapel[0]){if(n.length)o.push([b,d,n,g]);b+=d}return{noten:o,laenge:b}}
function lies(text){
 const a={tempo:100,hall:.2,schleife:false,laut:1,spuren:[],dinge:[],warnung:[]};let letzte=null
 for(const roh of String(text).replace(/\r/g,'').split('\n')){
  const z=roh.replace(/(^|\s)(\/\/|%|#(?=\s)).*$/,'').trim();if(!z)continue;let m
  if(m=/^(tempo|bpm|hall|laut|lautstärke|echo)\s*[:=]?\s*([\d.,]+)\s*(%?)\s*(bpm)?$/i.exec(z)){const k=m[1].toLowerCase(),v=parseFloat(m[2].replace(',','.'))/(m[3]?100:1);if(k==='tempo'||k==='bpm')a.tempo=begrenzt(v,20,300);else if(k==='hall'||k==='echo')a.hall=begrenzt(v>1?v/100:v,0,.9);else a.laut=begrenzt(v>3?v/100:v,.05,1.5);continue}
  if(m=/^(schleife|loop)\s*[:=]?\s*(ja|nein|an|aus|true|false)?$/i.exec(z)){a.schleife=!/nein|aus|false/i.test(m[2]||'');continue}
  if(/^(titel|title|takt|tonart|key)\b/i.test(z)&&!/^takt\w*\s*:.*:/.test(z))continue
  if(m=/^([a-zäöüß_0-9]+)\s*((?:\s*(?:laut|links|rechts|höhe|hoehe|länge|laenge|hall|bei|mal|alle|oktave)\s*=?\s*-?[\d.,]+%?)*)\s*:(.*)$/i.exec(z)||/^([a-zäöüß_]+)\s*((?:\s*(?:laut|links|rechts|höhe|hoehe|länge|laenge|hall|bei|mal|alle)\s*=?\s*-?[\d.,]+%?)*)\s*()$/i.exec(z)){
   const w={};for(const q of m[2].matchAll(/([a-zäöü]+)\s*=?\s*(-?[\d.,]+)(%?)/gi))w[q[1].toLowerCase().replace('ö','oe').replace('ä','ae')]=parseFloat(q[2].replace(',','.'))/(q[3]?100:1)
   let n=m[1].toLowerCase().replace(/_?\d+$/,'');n=AUCH[n]||n;const ding=n.replace('ä','ae').replace('ö','oe').replace('ü','ue').replace('ß','ss')
   if(DING[ding]){if(m[3]?.trim())for(const q of m[3].matchAll(/([a-zäöü]+)\s*=?\s*(-?[\d.,]+)(%?)/gi))w[q[1].toLowerCase().replace('ö','oe').replace('ä','ae')]=parseFloat(q[2].replace(',','.'))/(q[3]?100:1);a.dinge.push({n:ding,w});letzte=null;continue}
   const schlag=n==='schlagzeug';if(!schlag&&!INSTRUMENT[n])throw new Fehler('„'+m[1]+'“ kenne ich nicht. Instrumente: '+Object.keys(INSTRUMENT).join(', ')+', schlagzeug. Geräusche: '+Object.keys(DING).join(', ')+'.')
   letzte={n,name:m[1],w,schlag,t:m[3]};a.spuren.push(letzte);continue}
  if(letzte&&/[-[(a-hk-tx]/i.test(z[0])){letzte.t+=' '+z;continue}
  throw new Fehler('Die Zeile „'+z.slice(0,60)+'“ verstehe ich nicht.')}
 if(!a.spuren.length&&!a.dinge.length)throw new Fehler('Hier stehen weder Noten noch Geräusche.')
 if(a.spuren.length>16||a.dinge.length>40)throw new Fehler('Das sind zu viele Spuren.')
 for(const s of a.spuren)Object.assign(s,spur(s.t,s.schlag,'der Spur '+s.name))
 const l=Math.max(0,...a.spuren.map(s=>s.laenge));a.schlaege=l
 for(const s of a.spuren)if(s.laenge<l-.01){/* kürzere Spuren laufen weiter, wenn es aufgeht */const n=l/s.laenge;if(s.laenge&&Math.abs(n-Math.round(n))<.001){const k=s.noten;s.noten=[];for(let i=0;i<Math.round(n);i++)for(const x of k)s.noten.push([x[0]+i*s.laenge,...x.slice(1)])}else a.warnung.push('Die Spur '+s.name+' ist '+ +(l-s.laenge).toFixed(2)+' Schläge kürzer als die längste ('+ +l.toFixed(2)+').')}
 if(l*60/a.tempo>300)throw new Fehler('Das Stück ist länger als 5 Minuten.');return a}
/* ---------------------------------------------------------------- Zusammenrechnen */
function hall(l,r,g,schleife){/* acht verzögerte Wege, die sich mischen */
 const D=[1031,1327,1523,1871,2053,2377,2693,3011],B=D.map(d=>new Float32Array(Math.round(d*RATE/32000))),p=new Int32Array(8),t=new Float32Array(8),n=l.length,fb=.79+.12*g,hl=new Float32Array(n),hr=new Float32Array(n);for(let lauf=schleife?0:1;lauf<2;lauf++)for(let i=0;i<n;i++){const e=(l[i]+r[i])*.35;let s=0;const y=[];for(let k=0;k<8;k++){const v=B[k][p[k]];t[k]+=(v-t[k])*.45;y[k]=t[k];s+=t[k]}let a=0,b=0;for(let k=0;k<8;k++){B[k][p[k]]=e+(y[k]-s*.25)*fb;if(++p[k]>=B[k].length)p[k]=0;if(k&1)a+=y[k];else b+=y[k]}if(lauf){hl[i]=a;hr[i]=b}}
 for(let i=0;i<n;i++){l[i]=l[i]*(1-g*.35)+hl[i]*g*.5;r[i]=r[i]*(1-g*.35)+hr[i]*g*.5}}
function rechne(text){
 const a=lies(text),r=wuerfel(text),sek=60/a.tempo,kern=a.schlaege*sek,dinge=[];let ende=kern
 for(const d of a.dinge){const w=d.w,t=w.laenge?begrenzt(w.laenge,.03,60):0,x=DING[d.n](t,begrenzt(w.hoehe||1,.2,5),r);let g=0;for(const v of x)g=Math.max(g,Math.abs(v));const mal=begrenzt(Math.round(w.mal||1),1,200),alle=w.alle||x.length/RATE;for(let i=0;i<mal;i++){const b=(w.bei||0)+i*alle;if(b<0||b>300)continue;dinge.push([x,b,(w.laut??1)*.8/(g||1),w]);ende=Math.max(ende,b+x.length/RATE)}}
 if(ende>300)throw new Fehler('Das ist länger als 5 Minuten.')
 const nach=a.schleife?0:a.spuren.length?1.2+a.hall*3:a.hall*2.2,N=Math.ceil((ende+nach)*RATE),L=new Float32Array(N),R=new Float32Array(N)
 const mix=(x,t,g,pan)=>{const o=Math.round(t*RATE),gl=g*Math.cos((pan+1)*Math.PI/4)*1.2,gr=g*Math.sin((pan+1)*Math.PI/4)*1.2;for(let i=0;i<x.length;i++){let k=i+o;if(k>=N){if(!a.schleife)break;k%=N}L[k]+=x[i]*gl;R[k]+=x[i]*gr}}
 const lager=new Map()
 a.spuren.forEach((s,nr)=>{const pan=s.w.links?-begrenzt(s.w.links,0,1):s.w.rechts?begrenzt(s.w.rechts,0,1):s.schlag||s.n==='bass'?0:[0,-.3,.3,-.5,.5][nr%5],g=begrenzt(s.w.laut??1,0,2)*(s.schlag?.5:s.n==='bass'?.5:.34),okt=Math.round(s.w.oktave||0)*12
  for(const[b,d,n,st]of s.noten)for(const h of n){const k=s.n+h+'/'+d;let x=s.schlag?TROMMEL[h](r):lager.get(k);if(!x){x=INSTRUMENT[s.n](hz(h+okt),d*sek*.96,r);if(lager.size<400)lager.set(k,x)}mix(x,b*sek+(s.schlag?0:(r()-.5)*.006+.003),g*st*(.93+.14*r())/Math.sqrt(s.schlag?1:n.length**.6),pan)}})
 for(const[x,t,g,w]of dinge)mix(x,t,g,w.links?-begrenzt(w.links,0,1):w.rechts?begrenzt(w.rechts,0,1):0)
 if(a.hall>.01)hall(L,R,a.hall,a.schleife)
 if(a.schleife&&a.dinge.length&&!a.spuren.length){/* Anfang und Ende weich ineinander */const f=Math.min(RATE>>1,N>>2);for(const X of[L,R])for(let i=0;i<f;i++){const u=i/f;X[i]=X[i]*Math.sqrt(u)+X[N-f+i]*Math.sqrt(1-u)}return fertig(a,L.subarray(0,N-f),R.subarray(0,N-f))}
 return fertig(a,L,R)}
function fertig(a,L,R){let s=0,q=0;for(let i=0;i<L.length;i++){s=Math.max(s,Math.abs(L[i]),Math.abs(R[i]));q+=L[i]*L[i]+R[i]*R[i]}
 if(!(s>1e-5)||!isFinite(s))throw new Fehler('Das ergibt nur Stille.')
 const g=Math.min(.93/s*1.25,.16/Math.sqrt(q/2/L.length))*a.laut;for(const X of[L,R])for(let i=0;i<X.length;i++){const x=X[i]*g;X[i]=Math.abs(x)>.7?Math.sign(x)*(.7+.27*Math.tanh((Math.abs(x)-.7)/.27)):x}
 if(!a.schleife){const f=Math.min(L.length,RATE*.05|0);for(const X of[L,R])for(let i=0;i<f;i++)X[X.length-1-i]*=i/f}
 return{links:L,rechts:R,rate:RATE,sekunden:L.length/RATE,schleife:a.schleife,warnung:a.warnung,spuren:a.spuren.map(x=>x.name),dinge:a.dinge.map(x=>x.n)}}
function wav(k){const n=k.links.length,z=k.schleife?68:0,b=new ArrayBuffer(44+z+n*4),d=new DataView(b),s=(o,t)=>{for(let i=0;i<4;i++)d.setUint8(o+i,t.charCodeAt(i))}
 s(0,'RIFF');d.setUint32(4,36+z+n*4,true);s(8,'WAVE');s(12,'fmt ');d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,2,true);d.setUint32(24,k.rate,true);d.setUint32(28,k.rate*4,true);d.setUint16(32,4,true);d.setUint16(34,16,true)
 if(z){/* Schleifenmarke, Godot liest sie beim Import */s(36,'smpl');d.setUint32(40,60,true);d.setUint32(44+8,Math.round(1e9/k.rate),true);d.setUint32(44+12,60,true);d.setUint32(44+28,1,true);d.setUint32(44+44,0,true);d.setUint32(44+48,n-1,true)}
 s(36+z,'data');d.setUint32(40+z,n*4,true);for(let i=0;i<n;i++){d.setInt16(44+z+i*4,k.links[i]*32767,true);d.setInt16(46+z+i*4,k.rechts[i]*32767,true)}return new Uint8Array(b)}
return{rechne,wav,lies,Fehler,INSTRUMENTE:Object.keys(INSTRUMENT),GERAEUSCHE:Object.keys(DING),SCHLEIFE}
})()
if(typeof importScripts==='function')onmessage=e=>{try{const k=KLANGBAU.rechne(e.data),w=KLANGBAU.wav(k);postMessage({wav:w,sekunden:k.sekunden,warnung:k.warnung,schleife:k.schleife},[w.buffer])}catch(x){postMessage({fehler:x instanceof KLANGBAU.Fehler?x.message:'Das ließ sich nicht ausrechnen.'})}}
if(typeof module!=='undefined'&&typeof window==='undefined'){module.exports=KLANGBAU
 if(require.main===module){const fs=require('fs');try{const k=KLANGBAU.rechne(fs.readFileSync(0,'utf8')),w=KLANGBAU.wav(k);process.stderr.write(JSON.stringify({sekunden:k.sekunden,schleife:k.schleife,warnung:k.warnung,spuren:k.spuren,dinge:k.dinge}));fs.writeSync(1,w)===w.length||process.exit(4)}catch(e){process.stderr.write(JSON.stringify({fehler:e instanceof KLANGBAU.Fehler?e.message:'Unerwartet: '+e.message}));process.exit(3)}}}
