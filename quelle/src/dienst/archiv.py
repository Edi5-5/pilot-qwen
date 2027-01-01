"""Pilot Qwen | Archiv auf einer zweiten Festplatte. Aktuelles bleibt auf der SSD. Erst wenn die Kopie Byte für Byte stimmt, verschwindet das Original."""
import filecmp, os, secrets, shutil
from pathlib import Path
NAME='Pilot-Qwen-Archiv'
def drehend(ort):
    """Liegt dieser Ordner auf einer Festplatte mit drehenden Scheiben?"""
    try:
        d=os.stat(ort).st_dev;g=Path('/sys/dev/block/%d:%d'%(os.major(d),os.minor(d))).resolve()
        for x in (g,g.parent):
            if (x/'queue/rotational').exists():return (x/'queue/rotational').read_text().strip()=='1'
    except OSError:pass
    return None
def platten():
    """Eingehängte zweite Festplatten: [{ort, frei, groesse, hdd}]"""
    out=[];weg=set();probe=os.environ.get('PILOT_PLATTE')          # nur für die Tests
    if probe:n=shutil.disk_usage(probe);return [dict(ort=probe,frei=n.free,groesse=n.total,hdd=True)] if os.path.isdir(probe) else []
    try:z=Path('/proc/self/mounts').read_text().splitlines()
    except OSError:return out
    for l in z:
        dev,ort,art=l.split()[:3];ort=ort.encode().decode('unicode_escape').encode('latin1').decode('utf8','replace')
        if not dev.startswith('/dev/') or art in ('squashfs','iso9660','vfat','erofs') or dev in weg or not ort.startswith(('/mnt','/run/media','/var/mnt','/media','/var/run/media')):continue
        hdd=drehend(ort)
        if hdd is False:continue
        try:n=shutil.disk_usage(ort)
        except OSError:continue
        weg.add(dev);out.append(dict(ort=ort,frei=n.free,groesse=n.total,hdd=bool(hdd)))
    return out
def ziel(ordner,anlegen=False):
    """Der Archivordner, oder None, wenn die Platte nicht da ist. So landet nie etwas aus Versehen auf der SSD."""
    if not ordner:return None
    p=Path(ordner);z=p/NAME
    if not p.is_dir() or not anlegen and not (z/'pilot-qwen-archiv.txt').is_file():return None
    if anlegen:
        z.mkdir(exist_ok=True);(z/'pilot-qwen-archiv.txt').write_text('Archiv von Pilot Qwen. Bitte nicht von Hand verschieben, sonst findet die App die Chats nicht mehr.\n','utf8')
    return z
def kopiere(von,nach):
    nach.parent.mkdir(parents=True,exist_ok=True);t=nach.with_name('.'+nach.name+'.'+secrets.token_hex(3))
    try:
        with open(von,'rb') as a,open(t,'xb') as b:shutil.copyfileobj(a,b,1<<20);b.flush();os.fsync(b.fileno())
        if not filecmp.cmp(von,t,False):raise OSError('Die Kopie stimmt nicht.')
        os.replace(t,nach)
    finally:t.unlink(missing_ok=True)
def gleich(a,b):
    """Gleiche Dateien, gleicher Inhalt, auch in Unterordnern."""
    la=sorted(x.relative_to(a) for x in a.rglob('*'));return la==sorted(x.relative_to(b) for x in b.rglob('*')) and all((a/x).is_dir() or filecmp.cmp(a/x,b/x,False) for x in la)
def ordner_weg(von,nach):
    """Ganzen Ordner ins Archiv. Verknüpfungen bleiben, wo sie sind."""
    if von.is_symlink() or nach.exists() or any(x.is_symlink() for x in von.rglob('*')):return False
    nach.parent.mkdir(parents=True,exist_ok=True);t=nach.with_name('.'+nach.name+'.'+secrets.token_hex(3))
    try:
        shutil.copytree(von,t,copy_function=shutil.copyfile);os.sync()
        if not gleich(von,t):raise OSError('Die Kopie stimmt nicht.')
        os.replace(t,nach);shutil.rmtree(von);return True
    finally:shutil.rmtree(t,ignore_errors=True)
