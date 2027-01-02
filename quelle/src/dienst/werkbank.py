"""Bereich Code: Projektordner, in denen Qwen programmiert. Alles, was dort läuft, ist mit bubblewrap abgeschottet: kein Internet, kein Blick in andere Dateien."""
import glob, hashlib, io, json, os, re, resource, shutil, signal, subprocess as sp, threading, time, urllib.request, zipfile
from pathlib import Path
BRETTER={'arduino:avr:micro':'Pro Micro / Micro (5 V)','arduino:avr:leonardo':'Leonardo','arduino:avr:uno':'Uno','arduino:avr:nano':'Nano','arduino:avr:mega':'Mega 2560','python':'Python-Programm','godot':'Spiel mit Godot (2D oder 3D)'}
ENDEN={'.ino','.h','.hpp','.c','.cpp','.cc','.py','.txt','.md','.json','.csv','.ini','.cfg','.toml','.yaml','.yml','.sh','.js','.css','.html','.xml','.svg','.s','.pde','.scad','.gcode','.nc','.gd','.tscn','.tres','.godot','.gdshader'}
AUS={'.git','.godot','__pycache__','node_modules','.venv','venv','build'}
MAX_DATEI=400_000;MAX_ZAHL=300;MAX_STAENDE=30
class Fehler(Exception):pass
def finde_bwrap():return shutil.which('bwrap') or ''
def finde_cli():
    """arduino-cli liegt oft nicht im Suchpfad, zum Beispiel in einem Projektordner oder in der Arduino-IDE."""
    h=Path.home();l=[os.environ.get('PILOT_ARDUINO_CLI',''),shutil.which('arduino-cli') or '',h/'.local/bin/arduino-cli',h/'bin/arduino-cli','/home/linuxbrew/.linuxbrew/bin/arduino-cli']
    for m in ('.arduino-cli/arduino-cli','Arduino*/arduino-cli','Dokumente/*/arduino-cli','Dokumente/*/*/arduino-cli','Dokumente/*/*/bin/arduino-cli','Dokumente/*/bin/arduino-cli','.local/share/*/arduino-cli','.local/share/*/bin/arduino-cli','*/resources/app/lib/backend/resources/arduino-cli'):l+=sorted(glob.glob(str(h/m)))
    for o in ('/var/lib/flatpak',h/'.local/share/flatpak'):l+=glob.glob(str(o)+'/app/cc.arduino.*/current/active/files/arduino-ide/resources/app/lib/backend/resources/arduino-cli')
    return next((os.path.realpath(x) for x in l if x and os.path.isfile(x) and os.access(x,os.X_OK)),'')
def finde_daten(cli=''):
    """Ordner mit den installierten Boards (packages) und der mit den eigenen Bibliotheken."""
    h=Path.home();neben=[Path(cli).parent/x for x in ('data','daten','.arduino15','arduino15')]+[Path(cli).parent.parent/x for x in ('data','daten','.arduino15','arduino15')] if cli else []
    for d in [Path(os.environ['PILOT_ARDUINO_DATEN'])] if os.environ.get('PILOT_ARDUINO_DATEN') else [h/'.arduino15',*neben,h/'snap/arduino/current/.arduino15',h/'.var/app/cc.arduino.IDE2/.arduino15',h/'.var/app/cc.arduino.arduinoide/.arduino15']:
        if (d/'packages').is_dir():break
    else:d=None
    b=next((x for x in ([Path(os.environ['PILOT_ARDUINO_EIGEN'])] if os.environ.get('PILOT_ARDUINO_EIGEN') else [h/'Arduino',h/'Dokumente/Arduino',*( [d.parent/'user',d.parent/'Arduino'] if d else [])]) if (x/'libraries').is_dir()),None)
    return d,b
def bibliotheken(d,b):
    l=[]
    for o in ([b/'libraries'] if b else [])+([Path(x) for x in glob.glob(str(d/'packages/*/hardware/*/*/libraries'))]+[d/'libraries'] if d else []):
        try:l+=[p.name.replace('_',' ') for p in o.iterdir() if p.is_dir() and not p.name.startswith('.')]
        except OSError:pass
    return sorted(set(l),key=str.lower)[:150]
def kopfdateien(b,text):
    """Was die im Text genannten eigenen Bibliotheken wirklich können: ihre Kopfdateien, ohne Kommentare."""
    out=[]
    for p in sorted((b/'libraries').iterdir()) if b else []:
        if len(out)>=3 or not p.is_dir() or not re.search(r'(?<!\w)'+re.escape(p.name.replace('_',' '))+r'(?!\w)',text.replace('_',' '),re.I):continue
        for f in (p/'src'/(p.name+'.h'),p/(p.name+'.h')):
            try:t=f.read_text('utf8','replace')[:60_000]
            except OSError:continue
            t=re.sub(r'/\*.*?\*/|//[^\n]*','',t,flags=re.S);out.append('Kopfdatei '+f.name+' der installierten Bibliothek:\n'+kuerze(re.sub(r'\n\s*\n+','\n',t).strip(),9000));break
    return out
def grenzen(cpu):
    def f():
        for a,w in ((resource.RLIMIT_CPU,cpu),(resource.RLIMIT_FSIZE,60_000_000),(resource.RLIMIT_AS,6<<30),(resource.RLIMIT_CORE,0),(resource.RLIMIT_NOFILE,1024)):
            try:resource.setrlimit(a,(w,w))
            except (OSError,ValueError):pass
    return f
def kasten(befehl,bind=(),lese=(),wo='/projekt',zeit=20,abbruch=lambda:False,eingabe=b'',cpu=0):
    """Ein Programm abgeschottet ausführen. Liefert (Rückgabewert oder None bei Zeitablauf, Ausgabe)."""
    bw=finde_bwrap()
    if not bw:raise Fehler('Auf diesem PC fehlt das Programm bwrap. Ohne Abschottung starte ich nichts.')
    a=[bw,'--unshare-all','--die-with-parent','--new-session','--clearenv','--cap-drop','ALL','--ro-bind','/usr','/usr']
    for x in ('/bin','/sbin','/lib','/lib64','/lib32'):
        if os.path.islink(x):a+=['--symlink',os.readlink(x),x]
        elif os.path.isdir(x):a+=['--ro-bind',x,x]
    for x in ('/etc/ld.so.cache','/etc/ld.so.conf','/etc/ld.so.conf.d','/etc/alternatives','/etc/localtime'):a+=['--ro-bind-try',x,x]
    a+=['--proc','/proc','--dev','/dev','--tmpfs','/tmp','--dir','/tmp/heim','--setenv','HOME','/tmp/heim','--setenv','PATH','/usr/local/bin:/usr/bin:/bin','--setenv','LANG','C.UTF-8','--setenv','PYTHONDONTWRITEBYTECODE','1','--setenv','PYTHONUNBUFFERED','1']
    for q,z in lese:a+=['--ro-bind',str(q),z]
    for q,z in bind:a+=['--bind',str(q),z]
    p=sp.Popen(a+['--chdir',wo,'--']+list(befehl),stdin=sp.PIPE if eingabe else sp.DEVNULL,stdout=sp.PIPE,stderr=sp.STDOUT,start_new_session=True,preexec_fn=grenzen(cpu or int(zeit)+30));aus=[];n=[0]
    def lies():
        for s in iter(lambda:p.stdout.read1(8192),b''):
            n[0]+=len(s)
            if n[0]<400_000:aus.append(s)
    t=threading.Thread(target=lies,daemon=True);t.start()
    if eingabe:
        try:p.stdin.write(eingabe);p.stdin.close()
        except OSError:pass
    ende=time.time()+zeit;rc=None
    while time.time()<ende:
        rc=p.poll()
        if rc is not None or abbruch():break
        time.sleep(.05)
    if p.poll() is None:
        try:os.killpg(p.pid,signal.SIGKILL)
        except OSError:pass
        p.wait()
    t.join(2);return rc,b''.join(aus).decode('utf8','replace')
