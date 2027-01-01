"""Prüft den Zugang fürs Handy: Kopplung, Zertifikat, Sperren."""
import hashlib,hmac,http.client,json,os,pathlib,re,secrets,shutil,ssl,subprocess as sp,sys,tempfile,time
H=pathlib.Path(__file__).parent;D=pathlib.Path(tempfile.mkdtemp());(D/'w/Qwen-Werkstatt').mkdir(parents=True)
F=sp.Popen([sys.executable,H/'falsch.py','9244']);env=dict(os.environ,PILOT_PORT='8142',PILOT_HANDYPORT='8143',PILOT_DATEN=str(D/'d'),PILOT_LM='127.0.0.1:9244',PILOT_WERKSTATT='127.0.0.1:9244',PILOT_WERKORDNER=str(D/'w/Qwen-Werkstatt'),PILOT_BLEIBT='1',PILOT_PLATTE=str(D))
P=sp.Popen([sys.executable,H/'mitnetz.py'],env=env);n=f=0
def ok(a,x,mehr=''):
    global n,f;n+=1;f+=not x;print('ok  ' if x else 'FEHL',a,'' if x else mehr)
def pc(art,p,b=None,key=''):
    k=http.client.HTTPConnection('127.0.0.1',8142,timeout=9);k.request(art,p,json.dumps(b) if b is not None else None,{'X-Pilot':key});r=k.getresponse();return r.status,r.read().decode()
X=ssl._create_unverified_context()
def h(art,p,b=None,kopf={},host=None):
    k=http.client.HTTPSConnection('127.0.0.1',8143,timeout=9,context=X);k.connect();fp=hashlib.sha256(k.sock.getpeercert(True)).hexdigest();d=json.dumps(b).encode() if b is not None else b''
    k.putrequest(art,p,skip_host=True);k.putheader('Host',host or '127.0.0.1:8143');[k.putheader(*x) for x in kopf.items()];k.putheader('Content-Length',str(len(d)));k.endheaders(d);r=k.getresponse();return r.status,r.read().decode(),fp,r.headers
def zu():
    try:h('GET','/da');return False
    except OSError:return True
def kopple(code,fp=None):
    k=hashlib.pbkdf2_hmac('sha256',code.replace('-','').encode(),b'pilot-qwen-koppeln',200000);z=secrets.token_hex(16);fp=fp or h('GET','/da')[2]
    s,t,_,_=h('POST','/koppeln',dict(name='Testhandy',nonce=z,beweis=hmac.new(k,f'handy|{fp}|{z}'.encode(),'sha256').hexdigest()));x=json.loads(t)
    return s,x,s==200 and hmac.compare_digest(x['beweis'],hmac.new(k,f"pc|{fp}|{z}|{x['schluessel']}".encode(),'sha256').hexdigest())
