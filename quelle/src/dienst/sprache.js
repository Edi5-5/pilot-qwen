/* Pilot Qwen | Einsprechen und Vorlesen. Aufnahmen gehen nur an den eigenen PC und werden dort nicht gespeichert. */
'use strict'
{
const SYMBOL='M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3zM5 11a7 7 0 0 0 14 0M12 18v3',knopf=$('mikro'),feld=$('frage'),leiste=$('hoert'),uhr=leiste.querySelector('span'),stift=leiste.querySelector('canvas').getContext('2d')
const zeichne=an=>{const s=bild(an?'halt':'los');if(!an)s.firstChild.setAttribute('d',SYMBOL);knopf.replaceChildren(s);knopf.setAttribute('aria-pressed',an);knopf.setAttribute('aria-label',an?'Einsprechen beenden':'Einsprechen')};zeichne(false)
let A=null,schluss=null,letzte=null
/* Beim ersten Mal wird die Spracherkennung geladen */
async function bereit(){
 const s=(await hol('/api/stand')).sprache;if(s.bereit)return true
 const balken=el('progress',{max:100,'aria-label':'Fortschritt'}),t=el('p',{role:'status'},s.fehler||''),start=el('button',{class:'haupt'},'Jetzt laden')
 const d=fenster('Einsprechen und Vorlesen einrichten',[el('p',{},'Dafür lädt dein PC einmal rund 660 MB. Danach geht beides ohne Internet, und deine Stimme bleibt auf deinem PC.'),balken,t],[el('button',{onclick:()=>$('fenster').close()},'Schließen'),start])
 const folge=async()=>{balken.hidden=false;start.hidden=true;while(d.open&&balken.isConnected){const s=await hol('/api/stand').then(x=>x.sprache,()=>null);if(s?.bereit){d.close();kurz('Fertig. Tippe auf das Mikrofon und sprich los.');return}if(s&&!s.laedt){t.textContent=s.fehler;balken.hidden=true;start.hidden=false;return}if(s){balken.value=s.prozent;t.textContent=s.prozent+' %. Du kannst das Fenster schließen, es lädt weiter.'}await new Promise(f=>setTimeout(f,900))}}
 balken.hidden=true;start.onclick=mit(async()=>{await tu('sprache');folge()});if(s.laedt)folge();return false
}
async function schicke(pcm){const r=await fetch('/api/hoeren',{method:'POST',headers:{'X-Pilot':KEY,'Content-Type':'application/octet-stream'},body:pcm}),x=await r.json();if(!r.ok)throw Error(x.fehler);return x.text}
function setze(t){ // an der Schreibmarke einfügen, mit passendem Abstand
 if(!t)return;const v=feld.value.slice(0,feld.selectionStart),n=feld.value.slice(feld.selectionEnd),x=(v&&!/\s$/.test(v)?' ':'')+t+(n&&!/^\s/.test(n)?' ':'');feld.value=v+x+n;feld.selectionStart=feld.selectionEnd=(v+x).length;feld.dispatchEvent(new Event('input',{bubbles:true}));feld.scrollTop=feld.scrollHeight
}
async function an(){
 if(A||schluss)return;const a=A={startet:true}
 try{
  if(!await bereit()){A=null;return}
  if(!navigator.mediaDevices?.getUserMedia)throw Error('Das Mikrofon ist hier nicht erreichbar.')
  try{a.strom=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1,echoCancellation:true,noiseSuppression:true,autoGainControl:true}})}catch(e){throw Error(e.name==='NotFoundError'?'Ich finde kein Mikrofon.':e.name==='NotReadableError'?'Das Mikrofon wird gerade von einem anderen Programm benutzt.':AMHANDY?'Erlaube Pilot Qwen das Mikrofon in den Einstellungen deines Handys.':'Ich darf das Mikrofon nicht benutzen.')}
  const k=a.k=new AudioContext({sampleRate:16000});await k.audioWorklet.addModule('/mikro.js');if(k.state==='suspended')await k.resume()
  Object.assign(a,{teile:[],laut:0,still:0,seit:Date.now(),zuletzt:Date.now(),pegel:Array(60).fill(0),kette:Promise.resolve(),offen:0,grund:.004});const w=a.w=new AudioWorkletNode(k,'mikro',{numberOfOutputs:0});w.port.onmessage=e=>hoere(a,e.data);k.createMediaStreamSource(a.strom).connect(w);a.strom.getAudioTracks()[0].onended=()=>{if(A===a)aus()}
  a.startet=false;stumm();leiste.hidden=false;zeichne(true);male(a)
 }catch(e){a.strom?.getTracks().forEach(t=>t.stop());a.k?.close();A=null;leiste.hidden=true;zeichne(false);kurz(e.message)}
}
function hoere(a,b){ // alle 0,1 s ein Stück; nach einer Sprechpause wird der fertige Satz schon aufgeschrieben
 if(A!==a)return;let s=0;for(const x of b)s+=x*x;const p=Math.sqrt(s/b.length)/32768;a.grund=p<a.grund?(p+a.grund)/2:a.grund*1.004
 a.pegel.push(p);a.pegel.shift();a.teile.push(b);if(p>Math.max(.006,a.grund*2.6)){a.laut++;a.still=0;a.zuletzt=Date.now()}else a.still++
 if(!a.laut&&a.teile.length>6)a.teile.shift()
 if(a.laut>=15&&a.still>=8||a.teile.length>=240&&a.still>=2||a.teile.length>=600)schreibe(a)
 if(Date.now()-a.zuletzt>60000){kurz('Ich höre seit einer Minute nichts mehr und habe aufgehört.');aus()}
}
function schreibe(a){
 const t=a.teile,gut=a.laut>=2;a.teile=[];a.laut=0;if(!gut)return;const p=new Int16Array(t.length*1600);t.forEach((x,i)=>p.set(x,i*1600))
 a.offen++;a.kette=a.kette.then(()=>a.verworfen?'':schicke(p)).then(x=>{if(!a.verworfen)setze(x)}).catch(e=>{if(!a.verworfen)kurz(e.message)}).finally(()=>a.offen--)
}
function aus(weg){
 const a=A;if(!a||a.startet)return schluss||Promise.resolve();A=null;letzte=a;a.verworfen=!!weg;if(!weg)schreibe(a);a.strom.getTracks().forEach(t=>t.stop());a.k.close();zeichne(false)
 if(weg){leiste.hidden=true;return Promise.resolve()}
 uhr.textContent='Schreibt auf …';schluss=a.kette.finally(()=>{schluss=null;leiste.hidden=true;if(!AMHANDY)feld.focus()});return schluss
}
function male(a){if(A!==a)return;const c=stift;c.clearRect(0,0,360,32);c.fillStyle='#175c48';a.pegel.forEach((p,i)=>{const h=Math.max(2,Math.min(30,Math.sqrt(p)*72));c.fillRect(i*6,16-h/2,4,h)});const s=Math.floor((Date.now()-a.seit)/1000);uhr.textContent=Math.floor(s/60)+':'+String(s%60).padStart(2,'0');setTimeout(()=>male(a),80)}
knopf.onclick=()=>A?aus():an();$('hweg').onclick=()=>aus(true)
addEventListener('keydown',e=>{if(e.ctrlKey&&!e.altKey&&!e.shiftKey&&e.key.toLowerCase()==='m'){e.preventDefault();A?aus():an()}else if(e.key==='Escape'&&A&&!$('fenster').open){e.preventDefault();aus(true)}})
addEventListener('pagehide',()=>aus(true));document.addEventListener('visibilitychange',()=>{if(document.hidden&&AMHANDY)aus()})
/* Wer während der Aufnahme abschickt, bekommt den letzten Satz noch mit */
const erst=e=>{if(!A&&!schluss||A?.startet)return;e.preventDefault();e.stopImmediatePropagation();aus().then(()=>$('los').click())}
$('los').addEventListener('click',erst,true);feld.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!AMHANDY)erst(e)},true)
/* Wechselt das Berichtsheft auf oder zu, darf nichts Gesprochenes auf die andere Seite geraten */
window.heftstopp=()=>{if(letzte)letzte.verworfen=true;aus(true);stumm()}
/* ---------- Vorlesen ---------- */
let V=null;function stumm(){const v=V;V=null;if(v){v.ton?.pause();v.knopf.textContent='Vorlesen'}}
const stuecke=t=>{const out=[];let z='';for(const s of t.replace(/```[\s\S]*?(```|$)/g,'\nHier steht Code.\n').split(/(?<=[.!?:])\s+|\n+/)){const x=s.trim();if(!/[\p{L}\d]/u.test(x))continue;if(z&&(z+x).length>(out.length?260:90)){out.push(z);z=''}z+=(z?' ':'')+x+(/[.!?:,;]$/.test(x)?'':'.')}if(z)out.push(z);return out.flatMap(s=>s.match(/[\s\S]{1,1200}/g))}
window.vorlesen=async(text,k)=>{
 if(V?.knopf===k)return stumm();stumm();if(!await bereit())return;const v=V={knopf:k},l=stuecke(text);k.textContent='Stopp'
 const ton=async t=>{const r=await fetch('/api/sagen',{method:'POST',headers:{'X-Pilot':KEY,'Content-Type':'application/json'},body:JSON.stringify({text:t})});if(!r.ok)throw Error((await r.json()).fehler);return URL.createObjectURL(await r.blob())}
 let naechster=null;const hole=i=>{naechster=i<l.length&&V===v?ton(l[i]):null;naechster?.catch(()=>{})};hole(0)
 try{for(let i=0;i<l.length&&V===v;i++){const u=await naechster;if(V!==v||!u)break;hole(i+1);const a=v.ton=new Audio(u);await new Promise((f,x)=>{a.onended=a.onpause=f;a.onerror=()=>x(Error('Der Ton lässt sich nicht abspielen.'));a.play().catch(x)});URL.revokeObjectURL(u)}}finally{if(V===v)stumm()}
}
}