def kuerze(t,n=6000):return t if len(t)<=n else t[:n//3]+'\n[… gekürzt …]\n'+t[-n*2//3:]

class Ordner:
    """Ein Projektordner. Namen kommen von Qwen, darum wird jeder Pfad geprüft und Verknüpfungen werden nie verfolgt."""
    def __init__(s,wurzel,staende,bau):s.w=Path(wurzel);s.s=Path(staende);s.b=Path(bau)
    def pfad(s,n):
        n=str(n).strip().strip('"\'').replace('\\','/');n=n[2:] if n.startswith('./') else n;n=n[9:] if n.startswith('/projekt/') else n;t=n.split('/')
        if not n or len(n)>200 or any(x in ('','.','..') or x.startswith('-') or not re.fullmatch(r'[\w .()+,@&-]+',x) for x in t):raise Fehler('Dieser Dateiname geht nicht: '+n[:80])
        if t[0]=='.git':raise Fehler('In .git wird nichts geändert.')
        p=s.w
        for x in t:
            p=p/x
            if p.is_symlink():raise Fehler(n+' ist eine Verknüpfung, die fasse ich nicht an.')
        return p
    def dateien(s):
        out=[]
        for o,ds,fs in os.walk(s.w,followlinks=False):
            ds[:]=sorted(d for d in ds if d not in AUS and not os.path.islink(os.path.join(o,d)))
            for f in sorted(fs):
                p=Path(o)/f
                if p.is_symlink() or not p.is_file() or f.endswith(('.gd.uid','.gdshader.uid','.import')):continue
                out.append((str(p.relative_to(s.w)),p.stat().st_size))
                if len(out)>=MAX_ZAHL:return out
        return out
    def lies(s,n):
        p=s.pfad(n)
        if not p.is_file():raise Fehler(str(n)[:80]+' gibt es nicht.')
        f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(f,'rb') as h:b=h.read(MAX_DATEI+1)
        if len(b)>MAX_DATEI:raise Fehler(str(n)[:80]+' ist zu groß.')
        if b'\0' in b[:4000]:raise Fehler(str(n)[:80]+' ist keine Textdatei.')
        return b.decode('utf8','replace')
    def schreib(s,n,t):
        p=s.pfad(n)
        if len(t.encode())>MAX_DATEI:raise Fehler(str(n)[:80]+' ist zu groß.')
        if p.is_dir():raise Fehler(str(n)[:80]+' ist ein Ordner.')
        if not p.exists() and len(s.dateien())>=MAX_ZAHL:raise Fehler('Das Projekt hat schon zu viele Dateien.')
        p.parent.mkdir(parents=True,exist_ok=True);t_=p.with_name('.'+p.name+'.neu');f=os.open(t_,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o644)
        with os.fdopen(f,'wb') as h:h.write((t.rstrip('\n')+'\n').encode())
        os.replace(t_,p)
    def klang(s,n,text):
        """Musik oder ein Geräusch als WAV ablegen, der Text daneben, damit Qwen es später ändern kann."""
        n=str(n).strip();n=n if n.lower().endswith('.wav') else re.sub(r'\.(ogg|mp3|flac)$','',n,flags=re.I)+'.wav';p=s.pfad(n);b,x=klang(text);s.schreib(n+'.txt',text);t=p.with_name('.'+p.name+'.neu');t.write_bytes(b);os.replace(t,p);return n,x
    def loesche(s,n):
        p=s.pfad(n)
        if not p.is_file():raise Fehler(str(n)[:80]+' gibt es nicht.')
        p.unlink()
    def sichere(s):
        """Stand vor einem Auftrag festhalten. Kopiert wird nur, was ein Programmtext sein kann."""
        s.s.mkdir(parents=True,exist_ok=True);alt=sorted(int(p.name) for p in s.s.iterdir() if p.name.isdigit());n=(alt[-1] if alt else 0)+1;z=s.s/str(n);z.mkdir()
        for f,g in s.dateien():
            if g<=5_000_000:(z/f).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(s.w/f,z/f,follow_symlinks=False)
        for x in alt[:max(0,len(alt)+1-MAX_STAENDE)]:shutil.rmtree(s.s/str(x),ignore_errors=True)
        return n
    def zurueck(s,n):
        z=s.s/str(int(n))
        if not z.is_dir():raise Fehler('Diesen Stand gibt es nicht mehr.')
        s.sichere();(s.b/'proben.json').unlink(missing_ok=True);soll={str(p.relative_to(z)) for p in z.rglob('*') if p.is_file()}
        for f,g in s.dateien():
            if f not in soll and g<=5_000_000:s.pfad(f).unlink()
        for f in soll:p=s.pfad(f);p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(z/f,p)
    def art(s):
        if (s.w/'project.godot').is_file():return 'godot'
        e={Path(f).suffix.lower() for f,_ in s.dateien()};return 'arduino' if '.ino' in e else 'python' if '.py' in e else 'c' if e&{'.c','.cpp','.cc'} else ''
    def pruefe(s,brett='arduino:avr:micro',abbruch=lambda:False):
        """Liefert (True, False oder None wenn es nichts zu prüfen gibt, kurze Überschrift, Ausgabe)."""
        a=s.art()
        if a=='arduino':return s.arduino(brett if brett.startswith('arduino') else 'arduino:avr:micro',abbruch)
        if a=='godot':return s.godot(abbruch)
        if a=='python':
            l=[f for f,_ in s.dateien() if f.endswith('.py')];rc,t=kasten(['python3','-c','import sys\nz=0\nfor f in sys.argv[1:]:\n try:compile(open(f,encoding="utf8").read(),f,"exec")\n except (SyntaxError,ValueError) as e:z=1;print(f"{f}:{getattr(e,\'lineno\',0)}: {e}")\nsys.exit(z)',*l],lese=[(s.w,'/projekt')],zeit=30,abbruch=abbruch);return rc==0,'Python-Syntax in Ordnung' if rc==0 else 'Python-Syntaxfehler',t
        if a=='c':
            cc=next((x for x in ('g++','clang++') if shutil.which(x)),'')
            if not cc:return None,'Kein C-Compiler auf diesem PC, nichts geprüft',''
            l=[f for f,_ in s.dateien() if Path(f).suffix in ('.c','.cpp','.cc')];rc,t=kasten([cc,'-fsyntax-only','-Wall',*l],lese=[(s.w,'/projekt')],zeit=60,abbruch=abbruch);return rc==0,'C++ lässt sich übersetzen' if rc==0 else 'C++ lässt sich nicht übersetzen',t
        return None,'Hier gibt es nichts, was ich automatisch prüfen kann',''
    def skizzen(s):
        d={}
        for f,_ in s.dateien():
            if f.endswith('.ino'):d.setdefault(str(Path(f).parent),[]).append(f)
        out=[]
        for o,l in sorted(d.items()):                                     # die Hauptdatei heißt wie der Ordner oder enthält setup()
            l.sort(key=lambda f:(Path(f).stem!=(Path(o).name if o!='.' else s.w.name),'setup' not in s.lies(f),f));out.append((o,Path(l[0]).stem))
        return out[:6]
    def leer(s,n,k):f=s.b/n;f.write_text(json.dumps({k:[]}));return f         # fehlt das Verzeichnis, will arduino-cli es aus dem Internet holen
    def arduino(s,brett,abbruch):
        cli=finde_cli()
        if not cli:raise Fehler('Auf diesem PC finde ich arduino-cli nicht, darum kann ich das Arduino-Programm nicht übersetzen.')
        d,b=finde_daten(cli)
        if not d:raise Fehler('Ich finde die installierten Arduino-Boards nicht.')
        if brett not in BRETTER:raise Fehler('Dieses Board kenne ich nicht.')
        s.b.mkdir(parents=True,exist_ok=True);kopf=[];aus=[];gut=True;k=s.b/'config.yaml';k.write_text(json.dumps(dict(directories=dict(data='/arduino/daten',user='/arduino/eigene',downloads='/tmp/laden'),updater=dict(enable_notification=False),metrics=dict(enabled=False))))
        for o,name in s.skizzen():
            if not re.fullmatch(r'[\w][\w .-]{0,62}',name):raise Fehler('Arduino mag diesen Dateinamen nicht: '+name)
            bau=s.b/re.sub(r'\W','_',o+'_'+name+'_'+brett);bau.mkdir(exist_ok=True);ziel='/projekt/'+name
            lese=[(s.w/o,ziel),(cli,'/arduino/cli'),*[(x,'/arduino/daten/'+x.name) for x in sorted(d.iterdir()) if x.name=='packages' or x.name.endswith('.json')],(k,'/arduino/config.yaml')]+([(b/'libraries','/arduino/eigene/libraries')] if b else [])+[(s.leer(x,y),'/arduino/daten/'+x) for x,y in (('package_index.json','packages'),('library_index.json','libraries')) if not (d/x).exists()]
            rc,t=kasten(['/arduino/cli','compile','--config-file','/arduino/config.yaml','--fqbn',brett,'--build-path','/bau','--warnings','default','--no-color',ziel],bind=[(bau,'/bau')],lese=lese,wo='/projekt',zeit=240,abbruch=abbruch)
            t=t.replace(ziel+'/','').replace('/arduino/eigene/libraries/','Bibliothek ').replace('/arduino/daten/','');t=re.sub(r'(?m)^(?:Error initializing instance|Downloading index|Fehler beim Initialisieren).*\n?','',t);t=re.sub(r'(?m)^(?:Used library|Used platform|Benutzte).*(?:\n.+)*','',t).strip() if rc==0 else t.strip()
            m=re.search(r'(\d+)\D+\((\d+)%\)[^\n]*(?:program storage|Programmspeicher)',t);r=re.search(r'(\d+)\D+\((\d+)%\)[^\n]*(?:dynamic memory|Arbeitsspeicher|dynamischen Speicher)',t)
            if rc is None:raise Fehler('Das Übersetzen hat zu lange gedauert.')
            gut=gut and rc==0;kopf.append(name+(': übersetzt für '+BRETTER[brett]+(', Speicher zu '+m[2]+' % belegt' if m else '')+(', Arbeitsspeicher '+r[2]+' %' if r else '') if rc==0 else ': lässt sich nicht übersetzen'));aus.append(t)
        return gut,'; '.join(kopf),'\n\n'.join(aus)
    # ------------------------------------------------ Godot: geprüft wird an einer Kopie, damit der Ordner sauber bleibt
    def kopie(s):
        z=s.b/'godot';z.mkdir(parents=True,exist_ok=True);da=set()
        for o,ds,fs in os.walk(s.w,followlinks=False):
            ds[:]=[d for d in ds if d not in AUS and not os.path.islink(os.path.join(o,d))]
            for f in fs:
                p=Path(o)/f;r=p.relative_to(s.w);q=z/r
                if p.is_symlink() or not p.is_file():continue
                da.add(str(r));st=p.stat()
                if not q.exists() or q.stat().st_mtime_ns!=st.st_mtime_ns or q.stat().st_size!=st.st_size:q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,q);os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns))
        for o,ds,fs in os.walk(z):
            ds[:]=[d for d in ds if d!='.godot']
            for f in fs:
                r=str((Path(o)/f).relative_to(z))
                if r not in da and not f.endswith(('.uid','.import')) and not (r.startswith('modelle/') and f.endswith(('.png','.jpg'))):(Path(o)/f).unlink()   # .png: Texturen, die Godot aus den Modellen holt
        return z
    def godot(s,abbruch=lambda:False):
        g=finde_godot()
        if not g:raise Fehler('Godot ist noch nicht eingerichtet. Das geht unter „Code“ mit einem Klick')
        z=s.kopie();p=(z/'project.godot');t=p.read_text('utf8','replace');(z/'_pruefer.gd').write_text(PRUEFER);zeile='_Pruefer="*res://_pruefer.gd"\n'
        p.write_text(re.sub(r'(?m)^\[autoload\][ \t]*$',lambda m:m[0]+'\n'+zeile,t,count=1) if re.search(r'(?m)^\[autoload\][ \t]*$',t) else t.rstrip()+'\n\n[autoload]\n'+zeile)
        lese=[(g,'/godot')]+([('/etc/fonts','/etc/fonts')] if os.path.isdir('/etc/fonts') else []);lauf=lambda zeit,*a:kasten(['/godot','--headless','--path','/projekt',*a],bind=[(z,'/projekt')],lese=lese,zeit=zeit,abbruch=abbruch)
        rc,a=lauf(150,'--import');rc2,b=(None,'') if abbruch() else lauf(90,'--fixed-fps','60','--quit-after','40000')
        b=re.sub(r'\x1b\[[0-9;]*m','',b);a=re.sub(r'\x1b\[[0-9;]*m','',a);f=fehlerzeilen(b)
        if not f:f=[x for x in fehlerzeilen(a) if 'SCRIPT ERROR' in x or 'Parse' in x or 'res://' in x]
        sonst='\n'.join(x for x in b.split('\n') if x.strip() and not x.startswith('Godot Engine') and not re.match(r'\s+(at:|GDScript backtrace|\[\d)|(SCRIPT |USER )?(ERROR|WARNING)',x))[:1500]
        m=re.search(r'PRUEFER FERTIG (\d+) (\d+)',b);sonst=re.sub(r'(?m)^(PRUEFER|PROBE ).*\n?','',sonst).strip()
        if (z/'haupt.gd').is_file() and '# Hauptszene. Alles Weitere wird hier im Code aufgebaut.' in (h:=(z/'haupt.gd').read_text('utf8','replace')) and len(h)<500:sonst=('AUFFÄLLIG: haupt.gd ist noch die leere Vorlage, vom Spiel ist nichts zu sehen\n'+sonst).strip()
        if f:return False,'Das Spiel hat Fehler',('\n'.join(f)[:9000]+('\n\nAusgabe vom Spiel:\n'+sonst if sonst else ''))
        fehlen=s.fehlende()
        if fehlen:return False,'Dateien fehlen, die das Spiel laden will','\n'.join(fehlen[:20])+'\nHol oder erzeuge sie, oder nimm die Zeile heraus. Ein stiller Ersatz im Code zählt nicht als fertig.'
        proben=re.findall(r'(?m)^PROBE (probe_\w+): (.*)$',b);schlecht=[a+': '+x for a,x in proben if x!='gut'];begonnen=re.findall(r'(?m)^PROBE BEGINNT (\w+)',b)
        if rc2 is None and not abbruch():return False,'Das Spiel oder eine Probe hängt','Nach 90 Sekunden war es noch nicht fertig'+(', zuletzt lief '+begonnen[-1] if begonnen else '')+'. Such nach einer Schleife ohne Ende oder nach einem await, das nie kommt.'
        if not m:return False,'Das Spiel beendet sich gleich wieder','Es lief nicht bis zum Ende der Probe (Rückgabewert '+str(rc2)+').\n'+sonst
        fehlt,weg,anders=s.probenbuch([a for a,x in proben if x=='gut'],{a for a,x in proben if x!='gut'})
        sonst='\n'.join(x for x in (anders and 'GEÄNDERTE PROBEN: '+', '.join(anders)+'. Vorher schlugen sie fehl, dann hast du die Probe selbst geändert. Prüf, ob wirklich das Spiel stimmt und nicht nur die Probe milder geworden ist.',sonst) if x)
        if schlecht:return False,'%d von %d Proben schlagen fehl'%(len(schlecht),len(proben)),'\n'.join(schlecht)[:6000]+('\nDiese Proben waren schon einmal gut, deine letzten Änderungen haben dort etwas kaputt gemacht: '+', '.join(weg)+'. Behebe es im Spiel, nicht in der Probe.' if weg else '')+('\n\nAusgabe vom Spiel:\n'+sonst if sonst else '')
        if fehlt:return False,'%d Proben sind verschwunden'%len(fehlt) if len(fehlt)>1 else 'Eine Probe ist verschwunden','Diese Proben gab es schon und sie waren gut, jetzt fehlen sie: '+', '.join(fehlt)+'. Schreib sie wieder in proben.gd. Nur wenn es diesen Teil im Spiel nicht mehr geben soll oder die Probe bloß anders heißt, lass es so und schick einen Block ```pruefe .'
        return True,'Das Spiel startet und lief 20 Sekunden mit Probeklicks ohne Fehler'+(', alle %d Proben gut'%len(proben) if proben else '')+(', davon %d nachträglich geändert'%len(anders) if anders else ''),sonst
    def fotografiere(s,abbruch=lambda:False):
        """Das Spiel auf einem unsichtbaren Bildschirm laufen lassen und Fotos machen. Liefert [(Datei, Titel, Auffälligkeit)] und die Fehlerzeilen."""
        g=finde_godot();art=finde_schirm()
        if not g:raise Fehler('Godot ist noch nicht eingerichtet')
        if not art:raise Fehler('Auf diesem PC fehlt ein unsichtbarer Bildschirm für Fotos')
        z=s.kopie();p=z/'project.godot';t=p.read_text('utf8','replace');(z/'_fotograf.gd').write_text(FOTOGRAF);zeile='_Fotograf="*res://_fotograf.gd"\n'
        p.write_text(re.sub(r'(?m)^\[autoload\][ \t]*$',lambda m:m[0]+'\n'+zeile,t,count=1) if re.search(r'(?m)^\[autoload\][ \t]*$',t) else t.rstrip()+'\n\n[autoload]\n'+zeile)
        o=s.b/'fotos';n=s.b/'fotos.neu';shutil.rmtree(n,ignore_errors=True);n.mkdir(parents=True);lese=[(g,'/godot')]+([('/etc/fonts','/etc/fonts')] if os.path.isdir('/etc/fonts') else [])
        kasten(['/godot','--headless','--path','/projekt','--import'],bind=[(z,'/projekt')],lese=lese,zeit=150,abbruch=abbruch)
        rc,b=kasten(['sh','-c',SCHIRME[art]],bind=[(z,'/projekt'),(n,'/fotos')],lese=lese+[(x,x) for x in ('/etc/glvnd','/etc/xdg') if os.path.isdir(x)],zeit=100,abbruch=abbruch,cpu=900);b=re.sub(r'\x1b\[[0-9;]*m','',b);l=[];o.mkdir(exist_ok=True);zeit=time.strftime('%d%H%M%S')
        for a,hell,bunt,gleich,titel in re.findall(r'(?m)^FOTO (\d+) (\d+) (\d+) (\d+) (.*)$',b):
            f=n/(a+'.png')
            if f.is_symlink() or not f.is_file() or not 100<f.stat().st_size<8_000_000:continue
            q=o/(zeit+'-'+a+'.png');os.replace(f,q);l.append((q.name,titel.strip()[:60],'genau gleich wie das Foto davor' if gleich=='1' else 'fast ganz schwarz, man erkennt nichts' if int(hell)<6 else 'fast einfarbig, vermutlich ist nichts zu sehen' if int(bunt)<2 else ''))
        shutil.rmtree(n,ignore_errors=True)
        for x in sorted(o.iterdir())[:-60]:x.unlink()
        if not l and not abbruch():raise Fehler('Die Fotos vom Spiel haben nicht geklappt'+(': '+kuerze(b.strip(),400) if b.strip() else ''))
        return l,[x for x in fehlerzeilen(b) if 'res://' in x and '_fotograf' not in x]
    def foto(s,n):
        f=s.b/'fotos'/n
        if not re.fullmatch(r'\d{8}-\d{1,2}\.png',n) or f.is_symlink() or not f.is_file():raise Fehler('Dieses Foto gibt es nicht mehr.')
        return f.read_bytes()
    def fehlende(s):
        """Im Code genannte Modelle, Töne und Bilder, die es im Ordner nicht gibt. Fehlt ein Modell, merkt das sonst niemand, wenn der Code still einen Kasten nimmt."""
        da={f for f,_ in s.dateien()};out=[]
        for f in sorted(da):
            if not f.endswith('.gd'):continue
            try:t=re.sub(r'(?m)^\s*#.*$','',s.lies(f))
            except Fehler:continue
            for n in dict.fromkeys(re.findall(r'["\']res://([^"\'%{}]+\.(?:glb|gltf|wav|ogg|mp3|png|jpg|webp|svg|tscn|tres|gd|gdshader))["\']',t)):
                if n not in da and n!='proben.gd':out.append(f+' lädt res://'+n+', die Datei gibt es nicht'+(', hol sie mit dem Block hole' if n.startswith('modelle/') else ''))
            if re.search(r'["\']res://modelle/',t) and not any(x.startswith('modelle/') and x.endswith('.glb') for x in da) and not any(x.startswith(f+' ') for x in out):out.append(f+' lädt Modelle aus res://modelle/, aber dort liegt keins. Hol sie mit dem Block hole')
        return out
    def probenbuch(s,gut,schlecht):
        """Merkt sich, welche Proben schon einmal gut waren und wie sie aussahen. Liefert (still verschwundene, früher gute und jetzt schlechte, nach einem Fehlschlag geänderte)."""
        f=s.b/'proben.json';q=s.w/'proben.gd'
        try:b=json.loads(f.read_text('utf8'))
        except (OSError,ValueError):b={}
        t=q.read_text('utf8','replace') if q.is_file() and not q.is_symlink() else '';wie={m[1]:hashlib.sha256(re.sub(r'#.*|\s+','',m[0]).encode()).hexdigest()[:16] for m in re.finditer(r'(?ms)^func (probe_\w+).*?(?=^\S|\Z)',t)}
        war=b.get('gut',{});rot=b.get('rot',{});anders=[x for x in gut if x in rot and rot[x]!=wie.get(x)];weg=[x for x in war if x in schlecht]
        fehlt=[x for x in war if x not in gut and x not in schlecht];neu=[x for x in fehlt if x not in b.get('vermisst',[])] if not schlecht else []
        behalten=fehlt if neu or schlecht else []                        # beim zweiten Mal ohne sie war es Absicht
        s.b.mkdir(parents=True,exist_ok=True);f.write_text(json.dumps(dict(gut={x:1 for x in [*gut,*weg,*behalten]},rot={x:rot.get(x) or wie.get(x,'') for x in schlecht},vermisst=behalten if neu else b.get('vermisst',[]) if schlecht else [])))
        return (behalten if neu else []),weg,anders
    def spiele(s,ausgabe):
        """Das Spiel sichtbar starten. Es bekommt Bild, Ton und Tasten, sonst nichts: kein Internet, keine fremden Dateien."""
        g=finde_godot();bw=finde_bwrap();lz=os.environ.get('XDG_RUNTIME_DIR') or '/run/user/%d'%os.getuid();w=os.environ.get('WAYLAND_DISPLAY') or 'wayland-0'
        if not g:raise Fehler('Godot ist noch nicht eingerichtet.')
        if not bw:raise Fehler('Auf diesem PC fehlt bwrap. Ohne Abschottung starte ich nichts.')
        if not (Path(lz)/w).exists():raise Fehler('Ich finde den Bildschirm nicht.')
        z=s.kopie();heim=s.b/'heim';heim.mkdir(exist_ok=True)
        a=[bw,'--unshare-all','--die-with-parent','--new-session','--clearenv','--cap-drop','ALL','--ro-bind','/usr','/usr']
        for x in ('/bin','/sbin','/lib','/lib64'):a+=['--symlink',os.readlink(x),x] if os.path.islink(x) else ['--ro-bind-try',x,x]
        for x in ('/etc/ld.so.cache','/etc/alternatives','/etc/localtime','/etc/fonts','/etc/vulkan','/etc/glvnd','/etc/egl','/etc/drirc','/sys/dev/char','/sys/devices','/sys/class/drm','/sys/bus/pci'):a+=['--ro-bind-try',x,x]
        a+=['--proc','/proc','--dev','/dev','--dev-bind-try','/dev/dri','/dev/dri']
        for x in sorted(glob.glob('/dev/nvidia*')):a+=['--dev-bind-try',x,x]
        a+=['--tmpfs','/tmp','--dir','/lz','--setenv','XDG_RUNTIME_DIR','/lz','--setenv','WAYLAND_DISPLAY','wayland-0','--setenv','PATH','/usr/bin','--setenv','LANG','C.UTF-8','--setenv','HOME','/heim','--setenv','PULSE_SERVER','unix:/lz/pulse','--ro-bind',str(Path(lz)/w),'/lz/wayland-0','--ro-bind-try',lz+'/pulse/native','/lz/pulse','--ro-bind',g,'/godot','--bind',str(heim),'/heim','--bind',str(z),'/projekt','--chdir','/projekt']
        return sp.Popen(a+['--','/godot','--path','/projekt','--display-driver','wayland'],stdin=sp.DEVNULL,stdout=ausgabe,stderr=ausgabe,start_new_session=True)
    def starte(s,befehl,abbruch=lambda:False,zeit=20):
        """Befehl im Projektordner, geschrieben werden darf nur dort."""
        rc,t=kasten(['sh','-c',befehl],bind=[(s.w,'/projekt')],zeit=zeit,abbruch=abbruch);return rc,t

