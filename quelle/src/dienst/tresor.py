"""Pilot Qwen | Verschlossener Bereich „Berichtsheft“. Alles darin liegt nur verschlüsselt auf der Platte (AES-256-GCM aus OpenSSL).
Das Passwort wird nirgends gespeichert. Es öffnet über scrypt den eigentlichen Schlüssel, und der steht nur im Arbeitsspeicher, solange offen ist.
Jedes Fenster, das mit dem Passwort geöffnet hat, bekommt einen eigenen Schein. Ohne Schein kommt auch auf diesem PC niemand über die App heran."""
import base64, ctypes, ctypes.util, hashlib, hmac, json, os, re, secrets, threading, time, unicodedata
from pathlib import Path
KENN=b'PQT1';PAUSE=900;S=threading.RLock()
class Fehler(Exception):pass
def krypto():
    for n in ('libcrypto.so.3',ctypes.util.find_library('crypto')):
        try:
            c=ctypes.CDLL(n) if n else None
            if c:break
        except OSError:c=None
    if not c:raise Fehler('Auf diesem PC fehlt OpenSSL 3, deshalb kann ich nicht verschlüsseln.')
    c.EVP_CIPHER_CTX_new.restype=c.EVP_aes_256_gcm.restype=ctypes.c_void_p;return c
def gcm(key,iv,daten,aad,marke=None):
    """Ohne Marke verschlüsseln, liefert (Daten, Marke). Mit Marke entschlüsseln und prüfen."""
    c=krypto();zu=marke is None;f='EVP_Encrypt' if zu else 'EVP_Decrypt';x=ctypes.c_void_p(c.EVP_CIPHER_CTX_new());n=ctypes.c_int();out=ctypes.create_string_buffer(len(daten)+16);p=ctypes.c_void_p
    def ruf(name,*a):
        if getattr(c,name)(*a)!=1:raise Fehler('Die Datei ist beschädigt oder gehört nicht hierher.' if not zu else 'Das Verschlüsseln ging nicht.')
    try:
        ruf(f+'Init_ex',x,p(c.EVP_aes_256_gcm()),None,key,iv);ruf(f+'Update',x,None,ctypes.byref(n),aad,len(aad));l=0
        if daten:ruf(f+'Update',x,out,ctypes.byref(n),daten,len(daten));l=n.value
        if not zu:ruf('EVP_CIPHER_CTX_ctrl',x,0x11,16,ctypes.create_string_buffer(marke,16))
        ruf(f+'Final_ex',x,ctypes.byref(out,l),ctypes.byref(n));l+=n.value
        if zu:m=ctypes.create_string_buffer(16);ruf('EVP_CIPHER_CTX_ctrl',x,0x10,16,m);return ctypes.string_at(out,l),m.raw
        return ctypes.string_at(out,l)
    finally:ctypes.memset(out,0,len(out)) if not zu else None;c.EVP_CIPHER_CTX_free(x)
def zu(key,b,name):iv=secrets.token_bytes(12);d,m=gcm(key,iv,b,name.encode());return KENN+iv+m+d
def auf(key,b,name):
    if b[:4]!=KENN or len(b)<32:raise Fehler('Die Datei ist beschädigt oder gehört nicht hierher.')
    return gcm(key,b[4:16],b[32:],name.encode(),b[16:32])
def ableiten(pw,salz,n):return hashlib.scrypt(unicodedata.normalize('NFC',pw).encode(),salt=salz,n=n,r=8,p=1,maxmem=2**28,dklen=32)
def claude_da():
    """Läuft auf diesem PC gerade Claude? Dann bleibt der Bereich zu, denn Claude hätte dieselben Rechte wie der Mensch."""
    for p in Path('/proc').glob('[0-9]*'):
        try:
            if p.stat().st_uid!=os.getuid():continue
            a=(p/'cmdline').read_bytes().split(b'\0')[:3];n=(p/'comm').read_text().strip().lower()
        except OSError:continue
        if n in ('claude','claude-desktop','claude-code') or any(os.path.basename(x).lower() in (b'claude',b'claude-desktop',b'claude-code') or b'@anthropic-ai/claude' in x for x in a):return True
    return False
