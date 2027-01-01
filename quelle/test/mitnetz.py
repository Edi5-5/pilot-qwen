"""Startet den Dienst mit nachgemachtem Internet."""
import sys,runpy,json,pathlib
Q=pathlib.Path(__file__).parent.parent/'src/dienst';sys.path.insert(0,str(Q));sys.dont_write_bytecode=True
import netz
LOG=[]
def hole(url,body=None,spruenge=4,grenze=0,kopf=None):
    if 'tagesschau.de' in url and 'rss' not in url:return '<html><link rel="alternate" type="application/rss+xml" href="/index~rss2.xml"><nav>Menü</nav><span class="teaser__headline">Erste grosse Schlagzeile des Tages</span><p>'+'Langer Text der Startseite, damit es reicht. '*9+'</p></html>'
    if 'rss2.xml' in url:return '<?xml version="1.0"?><rss><item><title>Meldung aus dem Feed</title><link>https://www.tagesschau.de/x</link><pubDate>Fri, 01 Jan 2027</pubDate></item></rss>'
    if 'api.tavily.com' in url:
        if b'voll' in body:LOG.append(1);raise netz.Voll('600')
        if b'leer' in body:return '{"results":[]}'
        return json.dumps(dict(results=[dict(title='Arduino Treffer',url='https://beispiel.de/a',content='Arduino Inhalt '*20)]))
    if 'wikipedia' in url and 'voll' in url and 'api.php' in url:return '{"query":{"search":[{"title":"voll Artikel"}]}}'
    if 'wiki/voll' in url:return '<p>'+'Wikipedia über voll und ganz. '*9+'</p>'
    if 'wikipedia' in url:return '{"query":{"search":[]}}'
    if url=='https://spiel.example.com/news':return '<title>Spiel News</title><a href="/login?x=rabatt">Rabatt</a><a href="https://boese.com/rabatt">Rabatt</a><a href="/news/winter-sale"><div>Winter Sale</div></a>'+'<p>Viele Meldungen vom Spiel stehen hier untereinander.</p>'*5
    if url=='https://spiel.example.com/news/winter-sale':return '<title>Winter Sale</title>'+'<p>Im Winter Sale gibt es 50 Prozent Rabatt auf alle Flugzeuge bis zum 11. Januar.</p><p>Premium Konten sind 35 Prozent billiger im Sale.</p>'
    raise OSError('weg')
netz.hole=hole
import os,tresor
tresor.claude_da=lambda:os.path.exists(os.environ.get('PILOT_TESTCLAUDE','/gibtsnicht'))    # im Testrechner läuft Claude immer
if os.environ.get('PILOT_TESTPAUSE'):tresor.PAUSE=float(os.environ['PILOT_TESTPAUSE'])
sys.argv=[str(Q/'dienst.py')];runpy.run_path(str(Q/'dienst.py'),run_name='__main__')
