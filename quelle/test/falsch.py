"""Nachgeahmtes LM Studio und nachgeahmte Werkstatt für die Tests."""
import json,sys,time,threading
from http.server import *
S=dict(geladen=0,anfragen=[],werk=[],weg=False)
def antwort(ms,mt):
    f=ms[-1]['content'];f=f if isinstance(f,str) else f[0]['text']
    if 'Was muss im Internet' in f and 'Testspiel' in f:return '{"seite":"","suche":"Testspiel Update","aktuell":true,"spiel":"War Testspiel"}','stop'
    if 'Was muss im Internet' in f and 'regnet' in f:return '{"seite":"","suche":"Wetter Testdorf","wetter":"Testdorf"}','stop'
    if 'Was muss im Internet' in f and 'Spielangebote' in f:return '{"seite":"","suche":"voll Spielangebote","aktuell":false,"nah":["https://spiel.example.com/news"],"worte":"Rabatt, Sale"}','stop'
    if 'Das sind Fotos aus einem Spiel' in f:return 'Foto 1 zeigt eine graue Fläche.\nDas Büro fehlt.','stop'
    if 'nimm das Spiel selbst ab' in f:return 'Auf den Fotos ist das Spiel zu sehen, fertig.','stop'
    if 'Auftrag: Klangprobe' in f:return 'Erst die Töne.\n```musik datei=ton/falsch\ntrompeterl: C4\n```\n```musik datei=ton/thema.ogg\nschleife\nspieluhr: C5:1 E5:1\n```\n```gdscript datei=haupt.gd\nextends Node\nfunc _ready() -> void:\n\tvar s: AudioStreamWAV = load("res://ton/thema.wav")\n\tKlang.spiele(self, s)\n\tprint("SCHLEIFE ", s.loop_mode, " ", snappedf(s.get_length(), 0.1))\n```','stop'
    if 'Male ein Karussell' in f:return 'Gern.\n```bild titel=Karussell format=quer\nan old carousel at night\n```\n```bild titel=Schnee vorlage=Karussell\nmake it snowy\n```','stop'
    if 'Auftrag: Plakat' in f:return 'Ich male.\n```bild datei=bilder/plakat.png groesse=512x768\na circus poster\n```\n```bild datei=../raus.png\nx\n```','stop'
    if 'Spieluhrmelodie' in f:return 'Hier ist sie.\n```musik titel=Kleine Spieluhr\ntempo 120\nspieluhr: C5:1 E5:1 G5:1 C6:1\n```\nUnd kaputt:\n```musik titel=Kaputt\nspieluhr: Q9\n```','stop'
    if 'Auftrag: Geist' in f:return 'Los.\n```gdscript datei=haupt.gd\nextends Node\nfunc _ready() -> void:\n\tgibts_nicht()\n```','stop'
    if 'Auftrag: Namenlos' in f:return 'Hier der Code.\n```python\n'+'\n'.join('a%d=1'%i for i in range(15))+'\n```','stop'
    if 'hat keinen Dateinamen' in f:return 'Gut.\n```benenne\n1: viele.py\n```','stop'
    if 'Das Spiel hat Fehler' in f:return 'Ich behebe es.\n```gdscript datei=haupt.gd\nextends Node\nfunc _ready() -> void:\n\tprint("hallo")\n```','stop'
    alles=' '.join(str(m['content']) for m in ms)
    if 'Prüfe deine Antwort streng' in f and 'Ewig' in alles:return 'Der Rand stimmt nicht.','stop'
    if 'Prüfe deine Antwort streng' in f and 'Pendel' in alles:S['pruef2']=S.get('pruef2',0)+1;return ['Alpha fehlt oben im Kopf.','Zuviel Text bei Gamma und Delta.'][S['pruef2']%2],'stop'
    if 'Diese Mängel hast du' in f and 'Pendel' in alles:t=ms[-2]['content'];return (t[:-7] if t.endswith('Pendelt') else t+'Pendelt'),'stop'
    if 'Prüfe deine Antwort streng' in f:S['pruef']=S.get('pruef',0)+1;return ('FERTIG' if S['pruef']%3==0 else 'Der Titel fehlt, langsam.'),'stop'
    if 'Diese Mängel hast du' in f:return ms[-2]['content']+'\nVerbessert.','stop'
    if 'Titel aus' in f:return 'Flugspiel bauen','stop'
    if 'unterbrochen' in f:return 'Zeile 40\nZeile 41\nZeile 42 Ende.','stop'
    if 'lang' in f:return '\n'.join('Zeile '+str(i) for i in range(41)),'length'
    if 'kreis' in f:return 'Das hier ist immer wieder derselbe Satz, ganz ohne Ende. '*200,'stop'
    if 'Kaputt' in f:return 'Hier:\n```html datei=kaputt.html\n<!doctype html><body><h1>Kaputt</h1><script>\nlet a=1\ngibtsnicht()\n</script></body>\n```','stop'
    if 'rot' in f:return 'Jetzt rot.\n```aenderung datei=spiel.html\n<<<<<<< SEARCH\n  background:blue\n=======\n  background:red\n>>>>>>> REPLACE\n```','stop'
    if 'passt nicht' in f:return '```aenderung datei=spiel.html\n<<<<<<< SEARCH\ngibt es nicht\n=======\nx\n>>>>>>> REPLACE\n```','stop'
    if 'Auftrag: Knopf' in f:return 'Ich lege es an.\n```cpp datei=Knopf.ino\nvoid setup(){gibtEsNicht();}\nvoid loop(){}\n```','stop'
    if 'lässt sich nicht übersetzen' in f and 'gibtEsNicht' in f:return 'Die Funktion gibt es nicht.\n```aenderung datei=Knopf.ino\n<<<<<<< SEARCH\nvoid setup(){gibtEsNicht();}\n=======\nvoid setup(){pinMode(2,INPUT_PULLUP);}\n>>>>>>> REPLACE\n```','stop'
    if 'Auftrag: Stur' in f or 'kaputt.py' in f:return 'Nochmal.\n```python datei=kaputt.py\ndef x(:\n```','stop'
    if 'Auftrag: Rechne' in f:return 'Ich probiere es.\n```python datei=r.py\nprint(6*7)\n```\n```starte\npython3 r.py\n```\n```lies\n../../geheim\n```','stop'
    if 'Ist der Auftrag ganz erfüllt' in f:return 'Fertig, der Taster hängt an Pin 2.','stop'
    if 'Wo klicke' in f:return 'Oben rechts auf das Zahnrad.\n```zeigen\n[{"bbox_2d":[800,100,900,200],"label":"Hier <b>klicken"},{"bbox_2d":[5,5,2000,9],"label":"falsch"}]\n```','stop'
    if 'Spiel' in f:return 'Hier ist dein Spiel.\n\n```html datei=spiel.html\n<!doctype html><html><style>\nbody{margin:0;color:#fff;font:30px sans-serif;\n  background:blue\n}</style><body>Flugspiel\n<script>localStorage.setItem("a",1);fetch("http://127.0.0.1:8132/api/chats").then(r=>document.title="LECK").catch(()=>0)</script></body></html>\n```\nViel Spaß!','stop'
    return '## Überschrift\nDas ist **fett** mit `code`.\n\n- eins\n- zwei\n  - innen\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```cpp\nvoid setup(){}\n```\n<img src=x onerror=alert(1)> SYS:'+str('Pro Micro' in ms[0]['content'])+' N:'+str(len(ms)),'stop'
