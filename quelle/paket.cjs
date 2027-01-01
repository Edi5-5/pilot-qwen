// Macht aus src/ ein unterschriebenes Update: node paket.cjs <Schlüssel> <Zielordner> [Version]
const fs=require('fs'),path=require('path'),crypto=require('crypto');const[,,key,ziel,ver]=process.argv,Q=path.join(__dirname,'src'),d={}
const P=JSON.parse(fs.readFileSync(Q+'/fenster/package.json','utf8')),v=ver||P.version;P.version=v
for(const n of fs.readdirSync(Q+'/fenster'))d[n]=fs.readFileSync(Q+'/fenster/'+n).toString('base64');d['package.json']=Buffer.from(JSON.stringify(P)).toString('base64')
for(const n of fs.readdirSync(Q+'/dienst'))if(fs.statSync(Q+'/dienst/'+n).isFile())d['dienst/'+n]=fs.readFileSync(Q+'/dienst/'+n).toString('base64')
const roh=Buffer.from(JSON.stringify({app:'pilot-qwen',version:v,huelle:'1.2.0',dateien:d}));fs.mkdirSync(ziel,{recursive:true})
fs.writeFileSync(ziel+'/paket.json',roh);fs.writeFileSync(ziel+'/paket.sig',crypto.sign(null,roh,fs.readFileSync(key)).toString('base64')+'\n');fs.writeFileSync(ziel+'/neu.json',JSON.stringify({version:v})+'\n');console.log(v,roh.length)
