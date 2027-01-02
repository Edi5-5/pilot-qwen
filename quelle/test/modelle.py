"""Prüft die freien Modelle mit den echten Paketen (Ordner mit den .tgz als erstes Argument) und, wenn da, in Godot."""
import sys,tempfile,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'src/dienst'));sys.dont_write_bytecode=True
import modelle as M,werkbank as W
D=Path(tempfile.mkdtemp());n=[0,0]
def ok(w,b,m=''):n[0]+=1;n[1]+=bool(b);print('ok  ' if b else 'FEHLT',w,'' if b else m)
def faellt(f,*a):
    try:f(*a);return ''
    except (M.Fehler,W.Fehler) as ex:return str(ex)
M.ORT[0]=D/'modelle-1';Q=Path(sys.argv[1]);hol=lambda r:(Q/(r+'.tgz')).read_bytes()
s=M.SUMMEN[M.PAKETE[2][0]];M.SUMMEN[M.PAKETE[2][0]]='0';ok('falsche Prüfsumme: nichts übernommen','Prüfsumme' in faellt(M.lade,hol) and not M.da() and not list(D.iterdir()));M.SUMMEN[M.PAKETE[2][0]]=s
M.lade(hol);k=M.katalog();ok('Katalog',M.da() and len(k)>400 and 'chair' in k and not any('.' in x for x in k),len(k));ok('Maße',k['chair_a']['mass'][1]==1.26 and 'Idle' in k['skeleton_minion']['bewegungen'],k['chair_a'])
t=M.suche('Stühle Tür skelett quatschwort');ok('Suche auf Deutsch','door_a' in t and 'skeleton_minion' in t and 'quatschwort: nichts gefunden' in t,t);ok('Suche auf Englisch','pumpkin' in M.suche('pumpkin'))
p=D/'Spiel';p.mkdir();l,t=M.hole(p,'chair_a door_a.glb ../../etc skeleton_minion gibtsnicht');ok('ins Projekt gelegt, fremde Namen abgelehnt',l==['chair_a','door_a','skeleton_minion'] and sorted(x.name for x in (p/'modelle').iterdir())==['QUELLEN.txt','chair_a.glb','door_a.glb','skeleton_minion.glb'] and 'gibtsnicht gibt es nicht' in t,(l,t));M.hole(p,'chair_a');ok('Herkunft einmal je Modell',(p/'modelle/QUELLEN.txt').read_text().count('chair_a.glb')==1)
ok('Blöcke',[x[:1]+x[2:] for x in W.bloecke('x\n```modelle\nstuhl\n```\n```hole\nchair_a\n```')[1]]==[('modelle','stuhl'),('hole','chair_a')])
if W.finde_godot():
    o=W.Ordner(p,D/'st',D/'bau');[o.schreib(a,b.replace('NAME','Modelle')) for a,b in W.VORLAGE.items()]
    o.schreib('haupt.gd','extends Node\nfunc _ready() -> void:\n\tfor n in ["chair_a", "door_a", "skeleton_minion"]:\n\t\tvar m: Node3D = (load("res://modelle/" + n + ".glb") as PackedScene).instantiate()\n\t\tadd_child(m)\n\t\tvar a: AnimationPlayer = m.find_child("AnimationPlayer", true, false)\n\t\tif a:\n\t\t\ta.get_animation("Walking_A").loop_mode = Animation.LOOP_LINEAR\n\t\t\ta.play("Walking_A")\n\t\t\tprint("LÄUFT ", a.is_playing())\n\t\tprint("TEXTUR ", n, " ", m.find_children("*", "MeshInstance3D", true, false)[0].mesh.surface_get_material(0).albedo_texture != null)\n')
    for i in (1,2):g,a,t=o.pruefe();ok('Godot lädt sie, Lauf %d'%i,g is True and t.count(' true')==4 and 'false' not in t,(g,a,t))
    ok('Projektordner bleibt sauber',not [x for x in p.rglob('*') if x.suffix in ('.import','.png')])
shutil.rmtree(D);print(n[1],'von',n[0]);sys.exit(n[0]!=n[1])
