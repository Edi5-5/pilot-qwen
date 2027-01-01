"""Pilot Qwen | Erkennt laufende Spiele an den Programmen dieses Benutzers. Gelesen werden nur Programmnamen und Startpfade."""
import os, re
from pathlib import Path
PROC=Path('/proc')
FEST={'aces':'War Thunder','aces.exe':'War Thunder','dcs.exe':'DCS World','il-2.exe':'IL-2','retroarch':'RetroArch','dolphin-emu':'Dolphin','pcsx2-qt':'PCSX2','rpcs3':'RPCS3','ryujinx':'Ryujinx','cemu':'Cemu'}
KEINS=re.compile(r'^(proton|steamlinuxruntime|steam linux runtime|steamworks|steamvr|wallpaper|blender|krita|godot|obs)',re.I)
HELFER=re.compile(r'launcher|crash|helper|setup|install|update|service|webhelper|overlay|redist|wallpaper|^(steam|explorer|services|winedevice|plugplay|svchost|rpcss|tabtip|conhost|start|cmd|wineboot|rundll32|msiexec|epic.*|galaxy.*|battle\.net|agent|ubisoft.*|upc|eadesktop)$',re.I)
def grafik(pid):
    try:return any(re.match(r'/dev/(dri/|nvidia)',os.readlink(f)) for f in (PROC/str(pid)/'fd').iterdir())
    except OSError:return False
def name(argv,pid=0,bild=grafik):
    """Name des Spiels oder ''."""
    if not argv:return ''
    null=re.split(r'[\\/]',argv[0])[-1];ganz=' '.join(argv)
    if null.lower() in FEST:return FEST[null.lower()] if null.lower()!='aces' or 'thunder' in ganz.lower() or bild(pid) else ''
    if null=='reaper' and 'SteamLaunch' in argv:
        l=[d for d in re.findall(r'/steamapps/common/([^/]+)/',ganz) if not re.match(r'proton|steamlinuxruntime|steam linux runtime',d,re.I)]
        return '' if not l or KEINS.match(l[0]) else l[0][:60]
    if 'java' in null.lower() and re.search(r'net\.minecraft|KnotClient|(?:prismlauncher|multimc)\.EntryPoint',ganz):return 'Minecraft'
    m=re.match(r'(.+)\.exe$',null,re.I)
    if m and not re.match(r'^[a-z]:\\windows\\',argv[0],re.I) and not HELFER.search(m[1]) and bild(pid):
        d=re.search(r'[\\/]steamapps[\\/]common[\\/]([^\\/]+)',argv[0]);n=(d[1] if d else m[1])[:60];return '' if KEINS.match(n) else n
    return ''
def suchen(nie=()):
    out=[];ich=os.getuid()
    for f in PROC.iterdir():
        if not f.name.isdigit():continue
        try:
            if f.stat().st_uid!=ich:continue
            n=name([x for x in (f/'cmdline').read_bytes().decode('utf8','replace').split('\0') if x],int(f.name))
        except (OSError,ValueError):continue
        if n and n not in nie and n not in out:out.append(n)
    return out
