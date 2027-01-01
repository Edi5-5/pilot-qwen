'use strict'
/* Pilot Qwen | Startet die neueste geprüfte Fassung: die mitgelieferte oder ein geladenes Update.
   Ein Update zählt nur mit gültiger Unterschrift. Startet es nicht richtig, kommt beim nächsten Mal wieder die vorige Fassung. */
const fs=require('fs'),os=require('os'),path=require('path'),crypto=require('crypto')
const ABLAGE=path.join(os.homedir(),'.local','share','Pilot-Qwen'),UPDATES=path.join(ABLAGE,'updates'),PROBE=path.join(UPDATES,'probe.json')
const eigen=require('./package.json'),SCHLUESSEL=fs.readFileSync(path.join(__dirname,'update.pub'),'utf8')
const zahlen=v=>/^\d{1,4}\.\d{1,4}\.\d{1,4}$/.test(v)?v.split('.').map(Number):null
const neuer=(a,b)=>{const x=zahlen(a),y=zahlen(b);if(!x||!y)return false;for(let i=0;i<3;i++)if(x[i]!==y[i])return x[i]>y[i];return false}
const lies=(p,s)=>{try{return JSON.parse(fs.readFileSync(p,'utf8'))}catch{return s}}
/* Prüft Unterschrift und Inhalt. roh: das Paket als Bytes, sig: die Unterschrift in Base64 */
function pruefe(roh,sig){
 if(!crypto.verify(null,roh,SCHLUESSEL,Buffer.from(String(sig).trim(),'base64')))throw Error('Die Unterschrift stimmt nicht.')
 const p=JSON.parse(roh.toString('utf8'));if(p.app!=='pilot-qwen'||!zahlen(p.version)||!p.dateien?.['main.js']||!p.dateien['dienst/dienst.py'])throw Error('Das Paket ist unvollständig.')
 for(const n of Object.keys(p.dateien))if(!/^(dienst\/)?[\w-]+(\.[\w-]+)+$/.test(n))throw Error('Ungültiger Dateiname im Paket.')
 return p
}
function packe(p,roh,sig){
 const ziel=path.join(UPDATES,p.version),neu=ziel+'.neu';fs.rmSync(neu,{recursive:true,force:true});fs.mkdirSync(path.join(neu,'dienst'),{recursive:true})
 for(const[n,b]of Object.entries(p.dateien))fs.writeFileSync(path.join(neu,n),Buffer.from(b,'base64'))
 fs.writeFileSync(path.join(neu,'paket.json'),roh);fs.writeFileSync(path.join(neu,'paket.sig'),String(sig));fs.rmSync(ziel,{recursive:true,force:true});fs.renameSync(neu,ziel)
}
/* Vor jedem Start noch einmal gegen die Unterschrift prüfen, falls jemand Dateien geändert hat */
function heil(v){
 try{const d=path.join(UPDATES,v),p=pruefe(fs.readFileSync(path.join(d,'paket.json')),fs.readFileSync(path.join(d,'paket.sig'),'utf8'));return p.version===v&&(!p.huelle||!neuer(p.huelle,eigen.version))&&Object.entries(p.dateien).every(([n,b])=>fs.readFileSync(path.join(d,n)).equals(Buffer.from(b,'base64')))}catch{return false}
}
function waehle(){
 const s=lies(PROBE,{}),schlecht=new Set(s.schlecht||[]);if(s.probe){schlecht.add(s.probe);fs.writeFileSync(PROBE,JSON.stringify({gut:s.gut,schlecht:[...schlecht]}))}
 let l=[];try{l=fs.readdirSync(UPDATES).filter(zahlen)}catch{}
 const v=l.filter(x=>neuer(x,eigen.version)&&!schlecht.has(x)).sort((a,b)=>neuer(a,b)?-1:1).find(heil)
 for(const x of l)if(x!==v&&x!==s.gut&&(!v||neuer(v,x)))try{fs.rmSync(path.join(UPDATES,x),{recursive:true,force:true})}catch{}
 return v||''
}
/* Chats, Gedächtnis und Einstellungen vor dem ersten Start einer neuen Fassung sichern. Die zwei neuesten Sicherungen bleiben. */
function sichere(v){
 const von=path.join(ABLAGE,'daten'),nach=path.join(ABLAGE,'sicherungen'),z=path.join(nach,'vor-'+v);if(!fs.existsSync(von)||fs.existsSync(z))return
 fs.mkdirSync(nach,{recursive:true});fs.rmSync(z+'.neu',{recursive:true,force:true});fs.cpSync(von,z+'.neu',{recursive:true,filter:p=>!['dateien','papierkorb'].includes(path.relative(von,p))});fs.renameSync(z+'.neu',z)
 const l=fs.readdirSync(nach).filter(n=>/^vor-[\d.]+$/.test(n)).sort((a,b)=>neuer(a.slice(4),b.slice(4))?-1:1);for(const n of l.slice(2))fs.rmSync(path.join(nach,n),{recursive:true,force:true})
}
const P={UPDATES,eigen,neuer,pruefe,packe,version:eigen.version,ordner:__dirname,
 gut(){if(P.version===eigen.version)return;const s=lies(PROBE,{});delete s.probe;P.sicher=true;s.gut=P.version;fs.writeFileSync(PROBE,JSON.stringify(s))},
 schlecht:v=>(lies(PROBE,{}).schlecht||[]).includes(v)}
module.exports=P
if(process.versions.electron&&!process.env.PILOT_NUR_PRUEFEN){
 const allein=require('electron').app
 allein.setName('Pilot Qwen');allein.setPath('userData',path.join(os.homedir(),'.config','Pilot-Qwen'))
 if(!allein.requestSingleInstanceLock())allein.quit()
 else{
  let v='';try{v=waehle()}catch{}
  if(v)try{sichere(v);const s=lies(PROBE,{});if(s.gut!==v)fs.writeFileSync(PROBE,JSON.stringify({...s,probe:v}));P.version=v;P.ordner=path.join(UPDATES,v)}catch{P.version=eigen.version;P.ordner=__dirname}
  global.pilotStart=P;require(path.join(P.ordner,'main.js'))
 }
}
