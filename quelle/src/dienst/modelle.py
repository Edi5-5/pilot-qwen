"""Freie 3D-Modelle für Spiele: einmal von GitHub laden, danach ohne Internet suchen und ins Projekt legen.
Alle Pakete sind von Kay Lousberg und gemeinfrei (CC0). Jedes Modell wird eine einzelne .glb-Datei, die Herkunft steht in modelle/QUELLEN.txt."""
import hashlib, io, json, os, re, shutil, struct, tarfile, threading, urllib.request
from pathlib import Path
class Fehler(Exception):pass
PAKETE=(('KayKit-Furniture-Bits-1.0','96d5930a8dbdb363409bbc2d3341718b00e17c9c','moebel','Möbel und Wohnung'),
    ('KayKit-Halloween-Bits-1.0','6dc69bf6b2fa766a985754f35ec6a0324090e6c6','grusel','Friedhof, Kürbisse, Gruft, tote Bäume'),
    ('KayKit-Dungeon-Remastered-1.0','b0ca9bd96a8072ab36a3a5464f00ed1e06a16d07','verlies','Burg und Keller: Wände, Böden, Fässer, Kisten, Fackeln'),
    ('KayKit-Prototype-Bits-1.0','bb159596f4f5106b663741d002c8eb45c80c0f41','bauteile','Räume, Türen, Fenster, Ziele, Übungspuppe'),
    ('KayKit-Character-Pack-Skeletons-1.0','15b62b9bad122f72926c10fb14d622c73819fa54','skelette','Skelette mit Bewegungen'),
    ('KayKit-Character-Pack-Adventures-1.0','672074b73ba276876a19e8816ecdc5241817ab47','figuren','Ritter, Magier, Räuber mit Bewegungen, Waffen'))
SUMMEN={'KayKit-Furniture-Bits-1.0': '1cd710cf7c01fb97132af02790145db15b2811fdd0a8bd35c4dddd0f58c47dc7', 'KayKit-Halloween-Bits-1.0': '3386709285b14dc49f5e100df042ca99e31ce847025c7f9cc69e97676c517c45', 'KayKit-Dungeon-Remastered-1.0': 'd95c8059457162eca2bc6d0dc7248928e96cd49fcc1f9d2e66a4cd49cbca7ca0', 'KayKit-Prototype-Bits-1.0': '9cc793f18ce028befc4f9a3d2f583d49718915439f647b2886e4c77fe8a38e97', 'KayKit-Character-Pack-Skeletons-1.0': '426c535fc6fa62a36c84159f2daf549c8088594e47f726ffb022efb866143476', 'KayKit-Character-Pack-Adventures-1.0': '49d814a6ad1d06b48df4eac8f4c8847b09431bf71d9ecf1ea0e8e4c0d09af806'}
ADRESSE='https://codeload.github.com/KayKit-Game-Assets/%s/tar.gz/%s'
ORT=[Path.home()/'.local/share/Pilot-Qwen/werkzeuge/modelle-1'];SPERRE=threading.Lock()
def da():return (ORT[0]/'katalog.json').is_file()
def paket(b,kurz):
    """Aus dem Archiv nur Modelle und ihre Texturen nehmen. Liefert ({Name: glb}, Prüfsumme über den Inhalt)."""
    d={};h=hashlib.sha256()
    with tarfile.open(fileobj=io.BytesIO(b),mode='r:gz') as t:
        for m in t:
            if m.isfile() and re.search(r'/(Assets|Characters)/gltf/[\w.-]+\.(gltf|glb|bin|png)$',m.name) and m.size<20_000_000:d[m.name.split('/',1)[1]]=t.extractfile(m).read()
    for n in sorted(d):h.update(n.encode()+b'\0'+hashlib.sha256(d[n]).digest())
    out={}
    for n,x in d.items():
        if n.endswith('.glb'):out[Path(n).stem]=x
        elif n.endswith('.gltf'):
            try:out[re.sub(r'\.gltf$','',Path(n).name)]=pack(json.loads(x),lambda u:d[str(Path(n).parent/u)])
            except (KeyError,ValueError):pass
    return out,h.hexdigest()
