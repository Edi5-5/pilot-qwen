// Startet die App in einem unsichtbaren Bildschirm und bedient sie wie ein Mensch
const {spawn}=require('child_process'),p=require('puppeteer-core'),fs=require('fs'),path=require('path'),os=require('os')
const W=ms=>new Promise(f=>setTimeout(f,ms));let f=0;const ok=(n,x)=>{if(!x)f++;console.log(x?'ok  ':'FEHL',n)}
;(async()=>{
 const H=fs.mkdtempSync(path.join(os.tmpdir(),'heim-'));fs.mkdirSync(H+'/w/Qwen-Werkstatt',{recursive:true})
 const F=spawn('python3',[__dirname+'/falsch.py','9234'],{stdio:'inherit'}),env={...process.env,HOME:H,DISPLAY:':77',PILOT_LM:'127.0.0.1:9234',PILOT_WERKSTATT:'127.0.0.1:9234',PILOT_WERKORDNER:H+'/w/Qwen-Werkstatt',PILOT_WERKSTATT_SEITE:'http://127.0.0.1:9235',PILOT_BLEIBT:'1'}
 const X=spawn('Xvfb',[':77','-screen','0','1500x950x24'],{stdio:'ignore'});const B=spawn('python3',['-m','http.server','9235','--bind','127.0.0.1','-d',__dirname],{stdio:'ignore'});await W(1500)
 const A=spawn(process.argv[2],['--no-sandbox','--remote-debugging-port=9333','--disable-gpu','--use-fake-device-for-media-stream'],{env,stdio:['ignore','pipe','pipe']});let aus='';A.stderr.on('data',d=>aus+=d)
 try{
  await W(7000);const b=await p.connect({browserURL:'http://127.0.0.1:9333',defaultViewport:null}),seite=async u=>{for(let i=0;i<30;i++){for(const t of b.targets())if(t.url().startsWith(u))return t.page();await W(300)}throw Error('fehlt '+u+' '+b.targets().map(t=>t.url().slice(0,60)))}
  const c=await seite('http://127.0.0.1:8132/'),fehler=[];c.on('pageerror',e=>fehler.push(e.message));c.on('console',m=>m.type()==='error'&&fehler.push(m.text()));await W(1000)
  const schuss=n=>{require('child_process').execSync(`DISPLAY=:77 import -window root /tmp/fig/${n}.png`)}
  schuss('a1');const sende=async t=>{await c.type('#frage',t);await c.keyboard.press('Enter');await c.waitForFunction(()=>document.querySelector('.qwen:last-child .leiste'),{timeout:20000});await W(700)}
  await sende('Hallo Qwen');ok('Formatierung',await c.evaluate(()=>!!document.querySelector('.qwen table')&&!!document.querySelector('.qwen ul ul')&&document.querySelectorAll('.qwen .text img').length===0));schuss('a2')
  const darf=(s,w)=>s.evaluate(w=>navigator.mediaDevices.getUserMedia(w).then(s=>{s.getTracks().forEach(t=>t.stop());return 'ja'},e=>e.name),w);ok('Mikrofon erlaubt, Kamera nicht',await darf(c,{audio:true})==='ja'&&await darf(c,{video:true})==='NotAllowedError'&&await darf(c,{audio:true,video:true})==='NotAllowedError')
  await c.click('#schirm');await c.waitForSelector('#foto',{timeout:12000});await W(300);const gr=await c.$eval('#foto',x=>[x.width,x.height]);await c.evaluate(()=>[...document.querySelectorAll('dialog button')].find(x=>x.textContent==='Freigeben').click());await W(1500);schuss('a8');const vorher=await c.evaluate(()=>document.hidden);await sende('Was siehst du');const an=(await(await fetch('http://127.0.0.1:9234/S')).json()).anfragen;ok('laufende Freigabe: Bild kommt bei Qwen an',gr[0]===1500&&!vorher&&Array.isArray(an.at(-1).messages.at(-1).content));await c.click('#teilaus')
  await c.click('#neu');await sende('Bau ein Spiel');await W(800);ok('Vorschau geht von selbst auf',await c.evaluate(()=>!!document.querySelector('#rahmen iframe')));await sende('mach es rot');await W(1000)
  ok('zwei Stände zu sehen',await c.evaluate(()=>document.querySelectorAll('#staende button').length>=2));await c.click('#nver');await W(1200);schuss('a3');const r=b.targets().filter(t=>t.url().startsWith('http://localhost:8132/vorschau/'));ok('beide laufen getrennt',r.length===2)
  await c.click('#ncode');await W(500);ok('Unterschied im Code',await c.evaluate(()=>document.querySelector('.her')?.textContent.includes('red')&&document.querySelector('.weg')?.textContent.includes('blue')));await c.click('#nver')
  await c.click('#neu');await sende('Kaputt');await W(1200);ok('Spielfehler mit Zeile',await c.evaluate(()=>!document.getElementById('fehler').hidden&&/gibtsnicht.*Zeile 3\)/.test(document.getElementById('fehler').textContent)));console.log(await c.evaluate(()=>document.getElementById('fehler').textContent));schuss('a4')
  await c.click('#nweg');await c.evaluate(()=>document.getElementById('einst').click());await W(500);schuss('a5');await c.keyboard.press('Escape')
  await c.click('#schweb');await W(1500);schuss('a6');ok('kleines Fenster',b.targets().some(t=>t.url().endsWith('/pilot')))
  const l=await seite('file:');await l.click('#werk');await W(2500);ok('Werkstatt-Ansicht',b.targets().some(t=>t.url().startsWith('http://127.0.0.1:9235')));schuss('a7')
  ok('keine Fehler in der Seite',!fehler.length);if(fehler.length)console.log(fehler.slice(0,5));ok('Startmenü-Eintrag nur aus der AppImage',fs.existsSync(H+'/.local/share/applications/pilot-qwen.desktop')===!!process.argv[2].endsWith('.AppImage'));b.disconnect()
 }catch(e){f++;console.log(e.message,aus.slice(-1500))}
 A.kill();await W(500);require('child_process').spawnSync('pkill',['-f',H]);require('child_process').spawnSync('pkill',['-f','Pilot-Qwen/programm']);for(const x of[F,X,B])x.kill();console.log(f?f+' Fehler':'alles gut');process.exit(f?1:0)
})()
