package de.pilotqwen.app;
import java.io.ByteArrayOutputStream;import java.io.IOException;import java.io.InputStream;import java.io.OutputStream;
import java.net.*;import java.nio.charset.StandardCharsets;import java.security.MessageDigest;import java.security.SecureRandom;import java.security.cert.CertificateException;import java.security.cert.X509Certificate;
import java.util.*;import java.util.concurrent.*;
import javax.crypto.Mac;import javax.crypto.SecretKeyFactory;import javax.crypto.spec.PBEKeySpec;import javax.crypto.spec.SecretKeySpec;import javax.net.ssl.*;
/** Alles Netzwerk ohne Android: PC finden, Zertifikat prüfen, koppeln. */
final class Netz{
 static final int PORT=8133;
 static String hex(byte[] b){StringBuilder s=new StringBuilder();for(byte x:b)s.append(Character.forDigit((x>>4)&15,16)).append(Character.forDigit(x&15,16));return s.toString();}
 static String sha(byte[] b)throws Exception{return hex(MessageDigest.getInstance("SHA-256").digest(b));}
 static String zufall(int n){byte[] b=new byte[n];new SecureRandom().nextBytes(b);return hex(b);}
 /** Nimmt nur das Zertifikat mit dem erwarteten Fingerabdruck. Ohne Erwartung wird es nur gemerkt, es folgt dann immer der Beweis beim Koppeln. */
 static final class Pruefer implements X509TrustManager{
  final String soll;String gesehen;Pruefer(String s){soll=s;}
  public void checkClientTrusted(X509Certificate[] c,String a)throws CertificateException{throw new CertificateException();}
  public void checkServerTrusted(X509Certificate[] c,String a)throws CertificateException{try{gesehen=sha(c[0].getEncoded());}catch(Exception e){throw new CertificateException(e);}if(soll!=null&&!soll.equals(gesehen))throw new CertificateException("Falsches Zertifikat");}
  public X509Certificate[] getAcceptedIssuers(){return new X509Certificate[0];}
 }
 static SSLSocketFactory fabrik(Pruefer p)throws Exception{SSLContext c=SSLContext.getInstance("TLS");c.init(null,new TrustManager[]{p},null);return c.getSocketFactory();}
 /** Fingerabdruck des Dienstes, oder null */
 static String fingerabdruck(String host,int port,int ms){
  Socket s=new Socket();try{s.connect(new InetSocketAddress(host,port),ms);s.setSoTimeout(5000);Pruefer p=new Pruefer(null);SSLSocket t=(SSLSocket)fabrik(p).createSocket(s,host,port,true);try{t.startHandshake();return p.gesehen;}finally{t.close();}}catch(Exception e){return null;}finally{try{s.close();}catch(IOException e){}}
 }
 static boolean privat(InetAddress a){return a instanceof Inet4Address&&a.isSiteLocalAddress();}
 /** Alle Nachbarn im eigenen WLAN */
 static List<String> nachbarn(){
  LinkedHashSet<String> l=new LinkedHashSet<String>();
  try{for(NetworkInterface n:Collections.list(NetworkInterface.getNetworkInterfaces())){if(!n.isUp()||n.isLoopback()||n.isPointToPoint())continue;for(InterfaceAddress a:n.getInterfaceAddresses())if(privat(a.getAddress())){byte[] b=a.getAddress().getAddress();String v=(b[0]&255)+"."+(b[1]&255)+"."+(b[2]&255)+".";for(int i=1;i<255;i++)if(i!=(b[3]&255))l.add(v+i);}}}catch(SocketException e){}
  return new ArrayList<String>(l);
 }
 /** Alle Nachbarn im eigenen WLAN und dazu das Netz, in dem der PC zuletzt war. So klappt es auch über ein VPN nach Hause, wenn der PC eine neue Adresse hat. */
 static List<String> nachbarn(String ort){LinkedHashSet<String> l=new LinkedHashSet<String>(nachbarn());if(ort!=null&&ort.matches("(10|172|192)(\\.\\d{1,3}){3}")){String v=ort.substring(0,ort.lastIndexOf('.')+1);for(int i=1;i<255;i++)l.add(v+i);}return new ArrayList<String>(l);}
 /** Sucht PCs mit Pilot Qwen: Adresse -> Fingerabdruck. Mit soll wird nur der gekoppelte PC gefunden. */
 static Map<String,String> suche(List<String> orte,final int port,final String soll){
  final Map<String,String> da=new ConcurrentHashMap<String,String>();ExecutorService e=Executors.newFixedThreadPool(48);
  for(final String h:orte)e.execute(new Runnable(){public void run(){if(soll!=null&&!da.isEmpty())return;String f=fingerabdruck(h,port,900);if(f!=null&&(soll==null||soll.equals(f)))da.put(h,f);}});
  e.shutdown();try{e.awaitTermination(25,TimeUnit.SECONDS);}catch(InterruptedException x){}e.shutdownNow();return da;
 }
 static byte[] alles(InputStream i,int max)throws IOException{ByteArrayOutputStream o=new ByteArrayOutputStream();byte[] b=new byte[16384];int n;while((n=i.read(b))>0){o.write(b,0,n);if(o.size()>max)throw new IOException("Zu groß");}return o.toByteArray();}
 static byte[] schluessel(String code)throws Exception{return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(new PBEKeySpec(code.toCharArray(),"pilot-qwen-koppeln".getBytes(StandardCharsets.UTF_8),200000,256)).getEncoded();}
 static String mac(byte[] k,String t)throws Exception{Mac m=Mac.getInstance("HmacSHA256");m.init(new SecretKeySpec(k,"HmacSHA256"));return hex(m.doFinal(t.getBytes(StandardCharsets.UTF_8)));}
 static String code(String t){return t.toUpperCase(Locale.ROOT).replaceAll("[^A-Z0-9]","");}
 static final class Abgelehnt extends Exception{Abgelehnt(String t){super(t);}}
 static String feld(String json,String n){java.util.regex.Matcher m=java.util.regex.Pattern.compile("\""+n+"\"\\s*:\\s*\"((?:[^\"\\\\]|\\\\.)*)\"").matcher(json);return m.find()?m.group(1).replace("\\\"","\""):"";}
 /** Liefert den Schlüssel dieses Handys. Der PC muss beweisen, dass er den Code kennt. */
 static String kopple(String host,int port,String fp,byte[] k,String name)throws Exception{
  String z=zufall(16);HttpsURLConnection c=(HttpsURLConnection)new URL("https://"+host+":"+port+"/koppeln").openConnection(Proxy.NO_PROXY);c.setSSLSocketFactory(fabrik(new Pruefer(fp)));c.setHostnameVerifier(new HostnameVerifier(){public boolean verify(String h,SSLSession s){return true;}});
  c.setConnectTimeout(5000);c.setReadTimeout(10000);c.setRequestMethod("POST");c.setDoOutput(true);c.setRequestProperty("Content-Type","application/json");
  byte[] b=("{\"name\":\""+name.replaceAll("[^A-Za-z0-9 ._()-]","")+"\",\"nonce\":\""+z+"\",\"beweis\":\""+mac(k,"handy|"+fp+"|"+z)+"\"}").getBytes(StandardCharsets.UTF_8);
  try{OutputStream o=c.getOutputStream();o.write(b);o.close();int r=c.getResponseCode();String t=new String(alles(r==200?c.getInputStream():c.getErrorStream(),20000),StandardCharsets.UTF_8);
   if(r!=200)throw new Abgelehnt(feld(t,"fehler"));String s=feld(t,"schluessel");if(!s.matches("[a-f0-9]{64}")||!MessageDigest.isEqual(mac(k,"pc|"+fp+"|"+z+"|"+s).getBytes(),feld(t,"beweis").getBytes()))throw new Abgelehnt("Das ist nicht dein PC.");return s;
  }finally{c.disconnect();}
 }
}
