package de.pilotqwen.app;
import java.io.IOException;import java.io.OutputStream;import java.net.*;import java.nio.charset.StandardCharsets;import java.security.MessageDigest;import java.util.*;import java.util.regex.*;import javax.net.ssl.*;
/** PC wecken: im WLAN mit dem üblichen Wecksignal, über das VPN mit Hilfe der FRITZ!Box. Ohne Android. */
final class Weck{
 static boolean mac(String m){return m!=null&&m.matches("([0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}");}
 static byte[] signal(String m){byte[] b=new byte[102];Arrays.fill(b,0,6,(byte)255);String[] t=m.split(":");for(int i=0;i<16;i++)for(int k=0;k<6;k++)b[6+i*6+k]=(byte)Integer.parseInt(t[k],16);return b;}
 /** An alle im WLAN und zur Sicherheit direkt an die letzte Adresse des PCs. */
 interface Binder{void an(DatagramSocket s)throws IOException;}
 /** Läuft ein VPN, schluckt es das Signal. Mit wlan geht es zusätzlich direkt über das WLAN hinaus, sofern das VPN das erlaubt. Liefert, ob das ging. */
 static boolean funk(String m,String ort,int port,Binder wlan){boolean gut=false;
  byte[] b=signal(m);LinkedHashSet<String> z=new LinkedHashSet<String>();z.add("255.255.255.255");
  try{for(NetworkInterface n:Collections.list(NetworkInterface.getNetworkInterfaces()))if(n.isUp()&&!n.isLoopback()&&!n.isPointToPoint())for(InterfaceAddress a:n.getInterfaceAddresses())if(Netz.privat(a.getAddress())&&a.getBroadcast()!=null)z.add(a.getBroadcast().getHostAddress());}catch(SocketException e){}
  if(ort!=null&&ort.matches("(10|172|192)(\\.\\d{1,3}){3}")){z.add(ort);z.add(ort.substring(0,ort.lastIndexOf('.')+1)+"255");}
  for(int w=0;w<(wlan==null?1:2);w++)try{DatagramSocket s=new DatagramSocket();try{s.setBroadcast(true);if(w==1)wlan.an(s);for(int i=0;i<3;i++)for(String h:z)try{s.send(new DatagramPacket(b,b.length,InetAddress.getByName(h),port));if(w==1)gut=true;}catch(IOException e){}}finally{s.close();}}catch(IOException e){}
  return gut;
 }
 /** Die FRITZ!Box hat zu Hause fast immer die 1 am Ende. */
 static String box(String ort){return ort!=null&&ort.matches("(10|172|192)(\\.\\d{1,3}){3}")?ort.substring(0,ort.lastIndexOf('.')+1)+"1":"192.168.178.1";}
 static String md5(String t)throws Exception{return Netz.hex(MessageDigest.getInstance("MD5").digest(t.getBytes(StandardCharsets.UTF_8)));}
 static String teil(String kopf,String n){Matcher m=Pattern.compile("(?:^|[ ,])"+n+"=(?:\"([^\"]*)\"|([^ ,]+))").matcher(kopf);return m.find()?(m.group(1)!=null?m.group(1):m.group(2)):"";}
 static String ausweis(String kopf,String name,String wort,String pfad,String cn)throws Exception{
  String r=teil(kopf,"realm"),n=teil(kopf,"nonce"),q=teil(kopf,"qop"),a=md5(name+":"+r+":"+wort),b=md5("POST:"+pfad),x=q.isEmpty()?md5(a+":"+n+":"+b):md5(a+":"+n+":00000001:"+cn+":auth:"+b);
  return "Digest username=\""+name+"\", realm=\""+r+"\", nonce=\""+n+"\", uri=\""+pfad+"\", response=\""+x+"\""+(q.isEmpty()?"":", qop=auth, nc=00000001, cnonce=\""+cn+"\"")+(teil(kopf,"opaque").isEmpty()?"":", opaque=\""+teil(kopf,"opaque")+"\"");
 }
 /** Bittet die FRITZ!Box, den PC zu starten. Liefert den Fingerabdruck der Box, der ab dann immer gleich bleiben muss. Das Passwort selbst wird nie übertragen. */
 static String fritz(String host,int port,String fp,String name,String wort,String m)throws Exception{
  if(!mac(m))throw new Netz.Abgelehnt("Öffne die App einmal, solange der PC an ist. Dann kennt sie ihn.");
  if(name.matches(".*[\"\\\\\\r\\n].*"))throw new Netz.Abgelehnt("In diesem Benutzernamen sind Zeichen, mit denen es nicht geht.");
  String pfad="/upnp/control/hosts",dienst="urn:dslforum-org:service:Hosts:1",akt="X_AVM-DE_WakeOnLANByMACAddress",an="";Netz.Pruefer p=new Netz.Pruefer(fp==null||fp.isEmpty()?null:fp);
  byte[] b=("<?xml version=\"1.0\" encoding=\"utf-8\"?><s:Envelope s:encodingStyle=\"http://schemas.xmlsoap.org/soap/encoding/\" xmlns:s=\"http://schemas.xmlsoap.org/soap/envelope/\"><s:Body><u:"+akt+" xmlns:u=\""+dienst+"\"><NewMACAddress>"+m.toUpperCase(Locale.ROOT)+"</NewMACAddress></u:"+akt+"></s:Body></s:Envelope>").getBytes(StandardCharsets.UTF_8);
  for(int i=0;i<2;i++){
   HttpsURLConnection c=(HttpsURLConnection)new URL("https://"+host+":"+port+pfad).openConnection(Proxy.NO_PROXY);c.setSSLSocketFactory(Netz.fabrik(p));c.setHostnameVerifier(new HostnameVerifier(){public boolean verify(String h,SSLSession s){return true;}});
   c.setConnectTimeout(6000);c.setReadTimeout(12000);c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type","text/xml; charset=\"utf-8\"");c.setRequestProperty("SOAPAction","\""+dienst+"#"+akt+"\"");if(!an.isEmpty())c.setRequestProperty("Authorization",an);
   try{
    OutputStream o=c.getOutputStream();o.write(b);o.close();int r;try{r=c.getResponseCode();}catch(IOException e){r=401;}
    if(r==200)return p.gesehen;
    if(r==401&&an.isEmpty()){String k=null;for(Map.Entry<String,List<String>> e:c.getHeaderFields().entrySet())if("WWW-Authenticate".equalsIgnoreCase(e.getKey()))for(String v:e.getValue())if(v.regionMatches(true,0,"Digest",0,6))k=v.substring(6);if(k==null)throw new Netz.Abgelehnt("Die FRITZ!Box erlaubt keinen Zugriff für Apps. Schalte ihn in ihren Netzwerkeinstellungen ein.");an=ausweis(k,name,wort,pfad,Netz.zufall(8));continue;}
    if(r==401)throw new Netz.Abgelehnt("Die FRITZ!Box nimmt Benutzername oder Passwort nicht an.");
    String t="";try{t=new String(Netz.alles(c.getErrorStream(),20000),StandardCharsets.UTF_8);}catch(Exception e){}
    Matcher x=Pattern.compile("<errorCode>(\\d+)").matcher(t);String f=x.find()?x.group(1):""+r;throw new Netz.Abgelehnt("606".equals(f)?"Dieser Benutzer darf das nicht. Gib ihm in der FRITZ!Box das Recht „FRITZ!Box Einstellungen“.":"Die FRITZ!Box hat abgelehnt (Fehler "+f+").");
   }finally{c.disconnect();}
  }throw new Netz.Abgelehnt("Die FRITZ!Box antwortet nicht richtig.");
 }
}
