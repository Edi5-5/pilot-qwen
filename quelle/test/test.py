import json,os,subprocess as sp,sys,time,urllib.request,re,tempfile,pathlib,http.client,shutil
H=pathlib.Path(__file__).parent;D=pathlib.Path(tempfile.mkdtemp());(D/'w/.werkstatt').mkdir(parents=True);(D/'w/Qwen-Werkstatt').mkdir();(D/'hdd').mkdir();[((D/'w/Qwen-Werkstatt'/('sicherung-'+str(i))).mkdir(),(D/'w/Qwen-Werkstatt'/('sicherung-'+str(i))/'a.txt').write_text(str(i))) for i in range(4)];(D/'w/.werkstatt/zugang').write_text('geheim\n')
F=sp.Popen([sys.executable,H/'falsch.py','9234']);env=dict(os.environ,PILOT_DATEN=str(D/'d'),PILOT_LM='127.0.0.1:9234',PILOT_WERKSTATT='127.0.0.1:9234',PILOT_WERKORDNER=str(D/'w/Qwen-Werkstatt'),PILOT_BLEIBT='1',PILOT_PLATTE=str(D/'hdd'))
P=sp.Popen([sys.executable,'-I','-B',H/'mitnetz.py'],env=env);n=0;f=0
def ok(name,x,mehr=''):
    global n,f;n+=1
    if not x:f+=1
    print('ok  ' if x else 'FEHL',name,'' if x else mehr)
def roh(art,p,b=None,kopf={},host='127.0.0.1:8132'):
    k=http.client.HTTPConnection('127.0.0.1',8132,timeout=20);k.putrequest(art,p,skip_host=True);k.putheader('Host',host);d=json.dumps(b).encode() if b is not None else b''
    for a,c in kopf.items():k.putheader(a,c)
    k.putheader('Content-Length',str(len(d)));k.endheaders(d);r=k.getresponse();t=r.read().decode();return r.status,t,r.headers
