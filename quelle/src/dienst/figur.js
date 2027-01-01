/* Qwen-Werkstatt | Pilot Qwen. Eigene Zeichnung für die Werkstatt, nur Canvas, ohne fremde Bilder und ohne Netz.
   FIGUR.start(canvas, unterschrift)   unterschrift: Element mit <b></b><span></span>
   FIGUR.melde({aktiv, szene, versuch, sekunden})   szene: Name aus FIGUR.szenen, versuch: ab 1, sekunden: Dauer dieser Antwort
   FIGUR.blitz(szene, sekunden)   kurzes Ereignis, zum Beispiel absturz oder lob
   FIGUR.gas()   Knopf "Gas geben!", gibt die Zahl der Klicks zurück.  FIGUR.schalter(an)
   FIGUR.fenster(w)   w: Fenster, in das der Canvas verschoben wurde (Bild im Bild), null: zurück in der Seite */
const FIGUR=(()=>{
const T=Math.PI*2,{sin,cos,abs,min,max,floor}=Math,cl=(x,a=0,b=1)=>max(a,min(b,x)),mix=(a,b,k)=>a+(b-a)*k,weich=x=>(x=cl(x),x*x*(3-2*x))
const zuf=n=>{const x=sin(n*91.7+47.3)*24634.6345;return x-floor(x)}
let cv,g,W=480,M=240,an=true,raf=0,letzt=0,kap=null,sicht=true,jetzt=null,seit=0,fest=null,blitz_=null,gasT=-99,klicks=0,ort=[240,206],fen=null
const S={t:0,aktiv:false,szene:'leerlauf',versuch:1,sekunden:0,irr:0}
/* ---- Pinsel ---- */
const kreis=(x,y,r,f)=>{g.fillStyle=f;g.beginPath();g.arc(x,y,max(0,r),0,T);g.fill()}
const ei=(x,y,a,b,f,w=0)=>{g.fillStyle=f;g.beginPath();g.ellipse(x,y,max(0,a),max(0,b),w,0,T);g.fill()}
const kasten=(x,y,w,h,f,r=0)=>{g.fillStyle=f;g.beginPath();g.roundRect(x,y,w,h,r);g.fill()}
const zug=(p,f,w=2)=>{g.strokeStyle=f;g.lineWidth=w;g.lineCap=g.lineJoin='round';g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.stroke()}
const eck=(p,f)=>{g.fillStyle=f;g.beginPath();p.forEach((q,i)=>i?g.lineTo(q[0],q[1]):g.moveTo(q[0],q[1]));g.closePath();g.fill()}
const bogen=(x,y,r,a,b,f,w=2)=>{g.strokeStyle=f;g.lineWidth=w;g.lineCap='round';g.beginPath();g.arc(x,y,r,a,b);g.stroke()}
const wort=(s,x,y,n=12,f='#fff',al='center')=>{g.fillStyle=f;g.font='700 '+n+'px system-ui,sans-serif';g.textAlign=al;g.textBaseline='middle';g.fillText(s,x,y)}
const bei=(x,y,w,f,s=1)=>{g.save();g.translate(x,y);g.rotate(w);g.scale(s,s);f();g.restore()}
const blass=(a,f)=>{g.save();g.globalAlpha*=cl(a);f();g.restore()}
const rauch=(x,y,t,n=6,f='#d9e2e6',hoch=60)=>{for(let i=0;i<n;i++){const k=(t*.5+i/n)%1;blass((1-k)*.6,()=>kreis(x+sin(k*6+i*2)*10,y-k*hoch,5+k*12,f))}}
const blase=(s,x,y)=>{g.font='700 12px system-ui,sans-serif';const w=g.measureText(s).width+22;x=cl(x,w/2+6,W-w/2-6);kasten(x-w/2,y-13,w,26,'#fff',13);eck([[x-6,y+10],[x+6,y+10],[x,y+20]],'#fff');wort(s,x,y,12,'#1d2b33')}
const zeilen=(x,y,w,n,s=1)=>{for(let i=0;i<n;i++)kasten(x+zuf(i+s)*.22*w,y+i*7,w*(.25+zuf(i*3+s)*.5),3,['#7fe0c4','#ffd166','#ff9f7a','#9cc9ff'][(i+s)%4],1.5)}
/* ---- Pilot ---- */
const BLECH='#dfe7ea',KANTE='#93a4ad',LEDER='#7b4a2b',DUNKEL='#4f2e1b',ROT='#e4483b',GLAS='#12303a'
function arm(x,y,w,s,ding){const l=26,ex=x+s*sin(w)*l*.55+s*4,ey=y+cos(w)*l*.5,hx=x+s*sin(w)*l,hy=y+cos(w)*l;zug([[x,y],[ex,ey],[hx,hy]],KANTE,7);zug([[x,y],[ex,ey],[hx,hy]],BLECH,4);kreis(hx,hy,6,LEDER);if(ding)bei(hx,hy,0,ding)}
function auge(x,art,t,k,blick){
 const f=S.irr>.6?'#ff7a5c':'#7ff5d0'
 if(art==='zu')return zug([[x-6,0],[x+6,0]],f,3)
 if(art==='froh')return bogen(x,3,6,Math.PI*1.1,Math.PI*1.9,f,3.4)
 if(art==='x'){zug([[x-5,-5],[x+5,5]],f,3.2);return zug([[x+5,-5],[x-5,5]],f,3.2)}
 if(art==='kreis'){bogen(x,0,6,t*8*(k?1:-1),t*8*(k?1:-1)+4.4,f,3);return}
 if(art==='stern'){for(let i=0;i<4;i++)bei(x,0,i*Math.PI/4+t,()=>zug([[-7,0],[7,0]],'#ffd166',2.4));return}
 if(art==='schmal')return kasten(x-6,-2+(k?-1:1)*0,12,5,f,2.5)
 const h=art==='gross'?17:12;kasten(x-4.5+blick[0]*3,-h/2+blick[1]*2.5,9,h,f,4.5)
}
function mund(y,art,t){
 const f=S.irr>.6?'#ff7a5c':'#7ff5d0'
 if(art==='froh')bogen(0,y-3,6,.15*Math.PI,.85*Math.PI,f,2.4);else if(art==='trau')bogen(0,y+5,6,1.2*Math.PI,1.8*Math.PI,f,2.4)
 else if(art==='auf')kasten(-4,y-3,8,5+abs(sin(t*9))*4,f,3);else if(art==='zack')zug([[-9,y],[-5,y-3],[-1,y+2],[3,y-3],[8,y+1]],f,2.2)
 else zug([[-4,y],[4,y]],f,2.2)
}
function pilot(o={}){
 const t=S.t,gas=t-gasT,voll=gas<3.2&&!o.ruhig,x=o.x??M,y=(o.y??206)-(o.hoch||0)-(voll?abs(sin(gas*9))*9*(1-gas/3.2):0),s=o.s||1;ort=[x,y]
 if(!o.fliegt)ei(x,o.y??206,28*s,5,'#0003')
 bei(x,y,o.kipp||0,()=>{
  g.scale(o.links?-1:1,1)
  const lauf=o.lauf||0
  if(!o.sitzt)for(const k of[-1,1]){const w=lauf?sin(lauf+k*1.57)*8:0;zug([[k*10,-16],[k*10+w,-5]],KANTE,6);kasten(k*10+w-8+(k>0?0:-1),-8-max(0,k*sin(lauf))*(lauf?5:0),17,9,DUNKEL,4)}
  if(o.la!=null)arm(-22,-42,o.la,-1,o.lding)
  // Schal weht nach hinten
  const wind=(o.wind||1)*(voll?3:1);g.strokeStyle=ROT;g.lineWidth=8;g.lineCap='round';g.beginPath();g.moveTo(-12,-54);for(let i=1;i<9;i++)g.lineTo(-12-i*5,-53+sin(t*4*wind-i*.8)*(1+i*.7)-i*(wind>1?1.2:-.8));g.stroke()
  // Rumpf mit Nieten und Rundinstrument
  kasten(-23,-52,46,40,BLECH,13);kasten(-23,-24,46,12,'#c3d0d6',8);for(const k of[-17,17])for(const q of[-44,-20])kreis(k,q,1.6,KANTE)
  kreis(0,-32,9.5,'#25343c');bogen(0,-32,9.5,0,T,KANTE,2);bei(0,-32,voll?2.2+sin(t*40)*.2:-2.2+cl(S.sekunden/150+S.irr*.6)*4.2+sin(t*3)*.1,()=>zug([[0,0],[0,-7]],ROT,2))
  kasten(-15,-59,30,9,ROT,4.5)
  bei(o.kx||0,-82+(o.ky||0)+sin(t*2.4)*.8,(o.nick||0),()=>{
   // Propeller auf der Kappe
   zug([[0,-29],[0,-37]],KANTE,3);const p=t*(voll?46:o.ruhig?0:9),b=abs(cos(p))*22+3;ei(-b/2,-38,b/2,2.6,'#ffd166');ei(b/2,-38,b/2,2.6,'#f2b134');kreis(0,-38,3,ROT)
   if(voll)blass(.35,()=>ei(0,-38,26,5,'#ffd166'))
   kasten(-32,-26,64,50,BLECH,19)
   // Fliegerkappe
   g.fillStyle=LEDER;g.beginPath();g.moveTo(-34,6);g.quadraticCurveTo(-38,-32,0,-32);g.quadraticCurveTo(38,-32,34,6);g.lineTo(26,6);g.quadraticCurveTo(27,-12,16,-13);g.lineTo(-16,-13);g.quadraticCurveTo(-27,-12,-26,6);g.fill()
   for(const k of[-1,1]){ei(k*32,4,7,11,DUNKEL);ei(k*33,4,4,7,LEDER)}
   if(!o.brille){zug([[-31,-19],[31,-19]],DUNKEL,4);for(const k of[-11,11]){kreis(k,-20,8.5,'#c9a24a');kreis(k,-20,6,'#bfe6f2');zug([[k-3,-22],[k+1,-24]],'#fff',1.6)}}
   kasten(-23,-9,46,28,GLAS,11)
   const bl=(t*.31+zuf(floor(t/3))*.5)%2.7<.11;let a=voll?'gross':o.auge||'auf';if(bl&&a==='auf')a='zu';const blick=o.blick||[sin(t*.7)*.7,sin(t*.5)*.4]
   bei(0,2,0,()=>{auge(-10,a,t,0,blick);auge(10,a,t,1,blick)});mund(14,voll?'zack':o.mund||(S.irr>.7?'zack':'zu'),t)
   if(o.brille){for(const k of[-10.5,10.5]){kreis(k,2,11,'#c9a24a');kreis(k,2,8.5,'#9ed8ea');zug([[k-4,0],[k+2,-4]],'#fff',2)}zug([[-32,0],[-21,1]],DUNKEL,4);zug([[21,1],[32,0]],DUNKEL,4)}
   if(o.schweiss||voll)for(let i=0;i<3;i++){const k=(t*1.2+i/3)%1;blass(1-k,()=>ei((i-1)*(24+k*18),-24-sin(k*3)*12+k*18,2.4,4,'#8fd8ff'))}
   if(o.hut)o.hut()
  })
  if(o.ra!=null)arm(22,-42,o.ra,1,o.ding)
  if(o.vorn)o.vorn()
 },s)
}
/* ---- Flugzeug, Seitenansicht, Nase rechts ---- */
function flieger(x,y,w,s=1,o={}){bei(x,y,w,()=>{const t=S.t
 eck([[-62,-6],[-78,-30],[-62,-30],[-46,-8]],ROT);g.fillStyle='#f2b134';g.beginPath();g.moveTo(-70,-4);g.quadraticCurveTo(-20,-20,34,-16);g.quadraticCurveTo(54,-12,54,0);g.quadraticCurveTo(50,14,20,14);g.quadraticCurveTo(-30,12,-70,0);g.fill()
 kasten(-70,-3,124,4,'#fff8',2);ei(-2,8,36,5,'#c98a1c');if(!o.leer){kreis(2,-24,9,LEDER);kasten(-3,-26,13,8,GLAS,4);kasten(0,-24,3,4,'#7ff5d0',1);kasten(5,-24,3,4,'#7ff5d0',1);zug([[-5,-16],[-22,-19+sin(t*12)*3],[-34,-16+sin(t*12+1)*4]],ROT,4)}
 eck([[8,-15],[20,-28],[22,-15]],'#bfe6f2aa')
 zug([[12,12],[8,25]],'#4b5a62',3);kreis(8,27,6,'#25343c');kreis(8,27,2.4,'#93a4ad');kreis(-60,6,3,'#25343c')
 kreis(56,-1,5,ROT);if(o.steht)zug([[57,-20],[57,18]],DUNKEL,4);else{blass(.4,()=>ei(58,-1,4,25,'#fff'));zug([[58,-1+sin(t*50)*22],[58,-1-sin(t*50)*22]],DUNKEL,2.4)}
},s)}
const wolke=(x,y,s,f='#ffffffcc')=>{ei(x,y,26*s,11*s,f);kreis(x-10*s,y-7*s,11*s,f);kreis(x+8*s,y-9*s,14*s,f)}
/* ---- Kulissen ---- */
function himmel(sturm=0){const h=g.createLinearGradient(0,0,0,240);h.addColorStop(0,sturm?'#26313f':'#4aa3d8');h.addColorStop(1,sturm?'#55616e':'#cfeaf6');g.fillStyle=h;g.fillRect(0,-300,W,900);for(let i=0;i<6;i++){const v=sturm?90:14,x=((zuf(i)*W*1.3-S.t*v*(1+zuf(i+4)))%(W+140)+W+140)%(W+140)-70;wolke(x,30+zuf(i+9)*120,.7+zuf(i+2)*.8,sturm?'#3a4653cc':'#ffffffcc')}}
function halle(){const m=S.irr,h=g.createLinearGradient(0,0,0,240);h.addColorStop(0,m>.6?'#3a1f22':'#1d3a45');h.addColorStop(1,m>.6?'#5a2f2a':'#2f5a66');g.fillStyle=h;g.fillRect(0,-300,W,900)
 bogen(M,250,250,Math.PI,T,'#ffffff10',10);for(let i=-4;i<5;i++)zug([[M+i*62,206],[M+i*52,30]],'#ffffff0c',4)
 g.fillStyle='#0f2229';g.fillRect(0,206,W,300);for(let i=-9;i<10;i++)kasten(M+i*60-14,222,28,4,'#ffd16655',2)
 for(let i=0;i<min(24,S.versuch-1);i++){const x=22+(i%8)*9+floor((i%8)/5)*4,y=26+floor(i/8)*20;(i%5===4)?zug([[x-36,y+11],[x-2,y+1]],'#ffffff77',2):zug([[x,y],[x,y+12]],'#ffffff77',2)}
 if(m>.45)for(let i=0;i<floor(m*4);i++)blass(.55+.45*sin(S.t*7+i),()=>{const x=i%2?W-34:34;kreis(x,60+i*20,7,'#ff5b45');blass(.25,()=>kreis(x,60+i*20,18,'#ff5b45'))})}
const tisch=(x,w)=>{kasten(x-w/2,158,w,8,'#a8733f',3);kasten(x-w/2+8,166,7,40,'#7d532c');kasten(x+w/2-15,166,7,40,'#7d532c')}
const schirm=(x,y,w,h,f)=>{kasten(x-w/2-5,y-5,w+10,h+10,'#0b161b',7);g.save();g.beginPath();g.rect(x-w/2,y,w,h);g.clip();f(x-w/2,y);g.restore()}
/* ---- Szenen: Unterschrift, Gedanke, Bild ---- */
const Z={
leerlauf:['Qwen hat gerade nichts zu tun','Kein Flugverkehr heute',t=>{himmel();g.fillStyle='#79b35a';g.fillRect(0,196,W,400);flieger(M+70,170,0,1.25,{leer:1,steht:1});pilot({x:M-70,y:210,ruhig:1,auge:'zu',la:.5,ra:.5,kipp:-.12+sin(t*1.3)*.015});for(let i=0;i<3;i++){const k=(t*.3+i/3)%1;blass(1-k,()=>wort('Z',M-34+k*34+i*3,108-k*66,12+k*14,'#1d3a45'))}}],
auftrag:['Qwen liest den Auftrag','Wohin geht die Reise?',t=>{halle();const x=M+70;bei(x,112,sin(t)*.02,()=>{kasten(-74,-58,148,116,'#f1e2bd',5);for(let i=0;i<5;i++)zug([[-70,-40+i*20],[70,-46+i*22]],'#d8c18a',1.4);ei(-34,18,26,16,'#a9cf93');ei(36,-24,30,18,'#a9cf93');const n=8;for(let i=0;i<n;i++)if(i/n<(t*.3)%1.2)kreis(-44+i*12,28-i*8+sin(i)*6,2.6,ROT);zug([[42,-40],[52,-30]],ROT,3);zug([[52,-40],[42,-30]],ROT,3)});pilot({x:M-62,ra:1.75+sin(t*1.4)*.25,la:.4,blick:[1,-.2],ding:()=>zug([[0,0],[26,-7]],'#c98a4a',3)})}],
wissen:['Qwen schlägt im Projektwissen nach','SDA Pin 2, SCL Pin 3. Steht hier!',t=>{halle();for(let r=0;r<3;r++){kasten(M+10,56+r*48,170,5,'#7d532c',2);for(let i=0;i<11;i++){const h=26+zuf(i+r*11)*12;kasten(M+15+i*15,56+r*48-h,12,h,['#e4483b','#f2b134','#3f8f86','#4aa3d8','#a98ad6'][(i*3+r)%5],2)}}pilot({x:M-58,ra:1.2,la:1.2,blick:[.2,1],nick:.08,vorn:()=>bei(0,-34,0,()=>{eck([[-26,-14],[0,-8],[0,16],[-26,10]],'#fff5dc');eck([[26,-14],[0,-8],[0,16],[26,10]],'#ffe9bb');for(let i=0;i<3;i++){zug([[-21,-6+i*5],[-5,-3+i*5]],'#8a9aa3',1.4);zug([[5,-3+i*5],[21,-6+i*5]],'#8a9aa3',1.4)}})})}],
plan:['Qwen zeichnet einen Plan','Erst denken, dann starten',t=>{halle();const x=M+66;kasten(x-86,34,172,116,'#1f64a8',5);for(let i=1;i<9;i++)zug([[x-86+i*19,36],[x-86+i*19,148]],'#ffffff1c',1);for(let i=1;i<6;i++)zug([[x-84,34+i*19],[x+84,34+i*19]],'#ffffff1c',1);const P=[[-40,96],[40,96],[40,80],[10,76],[8,40],[18,14],[-6,8],[-14,40],[-10,76],[-40,80],[-40,96]].map(q=>[x+q[0],40+q[1]]),k=(t*.22%1.25)*(P.length-1),n=min(P.length-1,floor(k)),f=[...P.slice(0,n+1)];if(n<P.length-1)f.push([mix(P[n][0],P[n+1][0],k-n),mix(P[n][1],P[n+1][1],k-n)]);zug(f,'#fff',2.6);pilot({x:M-66,ra:2+sin(t*3)*.2,la:.3,blick:[1,-.6],ding:()=>zug([[0,0],[12,-13]],'#ffd166',4)})}],
denken:['Qwen denkt gründlich nach','Radar an. Irgendwo da draußen ist die Lösung',t=>{halle();const x=M+72,y=104;kreis(x,y,60,'#0b161b');kreis(x,y,54,'#0f3b33');for(const r of[18,36,54])bogen(x,y,r,0,T,'#4fd1a566',1.4);zug([[x-54,y],[x+54,y]],'#4fd1a544',1);zug([[x,y-54],[x,y+54]],'#4fd1a544',1);for(let i=0;i<14;i++)blass(.5-i*.035,()=>zug([[x,y],[x+cos(t*1.8-i*.05)*54,y+sin(t*1.8-i*.05)*54]],'#7ff5d0',2.5));for(let i=0;i<4;i++){const w=zuf(i)*T,d=((t*1.8-w)%T+T)%T;blass(1-d/3,()=>kreis(x+cos(w)*(14+zuf(i+5)*34),y+sin(w)*(14+zuf(i+5)*34),4,'#ffd166'))}pilot({x:M-56,ra:2.6,la:.3,nick:sin(t)*.07,blick:[1,-.5]})}],
tippen:['Qwen schreibt den Code','Semikolon. Klammer zu. Noch eine Klammer zu',t=>{halle();tisch(M+44,190);schirm(M+72,74,122,74,(x,y)=>{kasten(x,y,122,74,'#102a33');g.save();g.translate(0,-(t*16%7));zeilen(x+8,y+4,106,12,floor(t*16/7));g.restore()});kasten(M-8,152,58,7,'#cfd9de',3);pilot({x:M-34,ra:1.05+sin(t*22)*.16,la:.75+cos(t*19)*.2,blick:[1,-.2],auge:S.irr>.5?'schmal':'auf'})}],
modell:['Qwen baut ein 3D-Modell','Schicht 1 von 3.412',t=>{halle();const x=M+68;kasten(x-62,186,124,14,'#44555e',4);for(const k of[-56,50])kasten(x+k,52,7,136,'#6d808a',2);const h=(t*7)%62,y=184-h;for(let i=0;i<h/3;i++){const b=26-abs(sin(i*.32))*10;kasten(x-b,181-i*3,b*2,2.6,i%2?'#ff9f43':'#ffb266',1)}kasten(x-56,y-24,112,7,'#6d808a',2);const d=sin(t*6)*22;kasten(x+d-9,y-27,18,16,'#e4483b',3);eck([[x+d-4,y-11],[x+d+4,y-11],[x+d,y-4]],'#ffd166');pilot({x:M-60,la:.9,ra:1.3,blick:[1,.2],mund:'froh'})}],
kompilieren:['Der Compiler prüft den Code','Motor an, alle treten zurück',t=>{halle();const x=M+76;flieger(x,172,sin(t*38)*.006,1.2,{leer:1});for(let i=0;i<5;i++){const k=(t*1.7+i/5)%1;blass(.5*(1-k),()=>zug([[x-90-k*70,120+i*16],[x-110-k*90,120+i*16]],'#fff',2))}pilot({x:M-82,brille:1,wind:2.6,ra:2.5+sin(t*7)*.25,la:2.5-sin(t*7)*.25,mund:'auf'})}],
kontrolle:['Qwen prüft jede Forderung einzeln','Klappen? Ja. Ruder? Ja. Semikolon? … Moment',t=>{halle();flieger(M+84,174,0,1.15,{leer:1,steht:1});const n=floor(t*.9)%6;pilot({x:M-54,la:1.35,ra:1.1+sin(t*5)*.12,blick:[-.4,1],lding:()=>bei(6,-10,-.1,()=>{kasten(-19,-26,38,48,'#a8733f',4);kasten(-16,-21,32,40,'#fff',2);for(let i=0;i<5;i++){zug([[-4,-15+i*7.4],[12,-15+i*7.4]],'#a9b6bc',1.8);if(i<n)zug([[-13,-16+i*7.4],[-11,-13+i*7.4],[-7,-18+i*7.4]],'#2f9e6b',2.2)}}),ding:()=>zug([[0,0],[-12,-5]],'#ffd166',3)})}],
notizbuch:['Qwen schreibt ins Bordbuch, was funktioniert hat','Merke: genau so noch einmal',t=>{halle();tisch(M+22,170);kasten(M+82,118,5,40,'#c9a24a',2);eck([[M+64,118],[M+105,118],[M+96,98],[M+73,98]],'#2f9e6b');blass(.18,()=>eck([[M+64,118],[M+105,118],[M+140,158],[M+30,158]],'#ffe9a0'));bei(M+34,154,0,()=>{eck([[-34,3],[0,6],[0,-12],[-34,-15]],'#fff5dc');eck([[34,3],[0,6],[0,-12],[34,-15]],'#ffe9bb');for(let i=0;i<3;i++)zug([[5,-7+i*4],[5+min(24,((t*16+60-i*20)%80)),-8+i*4]],'#4aa3d8',1.5)});pilot({x:M-32,ra:1.15+sin(t*13)*.07,la:.8,blick:[.8,.9],nick:.07,mund:'froh',ding:()=>zug([[0,2],[10,-14]],'#e4483b',3)})}],
funk:['Qwen beantwortet deine Frage','Hier Qwen, höre dich laut und deutlich',t=>{halle();const x=M+82;kasten(x-44,120,88,84,'#4d6169',8);kreis(x-18,148,15,'#1a272d');for(let i=-2;i<3;i++)zug([[x-18+i*5,138],[x-18+i*5,158]],'#6d808a',2);kasten(x+6,136,28,10,'#ffd166',2);kreis(x+13,166,6,'#dfe7ea');kreis(x+29,166,6,ROT);zug([[x+30,120],[x+36,58]],'#93a4ad',3);for(let i=0;i<3;i++){const k=(t*.8+i/3)%1;blass(1-k,()=>bogen(x+36,58,6+k*36,-1,1,'#7ff5d0',2.5));blass(1-k,()=>bogen(x+36,58,6+k*36,Math.PI-1,Math.PI+1,'#7ff5d0',2.5))}pilot({x:M-46,ra:2.35,la:.4,mund:'auf',blick:[.8,0],ding:()=>{kasten(-7,-12,14,18,'#25343c',4);g.strokeStyle='#25343c';g.lineWidth=2.4;g.beginPath();g.moveTo(0,6);g.quadraticCurveTo(24,60,62,44);g.stroke()}})}],
neuplan:['Der Plan taugt nichts, Qwen fängt neu an','Kurs korrigieren. Schon wieder',t=>{halle();const k=t%1.6/1.6;for(let i=0;i<9;i++)bei(M+30+zuf(i)*150,200-zuf(i+3)*8,i,()=>eck([[-8,-6],[2,-9],[9,-2],[6,7],[-5,8]],i%2?'#dfe9f5':'#bcd3ec'));bei(M-20+k*150,110-sin(k*3.1)*66+k*88,k*9,()=>eck([[-9,-7],[2,-10],[10,-2],[6,8],[-6,8]],'#1f64a8'));pilot({x:M-56,ra:k<.25?2.9-k*6:1.2,la:1,auge:'schmal',mund:'trau'})}],
kreis:['Qwen dreht sich im Kreis, die Werkstatt hat es gemerkt','Warteschleife. Diese Wolke kenne ich doch',t=>{himmel();const x=M,y=112;g.setLineDash([5,7]);g.strokeStyle='#ffffff';g.lineWidth=2;g.beginPath();g.ellipse(x,y,140,56,0,0,T);g.stroke();g.setLineDash([]);wolke(x,y+8,1.7,'#fff');kreis(x-9,y-2,2.4,'#1d3a45');kreis(x+9,y-2,2.4,'#1d3a45');bogen(x,y+4,5,.2,Math.PI-.2,'#1d3a45',2);const w=t*1.35,r=cos(w)>0;ort=[x+cos(w)*140,y+sin(w)*56];g.save();g.translate(x+cos(w)*140,y+sin(w)*56);g.scale(-sin(w)>0?.85:-.85,.85);flieger(0,0,cos(w)*(sin(w)>0?-.18:.18));g.restore();wort('Runde '+(floor(t*1.35/T)+S.versuch),x,214,15,'#1d3a45')}],
absturz:['Der Code kompiliert nicht','Das war so nicht geplant',t=>{himmel();g.fillStyle='#79b35a';g.fillRect(0,196,W,400);const k=weich(t/.9);if(k<1)flieger(mix(-60,M+66,k),mix(20,160,k*k),mix(.2,.95,k),1.1);else{ei(M+90,202,60,9,'#6b4a2e');flieger(M+66,160,.95,1.1,{leer:1,steht:1});rauch(M+92,186,t,8,'#5b6770',110);pilot({x:M-62,auge:'x',mund:'zack',la:.3,ra:.3,kipp:-.05,schweiss:1});for(let i=0;i<4;i++){const w=t*3+i*T/4;bei(M-62+cos(w)*36,82+sin(w)*8,t,()=>{zug([[-4,0],[4,0]],'#ffd166',2.4);zug([[0,-4],[0,4]],'#ffd166',2.4)})}}}],
turbulenz:['Mehrere Versuche, Qwen fliegt weiter durch den Sturm','Bitte bleiben Sie angeschnallt',t=>{himmel(1);if(zuf(floor(t*4))>.86){g.fillStyle='#ffffff55';g.fillRect(0,-300,W,900);const x=zuf(floor(t*4)+2)*W;zug([[x,0],[x-14,50],[x+6,56],[x-12,120]],'#ffe9a0',3)}for(let i=0;i<34;i++){const y=(zuf(i)*240+t*420)%260-10,x=(zuf(i+50)*W*1.2-t*70%W+W)%W;zug([[x,y],[x-5,y+13]],'#a9c4d488',1.4)}const y=118+sin(t*2.3)*20+sin(t*7)*5;ort=[M,y];flieger(M,y,sin(t*2.9)*.2,1.5);wort('Versuch '+S.versuch,M,222,15,'#fff')}],
hitze:['Qwen rechnet schon lange an dieser Antwort','Öltemperatur: ja',t=>{halle();blass(.22,()=>kreis(M,130,90+sin(t*5)*5,'#ff6a3a'));rauch(M-30,96,t,6,'#e9eef0',80);rauch(M+30,96,t+.4,6,'#e9eef0',80);pilot({auge:'kreis',mund:'zack',schweiss:1,la:2.3,ra:2.3+sin(t*14)*.3,ding:()=>bei(0,-6,sin(t*14)*.4,()=>eck([[0,2],[-16,-24],[16,-24]],'#ffd166'))});const x=M+118;kasten(x-9,70,18,112,'#fff',9);kreis(x,186,16,'#fff');kreis(x,186,11,ROT);const h=60+cl(S.sekunden/300)*34+sin(t*3)*3;kasten(x-4,184-h,8,h,ROT,4)}],
funkstille:['LM Studio antwortet nicht','Tower? Hallo, Tower?',t=>{halle();const x=M+80;kasten(x-10,96,20,110,'#5d717a',2);kasten(x-34,62,68,38,'#7d929b',5);for(let i=0;i<3;i++)kasten(x-28+i*20,70,16,20,'#13242b',2);zug([[x-60,204],[x-26,198],[x-10,206]],'#0b161b',4);kasten(x-76,199,16,10,'#25343c',2);wort('?',x,40+sin(t*2)*4,30,'#ffd166');pilot({x:M-62,ra:2.4+sin(t*3)*.3,la:.3,mund:sin(t*2)>0?'auf':'trau',blick:[1,-.8],ding:()=>eck([[-6,-4],[-6,6],[18,-14],[18,8]].sort((a,b)=>a[0]-b[0]||a[1]-b[1]).map((q,i,a)=>a[[0,1,3,2][i]]),'#ffd166')})}],
hilfe:['Qwen steigt aus und braucht dich','Der Fallschirm geht immerhin auf',t=>{himmel();const x=M+sin(t*1.1)*34,y=max(0,1-t*.35)*-60;g.save();g.translate(0,y);bei(x,150,sin(t*1.1+.6)*.13,()=>{for(const k of[-58,-22,22,58])zug([[k,-84],[k>0?15:-15,-2]],'#fff',1.6);g.fillStyle=ROT;g.beginPath();g.arc(0,-82,62,Math.PI,T);g.fill();g.fillStyle='#fff5dc';for(const k of[-1,1]){g.beginPath();g.ellipse(k*30,-82,14,56,0,Math.PI,T);g.fill()}for(let i=0;i<4;i++)ei(-46.5+i*31,-81,15.5,6,'#6fb8df')});g.restore();pilot({x,y:206+y,s:.8,fliegt:1,la:2.6,ra:2.6,mund:'trau',auge:'gross',kipp:sin(t*1.1+.6)*.13})}],
fertig:['Fertig! Jetzt bist du dran','Bitte prüfen und Applaus',t=>{himmel();const x=((t*62)%(W+330))-90,y=84+sin(t*1.8)*9;ort=[x,y];zug([[x-78,y],[x-104,y+2]],'#1d3a45',1.6);g.fillStyle='#fff';g.beginPath();for(let i=0;i<=20;i++)g.lineTo(x-104-i*7.4,y-13+sin(t*6-i*.5)*3);for(let i=20;i>=0;i--)g.lineTo(x-104-i*7.4,y+15+sin(t*6-i*.5)*3);g.fill();wort('BITTE PRÜFEN',x-178,y+2,15,ROT);flieger(x,y,-.05,1.1);g.fillStyle='#79b35a';g.fillRect(0,196,W,400);for(let i=0;i<5;i++)kasten(M-150+i*70,204,36,5,'#fff',2)}],
lob:['Übernommen! Eine Aufgabe ist geschafft','Ich möchte meinem Compiler danken',t=>{halle();for(let i=0;i<10;i++)blass(.16,()=>eck([[M,120],[M+cos(i*T/10+t*.4)*260,120+sin(i*T/10+t*.4)*260],[M+cos(i*T/10+.2+t*.4)*260,120+sin(i*T/10+.2+t*.4)*260]],'#ffe9a0'));kasten(M-46,186,92,20,'#c9a24a',4);wort('1',M,196,15,'#5b3a12');for(let i=0;i<30;i++){const k=(t*.3+zuf(i))%1;bei(zuf(i+40)*W,k*210,t*4+i,()=>kasten(-3,-2,7,4,['#e4483b','#ffd166','#7ff5d0','#4aa3d8'][i%4],1))}pilot({y:188,auge:'stern',mund:'froh',ra:2.7+sin(t*7)*.2,la:2.7-sin(t*7)*.2,hoch:abs(sin(t*4))*6,vorn:()=>{zug([[-9,-50],[0,-24],[9,-50]],'#4aa3d8',4);kreis(0,-20,9,'#ffd166');wort('Q',0,-19.5,11,'#7d532c')}})}]
}
Z.start=['Qwen wird gestartet','Motor warmlaufen lassen',Z.kompilieren[2]]
/* ---- Auswahl ---- */
function waehle(){
 if(fest)return fest
 if(blitz_&&S.t<blitz_[1])return blitz_[0]
 if(S.aktiv&&!['funkstille','kreis','absturz'].includes(S.szene)){const n=floor(S.t/18)%3
  if(S.sekunden>150&&n===1)return'hitze'
  if(S.versuch>=3&&n===2)return'turbulenz'}
 return Z[S.szene]?S.szene:S.aktiv?'tippen':'leerlauf'
}
const RUF=['Vollgas! Mehr Tokens gibt es trotzdem nicht','He! Ich bin ein Präzisionsinstrument!','Schub auf 110 Prozent!','Das ist kein Schleudersitz, oder?','Ich fliege ja schon!','Mein Propeller ist empfindlich!','16 GB sind mein Tempolimit!','Mayday! Da drückt jemand wieder den Knopf!','Der Hebel links wäre die Bremse','Schneller geht nur bergab']
const RUHE=['Ich hab Pause!','Es liegt kein Flugplan vor!','Triebwerk ist noch kalt …']
function male(t){
 S.t=t;S.irr=S.aktiv||fest?cl((S.versuch-1)/6):0
 const id=waehle();if(id!==jetzt){jetzt=id;seit=t;if(kap){kap.firstElementChild.textContent=Z[id][0];kap.lastElementChild.textContent='„'+Z[id][1]+'“'}}
 const d=min(2,devicePixelRatio||1),w=cv.clientWidth||480,h=cv.clientHeight||240,W2=Math.round(w*d),H2=Math.round(h*d);if(cv.width!==W2||cv.height!==H2){cv.width=W2;cv.height=H2}
 const s=min(h/240,w/400);W=w/s;M=W/2;g.setTransform(d*s,0,0,d*s,0,d*(h-240*s)/2);g.clearRect(0,-400,W,1100)
 const q=t-gasT;g.save();if(q<1)g.translate(sin(t*80)*2.5*(1-q),0);Z[id][2](t-seit);g.restore();
 if(q>.15&&q<3.2)blase((S.aktiv?RUF:RUHE)[klicks%(S.aktiv?RUF:RUHE).length],ort[0],24)
}
const ruhig=()=>matchMedia('(prefers-reduced-motion:reduce)').matches
function schleife(){raf=0;if(!an||!cv)return;const da=fen||(sicht&&!document.hidden);if(da&&performance.now()-letzt>40){letzt=performance.now();male(letzt/1000)}if(!ruhig()&&da)raf=(fen||window).requestAnimationFrame(schleife)}
const los=()=>{if(an&&cv&&!raf)raf=(fen||window).requestAnimationFrame(schleife)}
return{
 start(c,k){cv=c;g=c.getContext('2d');kap=k;if('IntersectionObserver'in window)new IntersectionObserver(e=>{sicht=e[0].isIntersecting;los()}).observe(c);document.addEventListener('visibilitychange',los);los()},
 schalter(x){an=x;los()},
 melde(x){Object.assign(S,x);S.versuch=max(1,S.versuch|0);if(ruhig())los()},
 fenster(w){fen=w;raf=0;los()},
 blitz(z,s=6){if(Z[z]){blitz_=[z,performance.now()/1000+s];los()}},
 gas(){gasT=performance.now()/1000;klicks++;los();return klicks},
 szenen:Object.keys(Z),
 bild(z,t,x={}){fest=z;Object.assign(S,{aktiv:true,versuch:1,sekunden:0},x);jetzt=z;seit=0;gasT=x.gas!=null?t-x.gas:-99;male(t)}
}})()