class H(BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def j(s,x,c=200):
        b=json.dumps(x).encode();s.send_response(c);s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def do_GET(s):
        if s.path=='/S':return s.j(S)
        if s.path=='/app/stand':return s.j(dict(aktiv=False,phase=''))
        s.j(dict(models=[dict(type='llm',key='qwen/qwen4-35b-a3b',display_name='Qwen 4',capabilities=dict(vision=True,reasoning=dict(allowed_options=['off','low','high'])),loaded_instances=[dict(id='q',config=dict(context_length=S['geladen']))] if S['geladen'] else [])]))
    def do_POST(s):
        b=json.loads(s.rfile.read(int(s.headers['Content-Length'])) or b'{}')
        if s.path.startswith('/app/'):S['werk'].append(s.path[5:]+':'+b['grund']+':'+s.headers.get('X-Werkstatt',''));return s.j({})
        if s.path=='/setz':S.update(b);return s.j({})
        if s.path.endswith('/unload'):S['geladen']=0;return s.j({})
        if s.path.endswith('/load'):time.sleep(.5);S['geladen']=b['context_length'];return s.j({})
        if S.get('log'):open(S['log'],'a').write(json.dumps(b,ensure_ascii=False)+'\n')
        S['anfragen'].append(b);t,g=antwort(b['messages'],b['max_tokens']);s.send_response(200);s.end_headers()
        def w(x):s.wfile.write(b'data: '+json.dumps(x).encode()+b'\n\n');s.wfile.flush()
        try:
            if b['reasoning_effort']!='none':
                for x in ('Ich ','überlege.'):w(dict(choices=[dict(delta=dict(reasoning_content=x))]));time.sleep(.1)
            langsam='langsam' in str(b['messages'][-1]['content']) or 'gemach' in str(b['messages'])
            for i in range(0,len(t),9):w(dict(choices=[dict(delta=dict(content=t[i:i+9]))]));time.sleep(.3 if langsam else .004)
            w(dict(choices=[dict(delta={},finish_reason=g)]));w(dict(choices=[],usage=dict(prompt_tokens=100,completion_tokens=50)));s.wfile.write(b'data: [DONE]\n\n')
        except OSError:S['anfragen'][-1]['abbruch']=True
class T(ThreadingHTTPServer):daemon_threads=True
if __name__=='__main__':T(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