# ---------------------------------------------------------------- Was Qwen schreibt
PROG=dict(gdscript=('gd',),gd=('gd',),cpp=('ino','cpp','h','hpp'),c=('c','h'),arduino=('ino','h'),ino=('ino',),python=('py',),py=('py',),gdshader=('gdshader',),tscn=('tscn',))
def bloecke(t):
    """Zerlegt eine Antwort in Text und Taten. Liefert (Text, [(art, name, inhalt)], abgeschnitten)."""
    z=t.replace('\r\n','\n').split('\n');i=0;text=[];l=[];offen=False
    while i<len(z):
        m=re.match(r'\s{0,3}(`{3,})\s*([\w+#-]*)\s*(.*)$',z[i])
        if not m:text.append(z[i]);i+=1;continue
        j=i+1;tief=0
        while j<len(z):
            k=re.match(r'\s{0,3}(`{3,})\s*([\w+#-]*)',z[j])
            if k and len(k[1])>=len(m[1]):
                if k[2]:tief+=1                                          # Codeblock in einer Anleitung
                elif tief and re.search(r'\.(md|txt)\b',m[3]):tief-=1
                else:break
            j+=1
        c='\n'.join(z[i+1:j]);offen=j>=len(z);art=m[2].lower();n=re.search(r'datei\s*=\s*["\']?([^"\'\n]+)',m[3]);n=n[1].strip() if n else ''
        if not n and art in PROG and not offen:
            vor=next((x for x in reversed(text[-3:]) if x.strip()),'');e=i+1<j and re.match(r'\s*(?:#|//|;|/\*|<!--)+\s*(?:datei\w*\s*[:=]\s*)?(?:res://)?([\w./ -]{1,80}\.\w{1,10})\s*(?:\*/|-->)?\s*$',z[i+1],re.I);v=re.findall(r'(?:res://)?([\w./-]{1,80}\.(?:'+'|'.join(PROG[art])+r'))\b',vor)
            if e and e[1].rsplit('.',1)[1].lower() in PROG[art]:n=e[1].strip()
            elif len(set(v))==1:n=v[0]                                   # der Name steht direkt über dem Block
        if offen and (n or art in ('starte','aenderung') or art in PROG and j-i>12):break
        if art in ('musik','klang','geraeusch','geräusch'):l.append(('klang',n,c)) if n else text.extend(z[i:j+1])
        elif art=='bild':l.append(('bild',n,c)) if n else text.extend(z[i:j+1])
        elif art in ('aenderung','änderung') and n:l.append(('aendern',n,c))
        elif n:l.append(('datei',n,c))
        elif art in ('lies','loesche','lösche'):l+=[('lies' if art=='lies' else 'loesche',x.strip(),'') for x in c.split('\n') if x.strip()]
        elif art=='starte' and c.strip():l.append(('starte','',c.strip()))
        elif art in ('modelle','modell','hole') and c.strip():l.append(('hole' if art=='hole' else 'modelle','',c.strip()[:600]))
        elif art in ('foto','fotos'):l.append(('foto','',''))
        elif art in ('pruefe','prüfe'):l.append(('pruefe','',''))
        elif art=='benenne':l+=[('benenne',m_[2].strip(),m_[1]) for m_ in re.finditer(r'(?m)^\s*(?:Block\s*)?(\d+)\s*[:=.)-]?\s*(\S.*)$',c)]
        elif art in PROG and len([x for x in c.split('\n') if x.strip()])>=12:l.append(('ohne',art,c))
        else:text+=z[i:j+1]
        offen=False;i=j+1
    return re.sub(r'\n{3,}','\n\n','\n'.join(text)).strip(),l,offen
