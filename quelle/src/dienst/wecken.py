"""Pilot Qwen | PC vom Handy wecken: Netzwerkkarte vorbereiten, Aufwachen bemerken und nur dann wieder schlafen legen, wenn wirklich niemand den PC braucht."""
import re,shutil,subprocess as sp,time
from pathlib import Path
NETZ=Path('/sys/class/net');ROUTE=Path('/proc/net/route');PROC=Path('/proc')
def ruf(*a,zeit=6):
    """Ausgabe eines Programms, None wenn es nicht geht."""
    try:r=sp.run(a,stdin=sp.DEVNULL,capture_output=True,text=True,timeout=zeit);return r.stdout.strip() if r.returncode==0 else None
    except (OSError,sp.SubprocessError):return None
def karte():
    """Die Netzwerkkarte, über die der PC ins Heimnetz geht."""
    try:z=[x.split() for x in ROUTE.read_text().splitlines()[1:]]
    except OSError:return None
    l=sorted((int(x[6]),x[0]) for x in z if len(x)>7 and x[1]=='00000000' and (NETZ/x[0]/'device').exists())
    if not l:return None
    n=l[0][1];kabel=not (NETZ/n/'wireless').exists()
    try:mac=(NETZ/n/'address').read_text().strip()
    except OSError:return None
    return dict(name=n,mac=mac,kabel=kabel) if re.fullmatch(r'([0-9a-f]{2}:){5}[0-9a-f]{2}',mac) else None
def verbindung(n):return ruf('nmcli','-g','GENERAL.CON-UUID','device','show',n)
def lage():
    k=karte()
    if not k:return dict(geht=False,an=False,mac='',grund='Der PC hat gerade keine Netzwerkverbindung.')
    if not k['kabel']:return dict(geht=False,an=False,mac='',grund='Der PC hängt am WLAN. Wecken geht nur mit Netzwerkkabel.')
    u=verbindung(k['name'])
    if not u:return dict(geht=False,an=False,mac=k['mac'],grund='Die Netzwerkverbindung lässt sich nicht einstellen.')
    return dict(geht=True,an='magic' in (ruf('nmcli','-g','802-3-ethernet.wake-on-lan','connection','show',u) or ''),mac=k['mac'],grund='')
def stelle(an):
    k=karte();u=k and k['kabel'] and verbindung(k['name'])
    if not u:return False
    return ruf('nmcli','connection','modify',u,'802-3-ethernet.wake-on-lan','magic' if an else 'default',zeit=20) is not None and ruf('nmcli','device','reapply',k['name'],zeit=20) is not None
def untaetig():
    """Sekunden ohne Maus und Tastatur, None wenn unbekannt."""
    x=ruf('busctl','--user','call','org.freedesktop.ScreenSaver','/ScreenSaver','org.freedesktop.ScreenSaver','GetSessionIdleTime');m=re.fullmatch(r'u (\d+)',x or '');return int(m[1])/1000 if m else None
def gesperrt():
    """Ist der Bildschirm gesperrt? None wenn unbekannt."""
    x=ruf('busctl','--user','call','org.freedesktop.ScreenSaver','/ScreenSaver','org.freedesktop.ScreenSaver','GetActive');return {'b true':True,'b false':False}.get(x)
def ruhig(seit):
    """War seit diesem Zeitpunkt niemand am PC? KDE unter Wayland verrät die Ruhezeit nicht. Dann zählt der Sperrbildschirm: Er geht beim Schlafen zu und erst mit Passwort wieder auf."""
    u=untaetig();return gesperrt() is True if u is None else u>=seit-2
def sperren():
    """Programme, die den Schlaf gerade verhindern, zum Beispiel ein Video oder ein Download. None wenn unbekannt."""
    x=ruf('systemd-inhibit','--list','--no-legend','--no-pager')
    return None if x is None else [z for z in x.splitlines() if re.search(r'\bblock\b',z) and re.search(r'\b(sleep|idle)\b',z) and not re.search(r'PowerDevil|handle-',z)]
def verkehr():
    k=karte()
    try:return sum(int((NETZ/k['name']/'statistics'/x).read_text()) for x in ('rx_bytes','tx_bytes')) if k else None
    except (OSError,ValueError):return None
def arbeitet():
    """Läuft ein Systemupdate, ein Steam-Download oder Claude?"""
    for p in PROC.iterdir():
        if p.name.isdigit():
            try:n=(p/'comm').read_text().strip()
            except OSError:continue
            if n in ('rpm-ostree','ostree','bootc','flatpak','dnf','dnf5','claude','rsync','cp','ffmpeg'):return n
    return ''
class Waechter:
    """Merkt sich, ob der PC fürs Handy geweckt wurde. Im Zweifel bleibt er an."""
    PAUSE=900
    def __init__(s,zeit=time.time,lauf=time.monotonic):s.z=zeit;s.l=lauf;s.ab=zeit()-lauf();s.wach=0.0;s.geweckt=0.0;s.zuletzt=0.0;s.netz=None
    def aufgewacht(s):
        """Einmal True nach jedem Schlaf: Die laufende Uhr steht dann hinter der echten zurück."""
        ab=s.z()-s.l();weg=ab-s.ab;s.ab=ab
        if weg<20:return False
        s.wach=s.z();s.geweckt=0.0;s.netz=None;return True
    def vomhandy(s):
        """Das Handy meldet sich nach dem Wecken. Zählt nur kurz nach dem Aufwachen und wenn noch niemand am PC war."""
        t=s.z()
        if not s.wach or t-s.wach>300:return False
        if not ruhig(t-s.wach):return False
        s.geweckt=s.zuletzt=t;s.netz=(t,verkehr());return True
    def benutzt(s):s.zuletzt=s.z()
    def grund(s,beschaeftigt,spiel):
        """Leer heißt: darf schlafen. Sonst steht hier, warum der PC an bleibt."""
        t=s.z()
        if not s.geweckt:return 'nicht vom Handy geweckt'
        if not ruhig(t-s.wach):s.geweckt=0.0;return 'jemand war am PC'      # ab jetzt gehört der PC wieder dem Menschen davor
        if beschaeftigt or spiel:s.benutzt();s.netz=(t,verkehr());return 'Qwen arbeitet oder ein Spiel läuft'
        if t-s.zuletzt<s.PAUSE:
            if t-s.zuletzt<s.PAUSE-120:s.netz=(t,verkehr())
            return 'noch nicht lange genug ruhig'
        if s.netz is None or s.netz[1] is None or t-s.netz[0]<100:s.netz=s.netz or (t,verkehr());return 'Netz wird noch beobachtet'
        v=verkehr()
        if v is None or (v-s.netz[1])/(t-s.netz[0])>150_000:s.netz=(t,v);return 'ein Download läuft'
        if gesperrt() is not True:return 'der Bildschirm ist nicht gesperrt'
        b=sperren()
        if b is None or b:return 'ein Programm will nicht schlafen'
        return arbeitet() and 'ein Programm arbeitet noch'
    def schlafe(s):s.geweckt=0.0;s.wach=0.0;return ruf('systemctl','suspend',zeit=30) is not None
