"""Bereich Code über den Dienst, mit nachgemachtem Qwen. Aufruf: python3 code.py  (braucht arduino-cli, siehe werkbank.py)"""
import json,os,re,subprocess as sp,sys,tempfile,time,urllib.request,urllib.error;from pathlib import Path
H=Path(__file__).resolve().parent;D=Path(tempfile.mkdtemp());(D/'w/Qwen-Werkstatt').mkdir(parents=True);(D/'hdd').mkdir()
F=sp.Popen([sys.executable,H/'falsch.py','9284']);B=sp.Popen([sys.executable,'-B',H/'mitnetz.py'],env=dict(os.environ,PILOT_PORT='8182',PILOT_HANDYPORT='8183',PILOT_DATEN=str(D/'d'),PILOT_LM='127.0.0.1:9284',PILOT_WERKSTATT='127.0.0.1:9284',PILOT_WERKORDNER=str(D/'w/Qwen-Werkstatt'),PILOT_BLEIBT='1',PILOT_PLATTE=str(D/'hdd'),PILOT_CODE=str(D/'code')));n=[0,0]
def ok(a,x,m=''):n[0]+=1;n[1]+=bool(x);print('ok  ' if x else 'FEHL',a,'' if x else repr(m)[:1800])
U='http://127.0.0.1:8182'
for _ in range(50):
    try:K=re.search(r"KEY='([^']+)'",urllib.request.urlopen(U,timeout=2).read().decode())[1];break
    except OSError:time.sleep(.2)
def g(p,b=None):
    try:return json.loads(urllib.request.urlopen(urllib.request.Request(U+p,None if b is None else json.dumps(b).encode(),{'X-Pilot':K}),timeout=90).read())
    except urllib.error.HTTPError as ex:return json.loads(ex.read())
tu=lambda w,**b:g('/api/'+w,b)
def warte(r,s=60):
    z=time.time()
    while time.time()-z<s:
        m=next(m for m in g('/api/chat?id='+r['chat'])['nachrichten'] if m['id']==r['nachricht'])
        if m['status'] not in ('laeuft','wartet'):return m
        time.sleep(.15)
    return m
