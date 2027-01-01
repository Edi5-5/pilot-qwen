"""Pilot Qwen | Der eigene KI-Motor: startet und beendet llama.cpp (llama-server) selbst, ohne LM Studio.
Nach außen spricht er auf 127.0.0.1 die Sprache, die App und Werkstatt schon kennen. Es wird nichts mitgeschrieben."""
import ctypes,hashlib,http.client,json,os,queue,re,secrets,shutil,signal,socket,subprocess as sp,tarfile,threading,time,urllib.request
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
FASSUNG='b13865-cuda';QUELLE='https://github.com/ggml-org/llama.cpp/releases/download/b13865/'
PAKETE=[('llama-b13865-bin-ubuntu-cuda-13.5-x64.tar.gz','29170410eabd25af096e079289ad7e86a812a31ba7e827f55e3d24a3b616e340',229243408),
 ('cudart-llama-b13865-bin-ubuntu-cuda-13.5-x64.tar.gz','3af93e8af17937b3a15ebef73b111495e950554cd1504dc43487bb7634b5f532',444079985)]
def frei():
    """Freier Speicher der Grafikkarte in MiB, 0 heißt unbekannt."""
    try:return int(sp.run(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8).stdout.split()[0])
    except (OSError,ValueError,IndexError,sp.SubprocessError):return 0
