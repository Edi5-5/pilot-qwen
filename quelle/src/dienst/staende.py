"""Pilot Qwen | Stände: Webseiten und Spiele ergeben sich aus dem Gespräch. Jede Fassung bleibt abrufbar."""
import re
BLOCK=re.compile(r'^```([^\n`]*)\n(.*?)^```[ \t]*$',re.S|re.M)
TEIL=re.compile(r'^<{5,} ?SEARCH[ \t]*\n(.*?)\n?^={5,}[ \t]*\n(.*?)\n?^>{5,} ?REPLACE[ \t]*$',re.S|re.M)
def aendern(code,block):
    """SEARCH/REPLACE anwenden. Liefert None, wenn eine Stelle fehlt oder mehrfach vorkommt."""
    l=TEIL.findall(block)
    if not l:return None
    for alt,neu in l:
        if not alt.strip():return None
        if code.count(alt)==1:code=code.replace(alt,neu,1);continue
        z=code.split('\n');a=[x.strip() for x in alt.strip('\n').split('\n')];t=[i for i in range(len(z)-len(a)+1) if [x.strip() for x in z[i:i+len(a)]]==a]   # Einrückung darf abweichen
        if len(t)!=1:return None
        z[t[0]:t[0]+len(a)]=neu.split('\n');code='\n'.join(z)
    return code
def aus(nachrichten):
    """[{id, name, nummer, nachricht, code, passt}] in der Reihenfolge des Gesprächs."""
    da={};zahl={};out=[]
    for m in nachrichten:
        if m['rolle']!='qwen' or m.get('status') in ('laeuft','wartet'):continue
        for k,(kopf,code) in enumerate(BLOCK.findall(m['text'])):
            art=(kopf.split() or [''])[0].lower();n=re.search(r'(?:datei|file)\s*=\s*["\']?([\w.\- äöüÄÖÜß]+?)["\']?\s*$',kopf);name=n[1] if n else ''
            if art in ('aenderung','änderung'):
                name=name or next(reversed(da),'');neu=aendern(da[name],code) if name in da else None
            elif art in ('html','htm') or name.endswith(('.html','.htm')):
                if not re.search(r'<(?:!doctype|html|body|canvas|script|div|svg|main|h1)',code,re.I):continue
                if not name:name='seite.html'
                neu=code
            else:continue
            if neu is not None:da.pop(name,None);da[name]=neu;zahl[name]=zahl.get(name,0)+1
            out.append(dict(id=m['id']+'-'+str(k),name=name or 'Datei',nummer=zahl.get(name,0) if neu is not None else 0,nachricht=m['id'],code=neu or '',passt=neu is not None))
    return out
MELDER='''<script>(()=>{const s=(t,z)=>parent.postMessage({pilot:'fehler',text:String(t).slice(0,400),zeile:z|0},'*');addEventListener('error',e=>s(e.message||'Etwas lädt nicht',e.lineno-1),true);addEventListener('unhandledrejection',e=>s(e.reason&&e.reason.message||e.reason));const m=new Map();try{localStorage}catch{const l={getItem:k=>m.has(k)?m.get(k):null,setItem:(k,v)=>m.set(k,String(v)),removeItem:k=>m.delete(k),clear:()=>m.clear()};Object.defineProperty(window,'localStorage',{value:l});Object.defineProperty(window,'sessionStorage',{value:l})}})()</script>'''
def fuer_vorschau(code):
    """Der Melder steht in einer eigenen ersten Zeile, damit die Zeilennummern stimmen."""
    m=re.match(r'\s*<!doctype[^>]*>',code,re.I);return (m[0].strip() if m else '<!doctype html>')+MELDER+'\n'+(code[m.end():] if m else code)
