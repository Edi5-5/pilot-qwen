"""Pilot Qwen | Suche im Internet, nur wenn der Schalter im Chat an ist. Genannte Seiten werden direkt gelesen.
Hinaus gehen nur die Suchwörter und die Adresse der Seite. Adressen im eigenen Netz sind gesperrt."""
import html, http.client, ipaddress, json, re, socket, ssl, threading, time, urllib.parse
VOLL=0.0                                                              # bis dahin nimmt der Suchdienst ohne Schlüssel nichts an
class Voll(OSError):pass
KOPF={'User-Agent':'Mozilla/5.0 (compatible; Pilot-Qwen/1.1)','Accept-Language':'de,en;q=0.6','Accept-Encoding':'identity'}
SEITE=re.compile(r'(?:https?://)?((?:[a-z0-9äöüß](?:[a-z0-9äöüß-]{0,61}[a-z0-9äöüß])?\.)+(?:de|com|org|net|eu|at|ch|info|io|cc|tv|gg|dev|news|wiki))(/[^\s<>"\')\]]*)?(?![\w.@-]*[\w@])',re.I)
def hole(url,body=None,spruenge=4,grenze=4_000_000,kopf=None):
    """Verbindet sich mit genau der geprüften Adresse, auch nach Weiterleitungen."""
    try:u=urllib.parse.urlsplit(url);name=(u.hostname or '').encode('idna').decode();tor=u.port
    except (ValueError,UnicodeError):raise OSError('Ungültige Adresse')
    if u.scheme!='https' or not name or tor not in (None,443):raise OSError('Nur https-Seiten')
    ips=list(dict.fromkeys(a[4][0] for a in socket.getaddrinfo(name,443,type=socket.SOCK_STREAM) if ipaddress.ip_address(a[4][0].split('%')[0]).is_global))
    if not ips:raise OSError('Gesperrte Adresse')
    for n,ip in enumerate(ips[:3]):
        try:s=socket.create_connection((ip,443),6);break
        except OSError:
            if n==len(ips[:3])-1:raise
    k=http.client.HTTPSConnection(name,443,timeout=12)
    try:
        s.settimeout(12);k.sock=ssl.create_default_context().wrap_socket(s,server_hostname=name);pfad=urllib.parse.quote(u.path or '/',safe="/%:@!$&'()*+,;=~-._")+('?'+urllib.parse.quote(u.query,safe="/%:@!$&'()*+,;=~-._?") if u.query else '')
        k.request('POST' if body else 'GET',pfad,body,dict(KOPF,**(kopf or {})));r=k.getresponse()
        if r.status in (301,302,303,307,308) and spruenge:
            z=urllib.parse.urljoin(url,r.getheader('Location',''));return hole('https://'+z[7:] if z.startswith('http://') else z,None,spruenge-1,grenze)
        if r.status in (429,432,433):w=r.getheader('Retry-After') or '';raise Voll(w if w.isdigit() else '600')
        if r.status!=200:raise OSError('Antwort '+str(r.status))
        if not re.match(r'text/|application/([\w.+-]*xml|json)',r.getheader('Content-Type','')):raise OSError('Keine Textseite')
        b=r.read(grenze);m=re.search(rb'(?:charset|encoding)=["\']?([\w-]+)',b[:1500])
        try:return b.decode(r.headers.get_content_charset() or (m[1].decode() if m else 'utf8'),'replace')
        except LookupError:return b.decode('utf8','replace')
    except http.client.HTTPException as ex:raise OSError(str(ex) or 'Abgebrochen')
    finally:k.close();s.close()
