"""Pilot Qwen | Der Sprechprozess. Liest Aufträge von der Standardeingabe: eine Zeile JSON, danach die Töne. Kein Netz, keine Dateien."""
import array, importlib.machinery, importlib.util, io, json, os, re, sys, unicodedata, wave
ORT=sys.argv[1];sys.path.insert(0,ORT+'/werk')
raus=os.fdopen(os.dup(1),'wb');os.dup2(os.open(os.devnull,os.O_WRONLY),1)      # Meldungen der Bibliothek dürfen nicht dazwischenkommen
import sherpa_onnx
KERNE=max(2,min(8,(os.cpu_count() or 4)//2));modelle={}
def ohr():
    if 'ohr' not in modelle:o=ORT+'/ohr/';modelle['ohr']=sherpa_onnx.OfflineRecognizer.from_transducer(encoder=o+'encoder.int8.onnx',decoder=o+'decoder.int8.onnx',joiner=o+'joiner.int8.onnx',tokens=o+'tokens.txt',num_threads=KERNE,model_type='nemo_transducer')
    return modelle['ohr']
def mund():
    if 'mund' not in modelle:
        o=ORT+'/mund/';v=sherpa_onnx.OfflineTtsVitsModelConfig(model=o+'de_DE-thorsten-high.onnx',tokens=o+'tokens.txt')
        modelle['mund']=sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(vits=v,num_threads=KERNE)))
    return modelle['mund']
def laute(text):
    """Lautschrift je Satz, als Zeichennummern"""
    if 'wort' not in modelle:
        o=ORT+'/wort/piper_tts/';l=importlib.machinery.ExtensionFileLoader('espeakbridge',o+'espeakbridge.so');m=importlib.util.module_from_spec(importlib.util.spec_from_loader('espeakbridge',l));l.exec_module(m);m.initialize(o+'espeak-ng-data');m.set_voice('de');modelle['wort']=m
    saetze=[];satz=''
    for laut,zeichen,ende in modelle['wort'].get_phonemes(text):
        satz+=re.sub(r'\([^)]+\)','',laut)+zeichen+('' if ende else ' ')
        if ende:saetze.append(satz);satz=''
    return [[ord(c) for c in unicodedata.normalize('NFD',x)] for x in saetze+[satz] if x.strip()]
def hoeren(rate,b):
    t=array.array('h');t.frombytes(b[:len(b)&~1]);worte=[];i=0;fenster=rate//10
    while len(t)-i>=rate//4:
        ende=len(t)
        if ende-i>25*rate:                                          # lange Aufnahmen an der leisesten Stelle teilen
            ende=min(range(i+15*rate,i+25*rate,fenster),key=lambda k:sum(abs(x) for x in t[k:k+fenster:8]))+fenster//2
        s=ohr().create_stream();s.accept_waveform(rate,[x/32768 for x in t[i:ende]]);ohr().decode_stream(s);worte.append(s.result.text.strip());i=ende
    return ' '.join(w for w in worte if w)
def sagen(text):
    g=sherpa_onnx.GenerationConfig();g.sid=0;g.speed=1.0;g.phoneme_codepoints=laute(text);a=mund().generate(text,g);f=io.BytesIO()
    if not a.sample_rate:raise ValueError('kein Ton')
    with wave.open(f,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(a.sample_rate);w.writeframes(array.array('h',(int(max(-1,min(1,x))*32767) for x in a.samples)).tobytes())
    return f.getvalue()
while True:
    z=sys.stdin.buffer.readline()
    if not z:break
    q=json.loads(z);daten=sys.stdin.buffer.read(q['laenge']);a={};b=b''
    try:
        if q['tun']=='hoeren':a['text']=hoeren(q['rate'],daten)
        else:b=sagen(q['text'])
    except Exception as ex:a['fehler']='Das hat nicht geklappt: '+str(ex)[:150]
    raus.write(json.dumps(dict(a,laenge=len(b))).encode()+b'\n'+b);raus.flush()
