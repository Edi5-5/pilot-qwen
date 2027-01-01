package de.pilotqwen.app;
import android.annotation.SuppressLint;import android.app.*;import android.content.*;import android.content.pm.PackageInstaller;import android.content.pm.PackageManager;import android.graphics.*;import android.graphics.drawable.GradientDrawable;import android.net.Uri;import android.net.http.SslCertificate;import android.net.http.SslError;import android.os.*;import android.provider.Settings;import android.text.InputType;import android.util.TypedValue;import android.view.*;import android.view.inputmethod.InputMethodManager;import android.webkit.*;import android.widget.*;
import java.io.*;import java.net.HttpURLConnection;import java.net.URL;import java.nio.charset.StandardCharsets;import java.util.*;
/** Pilot Qwen fürs Handy: koppeln, dann die Oberfläche des eigenen PCs zeigen. */
@SuppressLint("SetJavaScriptEnabled")
public final class Haupt extends Activity{
 static final String UPDATE="https://raw.githubusercontent.com/Edi5-5/pilot-qwen/main/handy/";static final int TIEF=0xff102e28,LIME=0xffc9ef81,HELL=0xfff6fbf4,LEISE=0xffa9c1b5;
 private SharedPreferences ablage;private LinearLayout wurzel,leiste;private FrameLayout raum;private WebView web;private ValueCallback<Uri[]> dateien;private PermissionRequest mikro;private byte[] zuSpeichern;private final Handler haupt=new Handler(Looper.getMainLooper());
 private boolean offen,verbindet,vorn,geweckt;private File paket;private int lauf;private BroadcastReceiver melder;

