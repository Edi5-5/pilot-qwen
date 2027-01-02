"""Bilder malen auf dem eigenen PC: FLUX.2 klein über stable-diffusion.cpp, abgeschottet und ohne Internet.
Geladen wird nur nach einem Klick, jede Datei mit Prüfsumme. Qwen muss für die Zeit von der Grafikkarte."""
import glob, hashlib, io, os, random, re, shutil, signal, subprocess as sp, tempfile, threading, time, urllib.request, zipfile
from pathlib import Path
import werkbank
class Fehler(Exception):pass
HF='https://huggingface.co/'
PROGRAMM=('https://github.com/leejet/stable-diffusion.cpp/releases/download/master-1359-46b35a9/sd-master-46b35a9-bin-Linux-Ubuntu-24.04-x86_64-vulkan.zip',40833360,'b306a514f653e77ad8f97d296b46b2d5ad3292eff352ba8a90cb4de33612a968')
MODELLE=(('flux-2-klein-4b-Q8_0.gguf',HF+'leejet/FLUX.2-klein-4B-GGUF/resolve/main/flux-2-klein-4b-Q8_0.gguf',4300629440,'0bba6951258ec8f92d51114a8fa13e66828297bfff58a738f52729b3ef66fa28'),
    ('Qwen3-4B-Q4_K_M.gguf',HF+'unsloth/Qwen3-4B-GGUF/resolve/main/Qwen3-4B-Q4_K_M.gguf',2497281312,'f6f851777709861056efcdad3af01da38b31223a3ba26e61a4f8bf3a2195813a'),
    ('flux2-vae.safetensors',HF+'Comfy-Org/Flux-2-Klein-4B/resolve/main/split_files/vae/flux2-vae.safetensors',336211292,'868fe7b343cc8f3a19dbcfcafbc3d5f888802be3f89bd81b65b3621a066ce8f3'))
ORT=[Path(os.environ.get('PILOT_BILDERKI') or Path.home()/'.local/share/Pilot-Qwen/bilderki')]
LADEN=dict(laeuft=False,prozent=0,fehler='');HALT=threading.Event();FORMAT=dict(quadrat=(1024,1024),quer=(1216,832),hoch=(832,1216),breit=(1344,768))
GB=round((PROGRAMM[1]+sum(m[2] for m in MODELLE))/1e9,1)
def programm():return ORT[0]/'programm'/'sd-cli'
def bereit():return os.access(programm(),os.X_OK) and all((ORT[0]/n).is_file() and (ORT[0]/n).stat().st_size==g for n,_,g,_ in MODELLE)
def zustand():return dict(bereit=bereit(),gb=GB,**LADEN)
def hole(url,ziel,gross,summe,schon,alles):
    """Laden mit Fortsetzen. Ohne passende Prüfsumme bleibt nichts liegen."""
    t=ziel.with_name(ziel.name+'.teil');h=hashlib.sha256();da=0
    if t.exists():
        with open(t,'rb') as f:
            while x:=f.read(1<<22):h.update(x);da+=len(x)
        if da>gross:t.unlink();h=hashlib.sha256();da=0
    for versuch in range(6):
        if da==gross:break
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Pilot-Qwen','Range':'bytes=%d-'%da} if da else {'User-Agent':'Pilot-Qwen'}),timeout=60) as r:
                if da and r.status!=206:da=0;h=hashlib.sha256()
                with open(t,'ab' if da else 'wb') as f:
                    while x:=r.read(1<<20):
                        if HALT.is_set():raise Fehler('Angehalten. Beim nächsten Mal geht es an dieser Stelle weiter.')
                        f.write(x);h.update(x);da+=len(x);LADEN['prozent']=min(99,int((schon+da)*100/alles))
                        if da>gross:raise Fehler('Die Datei ist größer als erwartet.')
        except OSError as ex:
            if getattr(ex,'errno',0)==28:raise Fehler('Der Platz auf der SSD reicht nicht.')
            if versuch==5:raise Fehler('Die Verbindung brach ab. Beim nächsten Mal geht es an dieser Stelle weiter.')
            HALT.wait(3*(versuch+1))
    if da!=gross:raise Fehler('Die Verbindung brach ab. Beim nächsten Mal geht es an dieser Stelle weiter.')
    if h.hexdigest()!=summe:t.unlink();raise Fehler('Die Prüfsumme von '+ziel.name+' stimmt nicht, ich habe die Datei gelöscht.')
    os.replace(t,ziel)
