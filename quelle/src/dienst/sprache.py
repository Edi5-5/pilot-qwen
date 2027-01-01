"""Pilot Qwen | Einsprechen und Vorlesen. Alles läuft auf diesem PC und nur auf dem Prozessor, Aufnahmen werden nie gespeichert.
Benutzt sherpa-onnx (Apache 2.0), die Erkennung Parakeet TDT 0.6b v3 von NVIDIA (CC BY 4.0) die Piper-Stimme Thorsten (CC0) und die Lautschrift von piper-tts/espeak-ng (GPL 3, eigener Prozess).
Einmal werden rund 660 MB geladen, jede Datei mit fester Prüfsumme."""
import hashlib, json, os, platform, re, shutil, struct, subprocess as sp, sys, tarfile, threading, time, urllib.request, zipfile
from pathlib import Path
HIER=Path(__file__).resolve().parent;FASSUNG='2.0.4-2';MODELL='https://github.com/k2-fsa/sherpa-onnx/releases/download/'
RAD={
 "310": [
  "https://files.pythonhosted.org/packages/5a/8a/8fc9903935f7f81c0a70e5b44a360337089e52dc29d056f4f7875584aa91/sherpa_onnx-2.0.4-cp310-cp310-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
  "d0616a24687c14d0e0edeb8345f16744065b6f5aa5cd5ddbb6c09ccf19e51177",
  5154475
 ],
 "311": [
  "https://files.pythonhosted.org/packages/37/b6/b22d8b0b457a78ba7c9153c02a4bbee000b7d719b128e0e8836fbaddef81/sherpa_onnx-2.0.4-cp311-cp311-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
  "7f7c2a8ba13506d3a0ac149939b5da541857c165d5df0c501db80d997df96a0f",
  5154364
 ],
 "312": [
  "https://files.pythonhosted.org/packages/43/73/eb35466015d61ef29a1e6f5c10fdc7ebf151108101e58e9082a5243d8f2c/sherpa_onnx-2.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
  "7b36dccf08068325026bd5424213c531620a2439b0e3486d8846e21a024d7210",
  5154874
 ],
 "313": [
  "https://files.pythonhosted.org/packages/6a/ca/f4ddeaa7ac802ff2097fa5535149ece68765334f6dc707d8e6373fe7a36e/sherpa_onnx-2.0.4-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
  "95bdde099e4dceb73d8579ee4a3840d0493522434345b80408f12cd1e2137079",
  5155286
 ],
 "314": [
  "https://files.pythonhosted.org/packages/d1/44/58b27ae47779c51bc4a4b530f8cfa4971dced655ebd5457fb15d9ec00df7/sherpa_onnx-2.0.4-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
  "2995513aec4686ff2f47b50550a08455120543bf7093abdf69c0dc2aa13da901",
  5160487
 ],
 "315": [
  "https://files.pythonhosted.org/packages/bd/ff/b7ad27526c2172b0a062fa463443c6e9f756de45ac2f10486863a223e44c/sherpa_onnx-2.0.4-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.whl",
  "2db83d51ffa329c96d5d8bfafcb75b8a09ad6867dc106f33c43198b2a9460d0b",
  5160473
 ]
}
KERN=('https://files.pythonhosted.org/packages/eb/49/72fc824414b42d3f0729f9b6ed7f43c1c506b085b0f927f6217ebcbe6c02/sherpa_onnx_core-2.0.4-py3-none-manylinux2014_x86_64.whl','085a997fd0d12f1b0dcc98c72dfeed8127be31d88399fb28122c524cb4585698',11797675)
WORT=('https://files.pythonhosted.org/packages/52/a0/4c6cbb48f649325f6085671316030e9cf359f21a8d57956735169aa00bc8/piper_tts-1.9.3-cp39-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.manylinux_2_28_x86_64.whl','f84d62c0135feead44764c4c01c4c16c6808dff6494318f77002213ed72d6002',34812500)
OHR=(MODELL+'asr-models/sherpa-onnx-nemo-parakeet-tdt-0.6b-v3-int8.tar.bz2','45894326b0394a80b928be7f80dad937e94275acd0ebbd8de356c95f4d539f9d',488140948)
MUND=(MODELL+'tts-models/vits-piper-de_DE-thorsten-high.tar.bz2','dd4ed1b0d42c30a1a4862fc2b243e8044d52b8889c9ff3d1e99e92028888bc4a',115591546)
class Fehler(Exception):pass
def netzlader(url):return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'Pilot-Qwen'}),timeout=60)
class Sprache:
    def __init__(s,ordner,protokoll):s.o=ordner;s.log=protokoll;s.l=threading.Lock();s.start_l=threading.Lock();s.p=None;s.zuletzt=0;s.stand=dict(laedt=False,prozent=0,fehler='')
    def marke(s):return FASSUNG+' '+platform.python_version_tuple()[1]
    def bereit(s):
        try:return (s.o/'fertig.txt').read_text()==s.marke()
        except OSError:return False
    def lage(s):return dict(s.stand,bereit=s.bereit())
    # ---- Einrichten
    def einrichten(s):
        with s.start_l:
            if s.stand['laedt'] or s.bereit():return
            v='3'+platform.python_version_tuple()[1]
            if v not in RAD or platform.machine()!='x86_64':raise Fehler('Für Python '+platform.python_version()+' gibt es die Spracherkennung noch nicht.')
            s.o.parent.mkdir(parents=True,exist_ok=True)
            if shutil.disk_usage(s.o.parent).free<2_500_000_000:raise Fehler('Dafür müssen 2,5 GB auf der SSD frei sein.')
            s.stand=dict(laedt=True,prozent=0,fehler='')
        threading.Thread(target=s.hole_alles,args=([('werk',RAD[v]),('werk',KERN),('wort',WORT),('mund',MUND),('ohr',OHR)],),daemon=True).start()
    def hole_alles(s,liste):
        neu=s.o.with_name(s.o.name+'.neu');ges=sum(p[2] for _,p in liste);da=0
        try:
            shutil.rmtree(neu,ignore_errors=True);neu.mkdir(parents=True)
            for wohin,(url,summe,gr) in liste:
                f=neu/'paket';h=hashlib.sha256();n=0
                with netzlader(url) as r,open(f,'wb') as aus:
                    while True:
                        b=r.read(262144)
                        if not b:break
                        n+=len(b)
                        if n>gr:raise Fehler('Eine Datei ist größer als erwartet. Es wurde nichts eingerichtet.')
                        h.update(b);aus.write(b);s.stand['prozent']=int((da+n)*92/ges)
                if h.hexdigest()!=summe:raise Fehler('Eine Prüfsumme stimmt nicht. Es wurde nichts eingerichtet.')
                da+=n;z=neu/wohin;z.mkdir(exist_ok=True)
                if url.endswith('.whl'):
                    with zipfile.ZipFile(f) as x:x.extractall(z,None if wohin!='wort' else [n for n in x.namelist() if n=='piper_tts/espeakbridge.so' or n.startswith('piper_tts/espeak-ng-data/')])
                else:
                    with tarfile.open(f,'r:bz2') as x:x.extractall(z,filter='data')
                    innen=next(p for p in z.iterdir() if p.is_dir());shutil.rmtree(innen/'test_wavs',ignore_errors=True);innen.rename(neu/'x');shutil.rmtree(z);(neu/'x').rename(z)
                f.unlink()
            s.stand['prozent']=95;p=s.starte(neu)
            try:
                _,wav=s.frage(p,dict(tun='sagen',text='Guten Morgen, das ist eine Probe.'));r,_=s.frage(p,dict(tun='hoeren',rate=struct.unpack('<I',wav[24:28])[0]),wav[44:])
                if 'probe' not in r['text'].lower():raise Fehler('Die Probe hat nicht geklappt: '+r['text'][:80])
            finally:s.toete(p)
            (neu/'fertig.txt').write_text(s.marke());s.aus();shutil.rmtree(s.o,ignore_errors=True);neu.rename(s.o);s.stand=dict(laedt=False,prozent=100,fehler='')
        except Exception as ex:
            s.log(ex);shutil.rmtree(neu,ignore_errors=True);s.stand=dict(laedt=False,prozent=0,fehler=str(ex) if isinstance(ex,Fehler) else 'Das Laden hat nicht geklappt. Versuch es später noch einmal.')
    # ---- Eigener Prozess: stürzt er ab oder braucht er viel Speicher, betrifft das die App nicht
    def starte(s,ort):return sp.Popen([sys.executable,'-I','-B',str(HIER/'sprechen.py'),str(ort)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.DEVNULL,preexec_fn=lambda:os.nice(4))
    def toete(s,p):
        p.kill();p.wait()
        for f in (p.stdin,p.stdout):
            try:f.close()
            except OSError:pass
    def frage(s,p,kopf,daten=b''):
        wecker=threading.Timer(120,p.kill);wecker.start()
        try:
            k=json.dumps(dict(kopf,laenge=len(daten))).encode()+b'\n';p.stdin.write(k+daten);p.stdin.flush();z=p.stdout.readline()
            if not z:raise Fehler('Die Spracherkennung ist abgestürzt. Versuch es noch einmal.')
            a=json.loads(z);b=p.stdout.read(a['laenge'])
        except (OSError,ValueError):raise Fehler('Die Spracherkennung ist abgestürzt. Versuch es noch einmal.')
        finally:wecker.cancel()
        if a.get('fehler'):raise Fehler(a['fehler'])
        return a,b
    def tu(s,kopf,daten=b''):
        if not s.bereit():raise Fehler('Die Sprache ist noch nicht eingerichtet.')
        with s.l:
            if s.p is None or s.p.poll() is not None:s.p=s.starte(s.o)
            s.zuletzt=time.time();r=s.frage(s.p,kopf,daten);s.zuletzt=time.time();return r
    def ruhe(s,sofort=False):
        """Nach fünf Minuten ohne Benutzung oder beim Spielen den Arbeitsspeicher freigeben."""
        if s.p and (sofort or time.time()-s.zuletzt>300) and s.l.acquire(blocking=False):
            try:s.aus()
            finally:s.l.release()
    def aus(s):
        p,s.p=s.p,None
        if p:s.toete(p)
    def hoeren(s,pcm,rate=16000):return namen(s.tu(dict(tun='hoeren',rate=rate),pcm)[0]['text'])
    def sagen(s,text):return s.tu(dict(tun='sagen',text=sprechbar(text)))[1]
NAMEN=[(r'\b(?:[KG]w[eä]nn?|Quenn?|Kuh[ -]?[Ww][eä]nn?|Kju[- ]?[wW]?[eä]nn?|Q[- ]?[Ww]en)\b','Qwen'),(r'\b[Aa]rdu[iy]no\b','Arduino'),(r'\b[Oo]r[ck]a[- ]?[Ss]li[ct]?[sz]er\b','OrcaSlicer'),(r'\b[Ww]ar ?[Tt]h?[uoa]nder\b','War Thunder'),(r'\b[Ff]ree ?[CK][Aa][Dd]\b','FreeCAD'),(r'\b[Pp]ro[- ]?[Mm]i[ck]ro\b','Pro Micro'),(r'\bKlod\b','Claude')]
def namen(t):
    for a,b in NAMEN:t=re.sub(a,b,t)
    return re.sub(r'\s+',' ',t).strip()
def sprechbar(t):
    t=re.sub(r'```.*?(```|$)',' Hier steht Code. ',t,flags=re.S);t=re.sub(r'\[([^\]]+)\]\([^)]+\)',r'\1',t);t=re.sub(r'https?://\S+',' ein Link ',t);t=re.sub(r'\[\d+\]','',t);t=re.sub(r'\|[ :|-]+\|','',t).replace('|',', ')
    t=re.sub(r'(?m)^\s*(#+|[-*+]|>)\s*','',t);t=re.sub(r'[*_`~#]','',t);t=re.sub(r'\bQwen\b','Kwenn',t);t=re.sub(r'[\U0001F000-\U0001FFFF\u2600-\u27BF]','',t);return re.sub(r'\s+',' ',t).strip()[:1500] or 'Nichts zum Vorlesen.'