def pack(j,hole):
    """Beschreibung, Geometrie und Textur in eine .glb legen."""
    teile=b''.join(hole(b['uri']).ljust((b['byteLength']+3)//4*4,b'\0') for b in j['buffers'][:1])
    if len(j['buffers'])!=1:raise ValueError
    for i in j.get('images',[]):
        if 'uri' in i:x=hole(i.pop('uri'));i.update(mimeType='image/png',bufferView=len(j['bufferViews']));j['bufferViews'].append(dict(buffer=0,byteOffset=len(teile),byteLength=len(x)));teile+=x.ljust((len(x)+3)//4*4,b'\0')
    j['buffers']=[dict(byteLength=len(teile))];k=json.dumps(j,separators=(',',':')).encode();k=k.ljust((len(k)+3)//4*4,b' ');return struct.pack('<4sIIII',b'glTF',2,28+len(k)+len(teile),len(k),0x4E4F534A)+k+struct.pack('<II',len(teile),0x004E4942)+teile
def daten(x):
    """(Breite, Höhe, Tiefe, tiefster Punkt) in Metern und die Namen der Bewegungen."""
    n=struct.unpack('<I',x[12:16])[0];j=json.loads(x[20:20+n]);lo=[9e9]*3;hi=[-9e9]*3
    def geh(i,v,s):
        k=j['nodes'][i];t=k.get('translation',[0,0,0]);g=k.get('scale',[1,1,1]);r=k.get('rotation',[0,0,0,1]);qx,qy,qz,qw=r
        M=[[1-2*(qy*qy+qz*qz),2*(qx*qy-qz*qw),2*(qx*qz+qy*qw)],[2*(qx*qy+qz*qw),1-2*(qx*qx+qz*qz),2*(qy*qz-qx*qw)],[2*(qx*qz-qy*qw),2*(qy*qz+qx*qw),1-2*(qx*qx+qy*qy)]]
        A=[[sum(s[a][b]*M[b][c]*g[c] for b in range(3)) for c in range(3)] for a in range(3)];w=[v[a]+sum(s[a][b]*t[b] for b in range(3)) for a in range(3)]
        if 'mesh' in k:
            if 'skin' in k:A=[[1,0,0],[0,1,0],[0,0,1]];w=[0,0,0]
            for p in j['meshes'][k['mesh']]['primitives']:
                a=j['accessors'][p['attributes']['POSITION']]
                for e in range(8):
                    q=[a['max' if e>>c&1 else 'min'][c] for c in range(3)];z=[w[a_]+sum(A[a_][c]*q[c] for c in range(3)) for a_ in range(3)]
                    for c in range(3):lo[c]=min(lo[c],z[c]);hi[c]=max(hi[c],z[c])
        for c in k.get('children',[]):geh(c,w,A)
    for i in j['scenes'][j.get('scene',0)]['nodes']:geh(i,[0,0,0],[[1,0,0],[0,1,0],[0,0,1]])
    return [round(hi[c]-lo[c],2) for c in range(3)]+[round(lo[1],2)],[a.get('name','') for a in j.get('animations',[])]
def lade(hol=None):
    """Alles einmal laden, rund 19 MB. Erst wenn jedes Paket stimmt, wird es benutzt."""
    with SPERRE:
        if da():return
        z=ORT[0];t=z.with_name(z.name+'.neu');shutil.rmtree(t,ignore_errors=True);t.mkdir(parents=True);kat={}
        try:
            for repo,sha,kurz,was in PAKETE:
                if hol:b=hol(repo)
                else:
                    with urllib.request.urlopen(ADRESSE%(repo,sha),timeout=60) as r:b=r.read(60_000_000)
                l,s=paket(b,kurz)
                if s!=SUMMEN.get(repo):raise Fehler('Die Prüfsumme von '+repo+' stimmt nicht, ich habe nichts übernommen.')
                (t/kurz).mkdir()
                for n,x in l.items():
                    m,a=daten(x);k=n.lower().replace('.gltf','');k=k if k not in kat else kurz+'_'+k;(t/kurz/(k+'.glb')).write_bytes(x);kat[k]=dict(paket=kurz,mass=m,bewegungen=a)
            (t/'katalog.json').write_text(json.dumps(kat));shutil.rmtree(z,ignore_errors=True);os.replace(t,z)
        except (OSError,ValueError,KeyError,tarfile.TarError) as ex:raise Fehler('Die freien Modelle ließen sich nicht laden: '+str(ex)[:150])
        finally:shutil.rmtree(t,ignore_errors=True)
WOERTER={'stuhl':'chair stool','sessel':'armchair','sofa':'couch','couch':'couch','tisch':'table','schreibtisch':'table','bett':'bed','schrank':'cabinet','regal':'shelf','lampe':'lamp lantern','laterne':'lantern','teppich':'rug','bild':'pictureframe','kissen':'pillow','buch':'book','bücher':'book','kaktus':'cactus','tür':'door doorway','tor':'gate','wand':'wall','mauer':'wall','fenster':'window','boden':'floor','treppe':'stairs','säule':'pillar column','rampe':'slope','kiste':'box crate','truhe':'chest','fass':'barrel','dose':'can','münze':'coin','geld':'coin','ziel':'target','puppe':'dummy','fackel':'torch','kerze':'candle','fahne':'banner','flasche':'bottle','schlüssel':'key','schwert':'sword','axt':'axe','bogen':'bow crossbow','armbrust':'crossbow','schild':'shield','pfeil':'arrow','stab':'staff wand','dolch':'dagger','ritter':'knight','magier':'mage','zauberer':'mage','räuber':'rogue','barbar':'barbarian','skelett':'skeleton','monster':'skeleton','gegner':'skeleton','figur':'knight mage rogue barbarian skeleton','mensch':'knight mage rogue barbarian','grab':'grave gravestone gravemarker','grabstein':'gravestone gravemarker','sarg':'coffin','gruft':'crypt','friedhof':'grave fence crypt coffin','zaun':'fence','kürbis':'pumpkin','knochen':'bone ribcage','schädel':'skull','totenkopf':'skull','baum':'tree','bank':'bench','schrein':'shrine','weg':'path','palette':'pallet','teller':'plate','trümmer':'rubble','schutt':'rubble'}
def katalog():return json.loads((ORT[0]/'katalog.json').read_text())
def zeile(n,k):
    b,h,t,u=k['mass'];return n+': %g breit, %g hoch, %g tief'%(b,h,t)+(', Unterkante bei %g'%u if abs(u)>.02 else '')+(', %d Bewegungen'%len(k['bewegungen']) if k['bewegungen'] else '')
def suche(text):
    """Treffer zu deutschen oder englischen Wörtern, je Wort die kürzesten Namen zuerst."""
    kat=katalog();out=[]
    for w in re.findall(r'[\w]+',text.lower())[:12]:
        ws=next((WOERTER[x] for x in (w,w[:-1],w[:-2]) if x in WOERTER),w).split();l=sorted((n for n in kat if any(re.search(r'(?:^|_)'+re.escape(x),n) for x in ws)),key=lambda n:(len(n),n))
        out.append(w+': '+('\n  '+'\n  '.join(zeile(n,kat[n]) for n in l[:14])+('\n  und weitere: '+', '.join(l[14:40]) if len(l)>14 else '') if l else 'nichts gefunden'))
    return '\n'.join(out) or 'Nenne Wörter wie stuhl, tür oder skelett. Themen: '+'; '.join(p[3] for p in PAKETE)+'.'
def hole(ordner,namen):
    """Modelle in den Projektordner legen. Liefert, wie man sie benutzt."""
    kat=katalog();w=Path(ordner);z=w/'modelle';out=[];neu=[]
    if z.is_symlink():raise Fehler('Der Ordner modelle ist eine Verknüpfung.')
    for n in dict.fromkeys(re.findall(r'[\w-]+',namen.lower().replace('.glb',''))):
        if n not in kat:out.append(n+' gibt es nicht, such erst mit dem Block modelle.');continue
        if len(neu)>=40:break
        z.mkdir(exist_ok=True);q=z/(n+'.glb');k=kat[n]
        if q.is_symlink():raise Fehler(n+'.glb ist eine Verknüpfung.')
        shutil.copyfile(ORT[0]/k['paket']/(n+'.glb'),q);neu.append(n);out.append('modelle/'+zeile(n,k).replace(':','.glb:',1)+('\n  '+', '.join(k['bewegungen']) if k['bewegungen'] else ''))
    if neu:
        f=z/'QUELLEN.txt';alt='' if f.is_symlink() or not f.is_file() else f.read_text('utf8','replace')
        for repo,sha,kurz,was in PAKETE:
            l=[n for n in neu if kat[n]['paket']==kurz and not re.search(r'(?m)^- '+re.escape(n)+r'\.glb',alt)];alt+=''.join('- %s.glb aus %s von Kay Lousberg, CC0 (gemeinfrei), https://github.com/KayKit-Game-Assets/%s\n'%(n,repo,repo) for n in l)
        if f.is_symlink():f.unlink()
        f.write_text(alt,'utf8')
    return neu,'\n'.join(out)
