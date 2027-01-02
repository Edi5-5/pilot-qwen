'use strict'
/* Pilot Qwen | App-Fenster: oben die Leiste, darunter Chat oder Werkstatt. Der Dienst dahinter läuft nur auf diesem Rechner. */
const {app,BrowserWindow,WebContentsView,Menu,session,shell,ipcMain,desktopCapturer,screen}=require('electron'),{spawn}=require('child_process'),fs=require('fs'),os=require('os'),path=require('path')
const PORT=process.env.PILOT_PORT||'8132',CHAT='http://127.0.0.1:'+PORT,WERK=process.env.PILOT_WERKSTATT_SEITE||'http://127.0.0.1:8130',S=global.pilotStart,V=S.version,HOCH=46
const ABLAGE=path.join(os.homedir(),'.local','share','Pilot-Qwen'),PROGRAMM=path.join(ABLAGE,'programm',V),QUELLE=path.join(__dirname,'dienst'),APPDATEI=process.env.APPIMAGE||''
app.commandLine.appendSwitch('disable-component-update');app.commandLine.appendSwitch('enable-transparent-visuals');if(app.setDesktopName)app.setDesktopName('pilot-qwen.desktop')
let F=null,klein=null,chat=null,werk=null,jetzt='chat',ende=false
const warte=ms=>new Promise(f=>setTimeout(f,ms)),lebt=u=>fetch(u,{signal:AbortSignal.timeout(2500)}).then(r=>r.status<500).catch(()=>false)
/* Umgebung ohne Spuren der AppImage, damit Python und die Werkstatt wie gewohnt laufen */
function umgebung(){const e={...process.env};for(const k of Object.keys(e))if(/^(APPDIR|APPIMAGE|ARGV0|OWD|CHROME_DESKTOP|ELECTRON_.*|NODE_.*|LD_LIBRARY_PATH)$/.test(k))delete e[k];return e}
function einrichten(){
 const neu=PROGRAMM+'.neu';fs.rmSync(neu,{recursive:true,force:true});fs.mkdirSync(neu,{recursive:true});for(const f of fs.readdirSync(QUELLE))fs.copyFileSync(path.join(QUELLE,f),path.join(neu,f));fs.rmSync(PROGRAMM,{recursive:true,force:true});fs.renameSync(neu,PROGRAMM)
 if(!APPDATEI)return
 const icon=path.join(ABLAGE,'pilot-qwen.png');fs.copyFileSync(path.join(__dirname,'icon.png'),icon);const d=path.join(os.homedir(),'.local','share','applications');fs.mkdirSync(d,{recursive:true})
 fs.writeFileSync(path.join(d,'pilot-qwen.desktop'),`[Desktop Entry]\nType=Application\nName=Pilot Qwen\nComment=Qwen auf deinem PC\nExec="${APPDATEI.replace(/(["\\$`])/g,'\\$1')}"\nIcon=${icon}\nCategories=Development;Utility;\nStartupWMClass=pilot-qwen\n`)
}
async function dienst(){
 fs.mkdirSync(ABLAGE,{recursive:true});fs.writeFileSync(path.join(ABLAGE,'node.txt'),process.execPath)
 const da=await fetch(CHAT+'/da',{signal:AbortSignal.timeout(2500)}).then(r=>r.json()).catch(()=>null)
 if(da?.pilot){const alt=fs.readFileSync(path.join(ABLAGE,'laeuft.txt'),'utf8').trim();if(alt===V){S.gut();return}
  const k=/KEY='([^']+)'/.exec(await fetch(CHAT+'/').then(r=>r.text()))?.[1];if(k)await fetch(CHAT+'/api/ende',{method:'POST',headers:{'X-Pilot':k},body:'{}'}).catch(()=>{});for(let i=0;i<20&&await lebt(CHAT+'/da');i++)await warte(300)}
 einrichten();const log=fs.openSync(path.join(ABLAGE,'start.log'),'w')
 const p=spawn('python3',['-I','-B',path.join(PROGRAMM,'dienst.py')],{env:{...umgebung(),PILOT_PORT:PORT,PILOT_VERSION:V,PILOT_NODE:path.join(ABLAGE,'node.txt')},cwd:os.homedir(),detached:true,stdio:['ignore',log,log]});p.on('error',()=>{});p.unref();fs.closeSync(log)
 for(let i=0;i<50;i++){if(await lebt(CHAT+'/da')){fs.writeFileSync(path.join(ABLAGE,'laeuft.txt'),V);S.gut();return}await warte(200)}
 throw Error(fs.readFileSync(path.join(ABLAGE,'start.log'),'utf8').slice(-900)||'Der Dienst meldet sich nicht.')
}
function text(titel,t,knopf){const s=x=>x.replace(/&/g,'&amp;').replace(/</g,'&lt;');return 'data:text/html;charset=utf-8,'+encodeURIComponent('<!doctype html><meta charset="utf-8"><style>body{margin:0;height:100vh;display:grid;place-content:center;justify-items:center;gap:14px;text-align:center;font:16px/1.55 system-ui,sans-serif;background:#f4f4ef;color:#172c27;padding:0 24px;box-sizing:border-box}h1{font-size:24px;margin:0}p{margin:0;color:#566860;max-width:620px;white-space:pre-wrap;overflow-wrap:anywhere}a{background:#175c48;color:#fff;border-radius:10px;padding:10px 20px;text-decoration:none;font-weight:650}</style><h1>'+s(titel)+'</h1><p>'+s(t)+'</p>'+(knopf?'<a href="pilot://noch-einmal">'+s(knopf)+'</a>':''))}
const eigen=(u,basis)=>{try{return new URL(u).origin===new URL(basis).origin}catch{return false}},draussen=u=>{if(/^https?:\/\//i.test(u))shell.openExternal(u).catch(()=>{})}
function ansicht(basis,nochmal){
 const v=new WebContentsView({webPreferences:{sandbox:true,contextIsolation:true,nodeIntegration:false,spellcheck:false,backgroundThrottling:false}}),w=v.webContents;v.setBackgroundColor('#f4f4ef');F.contentView.addChildView(v)
 w.setWindowOpenHandler(({url})=>{if(eigen(url,CHAT)&&new URL(url).pathname==='/pilot'){pilot();return{action:'deny'}}
  if(w===chat?.webContents&&eigen(url,CHAT)&&['/beiseite','/zurueck'].includes(new URL(url).pathname)){if(url.endsWith('/beiseite'))F.minimize();else{F.restore();F.show();F.focus()}return{action:'deny'}}
  if(w===chat?.webContents&&eigen(url,CHAT)&&new URL(url).pathname==='/zeigen'){umrande(new URL(url).searchParams.get('d'));return{action:'deny'}}
  try{const u=new URL(url);if(['127.0.0.1','localhost'].includes(u.hostname)&&['8130','8131'].includes(u.port))return{action:'allow',overrideBrowserWindowOptions:{autoHideMenuBar:true,width:1100,height:760,webPreferences:{sandbox:true,contextIsolation:true}}}}catch{}
  draussen(url);return{action:'deny'}})
 w.on('will-navigate',e=>{if(e.url.startsWith('pilot://noch-einmal')){e.preventDefault();nochmal()}else if(!eigen(e.url,basis)){e.preventDefault();draussen(e.url)}})
 w.on('context-menu',(e,p)=>{const l=[];if(/^https?:/.test(p.linkURL))l.push({label:'Link im Browser öffnen',click:()=>draussen(p.linkURL)});if(p.isEditable)l.push({role:'cut',label:'Ausschneiden'});if(p.isEditable||p.selectionText)l.push({role:'copy',label:'Kopieren'});if(p.isEditable)l.push({role:'paste',label:'Einfügen'});if(l.length)Menu.buildFromTemplate(l).popup({window:F})})
 tasten(w);w.on('render-process-gone',()=>{if(!ende)nochmal()});return v
}
function tasten(w){w.on('before-input-event',(e,i)=>{if(i.type!=='keyDown')return;const c=i.control,z=w.getZoomLevel(),k=i.key.toLowerCase();if(c&&(k==='+'||k==='='))w.setZoomLevel(Math.min(4,z+.5));else if(c&&k==='-')w.setZoomLevel(Math.max(-3,z-.5));else if(c&&k==='0')w.setZoomLevel(0);else if(c&&k==='1')zeige('chat');else if(c&&k==='2')zeige('werk');else if(k==='f5'||c&&k==='r')w.reload();else if(k==='f11')F.setFullScreen(!F.isFullScreen());else if(c&&k==='q')app.quit();else return;e.preventDefault()})}
function masse(){if(!F)return;const[b,h]=F.getContentSize();for(const[n,v]of[['chat',chat],['werk',werk]])if(v){v.setVisible(n===jetzt);v.setBounds({x:0,y:HOCH,width:b,height:Math.max(0,h-HOCH)})}}
function zeige(n){jetzt=n;if(n==='werk'&&!werk){werk=ansicht(WERK,werkladen);werkladen()}masse();F.webContents.send('jetzt',n);(n==='chat'?chat:werk).webContents.focus()}
async function chatladen(){const w=chat.webContents;await w.loadURL(text('Qwen macht sich bereit','Das dauert nur einen Moment.')).catch(()=>{});try{await dienst();await w.loadURL(CHAT+'/')}catch(e){if(V!==S.eigen.version&&!S.sicher)return neustart();w.loadURL(text('Das ging noch nicht','Deine Chats sind nicht betroffen. Hilft „Noch einmal“ nicht, schick Claude diesen Text:\n\n'+e.message,'Noch einmal')).catch(()=>{})}}
async function werkladen(){
 const w=werk.webContents;if(!await lebt(WERK+'/')){await w.loadURL(text('Die Werkstatt startet','Das dauert nur einen Moment.')).catch(()=>{});const r=await chat.webContents.executeJavaScript("tu('werkstatt').then(()=>'',e=>e.message)").catch(e=>e.message);for(let i=0;i<60&&!r&&!await lebt(WERK+'/');i++)await warte(500)
  if(!await lebt(WERK+'/'))return w.loadURL(text('Die Werkstatt startet nicht',(r||'Sie meldet sich nicht.')+'\nDer Chat geht trotzdem.','Noch einmal')).catch(()=>{})}
 w.loadURL(WERK+'/?app=1').catch(()=>{})
}
/* Pilot Qwen schwebt über den anderen Fenstern */
function pilot(){
 if(klein){klein.close();return}
 klein=new BrowserWindow({width:340,height:270,minWidth:220,minHeight:180,frame:false,alwaysOnTop:true,skipTaskbar:true,title:'Pilot Qwen',backgroundColor:'#102e28',webPreferences:{sandbox:true,contextIsolation:true,backgroundThrottling:false}});klein.setAlwaysOnTop(true,'floating');klein.setVisibleOnAllWorkspaces(true)
 klein.webContents.setWindowOpenHandler(()=>({action:'deny'}));klein.webContents.on('will-navigate',e=>e.preventDefault());klein.on('closed',()=>{klein=null});klein.loadURL(CHAT+'/pilot').catch(()=>{})
}
/* Stellen auf dem echten Bildschirm umranden: ein durchsichtiges Fenster ohne Skripte, das keine Klicks annimmt und von selbst verschwindet */
let rahmen=null
function umrande(d){
 const melde=(a,n)=>chat?.webContents.executeJavaScript(`window.umrandet?.(${JSON.stringify(a)},${n|0})`).catch(()=>{});rahmen?.destroy();rahmen=null
 let x;try{x=JSON.parse(d)}catch{return}const z=n=>Math.max(0,Math.min(1,Number(n)||0)),B=+x.B,H=+x.H,l=(Array.isArray(x.stellen)?x.stellen:[]).slice(0,5).map(s=>({x:z(s.x),y:z(s.y),b:z(s.b),h:z(s.h),t:String(s.text||'').slice(0,80)}));if(!l.length||!(B>0&&H>0))return
 const alle=screen.getAllDisplays().sort((a,b)=>a.bounds.x-b.bounds.x||a.bounds.y-b.bounds.y),bx=Math.min(...alle.map(s=>s.bounds.x)),by=Math.min(...alle.map(s=>s.bounds.y)),ganz={x:bx,y:by,width:Math.max(...alle.map(s=>s.bounds.x+s.bounds.width))-bx,height:Math.max(...alle.map(s=>s.bounds.y+s.bounds.height))-by}
 const genau=(b,f)=>Math.abs(b.width*f-B)<3&&Math.abs(b.height*f-H)<3,form=b=>Math.abs(b.width/b.height-B/H)<.004&&B>=b.width*.9;let k=alle.filter(s=>genau(s.bounds,s.scaleFactor)||genau(s.bounds,1)).map(s=>s.bounds);if(!k.length&&alle.length>1&&(genau(ganz,1)||form(ganz)))k=[ganz];if(!k.length)k=alle.filter(s=>form(s.bounds)).map(s=>s.bounds)
 if(!k.length)return melde('fenster',0);const o=k[((+x.nr||0)%k.length+k.length)%k.length],s=t=>t.replace(/&/g,'&amp;').replace(/</g,'&lt;')
 const f=rahmen=new BrowserWindow({...o,show:false,frame:false,transparent:true,backgroundColor:'#00000000',hasShadow:false,resizable:false,movable:false,focusable:false,skipTaskbar:true,alwaysOnTop:true,enableLargerThanScreen:true,title:'Pilot Qwen zeigt',webPreferences:{sandbox:true,contextIsolation:true,javascript:false}})
 f.setIgnoreMouseEvents(true);f.setAlwaysOnTop(true,'screen-saver');f.setVisibleOnAllWorkspaces(true);f.webContents.setWindowOpenHandler(()=>({action:'deny'}));f.on('closed',()=>{if(rahmen===f)rahmen=null})
 f.loadURL('data:text/html;charset=utf-8,'+encodeURIComponent('<!doctype html><meta charset="utf-8"><style>html,body{margin:0;height:100%;overflow:hidden;background:transparent;font:650 17px/1.35 system-ui,sans-serif}body{animation:weg .6s 11s forwards}div{position:absolute;box-sizing:border-box;border:4px solid #c9ef81;border-radius:10px;box-shadow:0 0 0 3px #0c2721,0 0 0 9999px #0c272100,inset 0 0 0 2px #0c2721;animation:puls 1.1s ease-in-out 4}b{position:absolute;left:-4px;top:calc(100% + 9px);max-width:360px;width:max-content;background:#0c2721;color:#f6fbf4;border:2px solid #c9ef81;border-radius:10px;padding:6px 12px}b.r{left:auto;right:-4px}b.o{top:auto;bottom:calc(100% + 9px)}@keyframes puls{50%{outline:7px solid #c9ef8188;outline-offset:3px}}@keyframes weg{to{opacity:0}}@media(prefers-reduced-motion:reduce){div{animation:none}}</style>'+l.map((m,i)=>`<div style="left:calc(${m.x*100}% - 7px);top:calc(${m.y*100}% - 7px);width:calc(${m.b*100}% + 14px);height:calc(${m.h*100}% + 14px)">${m.t||l.length>1?`<b class="${m.x+m.b/2>.6?'r ':''}${m.y+m.h>.85?'o':''}">${l.length>1?i+1+'. ':''}${s(m.t)}</b>`:''}</div>`).join(''))).then(()=>{if(!f.isDestroyed()){f.setBounds(o);f.showInactive();melde('da',k.length);setTimeout(()=>{if(!f.isDestroyed())f.destroy()},11800)}}).catch(()=>{})
}
function wache(){let fehlt=0;setInterval(async()=>{if(ende||!F||!eigen(chat.webContents.getURL(),CHAT))return;fehlt=await lebt(CHAT+'/da')?0:fehlt+1;if(fehlt>=3){fehlt=0;chatladen()}},5000)}
/* Updates: still im Hintergrund laden, prüfen und beim nächsten Start benutzen. Hinaus geht nur der Abruf der Datei. */
const QUELLE_NETZ=process.env.PILOT_UPDATE||require(path.join(S.ordner,'package.json')).updates||'';let bereit=''
async function lade(name,grenze){const r=await fetch(QUELLE_NETZ+name,{signal:AbortSignal.timeout(60000),cache:'no-store'});if(!r.ok)throw Error('Antwort '+r.status);const b=Buffer.from(await r.arrayBuffer());if(b.length>grenze)throw Error('Zu groß');return b}
async function update(){
 if(!QUELLE_NETZ||ende)return
 try{const n=JSON.parse((await lade('neu.json',4000)).toString('utf8'));if(!S.neuer(n.version,bereit||V)||S.schlecht(n.version))return
  const roh=await lade('paket.json',20e6),sig=(await lade('paket.sig',1000)).toString('utf8'),p=S.pruefe(roh,sig);if(p.version!==n.version||p.huelle&&S.neuer(p.huelle,S.eigen.version))return
  S.packe(p,roh,sig);bereit=p.version;F?.webContents.send('update',bereit)
 }catch(e){try{fs.writeFileSync(path.join(ABLAGE,'update.log'),new Date().toISOString()+' '+e.message+'\n')}catch{}}
}
function neustart(){const o=APPDATEI?{execPath:APPDATEI,args:process.argv.slice(1)}:{};ende=true;app.relaunch(o);app.quit()}
const MASS=()=>path.join(app.getPath('userData'),'fenster.json')
{
 app.on('second-instance',()=>{if(F){if(F.isMinimized())F.restore();F.show();F.focus()}});app.on('window-all-closed',()=>app.quit())
 app.whenReady().then(async()=>{
  Menu.setApplicationMenu(null);const s=session.defaultSession,darf=new Set(['clipboard-sanitized-write','fullscreen','pointerLock']);s.setSpellCheckerEnabled(false);/* Das Mikrofon bekommt nur die Chat-Seite selbst, nie eine Vorschau von Qwen. Die Kamera bekommt niemand. */
  const ton=(w,was,d)=>was==='media'&&!!chat&&w===chat.webContents&&d.isMainFrame!==false&&eigen(d.securityOrigin||d.requestingUrl||'',CHAT)&&(d.mediaTypes?d.mediaTypes.every(x=>x==='audio'):d.mediaType==='audio')
  s.setPermissionRequestHandler((w,was,ok,d)=>ok(darf.has(was)||ton(w,was,d||{})||was==='display-capture'&&w===chat?.webContents&&d?.isMainFrame!==false&&eigen(w.getURL(),CHAT)));s.setPermissionCheckHandler((w,was,o,d)=>darf.has(was)||ton(w,was,{...d,securityOrigin:d?.securityOrigin||o}))
  /* Bildschirm zeigen: nur die Chat-Seite, nur nach einem Klick. Unter Wayland fragt KDE selbst, welcher Bildschirm, welches Fenster oder welcher Bereich es sein soll. */
  s.setDisplayMediaRequestHandler(async(q,ok)=>{const gut=chat&&q.frame===chat.webContents.mainFrame&&q.userGesture!==false&&eigen(q.securityOrigin||'',CHAT)&&!q.audioRequested;let l=[];if(gut)try{l=await desktopCapturer.getSources({types:process.env.XDG_SESSION_TYPE==='wayland'||process.env.WAYLAND_DISPLAY?['screen','window']:['screen'],thumbnailSize:{width:0,height:0}})}catch{};try{ok(l[0]?{video:l[0]}:{})}catch{}})
  let m={};try{m=JSON.parse(fs.readFileSync(MASS(),'utf8'))}catch{}
  F=new BrowserWindow({width:Math.max(760,m.width||1360),height:Math.max(560,m.height||880),minWidth:640,minHeight:480,title:'Pilot Qwen',icon:path.join(__dirname,'icon.png'),backgroundColor:'#0c2721',autoHideMenuBar:true,webPreferences:{sandbox:true,contextIsolation:true,preload:path.join(__dirname,'leiste-vor.js')}});if(m.voll)F.maximize()
  F.webContents.setWindowOpenHandler(()=>({action:'deny'}));F.webContents.on('will-navigate',e=>e.preventDefault());tasten(F.webContents)
  F.on('resize',masse);F.on('enter-full-screen',masse);F.on('leave-full-screen',masse);F.on('close',()=>{ende=true;try{fs.writeFileSync(MASS(),JSON.stringify({...F.getNormalBounds(),voll:F.isMaximized()}))}catch{}klein?.close();rahmen?.destroy()});F.on('closed',()=>{F=null})
  ipcMain.on('zeige',(e,n)=>{if(e.sender===F?.webContents&&['chat','werk'].includes(n))zeige(n)});ipcMain.on('neustart',e=>{if(e.sender===F?.webContents&&bereit)neustart()})
  await F.loadFile(path.join(__dirname,'leiste.html'));chat=ansicht(CHAT,chatladen);zeige('chat');await chatladen();wache();setTimeout(update,8000);setInterval(update,6*3600e3)
 })
}
