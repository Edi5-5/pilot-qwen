/* Pilot Qwen | Gemalte Bilder: Platz im Text, darunter Knöpfe für neue Fassungen */
function bildblock(kopf,code){const n=el('figure',{class:'gemalt'});n._kopf=kopf;n._text=code;n.append(el('figcaption',{},'🖌 '+(bildtitel(kopf)||'Bild')));return n}
const bildtitel=k=>/titel\s*=\s*["']?(.*?)["']?(?=\s+\w+\s*=|\s*$)/i.exec(k)?.[1]||''
const BILDER=new Map()
function bilddaten(id){if(!BILDER.has(id)){BILDER.set(id,hol('/api/bild?id='+id));if(BILDER.size>40)BILDER.delete(BILDER.keys().next().value)}return BILDER.get(id)}
function bilderfuellen(n,m,fertig){if(C?.code)return;[...n._t.querySelectorAll('.gemalt')].forEach((g,i)=>{
 const l=m.gemalt?.[i]||[],titel=bildtitel(g._kopf)||'Bild';if(!fertig){g.append(el('div',{class:'leer'},l.length?'Neue Fassung wird gemalt':'Wird gemalt, sobald Qwen fertig geschrieben hat'));return}
 const malen=mit(async()=>{const r=await tu('malen',{chat:C.id,id:m.id,nummer:i});lauf=r;await frisch()})
 if(l.length){let k=l.length-1;const b=el('img',{alt:titel}),z=el('span',{}),zeig=()=>{b.removeAttribute('src');z.textContent=l.length>1?(k+1)+' von '+l.length:'';bilddaten(l[k].id).then(x=>b.src='data:'+x.mime+';base64,'+x.bild,()=>{b.alt='Das Bild ist nicht mehr da.'})};b.onclick=()=>b.src&&fenster(titel,el('img',{class:'grossfoto',src:b.src,alt:titel}),[el('button',{class:'haupt',onclick:()=>$('fenster').close()},'Schließen')]);zeig()
  g.append(b,el('div',{class:'bildleiste'},l.length>1&&[el('button',{class:'still','aria-label':'Voriges Bild',onclick:()=>{k=(k+l.length-1)%l.length;zeig()}},'‹'),z,el('button',{class:'still','aria-label':'Nächstes Bild',onclick:()=>{k=(k+1)%l.length;zeig()}},'›')],el('button',{class:'still',onclick:mit(async()=>{const x=await bilddaten(l[k].id);sichere(titel.replace(/[\\/:*?"<>|]/g,'')+'.png',x.bild,x.mime)})},'Speichern'),el('button',{class:'still',onclick:malen},'Neue Fassung')))}
 else g.append(el('div',{class:'leer'},ST?.bilderki?el('button',{class:'haupt',onclick:malen},'Malen'):AMHANDY?'Die Bilder-KI richtest du einmal am PC ein.':el('button',{class:'haupt',onclick:()=>bilderkiholen(malen)},'Bilder-KI einrichten')))
 if(m.malfehler)g.append(el('div',{class:'hinweis schlecht'},m.malfehler))
 g.append(el('details',{},el('summary',{},'Beschreibung ansehen'),el('p',{},g._text)))})}
/* Einmaliger Download nach Klick, mit Fortsetzen */
async function bilderkiholen(danach){
 const a=await tu('malen',{zustand:true});if(a.bereit){ST.bilderki=true;return danach()}
 const t=el('p',{role:'status'},''),b=el('progress',{max:100,hidden:true,'aria-label':'Fortschritt'}),k=el('button',{class:'haupt'},'Jetzt laden'),d=fenster('Bilder malen einrichten',[el('p',{},'Dafür lädt die App einmal rund '+a.gb.toLocaleString('de-DE')+' GB auf deine SSD: die freie Bilder-KI FLUX.2 klein. Gemalt wird danach nur auf deinem PC, ohne Internet.'),el('p',{},'Beim Malen geht Qwen kurz von der Grafikkarte und kommt von selbst wieder.'),b,t],[el('button',{onclick:()=>$('fenster').close()},'Schließen'),k])
 const folge=async()=>{k.disabled=true;b.hidden=false;while(d.open&&b.isConnected){const x=await tu('malen',{zustand:true});if(x.bereit){ST.bilderki=true;d.close();return danach()}if(!x.laeuft){t.textContent=x.fehler;k.disabled=false;k.textContent='Weiter laden';return}b.value=x.prozent;t.textContent=x.prozent+' %. Du kannst das Fenster schließen, es lädt weiter.';await new Promise(f=>setTimeout(f,900))}}
 k.onclick=mit(async()=>{await tu('malen',{laden:true});await folge()});if(a.laeuft)folge()}

/* Pilot Qwen | Musik und Geräusche im Chat: ein Abspieler statt eines Codeblocks */
'use strict'
const KLAENGE=new Map()
function klangholen(t){if(!KLAENGE.has(t)){KLAENGE.set(t,new Promise((gut,weg)=>{const a=new Worker('/klangbau.js');a.onmessage=e=>{a.terminate();e.data.fehler?weg(new Error(e.data.fehler)):gut({...e.data,url:URL.createObjectURL(new Blob([e.data.wav],{type:'audio/wav'})),wav:null})};a.onerror=()=>{a.terminate();weg(new Error('Das ließ sich nicht ausrechnen.'))};a.postMessage(t)}));if(KLAENGE.size>12){const k=KLAENGE.keys().next().value;KLAENGE.get(k).then(x=>URL.revokeObjectURL(x.url),()=>{});KLAENGE.delete(k)}}return KLAENGE.get(t)}
function klangblock(kopf,code){
 const titel=(/titel\s*=\s*["']?([^"'\n]+?)["']?\s*$/i.exec(kopf)?.[1]||/^\s*titel\s*[:=]?\s*(.+)$/im.exec(code)?.[1]||'Klang').trim().slice(0,60),platz=el('div',{class:'klangplatz'}),k=el('button',{class:'haupt'},'▶ Anhören'),n=el('article',{class:'klang'},el('header',{},el('b',{},'♪ '+titel),k),platz,el('details',{},el('summary',{},'Noten ansehen'),el('pre',{tabindex:0},code)))
 k.onclick=async()=>{k.disabled=true;k.textContent='Wird gespielt …';k.textContent='Einen Moment …'
  try{const w=await klangholen(code),a=el('audio',{controls:true,src:w.url,'aria-label':titel});a.loop=w.schleife;platz.replaceChildren(a,...w.warnung.map(x=>el('div',{class:'hinweis'},x)));if(!window.PilotHandy)platz.append(el('button',{class:'still',onclick:()=>el('a',{href:w.url,download:titel.replace(/[^\wäöüÄÖÜß -]/g,'')+'.wav'}).click()},'Als WAV speichern'));k.remove();a.play().catch(()=>{})}
  catch(e){k.remove();platz.replaceChildren(el('div',{class:'hinweis schlecht'},e.message),el('button',{onclick:()=>sende('Dein Musikblock geht noch nicht: '+e.message+' Behebe das und schreib den Block neu.')},'Qwen beheben lassen'))}}
 return n}
