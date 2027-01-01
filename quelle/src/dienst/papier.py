"""Pilot Qwen | Antworten als PDF und Word. Alles entsteht im Arbeitsspeicher, auf die Platte kommt nur, was der Mensch selbst speichert."""
import html, io, re, time, zipfile, zlib
# ---------------------------------------------------------------- Text von Qwen in Blöcke zerlegen
def zeile(t):
    """[(Text, Art)], Art aus: '' fett kursiv code"""
    out=[];i=0
    for m in re.finditer(r'`([^`\n]+)`|\*\*([^*\n]+)\*\*|\*([^*\s][^*\n]*)\*|\[([^\]\n]+)\]\((https?://[^\s)]+)\)',t):
        if m.start()>i:out.append((t[i:m.start()],''))
        out.append((m[1],'code') if m[1] else (m[2],'fett') if m[2] else (m[3],'kursiv') if m[3] else (m[4]+' ('+m[5]+')',''));i=m.end()
    if i<len(t):out.append((t[i:],''))
    return out
LISTE=re.compile(r'^(\s*)([-*•]|\d+[.)])\s+(.*)')
def bloecke(t):
    z=t.replace('\r','').replace('\t','    ').split('\n');i=0;out=[]
    while i<len(z):
        l=z[i]
        if re.match(r'^\s*```',l):
            i+=1;c=[]
            while i<len(z) and not re.match(r'^\s*```\s*$',z[i]):c.append(z[i]);i+=1
            i+=1;out.append(('code',c));continue
        if not l.strip():i+=1;continue
        m=re.match(r'^(#{1,4})\s+(.*)',l)
        if m:out.append(('titel',min(3,len(m[1])),zeile(m[2])));i+=1;continue
        if re.match(r'^\s*([-*_])\1{2,}\s*$',l):out.append(('strich',));i+=1;continue
        if re.match(r'^\s*\|.*\|\s*$',l) and i+1<len(z) and re.match(r'^\s*\|[\s:|-]+\|\s*$',z[i+1]):
            r=[]
            while i<len(z) and re.match(r'^\s*\|.*\|\s*$',z[i]):r.append([x.strip() for x in z[i].strip()[1:-1].split('|')]);i+=1
            del r[1];n=max(map(len,r));out.append(('tabelle',[[zeile(x) for x in y+['']*(n-len(y))] for y in r]));continue
        m=LISTE.match(l)
        if m:
            s=m[3];i+=1
            while i<len(z) and z[i].strip() and re.match(r'^\s{2,}',z[i]) and not LISTE.match(z[i]):s+=' '+z[i].strip();i+=1
            out.append(('punkt',min(3,len(m[1])//2),m[2] if m[2][0].isdigit() else '•',zeile(s)));continue
        p=[re.sub(r'^>\s?','',l)];i+=1
        while i<len(z) and z[i].strip() and not re.match(r'^\s*```|^#{1,4}\s|^\s*\|.*\|\s*$',z[i]) and not LISTE.match(z[i]):p.append(re.sub(r'^>\s?','',z[i]));i+=1
        out.append(('absatz',[zeile(x) for x in p]))
    return out
# ---------------------------------------------------------------- PDF mit den Schriften, die jeder Betrachter mitbringt
HELV='278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584 761 556 761 222 556 333 1000 556 556 333 1000 667 333 1000 761 611 761 761 222 222 333 333 350 556 1000 333 1000 500 333 944 761 500 667 278 333 556 556 556 556 260 556 333 737 370 556 584 333 737 333 400 584 333 333 333 556 537 278 333 333 365 556 834 834 834 611 667 667 667 667 667 667 1000 722 667 667 667 667 278 278 278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611 556 556 556 556 556 556 889 500 556 556 556 556 278 278 278 278 556 556 556 556 556 556 556 584 611 556 556 556 556 500 556 500'.split()
FETT='278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584 761 556 761 278 556 500 1000 556 556 333 1000 667 333 1000 761 611 761 761 278 278 500 500 350 556 1000 333 1000 556 333 944 761 500 667 278 333 556 556 556 556 280 556 333 737 370 556 584 333 737 333 400 584 333 333 333 611 556 278 333 333 365 556 834 834 834 611 722 722 722 722 722 722 1000 722 667 667 667 667 278 278 278 278 722 722 778 778 778 778 778 584 778 722 722 722 722 667 667 611 556 556 556 556 556 556 889 556 556 556 556 556 278 278 278 278 611 611 611 611 611 611 611 584 611 611 611 611 611 556 611 556'.split()
ERSATZ={'→':'->','←':'<-','⇒':'=>','✓':'x','✔':'x','≤':'<=','≥':'>=','≠':'!=','≈':'~','−':'-','‑':'-','\u202f':' ','\u2009':' ','Ω':'Ohm','☐':'[ ]','☑':'[x]','⌀':'Ø','₀':'0','₁':'1','₂':'2','₃':'3'}
def ansi(t):return ''.join(ERSATZ.get(c,c) for c in t).encode('cp1252','ignore')
def breite(b,art,g):
    if art=='code':return len(b)*.6*g
    w=FETT if art=='fett' else HELV;return sum(int(w[c-32]) for c in b if c>=32)*g/1000
SCHRIFT={'':'F1','fett':'F2','kursiv':'F3','code':'F4'}
class Pdf:
    B,H,L,O,U=595.28,841.89,62.0,62.0,64.0                                  # A4, Ränder links/rechts, oben, unten
    def __init__(s):s.seiten=[];s.neu()
    def neu(s):s.s=[];s.seiten.append(s.s);s.y=s.H-s.O
    def platz(s,h):
        if s.y-h<s.U:s.neu()
    def wort(s,x,y,b,art,g):s.s.append(b'BT /%s %.1f Tf 1 0 0 1 %.2f %.2f Tm (%s) Tj ET'%(SCHRIFT[art].encode(),g,x,y,re.sub(rb'([\\()])',rb'\\\1',b)))
    def umbruch(s,teile,g,weit,fett=False):
        """In Zeilen brechen: [[(Bytes, Art, Breite)]]. Zu lange Wörter werden geteilt."""
        out=[[]];x=0
        for t,art in teile:
            art='fett' if fett and art!='code' else art
            for w in re.findall(r'\s+|\S+',t):
                b=ansi(w)
                if not b:continue
                if b.isspace():b=b' '
                n=breite(b,art,g)
                if x+n>weit and b!=b' ':
                    while n>weit:
                        k=next((k for k in range(len(b)-1,0,-1) if breite(b[:k],art,g)<=(weit-x if x<weit*.6 else 0)),0)
                        if k:out[-1].append((b[:k],art,breite(b[:k],art,g)));b=b[k:];n=breite(b,art,g)
                        out.append([]);x=0
                    if x+n>weit:out.append([]);x=0
                if b==b' ' and not out[-1]:continue
                out[-1].append((b,art,n));x+=n
        return [z for z in out if z] or [[]]
    def zeilen(s,l,x0,g,ab=1.42):
        for z in l:
            s.platz(g*ab);s.y-=g*ab;x=x0
            for b,art,n in z:s.wort(x,s.y+g*.3,b,art,g);x+=n
    def strich(s,x,y,x2,y2,grau=.75):s.s.append(b'%.2f G .6 w %.2f %.2f m %.2f %.2f l S'%(grau,x,y,x2,y2))
    def tabelle(s,r):
        n=len(r[0]);g=9.5;voll=s.B-2*s.L;w=[max(24.0,*(sum(breite(ansi(t),'fett',g) for t,_ in y[k])+10 for y in r)) for k in range(n)]
        if sum(w)>voll:
            fest=[min(x,voll/n) for x in w];rest=voll-sum(fest);mehr=sum(x-f for x,f in zip(w,fest)) or 1;w=[f+(x-f)*rest/mehr for x,f in zip(w,fest)]
        s.y-=4
        for j,y in enumerate(r):
            z=[s.umbruch(c,g,w[k]-10,j==0) for k,c in enumerate(y)];h=max(map(len,z))*g*1.35+6;s.platz(min(h,s.H-s.O-s.U));oben=s.y
            if j==0:s.strich(s.L,oben,s.L+sum(w),oben)
            x=s.L
            for k,c in enumerate(z):
                yy=oben-3
                for q in c:
                    yy-=g*1.35
                    if yy<s.U-20:break
                    xx=x+5
                    for b,art,m in q:s.wort(xx,yy+g*.3,b,art,g);xx+=m
                x+=w[k]
            s.y=oben-h;s.strich(s.L,s.y,s.L+sum(w),s.y);x=s.L
            for k in range(n+1):s.strich(x,oben,x,s.y);x+=w[k] if k<n else 0
        s.y-=8
    def fertig(s,titel):
        o=[b'<</Type/Catalog/Pages 2 0 R/Lang(de-DE)>>',b''];k=[]
        for i,n in enumerate(('Helvetica','Helvetica-Bold','Helvetica-Oblique','Courier')):o.append(b'<</Type/Font/Subtype/Type1/BaseFont/%s/Encoding/WinAnsiEncoding>>'%n.encode())
        o.append(b'<</Title <FEFF%s>/Producer(Pilot Qwen)>>'%titel.encode('utf-16-be').hex().upper().encode())
        for i,x in enumerate(s.seiten):
            if len(s.seiten)>1:s.s=x;b=b'%d / %d'%(i+1,len(s.seiten));s.wort(s.B/2-breite(b,'',8.5)/2,34,b,'',8.5)
            d=zlib.compress(b'\n'.join(x));o.append(b'<</Length %d/Filter/FlateDecode>>stream\n'%len(d)+d+b'\nendstream');o.append(b'<</Type/Page/Parent 2 0 R/MediaBox[0 0 %.2f %.2f]/Resources<</Font<</F1 3 0 R/F2 4 0 R/F3 5 0 R/F4 6 0 R>>>>/Contents %d 0 R>>'%(s.B,s.H,len(o)));k.append(len(o))
        o[1]=b'<</Type/Pages/Count %d/Kids[%s]>>'%(len(k),b' '.join(b'%d 0 R'%i for i in k));a=b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n';ort=[]
        for i,x in enumerate(o,1):ort.append(len(a));a+=b'%d 0 obj\n'%i+x+b'\nendobj\n'
        return a+b'xref\n0 %d\n0000000000 65535 f \n'%(len(o)+1)+b''.join(b'%010d 00000 n \n'%x for x in ort)+b'trailer<</Size %d/Root 1 0 R/Info 7 0 R>>\nstartxref\n%d\n%%%%EOF\n'%(len(o)+1,len(a))
def pdf(titel,text):
    p=Pdf();g=11;voll=p.B-2*p.L
    for b in bloecke(text):
        if b[0]=='titel':q={1:18,2:14.5,3:12}[b[1]];p.platz(q*3.4);p.y-=q*.55 if p.y<p.H-p.O else 0;p.zeilen(p.umbruch(b[2],q,voll,True),p.L,q,1.3);p.y-=4
        elif b[0]=='absatz':
            for t in b[1]:p.zeilen(p.umbruch(t,g,voll),p.L,g)
            p.y-=6
        elif b[0]=='punkt':
            x=p.L+8+b[1]*16;l=p.umbruch(b[3],g,voll-26-b[1]*16);p.platz(g*1.42);p.wort(x,p.y-g*1.12,ansi(b[2]),'',g);p.zeilen(l,x+18,g);p.y-=2
        elif b[0]=='code':
            p.y-=3
            for c in b[1]:p.zeilen([[(y,'code',0)] for y in [ansi(c)[i:i+86] for i in range(0,max(1,len(ansi(c))),86)]],p.L+6,9,1.3)
            p.y-=7
        elif b[0]=='strich':p.platz(14);p.y-=8;p.strich(p.L,p.y,p.B-p.L,p.y);p.y-=6
        else:p.tabelle(b[1])
    return p.fertig(titel)
# ---------------------------------------------------------------- Word
W='xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
def sauber(t):return html.escape(re.sub('[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff\ud800-\udfff]','',t),False)
def lauf(teile):
    a={'':'','fett':'<w:rPr><w:b/></w:rPr>','kursiv':'<w:rPr><w:i/></w:rPr>','code':'<w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:cs="Courier New"/></w:rPr>'}
    return ''.join('<w:r>'+a[k]+'<w:t xml:space="preserve">'+sauber(t)+'</w:t></w:r>' for t,k in teile)
def absatz(innen,stil='',mehr=''):return '<w:p>'+('<w:pPr>'+('<w:pStyle w:val="'+stil+'"/>' if stil else '')+mehr+'</w:pPr>' if stil or mehr else '')+innen+'</w:p>'
def docx(titel,text):
    k='';nummern=[];war=False
    for b in bloecke(text):
        if b[0]=='punkt' and b[2]!='•':
            if not war and b[1]==0:nummern.append(int(re.match(r'\d+',b[2])[0]))
            elif not nummern:nummern.append(1)
            war=True
        elif b[0]!='punkt':war=False
        if b[0]=='titel':k+=absatz(lauf(b[2]),'Heading'+str(b[1]))
        elif b[0]=='absatz':k+=absatz('<w:r><w:br/></w:r>'.join(lauf(t) for t in b[1]))
        elif b[0]=='punkt':k+=absatz(lauf(b[3]),'',f'<w:numPr><w:ilvl w:val="{b[1]}"/><w:numId w:val="{1 if b[2]=="•" else len(nummern)+1}"/></w:numPr><w:spacing w:after="40"/>')
        elif b[0]=='code':k+=absatz('<w:r><w:br/></w:r>'.join(lauf([(c,'code')]) for c in b[1]),'Code')
        elif b[0]=='strich':k+=absatz('','','<w:pBdr><w:bottom w:val="single" w:sz="6" w:space="1" w:color="BBBBBB"/></w:pBdr>')
        else:
            n=len(b[1][0]);w=9638//n;k+='<w:tbl><w:tblPr><w:tblStyle w:val="Gitter"/><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid>'+f'<w:gridCol w:w="{w}"/>'*n+'</w:tblGrid>'+''.join('<w:tr>'+''.join(f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/></w:tcPr>'+absatz(lauf([(t,'fett' if j==0 and a!='code' else a) for t,a in c]),'','<w:spacing w:before="40" w:after="40"/>')+'</w:tc>' for c in y)+'</w:tr>' for j,y in enumerate(b[1]))+'</w:tbl>'+absatz('')
    kopf='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';stil=lambda i,n,pp,rp,basis='Normal':f'<w:style w:type="paragraph" w:styleId="{i}"><w:name w:val="{n}"/><w:basedOn w:val="{basis}"/><w:next w:val="Normal"/><w:qFormat/><w:pPr>{pp}</w:pPr><w:rPr>{rp}</w:rPr></w:style>'
    punkte=''.join(f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="{"•–"[i%2]}"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{567*(i+1)}" w:hanging="283"/></w:pPr></w:lvl>' for i in range(4))
    zahlen=''.join(f'<w:lvl w:ilvl="{i}"><w:start w:val="1"/><w:numFmt w:val="decimal"/><w:lvlText w:val="%{i+1}."/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="{567*(i+1)}" w:hanging="397"/></w:pPr></w:lvl>' for i in range(4))
    d={'[Content_Types].xml':kopf+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/><Override PartName="/word/numbering.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.numbering+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
     '_rels/.rels':kopf+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/><Relationship Id="r2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/></Relationships>',
     'docProps/core.xml':kopf+'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>'+sauber(titel)+'</dc:title><dc:language>de-DE</dc:language></cp:coreProperties>',
     'word/_rels/document.xml.rels':kopf+'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/><Relationship Id="r2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/numbering" Target="numbering.xml"/></Relationships>',
     'word/styles.xml':kopf+f'<w:styles {W}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Arial" w:hAnsi="Arial" w:cs="Arial" w:eastAsia="Arial"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="de-DE"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'+''.join(stil(f'Heading{i}',f'heading {i}',f'<w:keepNext/><w:spacing w:before="{v}" w:after="80"/><w:outlineLvl w:val="{i-1}"/>',f'<w:b/><w:sz w:val="{z}"/>') for i,z,v in ((1,36,240),(2,28,220),(3,24,180)))+stil('Code','Code','<w:shd w:val="clear" w:color="auto" w:fill="F2F2F2"/><w:spacing w:after="120" w:line="240" w:lineRule="auto"/>','<w:sz w:val="18"/>')+'<w:style w:type="table" w:styleId="Gitter"><w:name w:val="Table Grid"/><w:tblPr><w:tblBorders>'+''.join(f'<w:{x} w:val="single" w:sz="4" w:space="0" w:color="999999"/>' for x in ('top','left','bottom','right','insideH','insideV'))+'</w:tblBorders><w:tblCellMar><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style></w:styles>',
     'word/numbering.xml':kopf+f'<w:numbering {W}><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/>{punkte}</w:abstractNum><w:abstractNum w:abstractNumId="1"><w:multiLevelType w:val="multilevel"/>{zahlen}</w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'+''.join(f'<w:num w:numId="{i+2}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="{n}"/></w:lvlOverride></w:num>' for i,n in enumerate(nummern))+'</w:numbering>',
     'word/document.xml':kopf+f'<w:document {W}><w:body>{k}<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:right="1134" w:bottom="1134" w:left="1134" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr></w:body></w:document>'}
    o=io.BytesIO()
    with zipfile.ZipFile(o,'w',zipfile.ZIP_DEFLATED) as z:
        for n,x in d.items():z.writestr(n,x)
    return o.getvalue()
