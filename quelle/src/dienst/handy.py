"""Pilot Qwen | Zugang fürs Handy im eigenen WLAN. Aus, bis er in den Einstellungen eingeschaltet wird.
Verschlüsselt mit einem eigenen Zertifikat. Beim Koppeln beweisen sich Handy und PC gegenseitig, dass sie denselben einmaligen Code
und dasselbe Zertifikat sehen. Ein Lauscher oder ein Gerät dazwischen fällt dabei auf. Danach gilt ein Schlüssel je Handy."""
import hashlib, hmac, http.cookies, ipaddress, json, os, re, secrets, socket, ssl, subprocess as sp, threading, time
from http.server import ThreadingHTTPServer
PORT=int(os.environ.get('PILOT_HANDYPORT','8133'));ZEICHEN='ABCDEFGHJKMNPQRSTVWXYZ23456789'
PLATZ=threading.BoundedSemaphore(48);KEY=secrets.token_urlsafe(24);S=threading.Lock()
class Zugang:
    def __init__(s,ordner,lies,schreib,nein):s.o=ordner;s.lies=lies;s.schreib=schreib;s.nein=nein;s.dienst=None;s.code=None;s.fp='';s.fehler=''
    def geraete(s):return s.lies(s.o/'geraete.json',[])
    def zertifikat(s):
        c,k=s.o/'handy.crt',s.o/'handy.key'
        if not (c.exists() and k.exists()):
            a=os.umask(0o077)
            try:
                r=sp.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:prime256v1','-nodes','-days','7300','-subj','/CN=Pilot Qwen','-keyout',str(k),'-out',str(c)],capture_output=True,timeout=30)
                if r.returncode:raise OSError(r.stderr.decode('utf8','replace')[-200:])
            finally:os.umask(a)
        s.fp=hashlib.sha256(ssl.PEM_cert_to_DER_cert(c.read_text())).hexdigest();return c,k
    def an(s,seite):
        if s.dienst:return
        try:c,k=s.zertifikat()
        except (OSError,sp.SubprocessError) as ex:raise s.nein('Das Zertifikat fürs Handy ließ sich nicht anlegen. '+str(ex)[:150])
        x=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);x.minimum_version=ssl.TLSVersion.TLSv1_2;x.load_cert_chain(c,k)
        class D(ThreadingHTTPServer):
            daemon_threads=True;allow_reuse_address=True
            def verify_request(d,r,a):
                i=ipaddress.ip_address(a[0]);return i.is_private and PLATZ.acquire(blocking=False)
            def process_request_thread(d,r,a):
                try:
                    r.settimeout(15);t=x.wrap_socket(r,server_side=True)
                    try:d.finish_request(t,a)
                    finally:
                        try:t.close()
                        except OSError:pass
                except (OSError,ValueError):pass
                finally:PLATZ.release();d.shutdown_request(r)
            def handle_error(d,r,a):pass
        try:s.dienst=D(('0.0.0.0',PORT),seite)
        except OSError:raise s.nein('Der Anschluss '+str(PORT)+' fürs Handy ist schon belegt.')
        threading.Thread(target=s.dienst.serve_forever,daemon=True).start()
    def aus(s):
        d,s.dienst,s.code=s.dienst,None,None
        if d:d.shutdown();d.server_close()
    def adressen(s):
        """Die Adresse im Heimnetz. Es wird dabei nichts gesendet."""
        k=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)
        try:k.connect(('192.0.2.1',9));a=k.getsockname()[0];return [a] if ipaddress.ip_address(a).is_private and not a.startswith('127.') else []
        except OSError:return []
        finally:k.close()
    def neuer_code(s):
        if not s.dienst:raise s.nein('Schalte den Zugang fürs Handy zuerst ein.')
        c=''.join(secrets.choice(ZEICHEN) for _ in range(10));k=hashlib.pbkdf2_hmac('sha256',c.encode(),b'pilot-qwen-koppeln',200_000)
        with S:s.code=dict(k=k,bis=time.time()+600,frei=8)
        return dict(code=c[:5]+'-'+c[5:],adressen=s.adressen(),port=PORT)
    def koppeln(s,b):
        n,w,name=(b.get(x) for x in ('nonce','beweis','name'))
        if not all(isinstance(x,str) for x in (n,w,name)) or not re.fullmatch(r'[a-f0-9]{32,64}',n):raise s.nein('Ungültige Anfrage.')
        with S:
            c=s.code
            if not c or c['bis']<time.time():s.code=None;raise s.nein('Der Code gilt nicht mehr. Lass dir am PC einen neuen zeigen.')
            if not hmac.compare_digest(hmac.new(c['k'],f'handy|{s.fp}|{n}'.encode(),'sha256').hexdigest().encode(),w.encode()):
                c['frei']-=1
                if c['frei']<=0:s.code=None
                raise s.nein('Der Code stimmt nicht.')
            s.code=None;t=secrets.token_hex(32);l=s.geraete();l.append(dict(id=secrets.token_hex(6),name=re.sub(r'[^\w .()-]','',name)[:40] or 'Handy',hash=hashlib.sha256(t.encode()).hexdigest(),zeit=time.time()));s.schreib(s.o/'geraete.json',l[-12:])
        return dict(schluessel=t,beweis=hmac.new(c['k'],f'pc|{s.fp}|{n}|{t}'.encode(),'sha256').hexdigest())
    def kennt(s,cookie):
        try:t=http.cookies.SimpleCookie(cookie or '')['pilot'].value
        except (KeyError,http.cookies.CookieError):return False
        h=hashlib.sha256(t.encode()).hexdigest();return any(hmac.compare_digest(h,g['hash']) for g in s.geraete())
    def entferne(s,i):
        with S:s.schreib(s.o/'geraete.json',[g for g in s.geraete() if g['id']!=i])
