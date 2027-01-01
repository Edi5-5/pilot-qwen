"""Pilot Qwen | Word, Excel, PowerPoint, OpenDocument und PDF lesen, nur mit Bordmitteln. Zwischendateien gibt es keine, denn hier können Dateien aus dem Berichtsheft durchlaufen."""
import datetime,io,posixpath,re,shutil,subprocess as sp,zipfile
import xml.etree.ElementTree as ET
MAX_TEIL=60_000_000;MAX_ZELLEN=200_000;MAX_SEITEN=12;MAX_BILDER=8
class Unlesbar(Exception):pass
def _art(e):return e.tag.rsplit('}',1)[-1] if isinstance(e.tag,str) else ''
def _eig(e,n):return next((v for k,v in e.attrib.items() if k.rsplit('}',1)[-1]==n),'')
class Paket:
    def __init__(s,x):
        try:s.z=zipfile.ZipFile(io.BytesIO(x));s.da=set(s.z.namelist())
        except zipfile.BadZipFile:raise Unlesbar('Die Datei ist beschädigt.')
    def roh(s,n):
        with s.z.open(n) as f:b=f.read(MAX_TEIL+1)
        if len(b)>MAX_TEIL:raise Unlesbar('In der Datei steckt zu viel auf einmal.')
        return b
    def xml(s,n):
        b=s.roh(n)
        if b'<!DOCTYPE' in b[:4000] or b'<!ENTITY' in b:raise Unlesbar('Die Datei ist ungewöhnlich aufgebaut, das lese ich sicherheitshalber nicht.')
        return ET.fromstring(b)
    def ziele(s,n):
        """Verweise eines Teils: Kennung zu Dateiname."""
        o,d=posixpath.split(n);r=f'{o}/_rels/{d}.rels'
        return {_eig(e,'Id'):posixpath.normpath(posixpath.join(o,_eig(e,'Target'))) if not _eig(e,'Target').startswith('/') else _eig(e,'Target')[1:] for e in s.xml(r)} if r in s.da else {}
    def bilder(s,ordner):
        l=[]
        for n in sorted((n for n in s.da if n.startswith(ordner) and re.search(r'\.(png|jpe?g)$',n,re.I)),key=lambda n:[int(t) if t.isdigit() else t for t in re.split(r'(\d+)',n)]):
            if 8000<s.z.getinfo(n).file_size<5_000_000:l.append(('image/png' if n.lower().endswith('png') else 'image/jpeg',s.roh(n)))
        return l
def _word_text(e):
    """Text eines Absatzes. Gelöschtes aus der Änderungsverfolgung und doppelte Ersatzdarstellungen zählen nicht."""
    a=_art(e)
    if a in ('Fallback','del','pPr','rPr','instrText'):return ''
    if a=='t':return e.text or ''
    if a=='tab':return '\t'
    if a in ('br','cr'):return '\n'
    return ''.join(_word_text(k) for k in e)
def _tafel(zeilen):return '\n'.join('| '+' | '.join(re.sub(r'\s*\n\s*',' / ',z.strip()) for z in r)+' |' for r in zeilen)
def _word_block(e):
    out=[]
    for k in e:
        a=_art(k)
        if a=='p':
            t=_word_text(k);p=next((x for x in k if _art(x)=='pPr'),());stil=next((_eig(x,'val') for x in p if _art(x)=='pStyle'),'');m=re.match(r'(?:heading|berschrift|überschrift)\s*(\d)',stil,re.I)
            if t.strip():out.append(('#'*int(m[1])+' ' if m and m[1]!='0' else '- ' if any(_art(x)=='numPr' for x in p) else '')+t.strip('\n'))
        elif a=='tbl':out.append(_tafel([['\n'.join(_word_block(c)) for c in r if _art(c)=='tc'] for r in k if _art(r)=='tr']))
        elif a in ('sdt','sdtContent','ins'):out+=_word_block(k)
    return out
def word(p):return '\n\n'.join(_word_block(next(e for e in p.xml('word/document.xml') if _art(e)=='body')))
def _spalte(i):
    s=''
    while i:i,r=divmod(i-1,26);s=chr(65+r)+s
    return s
def _blatt(name,zeilen):
    zeilen=[(n,z) for n,z in zeilen if any(z.values())]
    if not zeilen:return f'## Tabelle „{name}“\n(leer)'
    b=max(max(k for k,v in z.items() if v) for _,z in zeilen)
    return f'## Tabelle „{name}“\n| Zeile | '+' | '.join(_spalte(i) for i in range(1,b+1))+' |\n'+_tafel([[str(n)]+[z.get(i,'') for i in range(1,b+1)] for n,z in zeilen])
def _kommazahl(t):
    try:f=float(t)
    except ValueError:return t
    return str(int(f)) if f==int(f) and abs(f)<1e15 else format(f,'.12g').replace('.',',')