def aendere(alt,c):
    """Stellen ersetzen. Jede muss genau einmal vorkommen, Leerzeichen am Zeilenende zählen nicht."""
    l=re.findall(r'<{5,}[^\n]*\n(.*?)\n?={5,}[^\n]*\n(.*?)\n?>{5,}[^\n]*',c+'\n',re.S)
    if not l:raise Fehler('In der Änderung fehlen die Zeilen <<<<<<< SEARCH, ======= und >>>>>>> REPLACE.')
    for a,b in l:
        n=alt.count(a) if a.strip() else 0
        if n==1:alt=alt.replace(a,b);continue
        if n>1:raise Fehler('Diese Stelle kommt %d-mal vor, nimm mehr Zeilen davor und danach dazu:\n%s'%(n,a[:300]))
        z=alt.split('\n');s=[x.rstrip() for x in a.split('\n')];t=[x.rstrip() for x in z];k=[i for i in range(len(t)-len(s)+1) if t[i:i+len(s)]==s] if a.strip() else []
        if len(k)!=1:raise Fehler('Diese Stelle steht so nicht in der Datei:\n'+a[:300])
        z[k[0]:k[0]+len(s)]=b.split('\n');alt='\n'.join(z)
    return alt

# ---------------------------------------------------------------- Musik und Geräusche: klangbau.js rechnet sie aus, ohne Internet und ohne fremde Aufnahmen
def finde_node():
    """Die App bringt mit Electron ein Node mit. Den Ort schreibt sie bei jedem Start neu auf."""
    try:x=Path(os.environ.get('PILOT_NODE') or '/gibt/es/nicht').read_text('utf8').strip()
    except (OSError,UnicodeDecodeError):x=''
    return x if x and os.access(x,os.X_OK) else shutil.which('node') or ''