try:
    a=g('/api/codeprojekte');ok('Übersicht',a['arduino'] and a['abschottung'] and a['projekte']==[],a)
    ok('Name mit Pfad entschärft','fehler' in tu('codeprojekt',name='../..'));p=tu('codeprojekt',name='Knopf Test',brett='arduino:avr:micro');w=D/'code/Knopf Test';ok('Ordner angelegt',w.is_dir() and 'fehler' in tu('codeprojekt',name='Knopf Test'),p)
    r=tu('senden',text='Auftrag: Knopf bitte',code=p['id']);m=warte(r);t=(w/'Knopf.ino').read_text();ok('Qwen schreibt, Compiler findet den Fehler, Qwen behebt ihn',m['status']=='fertig' and 'INPUT_PULLUP' in t and [x['gut'] for s in m['werk'] for x in s['taten']]==[True,False,True,True] and m['text']=='Fertig, der Taster hängt an Pin 2.' and 'Geprüft: Knopf: übersetzt für Pro Micro' in m['hinweis'],m)
    c=g('/api/chat?id='+r['chat']);ok('Chat kennt das Projekt',c['code']['name']=='Knopf Test' and c['staende']==[] and m['tokens']['geschrieben']==150,c)
    S=json.loads(urllib.request.urlopen('http://127.0.0.1:9284/S').read())['anfragen'];x=[q for q in S if 'Auftrag: Knopf' in str(q['messages'])][0]['messages'];ok('Qwen kennt Regeln, Board und Bibliotheken','datei=Name.ino' in x[0]['content'] and 'Joystick' in x[-1]['content'] and 'Ordner ist noch leer' in x[-1]['content'])
    (w/'eigen.txt').write_text('meins');r=tu('senden',text='Auftrag: Rechne etwas',code=p['id']);m=warte(r);z=[x for s in m['werk'] for x in s['taten']];ok('Programm gestartet, Ausgabe da, fremder Pfad abgelehnt',any(x['art']=='starte' and x['gut'] and x['mehr'].strip()=='42' for x in z) and any(x['art']=='lies' and not x['gut'] for x in z),m)
    ok('zurücknehmen',tu('codezurueck',chat=r['chat'],id=r['nachricht'])=={} and not (w/'r.py').exists() and (w/'eigen.txt').read_text()=='meins' and 'INPUT_PULLUP' in (w/'Knopf.ino').read_text())
    q=tu('codeprojekt',name='Stur');r=tu('senden',text='Auftrag: Stur',code=q['id']);m=warte(r);ok('dreht nicht ewig, sagt es ehrlich',m['status']=='fertig' and 'allein nicht weiter' in m['text'] and 'Achtung: Python-Syntaxfehler' in m['hinweis'] and len(m['werk'])<9,m)
    r=tu('senden',text='Auftrag: Knopf gemach',code=q['id'],denken='low')
    time.sleep(1.5);tu('stopp',chat=r['chat']);m=warte(r,8);ok('anhalten',m['status']=='angehalten' and m['text'].startswith('Angehalten'),m)
    import base64;d=tu('datei',name='alt.ino',inhalt=base64.b64encode(b'void setup(){}\nvoid loop(){}').decode());s=tu('codeprojekt',name='Anhang');r=tu('senden',text='Hallo',code=s['id'],dateien=[d['id']]);warte(r);ok('angehängtes Programm landet im Ordner',(D/'code/Anhang/alt.ino').is_file())
    x=tu('codepruefen',id=s['id']);ok('von Hand prüfen',x['gut'] is True and 'übersetzt' in x['kopf'],x);y=g('/api/codeprojekt?id='+s['id']);ok('Dateiliste und Datei ansehen',y['dateien'][0]['name']=='alt.ino' and 'setup' in g('/api/codeprojekt?id='+s['id']+'&datei=alt.ino')['text'] and 'fehler' in g('/api/codeprojekt?id='+s['id']+'&datei=../Stur/kaputt.py'),y)
    tu('codeprojekt',id=s['id'],weg=True);ok('aus der Liste nehmen lässt den Ordner liegen',(D/'code/Anhang/alt.ino').is_file() and len(g('/api/codeprojekte')['projekte'])==2)
    r=tu('senden',text='Auftrag: Namenlos',code=q['id']);m=warte(r);ok('Block ohne Namen: nachgefragt und gespeichert',(D/'code/Stur/viele.py').read_text().count('=1')==15 and m['status']=='fertig',m)
    v=tu('codeprojekt',name='Klangspiel',brett='godot');r=tu('senden',text='Auftrag: Klangprobe',code=v['id']);m=warte(r);z=[x for s_ in m['werk'] for x in s_['taten']];ok('Musik fürs Spiel: Fehler gemeldet, Datei da, Schleife in Godot',[x['gut'] for x in z[:4]]==[False,True,True,True] and 'trompeterl' in z[0]['mehr'] and (D/'code/Klangspiel/ton/thema.wav').read_bytes()[:4]==b'RIFF' and 'spieluhr' in (D/'code/Klangspiel/ton/thema.wav.txt').read_text() and 'SCHLEIFE 1 1.2' in z[3]['mehr'],z)
    v=tu('codeprojekt',name='Nachtwache',brett='godot');r=tu('senden',text='Auftrag: Geist',code=v['id']);m=warte(r);z=[x for s_ in m['werk'] for x in s_['taten']];ok('Godot: Qwen baut, Probe findet Fehler, Qwen behebt ihn',(D/'code/Nachtwache/klang.gd').is_file() and [x['gut'] for x in z[:4]]==[True,False,True,True] and 'haupt.gd:3' in z[1]['mehr'] and 'ohne Fehler' in m['hinweis'],m)
    b=z[4].get('bilder') or [{}];y=g('/api/codeprojekt?id='+v['id']+'&foto='+str(b[0].get('name')));S=json.loads(urllib.request.urlopen('http://127.0.0.1:9284/S').read())['anfragen'];ok('Qwen bekommt Fotos vom Spiel zur Abnahme',len(z)==6 and 'Das Büro fehlt' in z[5]['mehr'] and not z[5]['gut'] and any('zweiter Blick' in str(q['messages'][-1]) for q in S) and len(b)==2 and 'ACHTUNG' in str([q['messages'][-1] for q in S if 'nimm das Spiel selbst ab' in str(q['messages'][-1])][0])[:3000] and y.get('bild','').startswith('iVBOR') and 'fehler' in g('/api/codeprojekt?id='+v['id']+'&foto=../../x.png') and 'Auf den Fotos' in m['text'],(z[4:],m['text'],str(y)[:200]))
    S=json.loads(urllib.request.urlopen('http://127.0.0.1:9284/S').read())['anfragen'];x=[q for q in S if 'Auftrag: Geist' in str(q['messages'])][0]['messages'];ok('Godot-Regeln nur dort','Godot 4.8' in x[0]['content'] and 'class_name Klang' in x[-1]['content'] and 'Arduino-Bibliotheken' not in x[-1]['content'] and all('Nachtwache' in str(q['messages']) or 'Klangspiel' in str(q['messages']) for q in S if 'Godot 4.8' in str(q['messages'][0])));ok('ohne Bildschirm klare Meldung','Bildschirm' in tu('codespiel',id=v['id'],start=True).get('fehler',''))
    h=tu('heft',passwort='erfunden-zum-testen',neu=True);K_=h.get('schein');q_=urllib.request.Request(U+'/api/codeprojekte',headers={'X-Pilot':K,'X-Heft':K_ or ''})
    try:urllib.request.urlopen(q_);zu=False
    except urllib.error.HTTPError as ex:zu=ex.code in (404,423)
    ok('im Berichtsheft gibt es den Bereich nicht',zu)
finally:B.kill();F.kill()
print(n[1],'von',n[0]);sys.exit(n[0]!=n[1])
