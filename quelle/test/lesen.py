"""Prüft das Lesen von Office-Dateien und PDF mit echten Dateien. Aufruf: python3 lesen.py (braucht python-docx, openpyxl, python-pptx, LibreOffice, poppler)"""
import datetime,io,subprocess as sp,sys,tempfile,zipfile;from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src/dienst'));import lesen as L
import docx,openpyxl,pptx;from PIL import Image,ImageDraw
n=[0,0]
def ok(a,x,m=''):n[0]+=1;n[1]+=bool(x);print('ok  ' if x else 'FEHL',a,'' if x else repr(m)[:900])
D=Path(tempfile.mkdtemp());b=Image.effect_noise((300,200),90).convert('RGB');b.save(D/'b.png')
def roh(o):x=io.BytesIO();o.save(x);return x.getvalue()
d=docx.Document();d.add_heading('Bericht Woche 3',1);d.add_paragraph('Erster Absatz mit Umlauten: äöüß');d.add_paragraph('Punkt eins',style='List Bullet');t=d.add_table(2,2);t.cell(0,0).text='Maß';t.cell(0,1).text='Wert';t.cell(1,0).text='Länge';t.cell(1,1).text='12,5 mm';d.add_picture(str(D/'b.png'));w=roh(d);(D/'w.docx').write_bytes(w)
t,bi=L.office(w);ok('Word: Text, Überschrift, Tabelle','# Bericht Woche 3' in t and 'äöüß' in t and '| Länge | 12,5 mm |' in t,t);ok('Word: Bild',len(bi)==1 and bi[0][0]=='image/png',len(bi))
e=openpyxl.Workbook();s=e.active;s.title='Kosten';s.append(['Teil','Preis','Datum']);s.append(['Poti',3.75,datetime.date(2027,1,4)]);s.append(['Summe','=SUM(B2:B2)']);s['D5']=.19;s['D5'].number_format='0 %';e.create_sheet('Leer');x=roh(e);(D/'x.xlsx').write_bytes(x)
t,_=L.office(x);ok('Excel: Zellen, Datum, Formel, Prozent','Tabelle „Kosten“' in t and '| 2 | Poti | 3,75 | 04.01.2027' in t and '(=SUM(B2:B2))' in t and '19 %' in t and '(leer)' in t,t)
p=pptx.Presentation();f=p.slides.add_slide(p.slide_layouts[1]);f.shapes.title.text='Regelkreis';f.placeholders[1].text='Soll und Ist';f.notes_slide.notes_text_frame.text='Langsam sprechen';p.slides.add_slide(p.slide_layouts[0]).shapes.title.text='Ende';y=roh(p);(D/'p.pptx').write_bytes(y)
t,_=L.office(y);ok('PowerPoint: Folien und Notizen',t.index('Folie 1')<t.index('Regelkreis')<t.index('Langsam')<t.index('Folie 2')<t.index('Ende'),t)
for a,z in(('w.docx','odt'),('x.xlsx','ods'),('p.pptx','odp'),('w.docx','pdf')):sp.run(['soffice','--headless','-env:UserInstallation=file://'+str(D/'prof'),'--convert-to',z,'--outdir',str(D),str(D/a)],capture_output=True,timeout=90)
t,_=L.office((D/'w.odt').read_bytes());ok('odt','Bericht Woche 3' in t and 'Länge' in t,t);t,_=L.office((D/'x.ods').read_bytes());ok('ods','Poti' in t and ('3,75' in t or '3.75' in t) and 'SUM' in t,t);t,_=L.office((D/'p.odp').read_bytes());ok('odp','Folie 2' in t and 'Regelkreis' in t,t)
t,bi,h=L.pdf((D/'w.pdf').read_bytes());ok('PDF mit Text',"12,5 mm" in t and not bi and not h,(t,h))
l=[]
for i in range(14):q=Image.new('RGB',(1240,1754),'white');ImageDraw.Draw(q).text((200,200),'Seite %d'%(i+1),fill='black',font_size=60);l.append(q)
v=io.BytesIO();l[0].save(v,'PDF',save_all=True,append_images=l[1:3]);t,bi,h=L.pdf(v.getvalue());ok('eingescannt: Seiten als Bilder',len(bi)==3 and 'Seite 3 ist ein Bild' in t and not h and Image.open(io.BytesIO(bi[0][1])).size[1]==1500,(len(bi),t,h))
v=io.BytesIO();l[0].save(v,'PDF',save_all=True,append_images=l[1:]);t,bi,h=L.pdf(v.getvalue());ok('zu viele Seiten: Hinweis',len(bi)==12 and '2 eingescannte Seiten' in h and h in t,(len(bi),h))
def faellt(x):
    try:L.office(x);return ''
    except L.Unlesbar as ex:return str(ex)
z=io.BytesIO();a=zipfile.ZipFile(z,'w');a.writestr('word/document.xml','<!DOCTYPE a [<!ENTITY b "c">]><a>&b;</a>');a.close();ok('Entitäten abgelehnt','ungewöhnlich' in faellt(z.getvalue()));z=io.BytesIO();a=zipfile.ZipFile(z,'w',zipfile.ZIP_DEFLATED);a.writestr('word/document.xml',b' '*70_000_000);a.close();ok('Zip-Bombe abgelehnt','zu viel' in faellt(z.getvalue()));ok('beschädigt','beschädigt' in faellt(w[:len(w)//2]));z=io.BytesIO();a=zipfile.ZipFile(z,'w');a.writestr('a.txt','x');a.close();ok('normales Zip ist kein Dokument',L.office(z.getvalue()) is None)
print(n[1],'von',n[0]);sys.exit(n[0]!=n[1])