def klang(text):
    """Liefert (WAV, dict mit sekunden, schleife, warnung)."""
    n=finde_node()
    if not n:raise Fehler('Zum Ausrechnen von Klängen fehlt ein Teil der App. Starte Pilot Qwen neu')
    try:p=sp.run([n,str(Path(__file__).resolve().parent/'klangbau.js')],input=text.encode(),capture_output=True,timeout=90,env=dict(PATH='/usr/bin:/bin',ELECTRON_RUN_AS_NODE='1'))
    except (OSError,sp.TimeoutExpired):raise Fehler('Der Klang ließ sich nicht ausrechnen.')
    try:x=json.loads(p.stderr.decode('utf8','replace').strip().split('\n')[-1])
    except ValueError:x={}
    if p.returncode or p.stdout[:4]!=b'RIFF':raise Fehler(x.get('fehler') or 'Der Klang ließ sich nicht ausrechnen.')
    return p.stdout,x

# ---------------------------------------------------------------- Godot
GODOT='4.8';GODOT_URL='https://github.com/godotengine/godot-builds/releases/download/4.8-stable/Godot_v4.8-stable_linux.x86_64.zip'
GODOT_SUMME='3b56f9fe8f0ea24c9af9ed820d6f7897664aef4aa0fba5fa8cfc2ed6022782bba1a7a1ca69b940e680b0e942b3e154c651db1609c9eb9c96f31f2fad8352193b'
WERKZEUGE=[Path.home()/'.local/share/Pilot-Qwen/werkzeuge'];LADEN=dict(laeuft=False,prozent=0,fehler='')
def finde_godot():
    l=[os.environ.get('PILOT_GODOT',''),str(WERKZEUGE[0]/('godot-'+GODOT)/'godot')];return next((os.path.realpath(x) for x in l if x and os.path.isfile(x) and os.access(x,os.X_OK)),'')
