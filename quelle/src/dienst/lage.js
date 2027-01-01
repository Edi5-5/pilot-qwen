/* Welche Szene zeigt Pilot Qwen? Nur, was gerade wirklich passiert. */
function LAGE(s,vor){
 const q=s.qwen,l=s.lauf,w=s.werkstatt||{};let z='leerlauf',an=false,sek=0
 if(q.zustand==='startet'){z='start';an=true}
 else if(l){an=true;sek=l.seit;z={starten:'auftrag',lesen:'auftrag',suchen:'funk',denken:'denken',schreiben:'tippen',zusammenfassen:'notizbuch',pruefen:'kontrolle',verbessern:'tippen'}[l.phase]||'denken'}
 else if(w.aktiv){an=true;const p=(w.phase||'').toLowerCase();z=/plan|zerleg/.test(p)?'plan':/compil|übersetz/.test(p)?'kompilieren':/prüf|kontroll/.test(p)?'kontrolle':/3d|modell/.test(p)?'modell':/denk|les/.test(p)?'denken':'tippen'}
 else if(!q.da)z='funkstille'
 FIGUR.melde({aktiv:an||z==='funkstille',szene:z,versuch:1,sekunden:sek})
 if(vor&&vor.lauf&&!l&&!s.spiel)FIGUR.blitz(s.letzter==='fehler'?'absturz':'fertig',5)
}