def klar(t):
    t=re.sub(r'(?is)<!--.*?-->',' ',t);t=re.sub(r'(?is)<(script|style|nav|footer|form|svg|noscript|aside|template|iframe|button|select)\b.*?</\1\s*>',' ',t)
    t=re.sub(r'(?i)<h[1-3]\b[^>]*>|<(?:span|div|p)\b[^>]*class="[^"]*(?:headline|schlagzeile)\b[^"]*"[^>]*>','\n# ',t);t=re.sub(r'(?i)<(br|/p|/li|/h\d|/tr|/div|/article|/section|/a)\b[^>]*>','\n',t);t=html.unescape(re.sub(r'<[^>]+>',' ',t));out=[]
    for z in t.split('\n'):
        z=re.sub(r'\s+',' ',z).strip()
        if z.strip('# ·|-–') and (not out or z!=out[-1]):out.append(z)
    return re.sub(r'(?m)^(?:# ?)+','# ',re.sub(r'(?m)^#\n(?=\S)','# ','\n'.join(out)))
def feed(t):
    """RSS oder Atom: [(Titel, Adresse, Text, Zeit)]"""
    def feld(x,*n):
        for k in n:
            m=re.search(r'<'+k+r'\b[^>]*>(.*?)</'+k+'>',x,re.S)
            if m:return klar(html.unescape(re.sub(r'<!\[CDATA\[(.*?)\]\]>',lambda m:html.escape(m[1],False),m[1],flags=re.S))).replace('\n',' ').strip('# ')
        return ''
    out=[]
    for x in re.findall(r'<(?:item|entry)\b.*?</(?:item|entry)>',t,re.S)[:30]:
        l=feld(x,'link') or (re.search(r'<link\b[^>]*href="([^"]+)"',x) or ['',''])[1];out.append((feld(x,'title'),html.unescape(l).strip(),feld(x,'description','summary')[:400],feld(x,'pubDate','updated','published')))
    return [x for x in out if x[0]]
ist_feed=lambda t:bool(re.match(r'\s*(<\?xml[^>]*>\s*)?(<\?[^>]*>\s*|<!--.*?-->\s*)*<(rss|feed|rdf:RDF)\b',t,re.S))
def lesen(url):
    """Eine Seite als Text. Hat eine Startseite einen Nachrichten-Feed, kommen dessen Meldungen zuerst dazu."""
    t=hole(url)
    if ist_feed(t):return '\n'.join('# '+a+(' ('+z+')' if z else '')+('\n'+d if d else '') for a,l,d,z in feed(t))[:7000]
    x=klar(t);teil=urllib.parse.urlsplit(url)
    if teil.path in ('','/'):
        y='\n'.join(z for z in x.split('\n') if len(z)>27);x=y if len(y)>600 else x
        m=next((m for m in re.findall(r'<link\b[^>]*>',t[:200_000]) if re.search(r'application/(rss|atom)\+xml',m)),'');h=re.search(r'href="([^"]+)"',m)
        if h:
            try:
                f=feed(hole(urllib.parse.urljoin(url,html.unescape(h[1]))))[:12]
                if f:x=x[:5000]+'\n\nNeueste Meldungen aus dem Feed der Seite:\n'+'\n'.join('- '+a+(' ('+z+')' if z else '') for a,l,d,z in f)
            except OSError:pass
    return x[:7500]
def verweise(t,url,worte):
    """Unterseiten derselben Seite, deren Text oder Adresse zu den Suchwörtern passt, beste zuerst."""
    w={y.lower() for y in re.findall(r'\w{4,}',worte)}|{j for j in re.findall(r'\b20\d\d\b',worte)};haus=(urllib.parse.urlsplit(url).hostname or '').removeprefix('www.');w-=set(re.split(r'\W',haus));punkte={}
    for m in re.finditer(r'(?is)<a\b([^>]*)>(.{0,1500}?)</a\s*>',t):
        h=re.search(r'href\s*=\s*["\']([^"\'#]+)',m[1])
        if not h:continue
        try:z=urllib.parse.urljoin(url,html.unescape(h[1]).strip());u=urllib.parse.urlsplit(z)
        except ValueError:continue
        if u.scheme!='https' or (u.hostname or '').removeprefix('www.')!=haus or u.path in ('','/') or z.split('#')[0]==url or re.search(r'log[io]n|regist|account|warenkorb|cart',u.path,re.I):continue
        x=(klar(m[2])+' '+' '.join(re.findall(r'(?:title|aria-label|alt)="([^"]+)"',m[0]))+' '+u.path+' '+u.query).lower();n=sum(y in x for y in w)
        if n:punkte[z]=max(punkte.get(z,0),n)
    return sorted(punkte,key=lambda z:-punkte[z])