def hole_godot():
    """Die amtliche Fassung laden, Prüfsumme vergleichen, auspacken. Ohne passende Prüfsumme kommt nichts auf die Platte."""
    LADEN.update(laeuft=True,prozent=0,fehler='')
    try:
        b=io.BytesIO();h=hashlib.sha512()
        with urllib.request.urlopen(GODOT_URL,timeout=60) as r:
            n=int(r.headers.get('Content-Length') or 67_000_000)
            while x:=r.read(1<<20):
                b.write(x);h.update(x);LADEN['prozent']=min(99,round(b.tell()*100/n))
                if b.tell()>200_000_000:raise Fehler('Die Datei ist viel zu groß.')
        if h.hexdigest()!=GODOT_SUMME:raise Fehler('Die Prüfsumme stimmt nicht, ich habe nichts installiert.')
        z=WERKZEUGE[0]/('godot-'+GODOT);z.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(b) as q:
            with q.open(q.namelist()[0]) as a,open(z/'neu','wb') as f:shutil.copyfileobj(a,f)
        os.chmod(z/'neu',0o755);os.replace(z/'neu',z/'godot')
    except (OSError,ValueError,Fehler,zipfile.BadZipFile) as ex:LADEN['fehler']=str(ex) if isinstance(ex,Fehler) else 'Godot ließ sich nicht laden: '+str(ex)[:150]
    finally:LADEN['laeuft']=False