DARF={'malen','codeprojekt','codepruefen','codezurueck','geweckt','papier','senden','stopp','nochmal','fassung','standzurueck','chat','weg','zurueck','merken','vergessen','einstellung','qwen','spiel','projekt','datei','archiv','sprache','hoeren','sagen','muster','heft'}
DARF_EINST={'kontext','denken','anweisung','spielmodus','archiv_tage','nie_weg'}
def handyseite(Seite,z,nein,daten,version,csp,hier,tun):
    """Gleiche Oberfläche wie am PC, aber nur für gekoppelte Handys und ohne alles, was den PC selbst verwaltet."""
    import urllib.parse
    class Handy(Seite):
        timeout=40
        def adresse(s):
            h=s.headers.get('Host','')
            try:return h.endswith(':'+str(PORT)) and ipaddress.ip_address(h.rsplit(':',1)[0]).is_private and h
            except ValueError:return ''
        def ab(s,n,x,code):
            """Ablehnen. Kleines vorher auslesen, sonst sieht das Handy statt der Meldung einen Abbruch."""
            if 0<n<=65536:s.rfile.read(n)
            s.close_connection=True;s.gib({'fehler':x},code)
        def do_GET(s):
            p=urllib.parse.urlsplit(s.path).path;h=s.adresse()
            if not h:return s.gib({'fehler':'Falsche Adresse'},403)
            if p=='/da':return s.gib({'pilot':version})
            if not z.kennt(s.headers.get('Cookie')):return s.gib({'fehler':'Dieses Handy ist nicht mehr gekoppelt.'},401)
            if p.startswith('/vorschau/'):
                try:return s.vorschau(p,'https://'+h)
                except nein as ex:return s.gib({'fehler':str(ex)},400)
            if p=='/':
                n=secrets.token_urlsafe(12);t=(hier/'app.html').read_text('utf8').replace('%NONCE%',n).replace("'%KEY%'",repr(KEY)+',HANDY=true').replace('<body>','<body class="handy">')
                return s.gib(t,typ='text/html',mehr={'Content-Security-Policy':re.sub(r'frame-src [^;]+',"frame-src 'self'",csp%n)})
            if p=='/pilot':return s.gib({'fehler':'Gibt es nicht'},404)
            return s.hole_get(KEY)
        def do_POST(s):
            try:n=int(s.headers.get('Content-Length','0'))
            except ValueError:n=-1
            h=s.adresse();p=s.path
            if p=='/koppeln':
                if not h or not 0<n<2000 or s.headers.get('Origin'):return s.ab(n,'Ungültige Anfrage.',400)
                try:
                    b=json.loads(s.rfile.read(n))
                    if not isinstance(b,dict):raise ValueError
                    return s.gib(z.koppeln(b))
                except nein as ex:return s.gib({'fehler':str(ex)},400)
                except ValueError:return s.gib({'fehler':'Ungültige Anfrage.'},400)
            if not h or not z.kennt(s.headers.get('Cookie')):return s.ab(n,'Dieses Handy ist nicht mehr gekoppelt.',401)
            if p.removeprefix('/api/') not in DARF:return s.ab(n,'Das geht nur am PC.',403)
            s.post(KEY,h,'https://'+h,DARF_EINST)
    return Handy