def S():return json.load(urllib.request.urlopen('http://127.0.0.1:9234/S'))
def setz(**k):urllib.request.urlopen('http://127.0.0.1:9234/setz',json.dumps(k).encode())
try:
    time.sleep(1.2);K=re.search(r"KEY='([^']+)'",roh('GET','/')[1])[1];kp={'X-Pilot':K}
    def g(p):c,t,_=roh('GET',p,kopf=kp);return json.loads(t)
    def tu(w,**b):c,t,_=roh('POST','/api/'+w,b,kp);return json.loads(t)
    def warte(r,bis=('fertig','fehler','angehalten','pause'),zeit=20):
        e=time.time()+zeit
        while time.time()<e:
            x=g(f"/api/lauf?chat={r['chat']}&id={r['nachricht']}")
            if x['status'] in bis:return x
            time.sleep(.1)
        return x
    ok('ohne Schlüssel gesperrt',roh('GET','/api/chats')[0]==403);ok('fremder Host gesperrt',roh('GET','/',host='boese.de')[0]==403)
    ok('fremde Herkunft gesperrt',roh('POST','/api/senden',{'text':'x'},dict(kp,Origin='http://boese.de'))[0]==403);ok('localhost zeigt keine Seite',roh('GET','/',host='localhost:8132')[0]==403)
    ok('kein Ausbruch aus dem Ordner',roh('GET','/../dienst.py')[0]!=200 and roh('GET','/dienst.py')[0]!=200)
    tu('merken',text='Ich benutze einen Pro Micro');r=tu('senden',text='Hallo',denken='low');x=warte(r);ok('Antwort fertig',x['status']=='fertig' and 'SYS:True' in x['text'],x)
    ok('mit 32768 geladen',S()['geladen']==32768);ok('Werkstatt macht Platz und dann weiter',S()['werk'][0]=='pause:chat:geheim' and 'weiter:chat:geheim' in S()['werk'],S()['werk'])
    c=r['chat'];ok('Titel',g('/api/chat?id='+c)['titel']=='Flugspiel bauen');ok('Nachdenken getrennt',g('/api/chat?id='+c)['nachrichten'][1]['gedanken']=='Ich überlege.')
    r2=tu('nochmal',chat=c,id=r['nachricht'],denken='off');warte(r2);z=g('/api/chat?id='+c);ok('zwei Fassungen',len(z['nachrichten'][1]['fassungen'])==2);tu('fassung',chat=c,id=r['nachricht']);ok('Fassung wechseln',g('/api/chat?id='+c)['nachrichten'][1]['id']==r['nachricht'])
    r=tu('senden',chat=c,text='lang bitte');x=warte(r);ok('lange Antwort ohne Naht',x['text']=='\n'.join('Zeile '+str(i) for i in range(43))+' Ende.',x['text'][-90:])
    r=tu('senden',chat=c,text='kreis');x=warte(r);ok('Endlosschleife gestoppt',x['status']=='fertig' and len(x['text'])<4000 and 'Kreis' in g('/api/chat?id='+c)['nachrichten'][-1].get('hinweis',''),(x['status'],len(x['text'])))
    r=tu('senden',text='Bau ein Spiel');warte(r);c=r['chat'];r=tu('senden',chat=c,text='mach es rot');warte(r);z=g('/api/chat?id='+c)['staende'];ok('zwei Stände',[s['nummer'] for s in z]==[1,2],z)
    ok('Änderung angewendet','background:red' in g(f"/api/code?chat={c}&id={z[1]['id']}")['code']);r=tu('senden',chat=c,text='passt nicht');warte(r);z=g('/api/chat?id='+c)['staende'];ok('unpassende Änderung gemeldet',not z[-1]['passt'])
    tu('standzurueck',chat=c,id=z[0]['id']);z=g('/api/chat?id='+c)['staende'];ok('zurück auf Stand 1',z[-1]['nummer']==3 and 'background:blue' in g(f"/api/code?chat={c}&id={z[-1]['id']}")['code'])
    a,t,h=roh('GET',f"/vorschau/{c}/{z[0]['id']}",host='localhost:8132');ok('Vorschau abgeschottet',a==200 and 'sandbox allow-scripts' in h['Content-Security-Policy']);ok('Vorschau nicht unter App-Adresse',roh('GET',f"/vorschau/{c}/{z[0]['id']}")[0]!=200)
    r=tu('senden',chat=c,text='langsam Hallo');time.sleep(1.5);tu('stopp',chat=c);x=warte(r);ok('Anhalten',x['status']=='angehalten',x)
    import base64;d=tu('datei',name='a.ino',inhalt=base64.b64encode('int geheimzahl=4711;'.encode()).decode());r=tu('senden',text='Was steht da',dateien=[d['id']]);warte(r);ok('Datei kommt an','4711' in str([q for q in S()['anfragen'] if 'Was steht' in str(q)][0]));ok('Binärdatei abgelehnt','fehler' in tu('datei',name='x.bin',inhalt=base64.b64encode(b'\0\1\2\0').decode()))
    png=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==');d=tu('datei',name='b.png',inhalt=base64.b64encode(png).decode());r=tu('senden',text='Bild da',dateien=[d['id']]);warte(r);ok('Bild kommt an','image_url' in str(S()['anfragen']))
    p=tu('projekt',name='Stick',anweisung='Immer Rev 3');r=tu('senden',text='Hallo P',projekt=p['id']);warte(r);ok('Projekt gilt','Immer Rev 3' in S()['anfragen'][-2]['messages'][0]['content'] or 'Immer Rev 3' in str(S()['anfragen'][-3:]))
    # Dazwischenreden
    r=tu('senden',text='langsam Hallo Anfang');warte_=time.time()
    while len(g(f"/api/lauf?chat={r['chat']}&id={r['nachricht']}")['text'])<20 and time.time()-warte_<9:time.sleep(.1)
    lp=g(f"/api/lauf?chat={r['chat']}&id={r['nachricht']}");r2=tu('senden',chat=r['chat'],text='Nimm lieber Grün',dazwischen=True);x=warte(r2);z=g('/api/chat?id='+r['chat'])['nachrichten'];fr=S()['anfragen'][-1]['messages']
    ok('Dazwischenreden: Angefangenes bleibt, neue Antwort kommt',x['status']=='fertig' and len(z)==4 and z[1]['status']=='fertig' and 5<len(z[1]['text'])<200 and 'dazwischengeredet' in z[1]['hinweis'] and any('Nimm lieber Grün' in str(q['messages']) and 'dazwischengesagt' in str(q['messages']) and z[1]['text'][:15] in str(q['messages'][-2]['content']) for q in S()['anfragen'][-3:]),(x,z))
    r=tu('senden',text='langsam nochmal Hallo',denken='low');r2=tu('senden',chat=r['chat'],text='Doch lieber kurz',dazwischen=True);x=warte(r2);ok('Dazwischenreden, bevor Text da ist',x['status']=='fertig' and any('langsam nochmal' in str(q['messages'][-1]['content']) and 'Doch lieber kurz' in str(q['messages'][-1]['content']) for q in S()['anfragen'][-3:]),x)
    # Tokens, Tempo, Kontext
    r=tu('senden',text='Zähl bitte');warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'][-1];ok('Tokens, Zeit und Kontext bei jeder Antwort',m['tokens']['geschrieben']==50 and m['tokens']['gemessen']==50 and m['tokens']['sekunden']>0 and m['voll']==150 and m['kontext']==32768,m)
    # Stellen auf dem Bildschirm
    d=tu('datei',name='Bildschirm.png',inhalt=base64.b64encode(png).decode(),ort=dict(B=1920,H=1080,x=0,y=0,b=960,h=540));r=tu('senden',text='Wo klicke ich',dateien=[d['id']]);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'][-1];k=m.get('marken') or {};ok('Stelle gezeigt, Block aus dem Text entfernt',m['text']=='Oben rechts auf das Zahnrad.' and len(k.get('stellen',[]))==1 and k['stellen'][0]['x']==.8 and k['stellen'][0]['b']==.1 and k['ort']['b']==960 and g('/api/bild?id='+k['bild'])['mime']=='image/png',m)
    # Office und eingescannte PDF
    import io,docx;from PIL import Image;o=io.BytesIO();w=docx.Document();w.add_paragraph('Geheimnis Achterbahn');w.save(o);d=tu('datei',name='w.docx',inhalt=base64.b64encode(o.getvalue()).decode());r=tu('senden',text='Was steht im Brief',dateien=[d['id']]);warte(r);ok('Word kommt an',any('Achterbahn' in str(q['messages'][-1]) for q in S()['anfragen'][-3:]))
    o=io.BytesIO();Image.new('RGB',(600,800),'white').save(o,'PDF');d=tu('datei',name='s.pdf',inhalt=base64.b64encode(o.getvalue()).decode());r=tu('senden',text='Was ist im Scan',dateien=[d['id']]);warte(r);ok('eingescannte PDF kommt als Bild an',d.get('seiten')==['image/jpeg'] and any('Was ist im Scan' in str(q['messages'][-1]) and 'data:image/jpeg' in str(q['messages'][-1]) for q in S()['anfragen'][-3:]),d)
    ok('altes Office: klare Meldung','altes Office' in tu('datei',name='x.doc',inhalt=base64.b64encode(b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1'+b'\0'*99).decode())['fehler'])
    # Große Dateien
    dat=lambda t:tu('datei',name='gross.txt',inhalt=base64.b64encode(t.encode()).decode())['id']
    r=tu('senden',text='Was steht ganz unten',dateien=[dat('Ein ganz normaler Satz. '*3000+'ENDMARKE')]);x=warte(r);z=g('/api/chat?id='+r['chat']);ok('große Datei kommt ganz an',x['status']=='fertig' and any('ENDMARKE' in str(q['messages']) and 'gekürzt' not in str(q['messages'][-1]) for q in S()['anfragen'][-2:]) and 'zu groß' not in z['nachrichten'][-1].get('hinweis',''),x);ok('langer Chat: Titel ohne KI',z['titel']=='Was steht ganz unten',z['titel'])
    r=tu('senden',text='Zahlen prüfen',dateien=[dat('12345;67890\n'*9000)]);x=warte(r);z=g('/api/chat?id='+r['chat']);q=S()['anfragen'][-1];i=str(q['messages']);ok('zu große Datei: gekürzt mit Hinweis und passt in den Kontext',x['status']=='fertig' and 'nur den Anfang' in z['nachrichten'][-1].get('hinweis','') and sum(x.isdigit() for x in i)+q['max_tokens']<32768,(z['nachrichten'][-1],q['max_tokens']))
    # Langes Gespräch wird zusammengefasst
    setz(geladen=8192);vor=len(S()['anfragen'])
    for i in range(7):r=tu('senden',chat=r['chat'],text='Hallo '+str(i)+' wort '*1100);x=warte(r)
    ok('langes Gespräch läuft weiter',x['status']=='fertig' and g('/api/chat?id='+r['chat'])['kurz'],x);mx=max(sum(len(str(m['content'])) for m in q['messages'])/3.1+q['max_tokens'] for q in S()['anfragen'][vor:]);ok('nie über dem Kontext',mx<8300,(mx,[(q['max_tokens'],[(m['role'],len(str(m['content']))) for m in q['messages']]) for q in S()['anfragen'][vor:] if sum(len(str(m['content'])) for m in q['messages'])/3.1+q['max_tokens']>8300]))
    # Dranbleiben und Papier
    r=tu('senden',text='Hallo Verbessern',denken='best');x=warte(r,zeit=40);c=r['chat'];h=lambda:g('/api/chat?id='+c)['nachrichten'][-1];m=h();ok('Verbessern: hört auf, wenn nichts mehr fehlt',x['text'].endswith('Verbessert.\nVerbessert.') and len(m['schritte'])==2 and m['status']=='fertig' and 'nach 2 Runden selbst nichts mehr' in m['hinweis'] and 'Verbessert.' not in m['erste'],(x,m))
    ok('Verbessern: lange nachgedacht, Chat hat Titel',g('/api/chat?id='+c)['titel']=='Flugspiel bauen' and any(q['reasoning_effort']=='high' for q in S()['anfragen']))
    v=tu('senden',chat=c,text='Ewig so',denken='best');warte(v,zeit=40);e=h();ok('Verbessern: immer derselbe Mangel',len(e['schritte'])==2 and 'denselben Mangel' in e['hinweis'],e)
    v=tu('senden',text='Pendel hin und her',denken='best');c=v['chat'];warte(v,zeit=40);e=h();ok('Verbessern: dreht sich nicht im Kreis',len(e['schritte'])==1 and 'von vorher' in e['hinweis'],e)
    c=r['chat'];v=tu('nochmal',chat=c,id=m['id'],denken='best')
    for _ in range(200):
        if g(f"/api/lauf?chat={c}&id={v['nachricht']}").get('runde',0)>1:break
        time.sleep(.05)
    tu('stopp',chat=c);warte(v);n2=next(q for q in [h()]);ok('Verbessern anhalten behält die ganze Fassung',n2['status']=='fertig' and n2['text'].startswith(m['erste'][:50]) and 'Angehalten' in n2['hinweis'],n2)
    import zipfile,io;p=tu('papier',chat=c,id=m['id'],art='pdf');q=tu('papier',chat=c,id=m['id'],art='docx');ok('PDF und Word',base64.b64decode(p['inhalt'])[:5]==b'%PDF-' and p['name'].endswith('.pdf') and 'berschrift' in zipfile.ZipFile(io.BytesIO(base64.b64decode(q['inhalt']))).read('word/document.xml').decode() and q['name'].endswith('.docx'),p)
    # Internet
    r=tu('senden',text='Nenne die drei Schlagzeilen auf tagesschau.de',netz=True);x=warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];fr=str(S()['anfragen'][-3:]);ok('genannte Seite direkt gelesen','Erste grosse Schlagzeile' in fr and 'Meldung aus dem Feed' in fr and 'Internet-Knopf ist an' in fr and 'tagesschau.de' in str(m[0].get('quellen')),(m[0],fr[:1500]))
    r=tu('senden',text='Arduino Neuheiten',netz=True);warte(r);ok('Suche ohne Konto, Unsinn aussortiert','falsch.example' not in str(g('/api/chat?id='+r['chat'])) and 'web.example.com' in str(g('/api/chat?id='+r['chat'])['nachrichten'][0].get('quellen')))
    r=tu('senden',text='leer bitte',netz=True);warte(r);ok('nichts gefunden ehrlich',bool(g('/api/chat?id='+r['chat'])['nachrichten'][1].get('hinweis')) and 'nichts Brauchbares' in str(S()['anfragen'][-3:]) )
    r=tu('senden',text='Gibt es gerade Spielangebote',netz=True);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];ok('ohne Suchdienst naheliegende Seite und Unterseite',[q['url'] for q in m[0].get('quellen',[])][:1]==['https://spiel.example.com/news/winter-sale'] and '50 Prozent' in str(S()['anfragen'][-3:]) and not m[1].get('hinweis') and 'boese' not in str(m[0]) and 'login' not in str(m[0]),m)
    r=tu('senden',text='voll Suche',netz=True);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];ok('Suchdienst voll: Wikipedia, ohne Aufforderung zur Anmeldung','wikipedia' in str(m[0].get('quellen')) and not m[1].get('hinweis'),m)
    r=tu('senden',text='voll Websuche',netz=True);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];ok('Websuche ohne Konto','web.example.com' in str(m[0].get('quellen')) and 'Pinbelegung steht hier' in str(S()['anfragen'][-3:]),m)
    r=tu('senden',text='Was ist neu in War Testspiel',netz=True);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];ok('Spielmeldungen','Steam' in str(m[0].get('quellen')) and 'Neue  Flugzeuge' in str(S()['anfragen'][-3:]).replace(' Neue ','Neue '),(m,str(S()['anfragen'][-2:])[-600:]))
    r=tu('senden',text='Was ist beim Pro Micro anders',netz=True);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];ok('Technikfrage: Anleitung fest mitgelesen, kein Lexikon','SparkFun' in str(m[0].get('quellen')) and 'nine analog inputs' in str(S()['anfragen'][-3:]) and 'wikipedia' not in str(m[0].get('quellen')),m)
    r=tu('senden',text='Ob es morgen regnet',netz=True);warte(r);m=g('/api/chat?id='+r['chat'])['nachrichten'];ok('Wetter','Testdorf' in str(m[0].get('quellen')) and '-4 bis 2 °C, leichter Schnee' in str(S()['anfragen'][-3:]),m)
    ok('falscher Schlüssel abgelehnt','fehler' in tu('einstellung',suchschluessel='abc'));tu('einstellung',suchschluessel='tvly-abcdefghijkl');ok('Schlüssel bleibt im Dienst',g('/api/einstellungen')['suchschluessel'] is True);tu('einstellung',suchschluessel='')
    # Archiv
    e=g('/api/einstellungen');A=D/'hdd/Pilot-Qwen-Archiv';ok('HDD von selbst gewählt',e['archiv']==str(D/'hdd') and e['archiv_da'],e)
    d=tu('datei',name='b.ino',inhalt=base64.b64encode(b'int archivzahl=7;').decode());r=tu('senden',text='Datei fürs Archiv',dateien=[d['id']]);warte(r);a=r['chat'];time.sleep(.5);tu('archiv',chat=a);ok('Chat liegt auf der HDD',(A/'chats'/(a+'.json')).exists() and not (D/'d/chats'/(a+'.json')).exists() and (A/'dateien'/(d['id']+'.txt')).exists() and not (D/'d/dateien'/(d['id']+'.txt')).exists())
    y=[q for q in g('/api/chats') if q['id']==a];ok('steht im Archiv',len(y)==1 and y[0].get('archiv'),y);ok('Archiv lesbar',len(g('/api/chat?id='+a)['nachrichten'])==2);ok('Lesen holt nicht zurück',(A/'chats'/(a+'.json')).exists())
    ok('Plattenwechsel gesperrt','fehler' in tu('einstellung',archiv=''));r=tu('senden',chat=a,text='Hallo weiter');warte(r);ok('Weiterschreiben holt zurück',(D/'d/chats'/(a+'.json')).exists() and not (A/'chats'/(a+'.json')).exists() and (D/'d/dateien'/(d['id']+'.txt')).exists() and len(g('/api/chat?id='+a)['nachrichten'])==4)
    tu('archiv',chat=a);(D/'hdd').rename(D/'weg');g('/api/chats');z=tu('senden',chat=a,text='Hallo ohne Platte');ok('ohne HDD klare Meldung, nichts verloren','nicht erreichbar' in z.get('fehler','') and (D/'weg/Pilot-Qwen-Archiv/chats'/(a+'.json')).exists() and not (D/'hdd').exists(),z);(D/'weg').rename(D/'hdd')
    z=tu('archiv');W=D/'w/Qwen-Werkstatt';ok('alte Sicherungen auf die HDD',z['sicherungen']==2 and sorted(p.name for p in W.glob('sicherung-*'))==['sicherung-2','sicherung-3'] and (A/'Werkstatt-Sicherungen/sicherung-0/a.txt').read_text()=='0',z);tu('weg',chat=a);ok('Archiv-Chat löschen und zurück',a not in [q['id'] for q in g('/api/chats')]);tu('zurueck',chat=a);ok('wieder da',a in [q['id'] for q in g('/api/chats')])
    # Spielmodus mit einem Programm, das so heißt wie War Thunder
    shutil.copy('/bin/sleep',D/'aces');G=sp.Popen([str(D/'aces'),'60'],cwd=D);G.kill();G.wait();q=D/'War Thunder';q.mkdir();shutil.copy('/bin/sleep',q/'aces')
    r=tu('senden',chat=c,text='langsam Spiel bitte');time.sleep(1);G=sp.Popen([str(q/'aces'),'60']);time.sleep(9);s=g('/api/stand');ok('Spiel erkannt',(s['spiel'] or {}).get('name')=='War Thunder',s);ok('Grafikkarte frei',S()['geladen']==0);ok('Antwort pausiert',g('/api/chat?id='+c)['nachrichten'][-1]['status']=='pause');ok('Werkstatt pausiert',any(w.startswith('pause:spiel') for w in S()['werk']))
    ok('kein Start im Spiel','fehler' in tu('qwen',an=True));r3=tu('senden',text='Hallo im Spiel');ok('Frage im Spiel wartet',warte(r3)['status']=='pause');G.kill();G.wait();time.sleep(13);ok('nach dem Spiel wieder an',S()['geladen']==32768 and not g('/api/stand')['spiel']);x=warte(r,zeit=40);ok('Antwort fortgesetzt',x['status']=='fertig',x);x=warte(r3,bis=('fertig',),zeit=20);ok('Frage aus dem Spiel nachgeholt',x['status']=='fertig',x)
    tu('weg',chat=c);ok('gelöscht',c not in [y['id'] for y in g('/api/chats')]);tu('zurueck',chat=c);ok('wiederhergestellt',c in [y['id'] for y in g('/api/chats')])
    tu('qwen',an=False);time.sleep(1);ok('Qwen aus',S()['geladen']==0)
    F.kill();F.wait();x=warte(tu('senden',text='Hallo'),zeit=70);ok('klare Meldung ohne LM Studio',x['status']=='fehler' and 'LM Studio' in g('/api/stand')['qwen']['fehler'],x)
    sys.path.insert(0,str(H.parent/'src/dienst'));sys.dont_write_bytecode=True;import spiel,netz
    N=lambda *a,b=True:spiel.name(list(a),1,lambda p:b)
    st='/home/e/.local/share/Steam/steamapps/common/'
    ok('War Thunder über Steam',N('/x/reaper','SteamLaunch','AppId=236390','--',st+'War Thunder/launcher')=='War Thunder');ok('Wallpaper Engine ist kein Spiel',N('/x/reaper','SteamLaunch','AppId=431960','--',st+'SteamLinuxRuntime_sniper/x',st+'wallpaper_engine/wallpaper64.exe')=='' and N('Z:\\steamapps\\common\\wallpaper_engine\\wallpaper64.exe')=='');ok('Windows-Spiel nur mit Grafik',N('Z:\\g\\Spiel.exe')=='Spiel' and N('Z:\\g\\Spiel.exe',b=False)=='');ok('Brave ist kein Spiel',N('/opt/brave/brave','--type=gpu')=='')
    for u in ('https://127.0.0.1/','https://localhost/','http://example.com/','https://192.168.178.1/'):
        try:netz.hole(u);e=False
        except OSError:e=True
        ok('Suche sperrt '+u,e)
finally:P.kill();F.kill()
log=D/'d/dienst.log';print(log.read_text()[-3000:] if log.exists() else 'kein Fehlerprotokoll');print(n-f,'von',n);shutil.rmtree(D,ignore_errors=True);sys.exit(bool(f))
