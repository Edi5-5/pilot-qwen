"""Bilder malen mit nachgemachter Bilder-KI: Kapsel, Laden mit Fortsetzen, Ablauf im Chat und bei Code."""
import hashlib,http.server,json,os,re,subprocess as sp,sys,tempfile,threading,time,urllib.request,urllib.error;from pathlib import Path
H=Path(__file__).resolve().parent;D=Path(tempfile.mkdtemp());sys.path.insert(0,str(H.parent/'src/dienst'));sys.dont_write_bytecode=True
import malen as M
n=[0,0]
def ok(a,x,m=''):n[0]+=1;n[1]+=bool(x);print('ok  ' if x else 'FEHL',a,'' if x else repr(m)[:1500])
def faellt(f,*a,**k):
    try:f(*a,**k);return ''
    except M.Fehler as ex:return str(ex)
masse=lambda b:(int.from_bytes(b[16:20],'big'),int.from_bytes(b[20:24],'big'))
# Laden
INHALT=os.urandom(3_000_000);ANFR=[]
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def do_GET(s):
        ANFR.append(s.headers.get('Range'));ab=int((s.headers.get('Range') or 'bytes=0-')[6:-1]);s.send_response(206 if ab else 200);s.send_header('Content-Length',str(len(INHALT)-ab));s.end_headers()
        s.wfile.write(INHALT[ab:ab+1_200_000] if len(ANFR)==1 else INHALT[ab:])
q=http.server.ThreadingHTTPServer(('127.0.0.1',0),S);threading.Thread(target=q.serve_forever,daemon=True).start();u='http://127.0.0.1:%d/x'%q.server_port;z=D/'x.bin';s=hashlib.sha256(INHALT).hexdigest()
class Flott(threading.Event):
    def wait(s,t=None):return False
M.HALT=Flott()
M.hole(u,z,len(INHALT),s,0,len(INHALT));ok('abgebrochener Download geht an der Stelle weiter',z.read_bytes()==INHALT and len(ANFR)==2 and ANFR[1] and not (D/'x.bin.teil').exists(),ANFR)
ok('falsche Prüfsumme wird gelöscht','Prüfsumme' in faellt(M.hole,u,D/'y.bin',len(INHALT),'0'*64,0,9) and not list(D.glob('y.bin*')))
# Malen
ok('nicht eingerichtet','nicht eingerichtet' in faellt(M.male,'x'));K=D/'ki';sp.run(['sh',H/'bilderki.sh',K],check=True);M.ORT[0]=K;stufen=[]
b=M.male('a house',1216,830,None,stufen.append);ok('Bild in der Kapsel gemalt',M.bereit() and masse(b)==(1216,816) and 'Schritt 2 von 4' in stufen,(masse(b),stufen));ok('zu wenig Platz: zweiter Versuch in Stücken',masse(M.male('speicherprobe',256,256))==(256,256));ok('Fehler verständlich','nicht geklappt' in faellt(M.male,'kaputt',256,256) and 'nicht, was' in faellt(M.male,' '));t=time.time();ok('anhalten','Angehalten' in faellt(M.male,'a',256,256,abbruch=lambda:True) and time.time()-t<2);ok('nichts bleibt liegen',not list(Path(tempfile.gettempdir()).glob('pilot-bild-*')))
# über den Dienst
(D/'w/Qwen-Werkstatt').mkdir(parents=True);(D/'hdd').mkdir();F=sp.Popen([sys.executable,H/'falsch.py','9284']);B=sp.Popen([sys.executable,'-B',H/'mitnetz.py'],env=dict(os.environ,PILOT_PORT='8182',PILOT_HANDYPORT='8183',PILOT_DATEN=str(D/'d'),PILOT_LM='127.0.0.1:9284',PILOT_WERKSTATT='127.0.0.1:9284',PILOT_WERKORDNER=str(D/'w/Qwen-Werkstatt'),PILOT_BLEIBT='1',PILOT_PLATTE=str(D/'hdd'),PILOT_CODE=str(D/'code'),PILOT_BILDERKI=str(K)));U='http://127.0.0.1:8182'
for _ in range(50):
    try:S_=re.search(r"KEY='([^']+)'",urllib.request.urlopen(U,timeout=2).read().decode())[1];break
    except OSError:time.sleep(.2)
def g(p,b=None):
    try:return json.loads(urllib.request.urlopen(urllib.request.Request(U+p,None if b is None else json.dumps(b).encode(),{'X-Pilot':S_}),timeout=90).read())
    except urllib.error.HTTPError as ex:return json.loads(ex.read())
tu=lambda w,**b:g('/api/'+w,b);phasen=set()
def warte(r,s=60):
    z=time.time()
    while time.time()-z<s:
        m=next(m for m in g('/api/chat?id='+r['chat'])['nachrichten'] if m['id']==r['nachricht'])
        if m['status'] not in ('laeuft','wartet'):return m
        phasen.add(m.get('phase'));phasen.add((m.get('malt') or '')[:13]);time.sleep(.1)
    return m
import base64
try:
    r=tu('senden',text='Male ein Karussell');m=warte(r);b=[g('/api/bild?id='+m['gemalt'][i][0]['id']) for i in ('0','1')];x=[base64.b64decode(y['bild']) for y in b];ok('zwei Bilder nach der Antwort, zweites aus dem ersten',m['status']=='fertig' and masse(x[0])==(1216,832) and masse(x[1])==(1024,1024) and x[0][60:400]!=x[1][60:400] and 'malen' in phasen and 'Bild 1 von 2,' in phasen and not m.get('malt'),(m,phasen))
    ok('Qwen ist danach wieder geladen',g('/api/stand')['qwen']['geladen'] and g('/api/stand')['bilderki'])
    m=warte(tu('malen',chat=r['chat'],id=r['nachricht'],nummer=0));ok('neue Fassung kommt dazu, Text bleibt',len(m['gemalt']['0'])==2 and len(m['gemalt']['1'])==1 and m['text'].startswith('Gern.') and m['status']=='fertig',m)
    r2=tu('senden',text='Und jetzt etwas anderes',chat=r['chat']);ok('weiter chatten geht',warte(r2)['status']=='fertig')
    p=tu('codeprojekt',name='Zirkus',brett='godot');r=tu('senden',text='Auftrag: Plakat',code=p['id']);m=warte(r);t=[y for s_ in m['werk'] for y in s_['taten']];ok('Bild fürs Spiel, fremder Pfad abgelehnt',masse((D/'code/Zirkus/bilder/plakat.png').read_bytes())==(512,768) and not (D/'code/raus.png').exists() and any(y['art']=='bild' and not y['gut'] for y in t) and any(y['was']=='bilder/plakat.png gemalt' for y in t),t)
    q_=json.loads(urllib.request.urlopen('http://127.0.0.1:9284/S').read())['anfragen'];ok('Regeln für Bilder nur, wenn es geht',any('bilder/plakat.png' in str(y['messages'][0]) for y in q_))
    f=D/'d/protokoll.txt';ok('kein Fehlerprotokoll',not any('Traceback' in y.read_text(errors='replace') for y in (D/'d').glob('*.log')))
finally:B.terminate();F.terminate();B.wait();F.wait()
import shutil;shutil.rmtree(D);print(n[1],'von',n[0]);sys.exit(n[0]!=n[1])