try:
    time.sleep(1.2);K=re.search(r"KEY='([^']+)'",pc('GET','/')[1])[1];tu=lambda w,**b:json.loads(pc('POST','/api/'+w,b,K)[1]);es=lambda:json.loads(pc('GET','/api/einstellungen',key=K)[1])
    ok('von Haus aus zu',zu());ok('kein Code ohne Zugang','fehler' in tu('handy',code=True));tu('handy',an=True);ok('eingeschaltet',h('GET','/da')[0]==200);ok('ohne Kopplung gesperrt',h('GET','/')[0]==401 and h('GET','/app.js')[0]==401 and h('GET','/api/chats')[0]==401 and h('POST','/api/senden',{'text':'x'})[0]==401)
    ok('Schlüsseldatei nur für mich',(D/'d/handy.key').stat().st_mode&0o77==0);c=tu('handy',code=True)['code'];ok('falscher Code',kopple('AAAAA-AAAAA')[0]==400);ok('fremdes Zertifikat dazwischen fällt auf',kopple(c,'00'*32)[0]==400)
    s,x,echt=kopple(c);ok('gekoppelt, PC beweist sich',s==200 and echt,x);ok('Code gilt nur einmal',kopple(c)[0]==400);C={'Cookie':'pilot='+x['schluessel']}
    s,t,_,kopf=h('GET','/',kopf=C);HK=re.search(r"KEY='([^']+)'",t)[1];ok('Seite fürs Handy',s==200 and 'HANDY=true' in t and HK!=K and "frame-src 'self'" in kopf['Content-Security-Policy']);B=dict(C,**{'X-Pilot':HK})
    ok('Handy-Schlüssel gilt nicht am PC',pc('GET','/api/chats',key=HK)[0]==403);ok('Cookie allein reicht nicht',h('GET','/api/chats',kopf=C)[0]==403 and h('POST','/api/senden',{'text':'x'},C)[0]==403);ok('fremde Herkunft',h('POST','/api/senden',{'text':'x'},dict(B,Origin='null'))[0]==403);ok('fremder Name',h('GET','/',kopf=C,host='boese.de:8143')[0]==403)
    s,t,_,_=h('POST','/api/senden',{'text':'Bau ein Spiel'},dict(B,Origin='https://127.0.0.1:8143'));r=json.loads(t);time.sleep(3);z=json.loads(h('GET','/api/chat?id='+r['chat'],kopf=B)[1]);ok('Chat vom Handy',z['nachrichten'][-1]['status']=='fertig',z);ok('am PC sichtbar',r['chat'] in pc('GET','/api/chats',key=K)[1])
    s,t,_,kopf=h('GET',f"/vorschau/{r['chat']}/{z['staende'][0]['id']}",kopf=C);ok('Vorschau abgeschottet',s==200 and 'sandbox allow-scripts' in kopf['Content-Security-Policy'] and 'https://127.0.0.1:8143' in kopf['Content-Security-Policy']);ok('Vorschau nur gekoppelt',h('GET',f"/vorschau/{r['chat']}/{z['staende'][0]['id']}")[0]==401)
    ok('Einsprechen nur gekoppelt',h('POST','/api/hoeren',{},{})[0]==401 and h('POST','/api/hoeren',{},B)[0]==400 and h('POST','/api/sagen',{'text':'x'},B)[0]==400)
    k=http.client.HTTPSConnection('127.0.0.1',8143,timeout=9,context=X)
    def dauer(art,p,b=None,t=''):k.request(art,p,json.dumps(b) if b is not None else None,dict(B,**({'X-Heft':t} if t else {})));r=k.getresponse();return r.status,json.loads(r.read())
    t=dauer('POST','/api/heft',{'passwort':'erfundenes Testwort','neu':True})[1]['schein'];ok('Berichtsheft am Handy, gleiche Verbindung danach normal',dauer('POST','/api/merken',{'text':'geheim'},t)[0]==200 and dauer('GET','/api/einstellungen',None,t)[1]['gemerkt'][0]['text']=='geheim' and dauer('GET','/api/einstellungen')[1]['gemerkt']==[] and dauer('GET','/api/chats')[0]==200 and dauer('GET','/api/chats',None,'falsch')[0]==423)
    ok('PC-Sachen gesperrt',all(h('POST','/api/'+w,{},B)[0]==403 for w in ('ende','werkstatt','handy')) and h('POST','/api/einstellung',{'archiv':''},B)[0]==400 and h('POST','/api/einstellung',{'suchschluessel':''},B)[0]==400)
    ok('kein Ausbruch',h('GET','/../handy.key',kopf=B)[0]==404);tu('handy',code=True);ok('zu viele Versuche',[kopple('BBBBB-BBBBB')[1]['fehler'] for _ in range(9)][-1].startswith('Der Code gilt nicht mehr'))
    i=es()['handys'][0]['id'];tu('handy',weg=i);ok('entfernt, sofort gesperrt',h('GET','/',kopf=C)[0]==401);tu('handy',an=False);ok('ausgeschaltet',zu())
finally:P.kill();F.kill()
l=D/'d/dienst.log';print(l.read_text()[-2000:] if l.exists() else 'kein Fehlerprotokoll');print(n-f,'von',n);shutil.rmtree(D,ignore_errors=True);sys.exit(bool(f))