def excel(p):
    w=p.xml('xl/workbook.xml');ziele=p.ziele('xl/workbook.xml');texte=[]
    if 'xl/sharedStrings.xml' in p.da:texte=[''.join(t.text or '' for r in e if _art(r)!='rPh' for t in r.iter() if _art(t)=='t') for e in p.xml('xl/sharedStrings.xml')]
    null=datetime.datetime(1904,1,1) if any(_eig(e,'date1904') in ('1','true') for e in w if _art(e)=='workbookPr') else datetime.datetime(1899,12,30);eigene={};formate=[]
    if 'xl/styles.xml' in p.da:
        for e in p.xml('xl/styles.xml'):
            if _art(e)=='numFmts':eigene={_eig(f,'numFmtId'):_eig(f,'formatCode') for f in e}
            if _art(e)=='cellXfs':formate=[_eig(f,'numFmtId') for f in e]
    def zeigt(t,stil):
        k=formate[int(stil)] if stil.isdigit() and int(stil)<len(formate) else '0';f=re.sub(r'"[^"]*"|\[[^\]]*\]|\\.','',eigene.get(k,''));n=int(k or 0)
        try:
            if 14<=n<=22 or 45<=n<=47 or re.search('[dyhs]',f,re.I):
                v=float(t);d=null+datetime.timedelta(seconds=round(v*86400));return d.strftime('%H:%M' if v<1 else '%d.%m.%Y' if v==int(v) else '%d.%m.%Y %H:%M')
            if n in (9,10) or '%' in f:return _kommazahl(str(float(t)*100))+' %'
        except (ValueError,OverflowError):pass
        return _kommazahl(t)
    out=[];zahl=0
    for b in next((e for e in w if _art(e)=='sheets'),()):
        n=ziele.get(next((v for k,v in b.attrib.items() if k.endswith('}id')),''),'')
        if n not in p.da:continue
        zeilen=[];nr=0
        for r in (r for d in p.xml(n) if _art(d)=='sheetData' for r in d):
            nr=int(_eig(r,'r') or nr+1);z={};sp_=0
            for c in r:
                m=re.match('[A-Z]+',_eig(c,'r'));sp_=sum((ord(x)-64)*26**i for i,x in enumerate(reversed(m[0]))) if m else sp_+1;art=_eig(c,'t');v=next((k.text or '' for k in c if _art(k)=='v'),'');f=next((k.text or '' for k in c if _art(k)=='f'),'')
                if art=='s':v=texte[int(v)] if v.isdigit() and int(v)<len(texte) else ''
                elif art=='inlineStr':v=''.join(t.text or '' for t in c.iter() if _art(t)=='t')
                elif art=='b':v='WAHR' if v=='1' else 'FALSCH'
                elif art not in ('str','e') and v:v=zeigt(v,_eig(c,'s') or '0')
                if f:v+=f' (={f[:200]})'
                if v:z[sp_]=v;zahl+=1
            zeilen.append((nr,z))
            if zahl>MAX_ZELLEN:break
        out.append(_blatt(_eig(b,'name'),zeilen))
        if zahl>MAX_ZELLEN:out.append('(Der Rest der Datei fehlt hier, sie hat zu viele Zellen.)');break
    return '\n\n'.join(out)
def _folie(e):
    out=[]
    for k in e.iter():
        if _art(k)=='p' and 'drawingml' in k.tag:
            t=''.join((x.text or '') if _art(x)=='t' else '\n' if _art(x)=='br' else '' for x in k.iter() if _art(x) in ('t','br')).strip()
            if t:out.append(t)
    return '\n'.join(out)
def powerpoint(p):
    z=p.ziele('ppt/presentation.xml');l=[z.get(next((v for k,v in e.attrib.items() if k.endswith('}id')),''),'') for e in p.xml('ppt/presentation.xml').iter() if _art(e)=='sldId'];out=[]
    for i,n in enumerate(x for x in l if x in p.da):
        t=f'## Folie {i+1}\n'+(_folie(p.xml(n)) or '(kein Text)');no=next((x for x in p.ziele(n).values() if 'notesSlide' in x and x in p.da),'')
        if no:
            a=re.sub(r'\n?\d+$','',_folie(p.xml(no))).strip()
            if a:t+='\nNotizen: '+a
        out.append(t)
    return '\n\n'.join(out)
def _offen_text(e):
    a=_art(e);t={'tab':'\t','line-break':'\n','s':' '*min(100,int(_eig(e,'c') or 1))}.get(a,'') if a in ('tab','line-break','s') else '' if a in ('tracked-changes','annotation') else (e.text or '')+''.join(_offen_text(k) for k in e)
    return t+(e.tail or '')
def _offen_absatz(e):
    t=e.tail;e.tail=None
    try:return _offen_text(e).strip()
    finally:e.tail=t
