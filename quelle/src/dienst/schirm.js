/* Pilot Qwen | Bildschirmfoto: nur auf Knopfdruck, einmal freigeben, dann geht bei jeder Nachricht ein aktuelles Bild mit, bis zum Beenden. Gemerkt wird nur die Lage des Bereichs, nie ein Bild. */
'use strict'
{
const TEXT='Löse die Aufgabe auf dem Bild. Zeig den Lösungsweg Schritt für Schritt und erklär ihn kurz. Kannst du etwas nicht sicher lesen, sag es.'
let macht=false,T=null;const klein=$('teilt').querySelector('canvas'),KEINS='Ich sehe deinen Bildschirm gerade nicht. Die Freigabe ist beendet, deine Nachricht steht noch da.'
const electron=navigator.userAgent.includes('Electron'),bildaus=async u=>{const b=new Image();b.src=u;await b.decode();return b}
/* Ein ganz einfarbiges Bild heißt: Das System gibt dem Fenster nichts zu sehen. */
function leer(v){const c=el('canvas',{width:64,height:36}),x=c.getContext('2d');x.drawImage(v,0,0,64,36);const d=x.getImageData(0,0,64,36).data;for(let i=0;i<d.length;i+=4)if(Math.abs(d[i]-d[0])+Math.abs(d[i+1]-d[1])+Math.abs(d[i+2]-d[2])>12)return false;return true}
/* Weg 1: laufende Freigabe über das System, wie bei Gemini. Weg 2: einzelne Fotos über Spectacle. */
async function strom(){
 if(!navigator.mediaDevices?.getDisplayMedia)return null;let s
 try{s=await navigator.mediaDevices.getDisplayMedia({video:{frameRate:{max:5}},audio:false})}catch(e){if(e.name==='NotAllowedError')return'nein';return null}
 const v=document.createElement('video');v.muted=true;v.srcObject=s;const spur=s.getVideoTracks()[0];try{await v.play();for(let i=0;i<30&&!v.videoWidth;i++)await new Promise(f=>setTimeout(f,100));if(!v.videoWidth)throw 0;await new Promise(f=>setTimeout(f,350));if(leer(v))throw 0}catch{spur.stop();return null}
 return{spur,bild:async()=>{if(spur.readyState!=='live'||!v.videoWidth)throw Error(KEINS);const c=el('canvas',{width:v.videoWidth,height:v.videoHeight});c.getContext('2d').drawImage(v,0,0);return c},zu:()=>{spur.stop();v.srcObject=null}}}
const fotos={bild:async()=>{let r;try{if(electron)open('/beiseite','beiseite');r=await tu('bildschirm')}finally{if(electron)open('/zurueck','zurueck')}return bildaus('data:image/png;base64,'+r.bild)},zu(){}}
async function start(einzeln){
 if(T)return schirmaus();if(macht||$('fenster').open)return;macht=true;const h=HEFT
 try{const q=einzeln===true?fotos:await strom()||fotos;if(q==='nein'){fenster('Nichts freigegeben',[el('p',{},'Du hast nichts ausgewählt, oder die Übertragung ging nicht auf. Ich kann stattdessen bei jeder Nachricht ein einzelnes Foto vom ganzen Bildschirm machen. Das Fenster verschwindet dafür kurz.')],[el('button',{onclick:()=>$('fenster').close()},'Abbrechen'),el('button',{class:'haupt',onclick:mit(async()=>{$('fenster').close();await start(true)})},'Einzelne Fotos nehmen')]);return}
  try{const b=await q.bild();if(h!==HEFT)throw Error('Das Berichtsheft ist zu.');zeigen(b,q)}catch(e){q.zu();throw e}}finally{macht=false}}
window.schirmaus=()=>{const t=T;T=null;window.schirmbild=null;clearInterval(t?.uhr);t?.q.zu();$('teilt').hidden=true;$('schirm').setAttribute('aria-pressed','false');klein.getContext('2d').clearRect(0,0,128,72)}
const masse=b=>[b.naturalWidth||b.width,b.naturalHeight||b.height]
function schnitt(b,r){const[B,H]=masse(b),q=r&&r.B===B&&r.H===H?r:{x:0,y:0,b:B,h:H},f=Math.min(1,2200/Math.max(q.b,q.h)),z=el('canvas',{width:Math.round(q.b*f),height:Math.round(q.h*f)}),k=z.getContext('2d');k.imageSmoothingQuality='high';k.drawImage(b,q.x,q.y,q.b,q.h,0,0,z.width,z.height);return z}
function vorschau(z){const k=klein.getContext('2d'),f=Math.min(128/z.width,72/z.height);k.fillStyle='#111';k.fillRect(0,0,128,72);k.drawImage(z,(128-z.width*f)/2,(72-z.height*f)/2,z.width*f,z.height*f)}
const lage_=(b,r)=>{const[B,H]=masse(b),q=r&&r.B===B&&r.H===H?r:{x:0,y:0,b:B,h:H};return{B,H,x:q.x,y:q.y,b:q.b,h:q.h}}
async function haenge(z,ort){const d=await tu('datei',{name:'Bildschirm.png',ort,inhalt:z.toDataURL('image/png').split(',')[1]});anhang.push(d);anhaenge()}
function teile(q,r,b){
 T={q,r};vorschau(schnitt(b,r));$('teilt').hidden=false;$('schirm').setAttribute('aria-pressed','true');if(q.spur){q.spur.onended=()=>{if(T?.q===q){schirmaus();kurz('Die Freigabe ist beendet.')}};T.uhr=setInterval(()=>q.bild().then(b=>T?.q===q&&vorschau(schnitt(b,r))).catch(()=>{}),1000)}
 window.schirmbild=async()=>{if(anhang.some(d=>d.name==='Bildschirm.png'))return;const t=T;let z,o;try{const b=await q.bild();z=schnitt(b,r);o=lage_(b,r)}catch(e){if(T===t)schirmaus();throw Error(e.message===KEINS?KEINS:e.message+' Die Freigabe ist beendet.')}if(T!==t)throw Error(KEINS);vorschau(z);await haenge(z,o)}}
function zeigen(b,quelle){
 let bleibt=false;const[B,H]=masse(b),c=el('canvas',{id:'foto',width:B,height:H,'aria-label':'Bildschirmfoto, Bereich mit der Maus aufziehen'}),x=c.getContext('2d'),grenze=(v,a,e)=>Math.max(a,Math.min(e,v));let r=null
 try{const g=JSON.parse(merke('bereich'));if(g&&g.B===B&&g.H===H&&g.b>8&&g.h>8)r={x:g.x,y:g.y,b:g.b,h:g.h}}catch{}
 const ok=el('button',{class:'haupt'},'Freigeben'),einmal=el('button',{},'Nur dieses Bild'),ganz=el('button',{},'Ganzes Bild'),t=el('p',{role:'status'})
 const mal=()=>{x.drawImage(b,0,0);if(r){x.fillStyle='#0c2721b0';x.fillRect(0,0,B,H);x.drawImage(b,r.x,r.y,r.b,r.h,r.x,r.y,r.b,r.h);x.strokeStyle='#c9ef81';x.lineWidth=Math.max(2,B/640);x.strokeRect(r.x,r.y,r.b,r.h)}t.textContent=r?'Nur der helle Bereich geht an Qwen. Zieh einen neuen auf, wenn er nicht passt. Ich merke ihn mir für das nächste Mal.':'Zieh mit der Maus einen Rahmen um die Aufgabe. Ohne Rahmen geht das ganze Bild an Qwen.';ganz.hidden=!r}
 const ort=e=>{const k=c.getBoundingClientRect();return[grenze(Math.round((e.clientX-k.left)/k.width*B),0,B),grenze(Math.round((e.clientY-k.top)/k.height*H),0,H)]}
 c.onpointerdown=e=>{c.setPointerCapture(e.pointerId);const[a,o]=ort(e),alt=r;c.onpointermove=e=>{const[p,q]=ort(e);r={x:Math.min(a,p),y:Math.min(o,q),b:Math.abs(p-a),h:Math.abs(q-o)};mal()};c.onpointerup=()=>{c.onpointermove=c.onpointerup=null;if(!r||r.b<12||r.h<12)r=alt;mal()}}
 ganz.onclick=()=>{r=null;mal()}
 const fertig=()=>{if(r)Object.assign(r,{B,H});merke('bereich',r?JSON.stringify(r):'')}
 ok.onclick=()=>{fertig();bleibt=true;$('fenster').close();teile(quelle,r,b);$('frage').focus()}
 einmal.onclick=mit(async()=>{fertig();einmal.disabled=ok.disabled=true;try{await haenge(schnitt(b,r),lage_(b,r));$('fenster').close();if(!$('frage').value.trim()){$('frage').value=TEXT;hoch()}$('frage').focus()}finally{einmal.disabled=ok.disabled=false}})
 const d=fenster('Bildschirm zeigen',[t,c],[el('button',{onclick:()=>$('fenster').close()},'Abbrechen'),ganz,einmal,ok]);d.addEventListener('close',()=>{if(!bleibt)quelle.zu();if(c.isConnected)d.replaceChildren()},{once:true});mal();ok.focus()}
const los=mit(start);$('schirm').onclick=los;$('teilaus').onclick=()=>schirmaus();addEventListener('pagehide',()=>schirmaus());addEventListener('keydown',e=>{if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.key.toLowerCase()==='b'&&!AMHANDY){e.preventDefault();los()}})
}
