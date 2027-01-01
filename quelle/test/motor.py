"""Prüft den eigenen KI-Motor mit einem nachgeahmten llama-server. Aufruf: python3 motor.py"""
import hashlib,http.client,json,os,re,shutil,signal,subprocess as sp,sys,tarfile,tempfile,threading,time
from pathlib import Path
H=Path(__file__).resolve().parent;D=Path(tempfile.mkdtemp(prefix='motor-'));n=[0,0];sys.dont_write_bytecode=True
def ok(a,x,m=''):n[0]+=1;n[1]+=bool(x);print('ok  ' if x else 'FEHL',a,'' if x else str(m)[:900],flush=True)
L=D/'log.jsonl';L.write_text('');log=lambda:[json.loads(z) for z in L.read_text().splitlines()]
(D/'p/ki/programm/x').mkdir(parents=True);shutil.copy(H/'falschmotor.py',D/'p/ki/programm/x/llama-server');os.chmod(D/'p/ki/programm/x/llama-server',0o755);(D/'p/ki/fertig.txt').write_text('b13865-cuda')
M=D/'m/lms/Qwen4-35B-A3B-GGUF';M.mkdir(parents=True);(M/'Qwen4-35B-A3B-Q4_K_M.gguf').write_text('x');(M/'mmproj-Qwen4-35B-A3B-BF16.gguf').write_text('x');(D/'w/Qwen-Werkstatt').mkdir(parents=True)
E=dict(os.environ,PILOT_PORT='8172',PILOT_HANDYPORT='8173',PILOT_KIPORT='8174',PILOT_STUFEN='32768,65536,131072',PILOT_DATEN=str(D/'p/daten'),PILOT_MODELLE=str(D/'m'),PILOT_LM='127.0.0.1:9274',PILOT_WERKSTATT='127.0.0.1:9274',PILOT_WERKORDNER=str(D/'w/Qwen-Werkstatt'),PILOT_PLATTE=str(D),PILOT_BLEIBT='1',PILOT_TESTORT=str(H),PILOT_TESTLOG=str(L))
def roh(port,art,pfad,b=None,kopf={},host=None):
    k=http.client.HTTPConnection('127.0.0.1',port,timeout=30);k.request(art,pfad,json.dumps(b) if b is not None else None,dict({'Content-Type':'application/json','Host':host or '127.0.0.1:%d'%port},**kopf));r=k.getresponse();t=r.read();k.close();return r.status,t.decode()
def lebt(p):
    try:return Path(f'/proc/{p}/stat').read_text().split(') ')[1][0]!='Z'
    except OSError:return False
LM=sp.Popen([sys.executable,'-B',str(H/'falsch.py'),'9274']);time.sleep(.6);roh(9274,'POST','/api/v1/models/load',dict(context_length=8192))
def start():
    global key
    p=sp.Popen([sys.executable,'-I','-B',str(H.parent/'src/dienst/dienst.py')],env=E);ende=time.time()+15
    while time.time()<ende:
        try:key=re.search(r'name="?schluessel"? content="([^"]+)"|KEY ?= ?[\'"]([^\'"]+)|data-key="([^"]+)"',roh(8172,'GET','/')[1]);break
        except OSError:time.sleep(.1)
    key=next(g for g in key.groups() if g);return p
g=lambda u:json.loads(roh(8172,'GET',u,kopf={'X-Pilot':key})[1]);tu=lambda w,**b:json.loads(roh(8172,'POST','/api/'+w,b,{'X-Pilot':key})[1])
def bis(f,zeit=20):
    e=time.time()+zeit
    while time.time()<e:
        if f():return True
        time.sleep(.1)
    return False