def _offen_tabelle(e):
    zeilen=[];nr=0;zahl=0
    for r in (r for r in e.iter() if _art(r)=='table-row'):
        z={};s=0
        for c in r:
            if _art(c) not in ('table-cell','covered-table-cell'):continue
            m=int(_eig(c,'number-columns-repeated') or 1);v='\n'.join(x for x in (_offen_absatz(k) for k in c if _art(k) in ('p','h')) if x);f=_eig(c,'formula')
            if v and f:v+=' (='+re.sub(r'^\w+:=','',f)[:200]+')'
            if v:
                for i in range(min(m,60)):z[s+i+1]=v;zahl+=1
            s+=m
        m=int(_eig(r,'number-rows-repeated') or 1)
        for i in range(min(m,60) if z else 1):zeilen.append((nr+i+1,z))
        nr+=m
        if zahl>MAX_ZELLEN:break
    return zeilen
def offen(p):
    b=next(e for e in p.xml('content.xml') if _art(e)=='body');out=[]
    def geh(e):
        for k in e:
            a=_art(k)
            if a=='table':
                z=_offen_tabelle(k);out.append(_blatt(_eig(k,'name'),z) if _art(b[0])=='spreadsheet' else _tafel([[v.get(i,'') for i in range(1,max(v,default=0)+1)] for _,v in z if v]))
            elif a in ('p','h'):
                t=_offen_absatz(k)
                if t:out.append(('#'*min(6,int(_eig(k,'outline-level') or 1))+' ' if a=='h' else '')+t)
            elif a=='page':out.append(f"## Folie {sum(x.startswith('## Folie') for x in out)+1}");geh(k)
            elif a!='tracked-changes':geh(k)
    geh(b);return '\n\n'.join(out)
def office(x):
    """Text und eingebettete Bilder einer Office-Datei. None, wenn es keine ist."""
    p=Paket(x)
    try:
        if 'word/document.xml' in p.da:return word(p),p.bilder('word/media/')
        if 'xl/workbook.xml' in p.da:return excel(p),p.bilder('xl/media/')
        if 'ppt/presentation.xml' in p.da:return powerpoint(p),p.bilder('ppt/media/')
        if 'content.xml' in p.da:return offen(p),p.bilder('Pictures/')
    except Unlesbar:raise
    except (ET.ParseError,KeyError,ValueError,IndexError,StopIteration,RuntimeError,NotImplementedError,zipfile.BadZipFile,RecursionError,OSError) as ex:raise Unlesbar('Die Datei ist beschädigt oder mit einem Passwort geschützt.') from ex
    return None
def _lauf(a,x,zeit):
    try:return sp.run(a,input=x,capture_output=True,timeout=zeit)
    except sp.TimeoutExpired:raise Unlesbar('Die PDF braucht zu lange zum Lesen.')
def pdf(x):
    """Text, Bilder der Seiten ohne Text und ein Hinweis, falls Seiten fehlen."""
    if not shutil.which('pdftotext'):raise Unlesbar('PDF-Dateien kann ich auf diesem PC noch nicht lesen, das Programm pdftotext fehlt.')
    r=_lauf(['pdftotext','-layout','-enc','UTF-8','-','-'],x,60);s=r.stdout.decode('utf8','replace').split('\f')
    if r.returncode:raise Unlesbar('Die PDF lässt sich nicht öffnen. Ist sie mit einem Passwort geschützt?')
    if len(s)>1 and not s[-1].strip():s.pop()
    leer=[i for i,t in enumerate(s) if len(re.sub(r'\s','',t))<25];bilder=[];hinweis='';kann=bool(shutil.which('pdftoppm'))
    for i in leer[:MAX_SEITEN] if kann else ():
        b=_lauf(['pdftoppm','-jpeg','-jpegopt','quality=82','-scale-to','1500','-f',str(i+1),'-l',str(i+1),'-'],x,40).stdout
        if b[:3]==b'\xff\xd8\xff':bilder.append(('image/jpeg',b));s[i]=s[i].strip()+f'\n(Seite {i+1} ist ein Bild und hängt als Bild {len(bilder)} an.)'
    fehlt=len(leer)-len(bilder)
    if fehlt and len(leer)>len(s)//2 or len(leer)>MAX_SEITEN:hinweis=f'{fehlt} eingescannte Seiten sieht Qwen nicht.' if bilder else ''
    if hinweis:s.append('('+hinweis+')')
    if not bilder and not re.sub(r'\s','',''.join(s)):raise Unlesbar('In dieser PDF steht kein lesbarer Text, wahrscheinlich ist sie eingescannt.'+('' if kann else ' Das Programm pdftoppm zum Ansehen fehlt.'))
    return '\n\n'.join(t.rstrip() for t in s),bilder,hinweis