def stumm():
    """Andere Programme dürfen den Speicher dieses Dienstes nicht lesen, und bei einem Absturz entsteht kein Abbild davon."""
    try:ctypes.CDLL(None).prctl(4,0,0,0,0)
    except (OSError,AttributeError):pass
class Tresor:
    def __init__(s,ordner):s.o=Path(ordner);s.key=None;s.scheine={};s.chats={};s.zuletzt=0.0;s.blick=(0.0,False);s.probe='';s.trotz=False
    def da(s):return (s.o/'schloss.json').is_file()
    def offen(s):return s.key is not None
    def claude(s):
        if time.time()-s.blick[0]>2:s.blick=(time.time(),claude_da())
        return s.blick[1]
    def schloss(s,pw,key):
        if not isinstance(pw,str) or len(pw)<10:raise Fehler('Das Passwort braucht mindestens 10 Zeichen. Drei oder vier Wörter sind gut zu merken.')
        salz=secrets.token_bytes(16);n=2**17;s.o.mkdir(parents=True,exist_ok=True);os.chmod(s.o,0o700);f=s.o/'schloss.json';t=f.with_suffix('.neu')
        t.write_text(json.dumps(dict(art=1,salz=salz.hex(),n=n,schluessel=base64.b64encode(zu(ableiten(pw,salz,n),key,'schloss')).decode())));os.chmod(t,0o600);t.replace(f)
    def entriegeln(s,pw):
        x=json.loads((s.o/'schloss.json').read_text())
        if x['n'] not in (2**15,2**16,2**17,2**18):raise Fehler('Das Schloss ist beschädigt.')
        try:return auf(ableiten(pw if isinstance(pw,str) else '',bytes.fromhex(x['salz']),x['n']),base64.b64decode(x['schluessel']),'schloss')
        except Fehler:time.sleep(1);raise Fehler('Das Passwort stimmt nicht.')
    def rein(s,pw,neu=False):
        with S:
            if s.claude():raise Fehler('Auf diesem PC arbeitet gerade Claude. Solange bleibt das Berichtsheft zu. Beende Claude, dann geht es auf.')
            if neu:
                if s.da():raise Fehler('Das Berichtsheft gibt es schon.')
                k=secrets.token_bytes(32);s.schloss(pw,k)
            else:k=s.entriegeln(pw)
            stumm();s.key=k;t=secrets.token_urlsafe(32);s.scheine[hashlib.sha256(t.encode()).digest()]=time.time();s.zuletzt=time.time();return t
    def aendern(s,alt,neu):
        with S:s.schloss(neu,s.entriegeln(alt))
    def gilt(s,t):
        h=hashlib.sha256((t or '').encode()).digest();return s.key is not None and any(hmac.compare_digest(h,x) for x in s.scheine)
    def raus(s):
        with S:s.key=None;s.scheine.clear();s.chats.clear();s.probe='';s.trotz=False
    def zu(s,b,name):
        k=s.key
        if k is None:raise Fehler('Das Berichtsheft ist zu.')
        return zu(k,b,name)
    def auf(s,b,name):
        k=s.key
        if k is None:raise Fehler('Das Berichtsheft ist zu.')
        return auf(k,b,name)
def lm_spur(marke,ordner=None):
    """Steht dieses Kennwort in den Protokollen von LM Studio? Nur nach dem einen zufälligen Wort wird gesucht."""
    m=marke.encode()
    for o in ordner or [Path.home()/'.lmstudio',Path.home()/'.cache/lm-studio']:
        for u in ('server-logs','logs','conversations'):
            for f in (o/u).rglob('*') if (o/u).is_dir() else ():
                try:
                    if not f.is_file() or f.stat().st_mtime<time.time()-120:continue
                    with f.open('rb') as h:h.seek(max(0,f.stat().st_size-8_000_000));t=h.read()
                    if m in t:return True
                except OSError:pass
    return False