def stoebern(seiten,worte):
    """Liest Seiten, die Qwen für naheliegend hält, und je Seite die zwei passendsten Unterseiten."""
    def eine(u):
        t=hole(u);l=[(u,t)]
        for v,y in zip(verweise(t,u,worte)[:2],parallel(verweise(t,u,worte)[:2],hole)):
            if y:l.append((v,y))
        return l
    out=[]
    for l in parallel(list(seiten)[:3],eine):
        for u,t in l or []:
            x=auszug(klar(t),worte)
            if len(x)>120 and all(x!=o['text'] for o in out):out.append(dict(titel=titel_(t,u),url=u,text=x))
    return sorted(out,key=lambda o:-sum(y.lower() in o['text'].lower() for y in re.findall(r'\w{4,}',worte)))[:5]
def titel_(t,u):
    m=re.search(r'(?is)<title[^>]*>(.*?)</title>',t[:200_000]);return (klar(m[1]).replace('\n',' ').strip('# ')[:110] if m else '') or urllib.parse.urlsplit(u).hostname.removeprefix('www.')
def genannt(text,viele=2):
    """Adressen, die in der Frage stehen."""
    out=[]
    for m in SEITE.finditer(text):
        if m.start() and text[m.start()-1] in '@./':continue
        u='https://'+m[1].lower()+(m[2] or '/').rstrip('.,;:!?')
        if u not in out:out.append(u)
    return out[:viele]
def tavily(worte,schluessel='',neu=False):
    """Suchdienst für Programme. Geht ohne Konto mit begrenzter Menge, mit kostenlosem Schlüssel öfter."""
    global VOLL
    if not schluessel and time.time()<VOLL:raise Voll()
    b=dict(query=worte,max_results=5,search_depth='basic',topic='news' if neu else 'general')
    if not neu:b['country']='germany'
    k={'Content-Type':'application/json','User-Agent':'Pilot-Qwen'};k.update({'Authorization':'Bearer '+schluessel} if schluessel else {'X-Tavily-Access-Mode':'keyless'})
    try:x=json.loads(hole('https://api.tavily.com/search',json.dumps(b).encode(),kopf=k))
    except Voll as ex:
        if not schluessel:VOLL=time.time()+min(int(str(ex) or 600),86400)
        raise
    l=x.get('results') if isinstance(x,dict) else None
    return [dict(titel=str(r.get('title') or r['url'])[:120],url=str(r['url']),kurz=(str(r.get('published_date') or '')+' '+str(r.get('content') or '')).strip()[:1500]) for r in l or [] if isinstance(r,dict) and r.get('url')]
def nachrichten(worte):
    """Öffentlicher Nachrichten-Feed. Der Verweis führt über Bing, die echte Adresse steht im Parameter url."""
    out=[]
    for a,l,d,z in feed(hole('https://www.bing.com/news/search?'+urllib.parse.urlencode(dict(format='rss',setlang='de',cc='de',q=worte))))[:8]:
        q=urllib.parse.parse_qs(urllib.parse.urlsplit(l).query).get('url');l=q[0] if q else l
        out.append(dict(titel=a[:120],url='https://'+l[7:] if l.startswith('http://') else l,kurz=(z+' '+d).strip()))
    return out
def web(worte):
    """Websuche als öffentlicher RSS-Feed, ohne Konto und ohne Schlüssel."""
    return [dict(titel=a[:120],url='https://'+l[7:] if l.startswith('http://') else l,kurz=d.strip()) for a,l,d,z in feed(hole('https://www.bing.com/search?'+urllib.parse.urlencode(dict(format='rss',setlang='de',cc='de',q=worte))))[:8]]