 @Override protected void onCreate(Bundle b){
  super.onCreate(b);ablage=getSharedPreferences("pilot",MODE_PRIVATE);wurzel=new LinearLayout(this);wurzel.setOrientation(LinearLayout.VERTICAL);wurzel.setBackgroundColor(TIEF);
  leiste=new LinearLayout(this);leiste.setGravity(Gravity.CENTER_VERTICAL);leiste.setBackgroundColor(0xff23463d);leiste.setPadding(dp(14),dp(6),dp(8),dp(6));leiste.setVisibility(View.GONE);wurzel.addView(leiste,new LinearLayout.LayoutParams(-1,-2));
  raum=new FrameLayout(this);wurzel.addView(raum,new LinearLayout.LayoutParams(-1,0,1));
  wurzel.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener(){public WindowInsets onApplyWindowInsets(View v,WindowInsets i){
   if(Build.VERSION.SDK_INT>=30){Insets r=i.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());v.setPadding(r.left,r.top,r.right,r.bottom);return WindowInsets.CONSUMED;}
   v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i.consumeSystemWindowInsets();}});
  setContentView(wurzel);if(Build.VERSION.SDK_INT>=30)getWindow().setDecorFitsSystemWindows(false);
  if(Build.VERSION.SDK_INT>=33)getOnBackInvokedDispatcher().registerOnBackInvokedCallback(0,new android.window.OnBackInvokedCallback(){public void onBackInvoked(){zurueck();}});
  if(ablage.getString("schluessel","").isEmpty())koppelseite("");else verbinde();
  haupt.postDelayed(new Runnable(){public void run(){nachsehen();}},6000);
 }
 @Override protected void onStart(){super.onStart();boolean war=vorn;vorn=true;if(!war&&web!=null){web.onResume();pruefeVerbindung();}if(paket!=null)zeigeUpdate();}
 @Override protected void onStop(){super.onStop();vorn=false;if(web!=null)web.onPause();if(paket!=null&&Build.VERSION.SDK_INT>=31&&getPackageManager().canRequestPackageInstalls())installiere();}
 @Override protected void onDestroy(){if(web!=null)web.destroy();if(melder!=null)unregisterReceiver(melder);super.onDestroy();}
 @Override public void onBackPressed(){zurueck();}
 private void zurueck(){
  if(web==null||!offen){finish();return;}
  web.evaluateJavascript("!!(window.zurueck&&zurueck())",new ValueCallback<String>(){public void onReceiveValue(String s){if(!"true".equals(s))moveTaskToBack(true);}});
 }

 // ------------------------------------------------ Aussehen
 private int dp(int n){return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP,n,getResources().getDisplayMetrics()));}
 private GradientDrawable flaeche(int f,int rand){GradientDrawable g=new GradientDrawable();g.setColor(f);g.setCornerRadius(dp(12));if(rand!=0)g.setStroke(dp(1),rand);return g;}
 private TextView text(String t,int gr,int farbe){TextView v=new TextView(this);v.setText(t);v.setTextSize(gr);v.setTextColor(farbe);v.setLineSpacing(0,1.15f);return v;}
 private Button knopf(String t,boolean voll){Button k=new Button(this);k.setText(t);k.setAllCaps(false);k.setTextSize(16);k.setTypeface(Typeface.DEFAULT_BOLD);k.setTextColor(voll?0xff14302a:HELL);k.setStateListAnimator(null);k.setBackground(new android.graphics.drawable.RippleDrawable(android.content.res.ColorStateList.valueOf(0x33000000),flaeche(voll?LIME:0xff23463d,voll?0:0xff3a5a50),null));k.setMinHeight(dp(50));k.setPadding(dp(18),0,dp(18),0);return k;}
 private EditText feld(String hinweis){EditText e=new EditText(this);e.setHint(hinweis);e.setHintTextColor(LEISE);e.setTextColor(HELL);e.setSingleLine(true);e.setBackground(flaeche(0xff1b3b33,0xff3a5a50));e.setPadding(dp(14),dp(12),dp(14),dp(12));return e;}
 private LinearLayout seite(String titel,String t){
  if(web!=null){web.destroy();web=null;}offen=false;raum.removeAllViews();ScrollView s=new ScrollView(this);s.setFillViewport(true);LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);l.setGravity(Gravity.CENTER);l.setPadding(dp(26),dp(20),dp(26),dp(20));
  ImageView i=new ImageView(this);i.setImageResource(R.drawable.pilot);l.addView(i,new LinearLayout.LayoutParams(dp(116),dp(116)));TextView k=text(titel,25,HELL);k.setTypeface(Typeface.DEFAULT_BOLD);k.setGravity(Gravity.CENTER);l.addView(k,platz(14));if(!t.isEmpty()){TextView u=text(t,16,LEISE);u.setGravity(Gravity.CENTER);l.addView(u,platz(8));}
  s.addView(l);raum.addView(s,new FrameLayout.LayoutParams(-1,-1));return l;
 }
 private LinearLayout.LayoutParams platz(int oben){LinearLayout.LayoutParams p=new LinearLayout.LayoutParams(-1,-2);p.topMargin=dp(oben);return p;}

 // ------------------------------------------------ Koppeln
 private void koppelseite(String grund){
  lauf++;final LinearLayout l=seite("Handy koppeln",(grund.isEmpty()?"":grund+"\n\n")+"Öffne Pilot Qwen auf deinem PC. Unter „Einstellungen und Gedächtnis“ schaltest du bei „Auf dem Handy“ den Zugriff ein und tippst auf „Handy koppeln“. Den Code gibst du hier ein.");
  final EditText code=feld("Code vom PC");code.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS|InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD);code.setTextSize(22);code.setTypeface(Typeface.MONOSPACE);code.setGravity(Gravity.CENTER);l.addView(code,platz(20));
  final EditText ort=feld("Adresse, zum Beispiel 192.168.178.20");ort.setInputType(InputType.TYPE_CLASS_PHONE);ort.setKeyListener(android.text.method.DigitsKeyListener.getInstance("0123456789."));ort.setTextSize(16);ort.setVisibility(View.GONE);l.addView(ort,platz(10));
  final Button los=knopf("Koppeln",true);l.addView(los,platz(12));final TextView st=text("",15,LIME);st.setGravity(Gravity.CENTER);st.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);l.addView(st,platz(12));
  los.setOnClickListener(new View.OnClickListener(){public void onClick(View v){
   final String c=Netz.code(code.getText().toString()),a=ort.getText().toString().trim();if(c.length()!=10){st.setText("Der Code hat 10 Zeichen.");return;}
   if(!a.isEmpty()&&!a.matches("(10|172|192)(\\.\\d{1,3}){3}")){st.setText("Das ist keine Adresse aus deinem WLAN.");return;}
   ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(code.getWindowToken(),0);los.setEnabled(false);st.setText("Ich suche deinen PC …");final int nr=++lauf;
   new Thread(){public void run(){String f="",o="",fp="",s="";
    try{Map<String,String> da=Netz.suche(a.isEmpty()?Netz.nachbarn():Collections.singletonList(a),Netz.PORT,null);if(da.isEmpty())throw new Netz.Abgelehnt("Ich finde deinen PC nicht. Ist das Handy im gleichen WLAN, und ist der Zugriff am PC eingeschaltet? Sonst gib unten die Adresse ein, die der PC zeigt.");
     byte[] k=Netz.schluessel(c);for(Map.Entry<String,String> e:da.entrySet())try{s=Netz.kopple(e.getKey(),Netz.PORT,e.getValue(),k,Build.MODEL==null?"Handy":Build.MODEL);o=e.getKey();fp=e.getValue();break;}catch(Netz.Abgelehnt x){f=x.getMessage();}
    }catch(Netz.Abgelehnt x){f=x.getMessage();}catch(Exception x){f="Die Verbindung ist abgebrochen. Versuch es noch einmal.";}
    final String F=f,O=o,P=fp,S=s;haupt.post(new Runnable(){public void run(){if(nr!=lauf||isDestroyed())return;los.setEnabled(true);if(S.isEmpty()){st.setText(F.isEmpty()?"Das hat nicht geklappt.":F);ort.setVisibility(View.VISIBLE);return;}ablage.edit().putString("ort",O).putString("fp",P).putString("schluessel",S).apply();oeffne();}});
   }}.start();
  }});
 }

 // ------------------------------------------------ Verbinden
 private void verbinde(){
  if(verbindet)return;verbindet=true;final int nr=++lauf;seite("Pilot Qwen","Ich verbinde mich mit deinem PC …");
  new Thread(){public void run(){
   final String fp=ablage.getString("fp","");String o=ablage.getString("ort","");boolean da=false;
   for(int i=0;i<2&&!da;i++)da=fp.equals(Netz.fingerabdruck(o,Netz.PORT,i==0?1800:4000));
   if(!da){Map<String,String> m=Netz.suche(Netz.nachbarn(o),Netz.PORT,fp);if(!m.isEmpty()){o=m.keySet().iterator().next();ablage.edit().putString("ort",o).apply();da=true;}}
   final boolean D=da;haupt.post(new Runnable(){public void run(){verbindet=false;if(nr!=lauf||isDestroyed())return;if(D)oeffne();else getrennt();}});
  }}.start();
 }
 private void getrennt(){
  lauf++;LinearLayout l=seite("Dein PC ist nicht erreichbar","Ist er an und mit Pilot Qwen gestartet? Zu Hause muss das WLAN an sein, unterwegs die VPN-Verbindung nach Hause (WireGuard).");Button n=knopf("Noch einmal",true);l.addView(n,platz(22));n.setOnClickListener(new View.OnClickListener(){public void onClick(View v){verbinde();}});
  if(Weck.mac(ablage.getString("mac",""))){Button w=knopf("PC wecken",true);l.addView(w,platz(10));w.setOnClickListener(new View.OnClickListener(){public void onClick(View v){wecke();}});Button u=knopf("Von unterwegs wecken einrichten",false);l.addView(u,platz(10));u.setOnClickListener(new View.OnClickListener(){public void onClick(View v){fritzseite();}});}
  Button k=knopf("Neu koppeln",false);l.addView(k,platz(10));k.setOnClickListener(new View.OnClickListener(){public void onClick(View v){koppelseite("");}});
 }
 // ------------------------------------------------ Wecken
 /** Zugang zur FRITZ!Box: liegt nur auf diesem Handy, verschlüsselt mit einem Schlüssel, den Android nicht herausgibt. */
 private static javax.crypto.SecretKey tresor()throws Exception{
  java.security.KeyStore k=java.security.KeyStore.getInstance("AndroidKeyStore");k.load(null);java.security.Key s=k.getKey("fritz",null);if(s!=null)return (javax.crypto.SecretKey)s;
  javax.crypto.KeyGenerator g=javax.crypto.KeyGenerator.getInstance("AES","AndroidKeyStore");g.init(new android.security.keystore.KeyGenParameterSpec.Builder("fritz",3).setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());return g.generateKey();
 }
 private static String zu(String t)throws Exception{javax.crypto.Cipher c=javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");c.init(1,tresor());return android.util.Base64.encodeToString(c.getIV(),2)+":"+android.util.Base64.encodeToString(c.doFinal(t.getBytes(StandardCharsets.UTF_8)),2);}
 private static String auf(String t)throws Exception{String[] x=t.split(":");javax.crypto.Cipher c=javax.crypto.Cipher.getInstance("AES/GCM/NoPadding");c.init(2,tresor(),new javax.crypto.spec.GCMParameterSpec(128,android.util.Base64.decode(x[0],2)));return new String(c.doFinal(android.util.Base64.decode(x[1],2)),StandardCharsets.UTF_8);}
 private android.net.Network netz(boolean vpn){
  try{android.net.ConnectivityManager c=(android.net.ConnectivityManager)getSystemService(CONNECTIVITY_SERVICE);for(android.net.Network n:c.getAllNetworks()){android.net.NetworkCapabilities k=c.getNetworkCapabilities(n);if(k!=null&&(vpn?k.hasTransport(4):!k.hasTransport(4)&&(k.hasTransport(1)||k.hasTransport(3))))return n;}}catch(RuntimeException e){}return null;
 }
 private void wecke(){
  final int nr=++lauf;final LinearLayout l=seite("Ich wecke deinen PC","Das dauert meistens unter einer Minute.");final TextView st=text("",15,LIME);st.setGravity(Gravity.CENTER);st.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);l.addView(st,platz(14));
  final android.net.Network w=netz(false);final boolean zuhause=w!=null&&netz(true)!=null;if(zuhause)st.setText("An deinem Handy ist gerade ein VPN an, zum Beispiel Proton oder WireGuard. Bist du zu Hause, schalte es aus. Sonst kommt das Wecksignal oft nicht beim PC an.");
  new Thread(){public void run(){
   final String m=ablage.getString("mac",""),fp=ablage.getString("fp","");String o=ablage.getString("ort",""),f="";boolean da=false;String name=ablage.getString("fritzname",""),g=ablage.getString("fritzwort","");
   if(!g.isEmpty())try{String p=Weck.fritz(ablage.getString("fritzort",Weck.box(o)),49443,ablage.getString("fritzfp",""),name,auf(g),m);ablage.edit().putString("fritzfp",p).apply();}catch(Netz.Abgelehnt x){f=x.getMessage();}catch(Exception x){f="Die FRITZ!Box ist nicht erreichbar.";}
   long ende=System.currentTimeMillis()+90000;
   for(int i=0;!da&&nr==lauf&&System.currentTimeMillis()<ende;i++){if(i%4==0)Weck.funk(m,o,9,w==null?null:new Weck.Binder(){public void an(java.net.DatagramSocket s)throws IOException{w.bindSocket(s);}});da=fp.equals(Netz.fingerabdruck(o,Netz.PORT,2500));if(!da)try{Thread.sleep(1500);}catch(InterruptedException x){}}
   if(!da&&nr==lauf){Map<String,String> n=Netz.suche(Netz.nachbarn(o),Netz.PORT,fp);if(!n.isEmpty()){o=n.keySet().iterator().next();ablage.edit().putString("ort",o).apply();da=true;}}
   final boolean D=da;final String F=f,G=g;haupt.post(new Runnable(){public void run(){if(nr!=lauf||isDestroyed())return;if(D){geweckt=true;oeffne();return;}getrennt();
    Toast.makeText(Haupt.this,!F.isEmpty()?F:zuhause&&G.isEmpty()?"Der PC ist nicht aufgewacht. Schalte das VPN am Handy aus und versuch es noch einmal.":G.isEmpty()?"Der PC ist nicht aufgewacht. Unterwegs brauchst du dafür die FRITZ!Box.":"Der PC ist nicht aufgewacht. Schläft er, oder ist er ganz aus?",Toast.LENGTH_LONG).show();}});
  }}.start();
 }
 private void fritzseite(){
  lauf++;final LinearLayout l=seite("Von unterwegs wecken","Über das VPN kann nur deine FRITZ!Box den PC wecken. Leg dort am besten einen eigenen Benutzer für die App an. Der Zugang bleibt verschlüsselt auf diesem Handy.");
  final EditText ort=feld("Adresse der FRITZ!Box"),name=feld("Benutzername"),wort=feld("Passwort");ort.setText(ablage.getString("fritzort",Weck.box(ablage.getString("ort",""))));ort.setInputType(InputType.TYPE_CLASS_PHONE);ort.setKeyListener(android.text.method.DigitsKeyListener.getInstance("0123456789."));name.setText(ablage.getString("fritzname",""));wort.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_VARIATION_PASSWORD);
  l.addView(ort,platz(18));l.addView(name,platz(10));l.addView(wort,platz(10));Button s=knopf("Speichern und wecken",true);l.addView(s,platz(14));
  s.setOnClickListener(new View.OnClickListener(){public void onClick(View v){String o=ort.getText().toString().trim();if(!o.matches("(10|172|192)(\\.\\d{1,3}){3}")||name.getText().length()==0||wort.getText().length()==0){Toast.makeText(Haupt.this,"Füll bitte alle drei Felder aus.",Toast.LENGTH_SHORT).show();return;}
   try{ablage.edit().putString("fritzort",o).putString("fritzname",name.getText().toString().trim()).putString("fritzwort",zu(wort.getText().toString())).remove("fritzfp").apply();}catch(Exception x){Toast.makeText(Haupt.this,"Das Handy konnte den Zugang nicht sicher speichern.",Toast.LENGTH_LONG).show();return;}
   ((InputMethodManager)getSystemService(INPUT_METHOD_SERVICE)).hideSoftInputFromWindow(wort.getWindowToken(),0);wecke();}});
  Button z=knopf("Zurück",false);l.addView(z,platz(10));z.setOnClickListener(new View.OnClickListener(){public void onClick(View v){getrennt();}});
  if(!ablage.getString("fritzwort","").isEmpty()){Button w=knopf("Zugang vom Handy löschen",false);l.addView(w,platz(10));w.setOnClickListener(new View.OnClickListener(){public void onClick(View v){ablage.edit().remove("fritzort").remove("fritzname").remove("fritzwort").remove("fritzfp").apply();getrennt();}});}
 }
 private void pruefeVerbindung(){
  final int nr=lauf;final String o=ablage.getString("ort",""),fp=ablage.getString("fp","");
  new Thread(){public void run(){boolean d=false;for(int i=0;i<3&&!d;i++)d=fp.equals(Netz.fingerabdruck(o,Netz.PORT,2000));if(!d)haupt.post(new Runnable(){public void run(){if(nr==lauf&&vorn&&!isDestroyed())verbinde();}});}}.start();
 }
 private String basis(){return "https://"+ablage.getString("ort","")+":"+Netz.PORT;}
 private boolean eigen(Uri u){return u!=null&&basis().equals(u.getScheme()+"://"+u.getAuthority());}
 static String fingerabdruck(SslCertificate c){byte[] b=c==null?null:SslCertificate.saveState(c).getByteArray("x509-certificate");try{return b==null?"":Netz.sha(b);}catch(Exception e){return "";}}
 private void oeffne(){
  lauf++;if(web!=null)web.destroy();raum.removeAllViews();offen=true;final WebView w=web=new WebView(this);w.setBackgroundColor(0xfff4f4ef);raum.addView(w,new FrameLayout.LayoutParams(-1,-1));
  WebSettings e=w.getSettings();e.setJavaScriptEnabled(true);e.setDomStorageEnabled(true);e.setAllowFileAccess(false);e.setAllowContentAccess(false);e.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);e.setCacheMode(WebSettings.LOAD_NO_CACHE);e.setMediaPlaybackRequiresUserGesture(false);e.setUserAgentString(e.getUserAgentString()+" PilotHandy/"+eigeneVersion());
  w.addJavascriptInterface(new Bruecke(),"PilotHandy");
  w.setWebViewClient(new WebViewClient(){
   @Override public void onReceivedSslError(WebView v,SslErrorHandler h,SslError x){Uri u=Uri.parse(x.getUrl()==null?"":x.getUrl());if(eigen(u)&&ablage.getString("fp","-").equals(fingerabdruck(x.getCertificate())))h.proceed();else h.cancel();}
   @Override public boolean shouldOverrideUrlLoading(WebView v,WebResourceRequest r){Uri u=r.getUrl();if(eigen(u))return false;if(r.isForMainFrame()&&r.hasGesture()&&("https".equals(u.getScheme())||"http".equals(u.getScheme())))try{startActivity(new Intent(Intent.ACTION_VIEW,u).addCategory(Intent.CATEGORY_BROWSABLE));}catch(ActivityNotFoundException x){}return true;}
   @Override public void onReceivedError(WebView v,WebResourceRequest r,WebResourceError x){if(r.isForMainFrame()&&v==web)haupt.post(new Runnable(){public void run(){if(!isDestroyed())getrennt();}});}
   @Override public void onReceivedHttpError(WebView v,WebResourceRequest r,WebResourceResponse x){if(r.isForMainFrame()&&x.getStatusCode()==401&&v==web)haupt.post(new Runnable(){public void run(){if(isDestroyed())return;ablage.edit().remove("schluessel").apply();koppelseite("Dieses Handy ist nicht mehr gekoppelt.");}});}
   @Override public boolean onRenderProcessGone(WebView v,RenderProcessGoneDetail d){if(v==web){raum.removeAllViews();web=null;v.destroy();haupt.post(new Runnable(){public void run(){if(!isDestroyed())verbinde();}});}return true;}
  });
  w.setWebChromeClient(new WebChromeClient(){
   /** Mikrofon nur für die Seite des eigenen PCs, nur Ton, und nur wenn Android es erlaubt. */
   @Override public void onPermissionRequest(PermissionRequest r){if(!nurTon(r)||!eigen(ohneStrich(r.getOrigin()))){r.deny();return;}if(checkSelfPermission(android.Manifest.permission.RECORD_AUDIO)==PackageManager.PERMISSION_GRANTED){r.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});return;}if(mikro!=null)mikro.deny();mikro=r;requestPermissions(new String[]{android.Manifest.permission.RECORD_AUDIO},3);}
   @Override public void onPermissionRequestCanceled(PermissionRequest r){if(r==mikro)mikro=null;}
   @Override public boolean onShowFileChooser(WebView v,ValueCallback<Uri[]> c,FileChooserParams p){if(dateien!=null)dateien.onReceiveValue(null);dateien=c;try{startActivityForResult(new Intent(Intent.ACTION_GET_CONTENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*").putExtra(Intent.EXTRA_ALLOW_MULTIPLE,true),1);}catch(ActivityNotFoundException x){dateien=null;return false;}return true;}});
  CookieManager k=CookieManager.getInstance();k.setAcceptCookie(true);k.setAcceptThirdPartyCookies(w,false);
  k.setCookie(basis(),"pilot="+ablage.getString("schluessel","")+"; Path=/; Secure; HttpOnly; SameSite=Strict",new ValueCallback<Boolean>(){public void onReceiveValue(Boolean x){if(w==web)w.loadUrl(basis()+(geweckt?"/?geweckt=1":"/"));geweckt=false;}});
 }
 /** Das Einzige, was die Seite vom Handy will: eine Datei ablegen. Wohin, entscheidet immer der Mensch im Dialog. */
 final class Bruecke{@JavascriptInterface public void weckdaten(String m){if(Weck.mac(m))ablage.edit().putString("mac",m).apply();else ablage.edit().remove("mac").apply();}
  @JavascriptInterface public void speichern(String name,String t){if(t!=null&&t.length()<8000000)ablegen(name,t.getBytes(StandardCharsets.UTF_8));}
  @JavascriptInterface public void speichernDatei(String name,String b64){if(b64!=null&&b64.length()<30000000)try{ablegen(name,android.util.Base64.decode(b64,0));}catch(IllegalArgumentException x){}}
  private void ablegen(final String name,final byte[] t){if(name==null)return;haupt.post(new Runnable(){public void run(){if(!vorn||zuSpeichern!=null)return;zuSpeichern=t;try{startActivityForResult(new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("application/octet-stream").putExtra(Intent.EXTRA_TITLE,name.replaceAll("[\\\\/:*?\"<>|]","_")),2);}catch(ActivityNotFoundException x){zuSpeichern=null;}}});}}
 static boolean nurTon(PermissionRequest r){String[] w=r.getResources();return w!=null&&w.length==1&&PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(w[0]);}
 private static Uri ohneStrich(Uri u){return u==null?null:Uri.parse(u.getScheme()+"://"+u.getAuthority());}
 @Override public void onRequestPermissionsResult(int n,String[] p,int[] r){super.onRequestPermissionsResult(n,p,r);if(n!=3||mikro==null)return;PermissionRequest m=mikro;mikro=null;if(r.length>0&&r[0]==PackageManager.PERMISSION_GRANTED)m.grant(new String[]{PermissionRequest.RESOURCE_AUDIO_CAPTURE});else m.deny();}
 @Override protected void onActivityResult(int n,int r,Intent i){
  super.onActivityResult(n,r,i);
  if(n==1&&dateien!=null){List<Uri> l=new ArrayList<Uri>();if(r==RESULT_OK&&i!=null){if(i.getClipData()!=null)for(int k=0;k<i.getClipData().getItemCount();k++)l.add(i.getClipData().getItemAt(k).getUri());else if(i.getData()!=null)l.add(i.getData());}dateien.onReceiveValue(l.isEmpty()?null:l.toArray(new Uri[0]));dateien=null;}
  if(n==2){byte[] t=zuSpeichern;zuSpeichern=null;if(r==RESULT_OK&&i!=null&&i.getData()!=null&&t!=null)try{OutputStream o=getContentResolver().openOutputStream(i.getData());o.write(t);o.close();Toast.makeText(this,"Gespeichert",Toast.LENGTH_SHORT).show();}catch(Exception x){Toast.makeText(this,"Das Speichern ging nicht.",Toast.LENGTH_LONG).show();}}
 }

 // ------------------------------------------------ Update der App selbst. Android nimmt nur Pakete mit derselben Unterschrift an.
 private String eigeneVersion(){try{return getPackageManager().getPackageInfo(getPackageName(),0).versionName;}catch(Exception e){return "0";}}
 private long eigeneNummer(){try{return getPackageManager().getPackageInfo(getPackageName(),0).versionCode;}catch(Exception e){return Long.MAX_VALUE;}}
 private static byte[] lade(String n,int max)throws Exception{HttpURLConnection c=(HttpURLConnection)new URL(UPDATE+n).openConnection();c.setConnectTimeout(9000);c.setReadTimeout(20000);c.setUseCaches(false);try{if(c.getResponseCode()!=200)throw new IOException();return Netz.alles(c.getInputStream(),max);}finally{c.disconnect();}}
 private void nachsehen(){
  if(isDestroyed())return;haupt.postDelayed(new Runnable(){public void run(){nachsehen();}},6*3600000L);
  new Thread(){public void run(){try{
   org.json.JSONObject j=new org.json.JSONObject(new String(lade("neu.json",4000),StandardCharsets.UTF_8));if(j.getLong("nummer")<=eigeneNummer())return;byte[] b=lade("Pilot-Qwen.apk",30000000);if(!Netz.sha(b).equals(j.getString("sha256")))return;
   final File f=new File(getCacheDir(),"neu.apk");FileOutputStream o=new FileOutputStream(f);o.write(b);o.close();haupt.post(new Runnable(){public void run(){paket=f;if(vorn&&!isDestroyed())zeigeUpdate();}});
  }catch(Exception e){}}}.start();
 }
 private void zeigeUpdate(){
  leiste.removeAllViews();leiste.addView(text("Eine neue Version ist da.",15,HELL),new LinearLayout.LayoutParams(0,-2,1));Button k=knopf("Installieren",true);k.setTextSize(14);k.setMinHeight(dp(44));leiste.addView(k);leiste.setVisibility(View.VISIBLE);
  k.setOnClickListener(new View.OnClickListener(){public void onClick(View v){if(!getPackageManager().canRequestPackageInstalls()){Toast.makeText(Haupt.this,"Erlaube Pilot Qwen einmal, Updates zu installieren.",Toast.LENGTH_LONG).show();try{startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,Uri.parse("package:"+getPackageName())));}catch(ActivityNotFoundException x){}}else installiere();}});
 }
 private void installiere(){
  final File f=paket;if(f==null||!f.exists())return;
  try{
   if(melder==null){melder=new BroadcastReceiver(){@Override public void onReceive(Context c,Intent i){if(i.getIntExtra(PackageInstaller.EXTRA_STATUS,-99)==PackageInstaller.STATUS_PENDING_USER_ACTION){Intent frage=i.getParcelableExtra(Intent.EXTRA_INTENT);if(vorn&&frage!=null)startActivity(frage.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));}}};IntentFilter t=new IntentFilter(getPackageName()+".UPDATE");if(Build.VERSION.SDK_INT>=33)registerReceiver(melder,t,Context.RECEIVER_NOT_EXPORTED);else registerReceiver(melder,t);}
   PackageInstaller p=getPackageManager().getPackageInstaller();for(PackageInstaller.SessionInfo s:p.getMySessions())try{p.abandonSession(s.getSessionId());}catch(Exception x){}
   PackageInstaller.SessionParams a=new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);a.setAppPackageName(getPackageName());if(Build.VERSION.SDK_INT>=31)a.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
   int id=p.createSession(a);PackageInstaller.Session s=p.openSession(id);OutputStream o=s.openWrite("app",0,f.length());InputStream i=new FileInputStream(f);byte[] b=new byte[65536];int n;while((n=i.read(b))>0)o.write(b,0,n);i.close();s.fsync(o);o.close();
   s.commit(PendingIntent.getBroadcast(this,id,new Intent(getPackageName()+".UPDATE").setPackage(getPackageName()),PendingIntent.FLAG_UPDATE_CURRENT|(Build.VERSION.SDK_INT>=31?PendingIntent.FLAG_MUTABLE:0)).getIntentSender());s.close();
  }catch(Exception e){if(vorn)Toast.makeText(this,"Das Update ging nicht. Ich versuche es später noch einmal.",Toast.LENGTH_LONG).show();}
 }
}