GODOT_BILD='/godot --path /projekt --display-driver %s --rendering-method gl_compatibility --rendering-driver opengl3 --audio-driver Dummy --resolution 960x540 --fixed-fps 30 --disable-vsync'
SCHIRME=dict(xvfb='export LIBGL_ALWAYS_SOFTWARE=1 DISPLAY=:7; mkdir -p /tmp/.X11-unix; Xvfb :7 -screen 0 960x540x24 -nolisten tcp >/dev/null 2>&1 & for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do [ -e /tmp/.X11-unix/X7 ] && break; sleep .1; done; exec '+GODOT_BILD%'x11',
    kwin='export LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe LP_NUM_THREADS=6 __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json XDG_RUNTIME_DIR=/tmp/lz; mkdir -p -m 700 /tmp/lz; mkdir -p /tmp/.X11-unix; echo "spieler:x:$(id -u):$(id -g)::/tmp/heim:/bin/sh" > /etc/passwd; printf "#!/bin/sh\\nexec '+GODOT_BILD%'wayland'+' --fullscreen\\n" > /tmp/los.sh; chmod 755 /tmp/los.sh; exec kwin_wayland --virtual --width 960 --height 540 --no-lockscreen --no-global-shortcuts --no-kactivities -s wl-foto --exit-with-session /tmp/los.sh')   # kein Fenster auf dem echten Bildschirm, keine Grafikkarte, kein Ton
def finde_schirm():return 'xvfb' if shutil.which('Xvfb') else 'kwin' if shutil.which('kwin_wayland') else ''
FOTOGRAF='''extends Node
# Fotografiert das laufende Spiel. Gehört zur Prüfung der App, nicht zum Spiel.
var nr := 0
var alt := PackedByteArray()
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_los()
func _warte(n: int) -> void:
	for i in n:
		await get_tree().process_frame
func _foto(titel: String) -> void:
	await RenderingServer.frame_post_draw
	var b: Image = get_viewport().get_texture().get_image()
	nr += 1
	b.save_png("/fotos/%d.png" % nr)
	b.resize(96, 54, Image.INTERPOLATE_BILINEAR)
	b.convert(Image.FORMAT_RGB8)
	var d := b.get_data()
	var summe := 0
	var farben := {}
	for i in range(0, d.size(), 3):
		summe += maxi(d[i], maxi(d[i + 1], d[i + 2]))
		farben[(d[i] >> 3) << 10 | (d[i + 1] >> 3) << 5 | (d[i + 2] >> 3)] = true
	print("FOTO ", nr, " ", summe / (d.size() / 3), " ", farben.size(), " ", 1 if d == alt else 0, " ", titel)
	alt = d
func _knopf(k: Node) -> Button:
	if k is Button and k.is_visible_in_tree() and not k.disabled:
		var t: String = k.text.to_lower()
		for w in ["start", "spiel", "neu", "los", "play", "beginn"]:
			if w in t and not "ende" in t:
				return k
	for c in k.get_children():
		var r := _knopf(c)
		if r:
			return r
	return null
func _los() -> void:
	await _warte(45)
	await _foto("gleich nach dem Öffnen")
	var k := _knopf(get_tree().root)
	if k:
		k.pressed.emit()
		await _warte(45)
		await _foto("nach dem Knopf „%s“" % k.text if is_instance_valid(k) else "nach dem Start")
	await _warte(180)
	await _foto("6 Sekunden später")
	if ResourceLoader.exists("res://proben.gd"):
		for m in (load("res://proben.gd") as Script).get_script_method_list():
			if not str(m.name).begins_with("bild_") or nr >= 9:
				continue
			get_tree().paused = false
			Engine.time_scale = 1.0
			get_tree().reload_current_scene()
			await _warte(5)
			var p: Node = load("res://proben.gd").new()
			get_tree().root.add_child(p)
			await p.call(m.name)
			await _warte(3)
			await _foto(str(m.name).trim_prefix("bild_").replace("_", " "))
			p.queue_free()
	get_tree().quit()
'''
def fehlerzeilen(t):
    """Fehler von Godot mit ihrer Stelle, jeder nur einmal. Bekannte harmlose Meldungen ohne Bildschirm und Ton zählen nicht."""
    z=t.split('\n');out=[];i=0
    while i<len(z):
        if re.match(r'\s*(SCRIPT ERROR|USER ERROR|ERROR|USER SCRIPT ERROR)\b',z[i]):
            j=i+1
            while j<len(z) and re.match(r'\s{2,}\S',z[j]):j+=1
            b='\n'.join(x.rstrip() for x in z[i:j]);i=j
            if re.search(r'leaked|still in use at exit|ObjectDB|audio driver|Audio|RID allocations|dummy|DisplayServer|not supported by the headless|Resources still',b):continue
            b=re.sub(r'\n\s+GDScript backtrace[^\n]*','',b)
            if b not in out:out.append(b)
        else:i+=1
    return out[:12]