def streng(l,worte):
    """Öffentliche Suchen liefern oft nur das erste Wort. Es zählt nur, was mindestens zwei Drittel der Suchwörter enthält."""
    w={y.lower() for y in re.findall(r'\w{3,}',worte)}-{'und','der','die','das','für','von','mit','wie','was','ist','neue','neues','neuer','aktuell','aktuelle'}
    return [x for x in l if w and sum(y in (x['titel']+' '+x['kurz']+' '+x['url']).lower() for y in w)>=max(1,-(-2*len(w)//3))]
def steam(spiel,worte):
    """Amtliche Meldungen zu einem Spiel über die öffentliche Schnittstelle von Steam."""
    l=json.loads(hole('https://store.steampowered.com/api/storesearch/?'+urllib.parse.urlencode(dict(term=spiel,l='german',cc='DE')))).get('items') or [];w=re.sub(r'\W','',spiel).lower();a=next((x for x in l if re.sub(r'\W','',x['name']).lower()==w),None) or next((x for x in l if w in re.sub(r'\W','',x['name']).lower()),None)
    if not a:return []
    n=json.loads(hole('https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?'+urllib.parse.urlencode(dict(appid=int(a['id']),count=8,maxlength=900))))['appnews']['newsitems'];t='\n\n'.join(time.strftime('%d.%m.%Y',time.localtime(x['date']))+': '+x['title']+'\n'+re.sub(r'\[/?[^\]]{1,40}\]|\{[A-Z_]+\}\S*',' ',klar(x['contents']))[:600] for x in n)
    return [dict(titel='Meldungen zu '+a['name']+' auf Steam',url='https://store.steampowered.com/news/app/%d'%int(a['id']),text=t[:5000],kurz='')] if n else []
def fachseiten(text):
    """Verlässliche Nachschlagewerke zu Technik, die Bastelprojekte oft brauchen: amtliche Godot-Klassen und die Anleitung zum Pro Micro."""
    out=[]
    if re.search(r'\b(godot|gdscript)\b',text,re.I):
        for w in dict.fromkeys(re.findall(r'\b(?:[A-Z][a-z]+(?:[A-Z0-9][A-Za-z0-9]*)+|[A-Z][a-z]+[23]D|Input|Node|Control|Label|Button|Timer|Tween|Signal|Array|Dictionary|String)\b',text)):
            if w.lower() not in ('gdscript','javascript'):out.append(('https://docs.godotengine.org/en/stable/classes/class_'+w.lower()+'.html','Godot-Handbuch: '+w))
    if re.search(r'pro[ -]?micro|atmega32u4|32u4',text,re.I):out.append(('https://learn.sparkfun.com/tutorials/pro-micro--fio-v3-hookup-guide/all','SparkFun-Anleitung zum Pro Micro'))
    return out[:3]
def fach(text,worte):
    def eine(u,n,t):
        x=klar(t or '');y=''
        if 'class_' in u:y='Konstanten und Eigenschaften (Name = Wert): '+', '.join(dict.fromkeys(re.sub(r'\s+',' ',z).strip('# ') for z in x.split('\n') if re.search(r'\b[A-Z][A-Z0-9_]{3,} = -?\d+',z) and len(z)<90))[:1500]+'\n'
        if 'pro-micro' in u:y=PRO_MICRO
        return dict(titel=n,url=u,text=y+auszug(x,worte),kurz='')
    l=fachseiten(text);return [eine(u,n,t) for (u,n),t in zip(l,parallel(l,lambda x:hole(x[0]))) if t]
PRO_MICRO='Anschlüsse am Pro Micro (ATmega32U4), von der App fest hinterlegt: 9 analoge Eingänge, A0 bis A3 sowie A6 = Pin 4, A7 = Pin 6, A8 = Pin 8, A9 = Pin 9, A10 = Pin 10. PWM: 3, 5, 6, 9, 10. Interrupts: 0, 1, 2, 3, 7. I2C: SDA = 2, SCL = 3.\n'
technik=lambda t:bool(re.search(r'\b(arduino|pro[ -]?micro|atmega\w*|godot|gdscript|python|linux|esp32|javascript)\b',t,re.I))
def stack(englisch,worte):
    """Fragen und Antworten von Technikern, auf Englisch. Ohne Konto sind 300 Abfragen am Tag frei."""
    w=englisch.strip()
    if not w:return []
    ort='arduino' if re.search('arduino|pro micro|atmega',w,re.I) else 'gamedev' if re.search('godot|unreal|unity|blender',w,re.I) else 'stackoverflow' if re.search('python|java|error|code|linux|script|c\\+\\+',w,re.I) else ''
    if not ort:return []
    z=w.split();x={}
    for q in dict.fromkeys((w,' '.join(y for y in z if y.lower() not in ('input','how','to','the','a','in','of','for','with','using','number','example'))[:80],' '.join(z[:3]))):   # jedes Wort muss vorkommen, also notfalls mit weniger fragen
        if q:x=json.loads(hole('https://api.stackexchange.com/2.3/search/advanced?'+urllib.parse.urlencode(dict(order='desc',sort='relevance',answers=1,site=ort,q=q,pagesize=3,filter='withbody'))))
        if x.get('items'):break
    return [dict(titel=html.unescape(r['title'])[:120],url=r['link'],kurz=klar(r.get('body') or '')[:500]) for r in x.get('items') or []]
LAGE={0:'klar',1:'meist klar',2:'teils bewölkt',3:'bedeckt',45:'Nebel',48:'Nebel mit Reif',51:'leichter Niesel',53:'Niesel',55:'starker Niesel',61:'leichter Regen',63:'Regen',65:'starker Regen',66:'gefrierender Regen',67:'starker gefrierender Regen',71:'leichter Schnee',73:'Schnee',75:'starker Schnee',77:'Schneegriesel',80:'leichte Schauer',81:'Schauer',82:'starke Schauer',85:'Schneeschauer',86:'starke Schneeschauer',95:'Gewitter',96:'Gewitter mit Hagel',99:'schweres Gewitter'}
def wetterlage(ort):
    """Vorhersage von Open-Meteo, frei und ohne Konto."""
    o=json.loads(hole('https://geocoding-api.open-meteo.com/v1/search?'+urllib.parse.urlencode(dict(name=ort,count=1,language='de'))))['results'][0]
    d=json.loads(hole('https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode(dict(latitude=o['latitude'],longitude=o['longitude'],timezone='auto',current='temperature_2m,weather_code,wind_speed_10m',daily='weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max'))));j=d['current'];t=d['daily']
    z=['Jetzt: %s °C, %s, Wind %s km/h'%(j['temperature_2m'],LAGE.get(j['weather_code'],'?'),j['wind_speed_10m'])]+['%s: %s bis %s °C, %s, Regenwahrscheinlichkeit %s %%, Wind bis %s km/h'%('.'.join(t['time'][i].split('-')[::-1]),t['temperature_2m_min'][i],t['temperature_2m_max'][i],LAGE.get(t['weather_code'][i],'?'),t['precipitation_probability_max'][i],t['wind_speed_10m_max'][i]) for i in range(len(t['time']))]
    return [dict(titel='Wetter in '+o['name']+(' ('+o['admin1']+')' if o.get('admin1') else ''),url='https://open-meteo.com/',text='\n'.join(z))]
def wikipedia(worte):
    l=[];ws=sorted(re.findall(r'\w{4,}',worte),key=len,reverse=True)
    for q in [worte]+([' OR '.join(ws[:4])] if len(ws)>1 else []):
        x=json.loads(hole('https://de.wikipedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',list='search',srsearch=q,srlimit=3,format='json'))));l=x.get('query',{}).get('search',[])
        if l:break
    return [dict(titel=r['title'],url='https://de.wikipedia.org/wiki/'+urllib.parse.quote(r['title'].replace(' ','_')),kurz='') for r in l]
def passt(x,worte):
    """Manche Suchen liefern Unsinn. Mindestens ein Suchwort muss vorkommen."""
    w=[y.lower() for y in re.findall(r'\w{4,}',worte)];return not w or any(y in (x['titel']+' '+x['kurz']+' '+x['url']).lower() for y in w)
def auszug(t,worte):
    w=[y.lower() for y in re.findall(r'\w{4,}',worte)];zs=[z for z in t.split('\n') if len(z)>25];n=sorted(sorted(range(len(zs)),key=lambda i:-sum(y in zs[i].lower() for y in w)*min(len(zs[i]),300))[:36]);return '\n'.join(zs[i][:600] for i in n)[:3400]
def parallel(l,f):
    out=[None]*len(l)
    def eins(i):
        try:out[i]=f(l[i])
        except (OSError,ValueError):pass
    ts=[threading.Thread(target=eins,args=(i,),daemon=True) for i in range(len(l))]
    for t in ts:t.start()
    for t in ts:t.join(40)
    return out
def suche(worte,seiten=(),schluessel='',neu=False,nah=(),stichworte='',englisch='',spiel='',wetter='',frage=''):
    """Liefert ([{titel,url,text}], Hinweis)."""
    out=[];hinweis='';gelesen=parallel(list(seiten),lesen)
    for u,t in zip(seiten,gelesen):
        if t and len(t)>120:out.append(dict(titel=urllib.parse.urlsplit(u).hostname.removeprefix('www.')+(urllib.parse.urlsplit(u).path.rstrip('/')[:50]),url=u,text=t))
        else:hinweis='Die Seite '+urllib.parse.urlsplit(u).hostname+' ließ sich nicht lesen.'
    if out or not worte:return out,hinweis
    mehr=(worte+' '+stichworte+' '+englisch).strip();l=[]
    if wetter:
        try:l=wetterlage(wetter)
        except (OSError,ValueError,KeyError,TypeError,IndexError):l=[]
        if l:return l,hinweis
    alles=frage+' '+mehr;wege=[lambda:fach(alles,mehr)]*bool(fachseiten(alles))+[lambda:[dict(titel='tagesschau.de',url='https://www.tagesschau.de/',text=lesen('https://www.tagesschau.de/')[:5000],kurz='')]]*bool(neu and not spiel and re.search(r'nachricht|schlagzeile|passiert|weltgeschehen|was ist (heute )?los',alles,re.I))+[lambda:steam(spiel,mehr)]*bool(spiel)+[lambda:stoebern(nah,mehr)]*bool(nah)+[lambda:tavily(worte,schluessel,neu)]*bool(schluessel)+[lambda:streng(nachrichten(worte),worte)]*bool(neu)+[lambda:streng(web(worte),worte),lambda:stack(englisch,worte)]+[lambda:[x for x in wikipedia(worte) if passt(x,worte)]]*(not neu and not technik(alles))
    for g in parallel(wege,lambda f:f()):
        for x in g or []:
            if x['url'].startswith('https://') and all(x['url']!=y['url'] for y in l):l.append(x)
    if not l and not neu:
        try:l=streng(nachrichten(worte),worte)
        except (OSError,ValueError):pass
    l=l[:6]
    for x,t in zip(l,parallel(l,lambda x:x.get('text') or klar(hole(x['url'])))):
        if x.get('text'):out.append(dict(titel=x['titel'],url=x['url'],text=x['text']));continue
        t=(x['kurz']+'\n'+(auszug(t,mehr) if t else '')).strip()
        if len(t)>80:out.append(dict(titel=x['titel'],url=x['url'],text=t))
    return out[:5],hinweis or ('' if out else 'Im Internet wurde dazu nichts gefunden. Nenn am besten die Seite, auf der es stehen könnte.')
