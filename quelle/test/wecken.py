"""Prüft die Regeln, wann der PC wieder schlafen darf. Aufruf: python3 wecken.py"""
import sys;from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src/dienst'));import wecken as w
n=[0,0]
def ok(a,x,m=''):n[0]+=1;n[1]+=bool(x);print('ok  ' if x else 'FEHL',a,'' if x else m)
class Welt:
    t=1000.0;schlaf=0.0;tat=0.0;v=0;sperre=True;bl=[];ar=''
W=Welt();w.untaetig=lambda:None if W.tat is None else W.t-W.tat;w.gesperrt=lambda:W.sperre;w.sperren=lambda:W.bl;w.verkehr=lambda:W.v;w.arbeitet=lambda:W.ar;g=[];w.ruf=lambda *a,**k:g.append(a) or ''
def neu():global_=w.Waechter(lambda:W.t,lambda:W.t-W.schlaf);W.sperre=True;W.bl=[];W.ar='';return global_
def wach(x):W.t+=5000;W.schlaf+=5000;r=x.aufgewacht();W.tat=W.t-6000;return r
def lauf(x,sek,rate=0,**k):
    for _ in range(int(sek//30)):
        W.t+=30;W.v+=rate*30;r=x.grund(k.get('b',False),k.get('s',False))
        if not r:return ''
    return r
x=neu();ok('ohne Schlaf kein Aufwachen',not x.aufgewacht());ok('nie geweckt: bleibt an',lauf(x,9000));ok('Aufwachen erkannt',wach(x) and not x.aufgewacht());ok('selbst geweckt: bleibt an',lauf(x,9000))
x=neu();wach(x);W.t+=40;ok('Handy meldet sich',x.vomhandy());ok('nach 10 Minuten noch an',lauf(x,600));ok('nach 15 ruhigen Minuten darf er',lauf(x,1200)=='');ok('schläft über das System',x.schlafe() and g[-1][:2]==('systemctl','suspend') and not x.geweckt)
def fall(name,**k):
    x=neu();wach(x);W.t+=40;x.vomhandy();W.__dict__.update(k.get('w',{}));ok(name,lauf(x,4000,k.get('rate',0),b=k.get('b'),s=k.get('s')));return x
fall('Qwen arbeitet',b=True);fall('Spiel läuft',s=True);fall('Download läuft',rate=2_000_000);fall('Bildschirm offen',w=dict(sperre=False));fall('Sperre unbekannt',w=dict(sperre=None));fall('Programm hält wach',w=dict(bl=['x']));fall('unbekannt, was wach hält',w=dict(bl=None));fall('Update läuft',w=dict(ar='rpm-ostree'))
x=neu();wach(x);W.t+=40;x.vomhandy();W.t+=100;W.tat=W.t;lauf(x,60);W.tat=W.t;ok('jemand war am PC: nie mehr von selbst aus',lauf(x,9000) and not x.geweckt)
x=neu();wach(x);W.t+=40;W.tat=W.t;ok('schon jemand da: Handy zählt nicht',not x.vomhandy());x=neu();wach(x);W.t+=400;ok('Handy erst später: zählt nicht',not x.vomhandy());x=neu();wach(x);W.tat=None;W.sperre=None;ok('unbekannt: zählt nicht',not x.vomhandy())
x=neu();wach(x);W.tat=None;W.t+=40;ok('KDE ohne Ruhezeit, gesperrt: Handy zählt',x.vomhandy());ok('und er schläft wieder ein',lauf(x,1800)=='')
x=neu();wach(x);W.tat=None;W.t+=40;x.vomhandy();W.sperre=False;lauf(x,60);W.sperre=True;ok('KDE, jemand hat entsperrt: bleibt an',lauf(x,9000) and not x.geweckt)
x=neu();wach(x);W.tat=None;W.sperre=False;ok('KDE ohne Sperrbildschirm: Handy zählt nicht',not x.vomhandy());W.tat=0
print(n[1],'von',n[0]);sys.exit(n[0]!=n[1])