def wege(moe,kontext,platz):
    """Der Reihe nach probiert, schnell zuerst. Gemessen auf einer 5060 Ti mit 16 GB: Alles außer dem Zwischenspeicher für die Experten braucht bei 32768 Kontext rund 6400 MiB samt Reserve, je weitere 32768 etwa 500 mehr."""
    grund=['--cache-ram','0','--checkpoint-min-step','512','--flash-attn','on','--cache-type-k','q8_0','--cache-type-v','q8_0']
    if not moe:return [grund+['--fit','on']]
    n=min(9000,(platz or 10500)-6400-max(0,kontext-32768)*500//32768-(400 if kontext>131072 else 0));basis=grund+['--cpu-moe','--ubatch-size','4096','--batch-size','4096']
    return [basis+['--moe-cache-mib',str(x)] for x in dict.fromkeys((n,n-1200,n-2800)) if x>=800]+[grund+['--cpu-moe']]
class Fehler(Exception):pass
def lader(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Pilot-Qwen'}),timeout=60)
def kerne():
    try:return len({(re.search(r'physical id\s*: (\d+)',b) or [0,0])[1]+'/'+re.search(r'core id\s*: (\d+)',b)[1] for b in Path('/proc/cpuinfo').read_text().split('\n\n') if 'core id' in b}) or 4
    except (OSError,TypeError):return 4
LIBC=ctypes.CDLL(None)
def mitsterben():LIBC.prctl(1,signal.SIGTERM)                          # stirbt der Dienst, geht auch die KI aus und gibt die Karte frei
def gguf(w):
    """Alle Modelldateien, auch hinter Verknüpfungen auf eine andere Platte. Jeder Ordner nur einmal."""
    l=[];war=set()
    for o,d,n in os.walk(w,followlinks=True):
        r=os.path.realpath(o)
        if r in war or len(war)>3000:d[:]=[];continue
        war.add(r);l+=[Path(o)/x for x in n if x.lower().endswith('.gguf')]
    return sorted(l)
class Motor:
    def __init__(s,ordner,protokoll,port=8134,wurzeln=None):
        s.o=Path(ordner);s.log=protokoll;s.port=port;s.wurzeln=wurzeln or [s.o.parent/'modelle',Path.home()/'.lmstudio/models',Path.home()/'.cache/lm-studio/models']
        s.l=threading.RLock();s.stand=dict(laedt=False,prozent=0,fehler='');s.p=None;s.innen=0;s.key='';s.modell=None;s.kontext=0;s.zeilen=[];s.q=queue.Queue();s.d=None;s.merk=(0,[]);s.halt=False;s.wecken=None
        threading.Thread(target=s.werft,daemon=True).start()
    # ---- Programm und Modelle
    def programm(s):return next((p for p in sorted((s.o/'programm').rglob('llama-server')) if p.is_file()),None)
    def bereit(s):
        try:return (s.o/'fertig.txt').read_text()==FASSUNG
        except OSError:return False
    def modelle(s):
        if time.time()-s.merk[0]<20:return s.merk[1]
        l=[]
        for w in s.wurzeln:
            for f in gguf(w):
                n=f.name.lower()
                if 'mmproj' in n or re.search(r'-0000[2-9]-of-|-000[1-9]\d-of-',n) or not f.exists():continue
                auge=next((x for x in sorted(f.parent.glob('*.gguf')) if 'mmproj' in x.name.lower()),None);kurz=re.sub(r'-(ud-)?(i?q\d\w*|bf16|f16)(-0000\d-of-\d+)?$','',f.stem,flags=re.I)
                k=('qwen/' if kurz.lower().startswith('qwen') else '')+kurz.lower()
                if not any(x['key']==k for x in l):l.append(dict(key=k,name=kurz.replace('-',' '),pfad=f,auge=auge))
        s.merk=(time.time(),l);return l
    def da(s):return s.bereit() and bool(s.modelle())
    def lage(s):return dict(s.stand,bereit=s.bereit(),modell=bool(s.modelle()))
    def finde(s,name):
        n=str(name or '').lower().split('/')[-1].split('@')[0].split(':')[0];l=s.modelle();k=lambda m:m['key'].split('/')[-1];return next((m for m in l if k(m)==n),None) or next((m for m in l if n and (k(m).startswith(n) or n.startswith(k(m)))),None)
    # ---- Einrichten: nur die offiziellen Pakete mit fester Prüfsumme
    def einrichten(s):
        with s.l:
            if s.stand['laedt'] or s.bereit():return
            s.o.mkdir(parents=True,exist_ok=True)
            if not shutil.which('nvidia-smi'):raise Fehler('Der eigene Motor ist bisher nur für NVIDIA-Karten da.')
            if shutil.disk_usage(s.o).free<2_500_000_000:raise Fehler('Dafür müssen 2,5 GB auf der SSD frei sein.')
            s.stand=dict(laedt=True,prozent=0,fehler='')
        threading.Thread(target=s.hole,daemon=True).start()
    def hole(s):
        neu=s.o/'programm.neu';ges=sum(p[2] for p in PAKETE);da=0
        try:
            shutil.rmtree(neu,ignore_errors=True);neu.mkdir()
            for name,summe,gr in PAKETE:
                f=s.o/'paket.teil';h=hashlib.sha256();n=0
                with lader(QUELLE+name) as r,open(f,'wb') as aus:
                    while b:=r.read(1<<20):
                        n+=len(b)
                        if n>gr:raise Fehler('Eine Datei ist größer als erwartet. Es wurde nichts eingerichtet.')
                        h.update(b);aus.write(b);s.stand['prozent']=int((da+n)*94/ges)
                if h.hexdigest()!=summe:raise Fehler('Eine Prüfsumme stimmt nicht. Es wurde nichts eingerichtet.')
                da+=n
                with tarfile.open(f) as x:x.extractall(neu,filter='data')
                f.unlink()
            s.fertig(neu)
        except Exception as ex:s.log(ex);shutil.rmtree(neu,ignore_errors=True);(s.o/'paket.teil').unlink(missing_ok=True);s.stand=dict(laedt=False,prozent=0,fehler=str(ex) if isinstance(ex,Fehler) else 'Das Laden hat nicht geklappt. Versuch es später noch einmal.')
    def fertig(s,neu):
        """Alle Teile nebeneinander legen, damit das Programm seine Bibliotheken findet, und einmal probieren."""
        p=next(p for p in neu.rglob('llama-server') if p.is_file())
        for b in [b for b in neu.rglob('*.so*') if b.parent!=p.parent]:
            if not (p.parent/b.name).exists():b.rename(p.parent/b.name)
        r=sp.run([str(p),'--list-devices'],capture_output=True,text=True,timeout=60,env=s.umgebung(p))
        if 'CUDA0' not in r.stdout+r.stderr:raise Fehler('Der Motor findet die Grafikkarte nicht.')
        shutil.rmtree(s.o/'programm',ignore_errors=True);neu.rename(s.o/'programm');(s.o/'fertig.txt').write_text(FASSUNG);s.stand=dict(laedt=False,prozent=100,fehler='')
    def umgebung(s,p,**mehr):return dict({k:v for k,v in os.environ.items() if not k.startswith('LLAMA_') and k!='LD_PRELOAD'},LD_LIBRARY_PATH=str(p.parent),**mehr)
    # ---- Starten und beenden
    def werft(s):
        """Ein eigener Faden startet die Programme: Das Mitsterben hängt am startenden Faden, und dieser lebt so lange wie der Dienst."""
        while True:
            a,env,fertig=s.q.get()
            try:fertig.put(sp.Popen(a,env=env,stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.PIPE,cwd='/',preexec_fn=mitsterben))
            except Exception as ex:fertig.put(ex)
    def platz(s):
        """Eben beendete Programme geben die Karte erst nach einem Moment frei, deshalb kurz warten, bis sich nichts mehr ändert."""
        a=frei()
        for _ in range(12 if a else 0):
            time.sleep(.4);b=frei()
            if b<=a+50:return b
            a=b
        return a
    def laeuft(s):return s.p is not None and s.p.poll() is None and bool(s.modell)
    def zeile(s,m,kontext,port,art):
        a=[str(s.programm()),'--model',str(m['pfad']),'--ctx-size',str(kontext),'--host','127.0.0.1','--port',str(port),'--parallel','1','--threads',str(kerne()),'--jinja','--offline','--no-webui']+art
        return a+(['--mmproj',str(m['auge'])] if m['auge'] else [])
    def frist(s,m):
        """So lange darf das Laden dauern. Von einer Festplatte mit 60 MB/s braucht ein Modell mit 17 GB schon zehn Minuten."""
        try:g=m['pfad'].stat().st_size/1e9
        except OSError:g=0
        return float(os.environ.get('PILOT_LADEFRIST') or max(300,90*g))
    def an(s,name,kontext):
        m=s.finde(name) or next(iter(s.modelle()),None)
        if not m:raise Fehler('Auf diesem PC liegt kein Modell.')
        with s.l:
            if s.laeuft() and s.modell['key']==m['key'] and s.kontext==kontext:return
            s.aus();s.halt=False;grund=''
            for art in wege(re.search(r'\d+b-a\d+b',m['key']),kontext,s.platz()):
                with socket.socket() as k:k.bind(('127.0.0.1',0));port=k.getsockname()[1]
                key=secrets.token_hex(24);f=queue.Queue();s.q.put((s.zeile(m,kontext,port,art),s.umgebung(s.programm(),LLAMA_API_KEY=key),f));p=f.get()
                if isinstance(p,Exception):raise Fehler('Der Motor startet nicht: '+str(p)[:200])
                s.p=p;zeilen=[];lesen=threading.Thread(target=s.ablauf,args=(p,zeilen),daemon=True);lesen.start();frist=s.frist(m);ende=time.time()+frist
                while time.time()<ende and p.poll() is None and not s.halt:
                    try:
                        k=http.client.HTTPConnection('127.0.0.1',port,timeout=3);k.request('GET','/health',headers={'Authorization':'Bearer '+key});gut=k.getresponse().status==200;k.close()
                        if gut:s.innen,s.key,s.kontext,s.modell=port,key,kontext,m;zeilen.clear();zeilen.append(None);return
                    except OSError:pass
                    time.sleep(.15)
                zulang=p.poll() is None;s.toete()
                if s.halt:raise Fehler('Der Start wurde abgebrochen.')
                if zulang:raise Fehler('Das Modell war nach %d Minuten noch nicht geladen. Liegt es auf einer langsamen Festplatte?'%max(1,round(frist/60)))
                lesen.join(1);grund=' '.join(z for z in zeilen if z and re.search('error|fail|memory|unable',z,re.I))[-300:]
            raise Fehler('Die KI startet nicht. '+(grund or 'Vielleicht ist die Grafikkarte noch belegt.'))
    def ablauf(s,p,zeilen):
        """Meldungen nur während des Starts behalten, danach wegwerfen. Auf die Platte kommt nie etwas."""
        for z in p.stderr:
            if zeilen and zeilen[0] is None:continue
            zeilen.append(z.decode('utf8','replace').strip()[:300]);del zeilen[:-40]
    def toete(s):
        p,s.p=s.p,None;s.modell=None;s.innen=0;s.kontext=0
        if p and p.poll() is None:
            p.terminate()
            try:p.wait(6)
            except sp.TimeoutExpired:p.kill();p.wait()
    def aus(s):
        s.halt=True
        with s.l:s.toete()
    # ---- Anschluss für App und Werkstatt
    def liste(s):
        return [dict(type='llm',key=m['key'],display_name=m['name'],capabilities=dict(vision=bool(m['auge']),reasoning=dict(allowed_options=['off','low','high'])),loaded_instances=[dict(id=m['key'],config=dict(context_length=s.kontext))] if s.laeuft() and s.modell['key']==m['key'] else []) for m in s.modelle()]
    def oeffne(s):
        if s.d:return
        M=s
        class Tor(BaseHTTPRequestHandler):
            protocol_version='HTTP/1.1';timeout=900
            def log_message(t,*a):pass
            def gib(t,x,code=200):
                b=json.dumps(x).encode();t.send_response(code);t.send_header('Content-Type','application/json');t.send_header('Content-Length',str(len(b)));t.end_headers();t.wfile.write(b)
            def darf(t):                                                  # Webseiten schicken immer eine Herkunft mit, App und Werkstatt nie
                if t.headers.get('Origin') is None and t.headers.get('Sec-Fetch-Site') in (None,'none') and t.headers.get('Host') in ('127.0.0.1:%d'%M.port,'localhost:%d'%M.port):return True
                t.close_connection=True;t.gib(dict(error=dict(message='Nur für Pilot Qwen')),403)
            def do_GET(t):
                if not t.darf():return
                p=t.path.split('?')[0]
                if p=='/api/v1/models':return t.gib(dict(models=M.liste()))
                if p=='/api/v0/models':return t.gib(dict(data=[dict(id=m['key'],type='vlm' if m['capabilities']['vision'] else 'llm',state='loaded' if m['loaded_instances'] else 'not-loaded',**(dict(loaded_context_length=M.kontext) if m['loaded_instances'] else {})) for m in M.liste()]))
                if p=='/v1/models':return t.gib(dict(object='list',data=[dict(id=m['key'],object='model') for m in M.liste()]))
                t.gib(dict(error=dict(message='Gibt es nicht')),404)
            def do_POST(t):
                if not t.darf():return
                try:
                    n=int(t.headers.get('Content-Length','0'))
                    if not 0<=n<=120_000_000:t.close_connection=True;return t.gib(dict(error=dict(message='Zu groß')),413)
                    x=json.loads(t.rfile.read(n) or b'{}');p=t.path.split('?')[0]
                    if p=='/api/v1/models/load':M.an(x.get('model'),int(x.get('context_length') or 32768));return t.gib(dict(status='loaded',instance_id=M.modell['key'] if M.modell else ''))
                    if p=='/api/v1/models/unload':M.aus();return t.gib(dict(instance_id=x.get('instance_id','')))
                    if p=='/v1/chat/completions':return t.weiter(x)
                    t.gib(dict(error=dict(message='Gibt es nicht')),404)
                except Fehler as ex:t.gib(dict(error=dict(message=str(ex))),500)
                except ValueError:t.gib(dict(error=dict(message='Ungültige Anfrage')),400)
                except (BrokenPipeError,ConnectionResetError):t.close_connection=True
            def weiter(t,x):
                if not M.laeuft() and M.wecken:M.wecken()                 # die Werkstatt fragt einfach los, dann geht die KI dafür an
                port=M.innen
                if not M.laeuft():return t.gib(dict(error=dict(message='Die KI ist gerade aus.')),503)
                k=http.client.HTTPConnection('127.0.0.1',port,timeout=900);t.close_connection=True
                try:
                    k.request('POST','/v1/chat/completions',json.dumps(denkart(x)).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+M.key});dose=k.sock;threading.Thread(target=t.horch,args=(dose,),daemon=True).start();r=k.getresponse();t.send_response(r.status);t.send_header('Content-Type',r.getheader('Content-Type','application/json'));t.send_header('Connection','close');t.end_headers()
                    while b:=r.read1(65536):t.wfile.write(b);t.wfile.flush()
                except (OSError,http.client.HTTPException,ValueError,AttributeError):pass
                finally:k.close()
            def horch(t,dose):
                """Legt die App auf, hört auch die KI sofort auf zu rechnen."""
                try:
                    if t.connection.recv(1)==b'':dose.shutdown(socket.SHUT_RDWR)
                except (OSError,AttributeError,ValueError):pass
        ThreadingHTTPServer.allow_reuse_address=True;d=ThreadingHTTPServer(('127.0.0.1',s.port),Tor);d.daemon_threads=True;s.d=d;threading.Thread(target=d.serve_forever,daemon=True).start()
def denkart(x):
    """Nachdenken begrenzen und so auswählen, wie es die Hersteller von Qwen empfehlen."""
    x=dict(x);e=x.get('reasoning_effort') or 'none';x['reasoning_effort']=e={'off':'none','minimal':'low','medium':'low','max':'high'}.get(e,e);x.setdefault('top_p',.8 if e=='none' else .95);x.setdefault('top_k',20)
    if e!='none':x['thinking_budget_tokens']=min(1500 if e=='low' else 12000,int((x.get('max_tokens') or 8000)*.6))      # es bleibt immer Platz für die Antwort
    return x
