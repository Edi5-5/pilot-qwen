"""Prüft das Berichtsheft mit erfundenen Texten: nur mit Passwort, nie im Klartext auf der Platte, nichts sickert durch."""
import base64,http.client,json,os,pathlib,re,shutil,subprocess as sp,sys,tempfile,time,urllib.request
H=pathlib.Path(__file__).parent;D=pathlib.Path(tempfile.mkdtemp());(D/'w/Qwen-Werkstatt').mkdir(parents=True);(D/'hdd').mkdir();(D/'lm/server-logs').mkdir(parents=True);C=D/'claude'
env=dict(os.environ,PILOT_PORT='8162',PILOT_HANDYPORT='8163',PILOT_DATEN=str(D/'p/daten'),PILOT_LM='127.0.0.1:9264',PILOT_WERKSTATT='127.0.0.1:9264',PILOT_WERKORDNER=str(D/'w/Qwen-Werkstatt'),PILOT_BLEIBT='1',PILOT_PLATTE=str(D/'hdd'),PILOT_LMORDNER=str(D/'lm'),PILOT_TESTCLAUDE=str(C),PILOT_TESTPAUSE='7')
F=sp.Popen([sys.executable,H/'falsch.py','9264'],env=env);start=lambda:sp.Popen([sys.executable,H/'mitnetz.py'],env=env);P=start();n=f=0;PW='erfundenes Testwort 1';G='Geheimflansch'
def ok(a,x,mehr=''):
    global n,f;n+=1;f+=not x;print('ok  ' if x else 'FEHL',a,'' if x else str(mehr)[:700])
def ruf(art,p,b=None,t='',key=None):
    k=http.client.HTTPConnection('127.0.0.1',8162,timeout=20);h={'X-Pilot':K if key is None else key}
    if t:h['X-Heft']=t
    k.request(art,p,json.dumps(b) if b is not None else None,h);r=k.getresponse();x=r.read().decode();return r.status,(json.loads(x) if x[:1] in '{[' else x)
g=lambda p,t='':ruf('GET',p,None,t)[1];tu=lambda w,t='',**b:ruf('POST','/api/'+w,b,t)[1]
S=lambda:json.load(urllib.request.urlopen('http://127.0.0.1:9264/S'));setz=lambda **k:urllib.request.urlopen('http://127.0.0.1:9264/setz',json.dumps(k).encode())
def warte(r,t,zeit=15):
    e=time.time()+zeit
    while time.time()<e:
        x=g(f"/api/lauf?chat={r['chat']}&id={r['nachricht']}",t)
        if x.get('status') in ('fertig','fehler','angehalten','pause'):return x
        time.sleep(.1)
    return x
def klartext(w):return [str(q) for o in (D/'p',D/'hdd',D/'lm') for q in o.rglob('*') if q.is_file() and (w.encode() in q.read_bytes() or base64.b64encode(w.encode())[:12] in q.read_bytes())]
def bereit():
    global K
    for _ in range(40):
        try:K=re.search(r"KEY='([^']+)'",ruf('GET','/',key='')[1])[1];return
        except OSError:time.sleep(.2)