lauf=lambda r:g(f"/api/lauf?chat={r['chat']}&id={r['nachricht']}");fertig=lambda r,z=20:(bis(lambda:lauf(r)['status'] not in('laeuft','wartet'),z),lauf(r))[1]
P=start()
try:
    ok('KI startet mit der App',bis(lambda:g('/api/stand')['qwen']['geladen']),g('/api/stand')['qwen']);st=[x for x in log() if 'start' in x]
    ok('zu wenig Platz: sparsamer noch einmal',len(st)==2 and '2900' in st[1]['start'] and '4100' in st[0]['start'],st);a=' '.join(st[-1]['start']);ok('Modell, Augen, Kontext',' --ctx-size 32768 ' in a and 'mmproj-Qwen4' in a and '--host 127.0.0.1' in a,a)
    ok('LM Studio hat die Karte freigegeben',json.loads(roh(9274,'GET','/S')[1])['geladen']==0);q=g('/api/stand')['qwen'];ok('Anzeige',q['kontext']==32768 and q['bilder'] and q['name']=='Qwen4 35B A3B',q)
    pid=st[-1]['pid'];port=int(st[-1]['start'][st[-1]['start'].index('--port')+1]);ok('Motor selbst ist verschlossen',roh(port,'POST','/v1/chat/completions',dict(messages=[dict(role='user',content='x')]))[0]==401);ok('Schlüssel nicht in der Befehlszeile','api-key' not in a)
    ok('Webseiten kommen nicht an die KI',roh(8174,'GET','/api/v1/models',kopf={'Origin':'https://boese.de'})[0]==403 and roh(8174,'GET','/api/v1/models',host='boese.de:8174')[0]==403 and roh(8174,'GET','/api/v1/models')[0]==200)
    r=tu('senden',text='Hallo',denken='off');x=fertig(r);ok('Antwort',x['status']=='fertig' and 'fett' in x['text'],x);r=tu('senden',text='Hallo zwei',denken='high');fertig(r);f=[x for x in log() if str(x.get('frage')).startswith('Hallo')];ok('Nachdenken aus und an',f[0]['effort']=='none' and f[-1]['effort']=='high' and f[-1]['budget']==4800,f)
    r=tu('senden',text='langsam bitte');bis(lambda:len(lauf(r)['text'])>9);tu('stopp',chat=r['chat']);x=fertig(r,4);ok('Anhalten wirkt sofort',x['status']=='angehalten' and bis(lambda:any('abgebrochen' in z for z in log()),4),x)
    r=tu('senden',text='leselang bitte');bis(lambda:any(x.get('frage')=='leselang bitte' for x in log()));z=time.time();tu('stopp',chat=r['chat']);x=fertig(r,7);ok('Anhalten wirkt auch beim Lesen',x['status']=='angehalten' and time.time()-z<1.5 and bis(lambda:any('lesen_abgebrochen' in y for y in log()),2),(x,time.time()-z))
    for i in range(3):r=tu('senden',text='langsam aus %d'%i);bis(lambda:len(lauf(r)['text'])>9);tu('qwen',an=False);x=fertig(r,8);ok('Ausschalten mitten in der Antwort: angehalten',x['status']=='angehalten',x)
    tu('qwen',an=True);bis(lambda:g('/api/stand')['qwen']['geladen']);pid=[x for x in log() if 'start' in x][-1]['pid']
    r=tu('senden',text='Hallo '+'Wort '*24000,denken='off');x=fertig(r,30);c=[y['start'] for y in log() if 'start' in y][-1];k=c[c.index('--ctx-size')+1];ok('voller Chat: eine Stufe höher',x['status']=='fertig' and k=='65536' and g('/api/stand')['qwen']['kontext']==65536,(k,x['status']))
    v=len([1 for y in log() if 'start' in y]);r2=tu('senden',text='Hallo kurz');fertig(r2);r3=tu('senden',chat=r['chat'],text='und weiter',denken='off');fertig(r3,30);ok('kein Hin und Her beim Chatwechsel',v==len([1 for y in log() if 'start' in y]));ok('nichts zusammengefasst',not g('/api/chat?id='+r['chat'])['kurz'])
    Path(str(L)+'.eng').write_text('131072');r4=tu('senden',chat=r['chat'],text='Nummer zwei '+'Wort '*30000,denken='off');x=fertig(r4,60);q=g('/api/stand')['qwen'];ok('größte Stufe passt nicht: bleibt bei der alten und fasst sichtbar zusammen',x['status']=='fertig' and q['kontext']==65536 and not q['fehler'],(x['status'],q));tu('qwen',an=False);bis(lambda:not g('/api/stand')['qwen']['geladen']);tu('qwen',an=True);ok('nach dem nächsten Start wieder klein und schnell',bis(lambda:g('/api/stand')['qwen']['kontext']==32768));pid=[y for y in log() if 'start' in y][-1]['pid']
    (D/'hdd/Q').mkdir(parents=True);(D/'hdd/Q/Qwen3.8-27B-Q4_K_M.gguf').write_text('x');(D/'m/lms/Q').symlink_to(D/'hdd/Q');(D/'hdd/Q/kreis').symlink_to(D/'m');ok('Modell hinter einer Verknüpfung',bis(lambda:'qwen3.8-27b' in roh(8174,'GET','/v1/models')[1],25))
    q=D/'War Thunder';q.mkdir();shutil.copy('/bin/sleep',q/'aces');r=tu('senden',text='langsam im Spiel');bis(lambda:len(lauf(r)['text'])>9);S=sp.Popen([str(q/'aces'),'60']);ok('Spiel: KI ist weg, Karte frei',bis(lambda:not lebt(pid),15) and bis(lambda:lauf(r)['status']=='pause',5),lauf(r));S.kill();S.wait()
    ok('nach dem Spiel geht es von selbst weiter',bis(lambda:g('/api/stand')['qwen']['geladen'],30) and fertig(r,30)['status']=='fertig',lauf(r));pid=[x for x in log() if 'start' in x][-1]['pid']
    tu('qwen',an=False);ok('Ausschalten beendet das Programm',bis(lambda:not lebt(pid) and not g('/api/stand')['qwen']['geladen'],8));r=tu('senden',text='Hallo drei');ok('nächste Frage schaltet wieder ein',fertig(r)['status']=='fertig',lauf(r));pid=[x for x in log() if 'start' in x][-1]['pid']
    tu('qwen',an=False);bis(lambda:not lebt(pid),8);c,t=roh(8174,'POST','/v1/chat/completions',dict(model='qwen/qwen4-35b-a3b',messages=[dict(role='user',content='Hallo Werkstatt')],max_tokens=50,reasoning_effort='none'));ok('Werkstatt fragt: KI geht dafür an',c==200 and 'DONE' in t,t);ok('Name wie bisher','"qwen/qwen4-35b-a3b"' in roh(8174,'GET','/v1/models')[1] and '"loaded"' in roh(8174,'GET','/api/v0/models')[1]);pid=[x for x in log() if 'start' in x][-1]['pid']
    os.kill(pid,signal.SIGKILL);time.sleep(.5);r=tu('senden',text='Hallo vier');ok('abgestürzte KI kommt wieder',fertig(r)['status']=='fertig',lauf(r));pid=[x for x in log() if 'start' in x][-1]['pid']
    tu('qwen',an=False);bis(lambda:not lebt(pid),8);Path(str(L)+'.hdd').write_text('');n0=len(log());r=tu('senden',text='Hallo Platte');bis(lambda:any('start' in y for y in log()[n0:]));time.sleep(.5);z=time.time();tu('stopp',chat=r['chat']);x=fertig(r,9);ok('Anhalten, während das Modell lädt',x['status']=='angehalten' and time.time()-z<8 and not g('/api/stand')['qwen']['fehler'],(x,time.time()-z));Path(str(L)+'.hdd').unlink();r=tu('senden',text='Hallo danach');ok('danach lädt es wieder',fertig(r)['status']=='fertig',lauf(r));pid=[x for x in log() if 'start' in x][-1]['pid']
    P.kill();P.wait();ok('stürzt die App ab, bleibt nichts übrig',bis(lambda:not lebt(pid),5));L.write_text('');P=start();tu('einstellung',selbststart=False);P.terminate();P.wait(15);L.write_text('');P=start();time.sleep(3);ok('Selbststart abschaltbar',not log(),log())
    ok('nichts mitgeschrieben',not any('langsam im Spiel' in f.read_text(errors='ignore') for f in (D/'p').rglob('*') if f.is_file() and 'chats' not in str(f)))
    # Laden mit Prüfsumme
    sys.path.insert(0,str(H.parent/'src/dienst'));import ki
    (D/'t1/llama-b1').mkdir(parents=True);(D/'t2/rt').mkdir(parents=True);shutil.copy(H/'falschmotor.py',D/'t1/llama-b1/llama-server');os.chmod(D/'t1/llama-b1/llama-server',0o755);(D/'t2/rt/libcudart.so.13').write_text('x');P2=[]
    for i,o in (('a','t1'),('b','t2')):
        with tarfile.open(D/(i+'.tar.gz'),'w:gz') as t:t.add(next((D/o).iterdir()),next((D/o).iterdir()).name)
        b=(D/(i+'.tar.gz')).read_bytes();P2.append((i+'.tar.gz',hashlib.sha256(b).hexdigest(),len(b)))
    os.environ.update(PILOT_TESTORT=str(H),PILOT_TESTLOG=str(L));ki.lader=lambda u:open(D/u.rsplit('/',1)[1],'rb');m=ki.Motor(D/'neu/ki',print,8175,[D/'m']);m.o.mkdir(parents=True);ki.PAKETE=P2;m.hole();ok('Laden und Einrichten',m.da() and (m.programm().parent/'libcudart.so.13').exists(),m.lage())
    ki.PAKETE=[(P2[0][0],'0'*64,P2[0][2])];m2=ki.Motor(D/'neu2/ki',lambda e:0,8176,[D/'m']);m2.o.mkdir(parents=True);m2.hole();ok('falsche Prüfsumme abgelehnt',not m2.bereit() and 'Prüfsumme' in m2.stand['fehler'] and not any(m2.o.iterdir()),m2.lage())
    gross=D/'riesig';gross.touch();os.truncate(gross,17*10**9);ok('langsame Platte bekommt mehr Zeit',m.frist(dict(pfad=gross))>1200 and m.frist(dict(pfad=D/'hdd/Q/Qwen3.8-27B-Q4_K_M.gguf'))==300);Path(str(L)+'.hdd').write_text('');os.environ['PILOT_LADEFRIST']='2';n0=len(log())
    try:m.an('qwen3.8-27b',32768);e=''
    except ki.Fehler as ex:e=str(ex)
    ok('Frist vorbei: klare Meldung, kein zweiter Versuch','langsamen Festplatte' in e and len([1 for y in log()[n0:] if 'start' in y])==1,e);Path(str(L)+'.hdd').unlink()
    f=D/'p/daten/dienst.log';ok('kein Fehlerprotokoll',not f.exists(),f.exists() and f.read_text()[-700:])
finally:P.terminate();LM.terminate()
print(n[1],'von',n[0]);os._exit(n[0]!=n[1])