def lade():
    HALT.clear();LADEN.update(laeuft=True,prozent=0,fehler='')
    try:
        o=ORT[0];o.mkdir(parents=True,exist_ok=True);alles=PROGRAMM[1]+sum(m[2] for m in MODELLE);schon=0
        fehlt=sum(g for n,_,g,_ in MODELLE if not (o/n).is_file())
        if shutil.disk_usage(o).free<fehlt+4_000_000_000:raise Fehler('Auf der SSD ist zu wenig Platz. Gebraucht werden rund %d GB und etwas Luft.'%(fehlt//10**9+1))
        if not programm().is_file():
            hole(PROGRAMM[0],o/'programm.zip',PROGRAMM[1],PROGRAMM[2],0,alles);n=o/'programm.neu';shutil.rmtree(n,ignore_errors=True);n.mkdir()
            with zipfile.ZipFile(o/'programm.zip') as z:
                for i in z.infolist():
                    if re.fullmatch(r'sd-cli|lib[\w.+-]+\.so[\d.]*|[\w.+-]+\.txt',i.filename):(n/i.filename).write_bytes(z.read(i));os.chmod(n/i.filename,0o755)
            shutil.rmtree(o/'programm',ignore_errors=True);os.replace(n,o/'programm');(o/'programm.zip').unlink()
        schon=PROGRAMM[1]
        for n,u,g,s in MODELLE:
            if not ((o/n).is_file() and (o/n).stat().st_size==g):hole(u,o/n,g,s,schon,alles)
            schon+=g
    except Fehler as ex:LADEN['fehler']=str(ex)
    except (OSError,zipfile.BadZipFile) as ex:LADEN['fehler']='Das Laden ging nicht: '+str(ex)[:150]
    finally:LADEN['laeuft']=False
def befehl(tmp,rest):
    """In der Kapsel: nur Grafikkarte, Programm, Modelle und ein leerer Ordner fürs Ergebnis. Kein Internet, keine Dateien von draußen."""
    bw=werkbank.finde_bwrap()
    if not bw:raise Fehler('Auf diesem PC fehlt bwrap. Ohne Abschottung starte ich nichts.')
    a=[bw,'--unshare-all','--die-with-parent','--new-session','--clearenv','--cap-drop','ALL','--ro-bind','/usr','/usr']
    for x in ('/bin','/sbin','/lib','/lib64'):a+=['--symlink',os.readlink(x),x] if os.path.islink(x) else ['--ro-bind-try',x,x]
    for x in ('/etc/ld.so.cache','/etc/alternatives','/etc/vulkan','/etc/glvnd','/etc/egl','/etc/drirc','/sys/dev/char','/sys/devices','/sys/class/drm','/sys/bus/pci'):a+=['--ro-bind-try',x,x]
    a+=['--proc','/proc','--dev','/dev','--dev-bind-try','/dev/dri','/dev/dri']
    for x in sorted(glob.glob('/dev/nvidia*')):a+=['--dev-bind-try',x,x]
    return a+['--tmpfs','/tmp','--setenv','HOME','/tmp','--setenv','PATH','/usr/bin','--setenv','LANG','C.UTF-8','--setenv','LD_LIBRARY_PATH','/programm','--ro-bind',str(ORT[0]/'programm'),'/programm','--ro-bind',str(ORT[0]),'/modelle','--bind',str(tmp),'/aus','--chdir','/aus','--','/programm/sd-cli']+rest
def grund(t):
    if re.search(r'out of (device )?memory|ErrorOutOfDeviceMemory|failed to allocate|alloc.*failed',t,re.I):return 'Auf der Grafikkarte ist gerade zu wenig Platz. Schließ andere Programme wie Spiele und versuch es noch einmal.'
    if re.search(r'no .*vulkan|vulkan.*not found|No devices found',t,re.I):return 'Die Bilder-KI findet die Grafikkarte nicht.'
    return 'Das Malen hat nicht geklappt.'
def male(text,breite=1024,hoehe=1024,vorlage=None,sag=lambda t:None,abbruch=lambda:False,saat=None):
    """Ein Bild. Die Grafikkarte muss schon frei sein. Liefert PNG."""
    if not bereit():raise Fehler('Die Bilder-KI ist noch nicht eingerichtet.')
    text=re.sub(r'\s+',' ',text).strip()[:1800];b,h=(max(256,min(1536,int(x)//16*16)) for x in (breite,hoehe))
    if not text:raise Fehler('Hier steht nicht, was zu sehen sein soll.')
    with tempfile.TemporaryDirectory(prefix='pilot-bild-') as d:
        d=Path(d);m=[x[0] for x in MODELLE];rest=['--diffusion-model','/modelle/'+m[0],'--llm','/modelle/'+m[1],'--vae','/modelle/'+m[2],'-p',text,'--cfg-scale','1.0','--steps','4','--sampling-method','euler','-W',str(b),'-H',str(h),'-s',str(saat if saat is not None else random.randrange(1,2**31)),'--offload-to-cpu','-o','/aus/bild.png']
        if vorlage:(d/'vorlage.png').write_bytes(vorlage);rest+=['-r','/aus/vorlage.png']
        for mehr in ([],['--vae-tiling']):
            log=d/'log';z=time.time()
            with open(log,'wb') as f:p=sp.Popen(befehl(d,rest+mehr),stdin=sp.DEVNULL,stdout=f,stderr=f,start_new_session=True)
            try:
                while p.poll() is None:
                    if abbruch():raise Fehler('Angehalten.')
                    if time.time()-z>600:raise Fehler('Das Malen dauerte zu lange.')
                    l=re.findall(r'\|\s*(\d+)/4\b',log.read_text('utf8','replace')[-3000:]);sag('Schritt %s von 4'%l[-1] if l and l[-1]!='4' else 'gleich fertig' if l else 'bereitet sich vor');time.sleep(.4)
            finally:
                if p.poll() is None:
                    try:os.killpg(p.pid,signal.SIGKILL)
                    except OSError:pass
                    p.wait()
            f=d/'bild.png'
            if p.returncode==0 and f.is_file() and not f.is_symlink() and f.stat().st_size<30_000_000 and (x:=f.read_bytes())[:4]==b'\x89PNG':return x
            t=log.read_text('utf8','replace');g=grund(t)
            if 'zu wenig Platz' not in g:break                          # sonst noch einmal in Stücken, das braucht weniger
        raise Fehler(g)
def lies_kopf(kopf):
    """titel=… format=quer vorlage=… aus der ersten Zeile eines Blocks."""
    w={k.lower():(a or b or c).strip() for k,a,b,c in re.findall(r'(\w+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|(.*?(?=\s+\w+\s*=|\s*$)))',kopf)};b,h=FORMAT.get(w.get('format','').lower(),FORMAT['quadrat']);g=re.fullmatch(r'(\d{3,4})\s*[x×]\s*(\d{3,4})',w.get('groesse','') or w.get('größe',''))
    if g:b,h=int(g[1]),int(g[2])
    return dict(titel=w.get('titel','')[:60],datei=w.get('datei','')[:120],vorlage=w.get('vorlage','')[:60],breite=b,hoehe=h)