try:
    bereit();ok('noch keins da',g('/api/stand')['heft']==dict(da=False,offen=False,claude=False));ok('kurzes Passwort abgelehnt','10 Zeichen' in tu('heft',passwort='kurz',neu=True)['fehler'])
    T=tu('heft',passwort=PW,neu=True)['schein'];ok('kein zweites Anlegen','schon' in tu('heft',passwort='ganz anderes Wort',neu=True)['fehler'])
    tu('merken',text='Normal gemerkt');tu('merken',T,text=G+' gemerkt');tu('einstellung',T,anweisung='Regel '+G);tu('muster',T,name='Woche 1',text='Muster mit '+G)
    d=tu('datei',T,name='plan.txt',inhalt=base64.b64encode(('Datei '+G).encode()).decode());r=tu('senden',T,text='Bericht über '+G,dateien=[d['id']],netz=True);x=warte(r,T);a=S()['anfragen'];ok('Antwort im Heft',x['status']=='fertig',x)
    b=str(a[-2:]);ok('eigene Regeln, Muster, Datei und Gedächtnis kommen an',all(w in b for w in ('Regel '+G,'Muster mit '+G,'Datei '+G,G+' gemerkt')) and 'Normal gemerkt' not in b,b);ok('kein Internet im Heft','Was muss im Internet' not in str(a) and not g('/api/chat?id='+r['chat'],T)['nachrichten'][0].get('quellen'))
    ok('Probewort zuerst, ohne Inhalt','pilotprobe' in str(a[0]) and G not in str(a[0]),a[0]);r2=tu('senden',text='Hallo normal');warte(r2,'');ok('normaler Chat weiß nichts davon',G not in str(S()['anfragen'][-2:]) and 'Normal gemerkt' in str(S()['anfragen'][-2:]))
    ok('Chatlisten getrennt',[c['id'] for c in g('/api/chats')]==[r2['chat']] and [c['id'] for c in g('/api/chats',T)]==[r['chat']])
    i=r['chat'];ok('ohne Schein nichts zu sehen',all(G not in str(ruf('GET',p)[1]) for p in ('/api/chats','/api/chat?id='+i,f"/api/lauf?chat={i}&id={r['nachricht']}",'/api/einstellungen','/api/stand','/api/finden?q=geheim','/vorschau/'+i+'/x')) and ruf('GET','/api/chat?id='+i)[0]==400)
    ok('falscher Schein fällt nicht in die normalen Chats',ruf('GET','/api/chats',None,'x'*43)[0]==423 and ruf('POST','/api/merken',{'text':'x'},'x'*43)[0]==423);ok('Stand verrät keinen Chat',i not in str(g('/api/stand')))
    ok('PC-Einstellungen im Heft gesperrt','fehler' in tu('einstellung',T,kontext=8192) and 'fehler' in tu('handy',T,an=True) and 'fehler' in tu('einstellung',T,anweisung='x',archiv=''))
    ok('kein Klartext auf der Platte',not klartext(G),klartext(G));ok('Passwort steht nirgends',not klartext(PW),klartext(PW))
    tu('archiv',T,chat=i);ok('Archiv: verschlüsselt auf der HDD',any('Berichtsheft' in str(q) and q.stem==i for q in (D/'hdd').rglob('*.json')) and not klartext(G) and any(c.get('archiv') for c in g('/api/chats',T)),list((D/'hdd').rglob('*')));ok('aus dem Archiv lesbar',G in str(g('/api/chat?id='+i,T)));tu('archiv',T,chat=i,zurueck=True);ok('zurückgeholt samt Datei',not [q for q in (D/'hdd').rglob(i+'*')] and G in str(g('/api/chat?id='+i,T)))
    tu('weg',T,chat=i);ok('gelöscht, auch im Papierkorb verschlüsselt',not g('/api/chats',T) and not klartext(G));tu('zurueck',T,chat=i);ok('Löschen rückgängig',len(g('/api/chats',T))==1)
    r=tu('senden',T,text='langsam '+G);time.sleep(1);tu('heft',T,zu=True);ok('Abschließen mitten in der Antwort',not g('/api/stand')['heft']['offen'] and ruf('GET','/api/chats',None,T)[0]==423 and not klartext(G))
    a=time.time();ok('falsches Passwort','stimmt nicht' in tu('heft',passwort='falsches Testwort')['fehler'] and time.time()-a>1);T=tu('heft',passwort=PW)['schein'];ok('wieder auf, alles noch da',G in str(g('/api/chat?id='+r['chat'],T)) and g('/api/chat?id='+r['chat'],T)['nachrichten'][-1]['status']=='angehalten')
    ok('falsches altes Passwort ändert nichts','stimmt nicht' in tu('heft',T,passwort='falsches Testwort',aendern='neues Testwort 2')['fehler']);tu('heft',T,passwort=PW,aendern='neues Testwort 2');tu('heft',T,zu=True);ok('altes Passwort gilt nicht mehr','fehler' in tu('heft',passwort=PW));T=tu('heft',passwort='neues Testwort 2')['schein'];ok('neues Passwort gilt',G in str(g('/api/chat?id='+r['chat'],T)))
    C.touch();[time.sleep(.5) for _ in range(24) if g('/api/stand')['heft']['offen']];time.sleep(2.2);ok('Claude startet: Heft geht zu',g('/api/stand')['heft']==dict(da=True,offen=False,claude=True) and ruf('GET','/api/chats',None,T)[0]==423);ok('und bleibt zu','Claude' in tu('heft',passwort='neues Testwort 2')['fehler']);C.unlink();time.sleep(2.5)
    T=tu('heft',passwort='neues Testwort 2')['schein'];r=tu('senden',T,text='Hallo, besser bitte '+G,denken='best');x=warte(r,T,30);c=g('/api/chat?id='+r['chat'],T)['nachrichten'][-1];ok('Verbessern im Heft, verschlüsselt',x['status']=='fertig' and len(c['schritte'])==2 and not klartext(G),c);tu('heft',T,zu=True)
    setz(log=str(D/'lm/server-logs/x.log'));T=tu('heft',passwort='neues Testwort 2')['schein'];r=tu('senden',T,text='Noch ein '+G);x=warte(r,T);c=g('/api/chat?id='+r['chat'],T)['nachrichten'][-1];ok('LM Studio schreibt mit: Frage bleibt hier',c.get('fehler')=='SPUR' and G not in (D/'lm/server-logs/x.log').read_text(),c)
    tu('heft',T,trotz=True);x=warte(tu('nochmal',T,chat=r['chat'],id=r['nachricht']),T);ok('trotzdem nur auf Wunsch',x['status']=='fertig',x);setz(log='')
    ok('Speicher für andere Programme gesperrt',sp.run([sys.executable,'-B','-c','import sys,ctypes;sys.path.insert(0,sys.argv[1]);import tresor;tresor.stumm();print(ctypes.CDLL(None).prctl(3,0,0,0,0))',str(H.parent/'src/dienst')],capture_output=True,text=True).stdout.strip()=='0');time.sleep(11);ok('schließt sich nach der Pause',not g('/api/stand')['heft']['offen'])
    l=D/'p/daten/dienst.log';ok('Protokoll ohne Inhalte',not l.exists() or G not in l.read_text());P.terminate();P.wait(9);P=start();bereit();T=tu('heft',passwort='neues Testwort 2')['schein'];ok('nach Neustart alles da',len(g('/api/chats',T))==4 and g('/api/einstellungen',T)['muster'][0]['name']=='Woche 1')
    q=next((D/'p/berichtsheft/chats').glob('*.json'));b=q.read_bytes();q.write_bytes(b[:-1]+bytes([b[-1]^1]));P.terminate();P.wait(9);P=start();bereit();T=tu('heft',passwort='neues Testwort 2')['schein'];ok('veränderte Datei wird erkannt',len(g('/api/chats',T))==3 and len(list((D/'p/berichtsheft/chats').glob('*defekt*')))==1);ok('normale Chats unberührt',len(g('/api/chats'))==1 and g('/api/einstellungen')['gemerkt'][0]['text']=='Normal gemerkt')
finally:
    for x in (P,F):x.kill()
    l=D/'p/daten/dienst.log';print(l.read_text()[-1500:] if l.exists() else 'kein Fehlerprotokoll');shutil.rmtree(D,ignore_errors=True);print(n-f,'von',n)
sys.exit(f>0)