PRUEFER='''extends Node
# Von Pilot Qwen: lädt alle Dateien und drückt Knöpfe und Tasten, damit Fehler auffallen. Nur in der Prüfkopie.
var n := 0
var z := RandomNumberGenerator.new()
var orte := {}
const TASTEN := [KEY_W, KEY_A, KEY_S, KEY_D, KEY_SPACE, KEY_E, KEY_F, KEY_Q, KEY_C, KEY_ENTER, KEY_TAB, KEY_1, KEY_2, KEY_3, KEY_UP, KEY_DOWN, KEY_LEFT, KEY_RIGHT, KEY_SHIFT]
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	z.seed = 7
	_lade.call_deferred("res://")
func _lade(o: String) -> void:
	for f in DirAccess.get_files_at(o):
		if f.get_extension() in ["gd", "tscn", "tres", "gdshader"] and not f.begins_with("_pruefer"):
			load(o.path_join(f))
	for d in DirAccess.get_directories_at(o):
		if not d.begins_with("."):
			_lade(o.path_join(d))
func _knoepfe(k: Node, l: Array) -> void:
	if k is BaseButton and k.is_visible_in_tree() and not k.disabled:
		l.append(k)
	for c in k.get_children():
		_knoepfe(c, l)
func _process(_d: float) -> void:
	n += 1
	if n > 60 and n % 20 == 0 and n < 1200:
		var t := InputEventKey.new()
		t.keycode = TASTEN[z.randi() % TASTEN.size()]
		t.physical_keycode = t.keycode
		t.pressed = true
		Input.parse_input_event(t)
		var u: InputEventKey = t.duplicate()
		u.pressed = false
		get_tree().create_timer(0.2).timeout.connect(func() -> void: Input.parse_input_event(u))
	if n > 90 and n % 7 == 0 and n < 1200:
		var b := InputEventMouseMotion.new()
		b.relative = Vector2(z.randf_range(-30.0, 30.0), z.randf_range(-20.0, 20.0))
		b.position = get_viewport().get_visible_rect().size * Vector2(z.randf(), z.randf())
		b.global_position = b.position
		Input.parse_input_event(b)
	if n % 100 == 0 and n < 1200:
		_merke_orte(get_tree().root)
	if n > 90 and n % 35 == 0 and n < 1200:
		var g := get_viewport().get_visible_rect().size
		var ort := Vector2(z.randf() * g.x, z.randf() * g.y)
		for an in [true, false]:
			var m := InputEventMouseButton.new()
			m.button_index = MOUSE_BUTTON_LEFT
			m.position = ort
			m.global_position = ort
			m.pressed = an
			Input.parse_input_event(m)
	if n > 120 and n % 150 == 0 and n < 1200:
		var l: Array = []
		_knoepfe(get_tree().root, l)
		var text := func(b: BaseButton) -> String: return b.text.to_lower() if b is Button else ""
		l = l.filter(func(b: BaseButton) -> bool: return not ("ende" in text.call(b) or "quit" in text.call(b) or "exit" in text.call(b) or "verlassen" in text.call(b)))
		if l.size() > 0:
			l[z.randi() % l.size()].pressed.emit()
	if n == 1200:
		_schluss()
func _merke_orte(k: Node) -> void:
	if k is CharacterBody3D or k is CharacterBody2D or k is RigidBody3D or k.is_in_group("gegner"):
		if k is Node3D or k is Node2D:
			var w := str(k.name)
			if not orte.has(w):
				orte[w] = [k.global_position, 0.0, 0]
			var e: Array = orte[w]
			if typeof(e[0]) == typeof(k.global_position):
				e[1] = maxf(e[1], e[0].distance_to(k.global_position))
				e[2] += 1
	for c in k.get_children():
		_merke_orte(c)
func _schluss() -> void:
	for w in orte:
		if orte[w][2] > 2 and orte[w][1] < 0.05:
			print("AUFFÄLLIG: ", w, " hat sich in der ganzen Zeit nicht bewegt")
	if ResourceLoader.exists("res://proben.gd"):
		get_tree().paused = false
		Engine.time_scale = 1.0
		for m in (load("res://proben.gd") as Script).get_script_method_list():
			if not str(m.name).begins_with("probe_"):
				continue
			get_tree().reload_current_scene()
			for i in 5:
				await get_tree().process_frame
			var p: Node = load("res://proben.gd").new()
			get_tree().root.add_child(p)
			print("PROBE BEGINNT ", m.name)
			var r: Variant = await p.call(m.name)
			print("PROBE ", m.name, ": ", "gut" if r is String and r == "" else "FEHLGESCHLAGEN, " + str(r))
			p.queue_free()
	print("PRUEFER FERTIG ", n, " ", get_tree().get_node_count())
	get_tree().quit()
'''
VORLAGE={'project.godot':'''config_version=5

[application]

config/name="NAME"
run/main_scene="res://haupt.tscn"
config/features=PackedStringArray("4.8", "GL Compatibility")

[display]

window/size/viewport_width=1280
window/size/viewport_height=720
window/stretch/mode="canvas_items"
window/stretch/aspect="expand"

[rendering]

renderer/rendering_method="gl_compatibility"
''',
'haupt.tscn':'''[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://haupt.gd" id="1"]

[node name="Haupt" type="Node"]
script = ExtResource("1")
''',
'haupt.gd':'''extends Node
# Hauptszene. Alles Weitere wird hier im Code aufgebaut.

func _ready() -> void:
	var text := Label.new()
	text.text = "NAME"
	text.add_theme_font_size_override("font_size", 64)
	text.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	add_child(text)
''',
'klang.gd':'''class_name Klang
extends RefCounted
# Erzeugt Geräusche ohne Tondateien, zum Beispiel: Klang.spiele(self, Klang.ton(220.0, 0.4))
const RATE := 22050

static func _wav(w: PackedFloat32Array, schleife: bool) -> AudioStreamWAV:
	var b := PackedByteArray()
	b.resize(w.size() * 2)
	for i in w.size():
		b.encode_s16(i * 2, int(clampf(w[i], -1.0, 1.0) * 32000.0))
	var s := AudioStreamWAV.new()
	s.format = AudioStreamWAV.FORMAT_16_BITS
	s.mix_rate = RATE
	s.data = b
	if schleife:
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = w.size()
	return s

## Ton mit Ausklingen. ziel: Tonhöhe am Ende (0 heißt gleichbleibend).
static func ton(hz: float, sekunden: float, laut := 0.5, ziel := 0.0) -> AudioStreamWAV:
	var w := PackedFloat32Array()
	w.resize(int(RATE * sekunden))
	var p := 0.0
	for i in w.size():
		var t := float(i) / w.size()
		p += TAU * lerpf(hz, ziel if ziel > 0.0 else hz, t) / RATE
		w[i] = sin(p) * laut * (1.0 - t) * minf(1.0, i / 200.0)
	return _wav(w, false)

## Rauschen, zum Beispiel Schritte, Türen, Funkstörung. dumpf: 0 hell bis 0.99 dumpf.
static func rauschen(sekunden: float, laut := 0.5, dumpf := 0.8, schleife := false) -> AudioStreamWAV:
	var w := PackedFloat32Array()
	w.resize(int(RATE * sekunden))
	var l := 0.0
	for i in w.size():
		l = lerpf(randf_range(-1.0, 1.0), l, dumpf)
		w[i] = l * laut * (1.0 + dumpf * 3.0) * (1.0 if schleife else 1.0 - float(i) / w.size())
	return _wav(w, schleife)

## Tiefes Brummen als Schleife für die Stimmung im Hintergrund.
static func brummen(hz := 55.0, laut := 0.3) -> AudioStreamWAV:
	var n := int(RATE * 2.0)
	var w := PackedFloat32Array()
	w.resize(n)
	var f := roundf(hz * 2.0) / 2.0
	for i in n:
		var t := float(i) / RATE
		w[i] = (sin(TAU * f * t) + 0.5 * sin(TAU * f * 2.0 * t) + 0.3 * sin(TAU * f * 3.0 * t)) * laut * (0.8 + 0.2 * sin(TAU * 0.5 * t)) / 1.8
	return _wav(w, true)

## Spielt einen Klang ab und räumt ihn danach weg. Gibt den Spieler zurück, damit man ihn anhalten kann.
static func spiele(wo: Node, s: AudioStream, db := 0.0) -> AudioStreamPlayer:
	var a := AudioStreamPlayer.new()
	a.stream = s
	a.volume_db = db
	wo.add_child(a)
	a.finished.connect(a.queue_free)
	a.play()
	return a
'''}
