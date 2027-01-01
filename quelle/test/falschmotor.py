#!/usr/bin/env python3
"""Nachgeahmter llama-server für test/motor.py."""
import json,os,signal,sys,threading,time
sys.path.insert(0,os.environ.get('PILOT_TESTORT',''));import falsch
a=sys.argv;o=os.environ['PILOT_TESTLOG']
def log(x):open(o,'a').write(json.dumps(x)+'\n')
if '--list-devices' in a:print('  CUDA0: Test');sys.exit()
log(dict(start=a,pid=os.getpid()))
if '--moe-cache-mib' in a and a[a.index('--moe-cache-mib')+1]=='4100':print('error: unable to allocate CUDA0 buffer',file=sys.stderr);sys.exit(1)
if os.path.exists(o+'.eng') and a[a.index('--ctx-size')+1]==open(o+'.eng').read():sys.exit(1)
K=os.environ['LLAMA_API_KEY'];bereit=time.time()+(60 if os.path.exists(o+'.hdd') else 1)
class H(falsch.H):
    def do_GET(s):s.j({},200 if time.time()>bereit else 503)
    def do_POST(s):
        b=json.loads(s.rfile.read(int(s.headers['Content-Length'])))
        if s.headers.get('Authorization')!='Bearer '+K:return s.j(dict(error=dict(message='key')),401)
        log(dict(frage=b['messages'][-1]['content'],kw=b.get('chat_template_kwargs'),effort=b.get('reasoning_effort'),budget=b.get('thinking_budget_tokens')));t,g=falsch.antwort(b['messages'],b['max_tokens'])
        if 'leselang' in str(b['messages'][-1]['content']):
            s.connection.settimeout(8)
            try:
                if s.connection.recv(1)==b'':log(dict(lesen_abgebrochen=True));return
            except OSError:pass
        s.send_response(200);s.send_header('Connection','close');s.end_headers();w=lambda x:(s.wfile.write(b'data: '+json.dumps(x).encode()+b'\n\n'),s.wfile.flush())
        try:
            for i in range(0,len(t),9):w(dict(choices=[dict(delta=dict(content=t[i:i+9]))]));time.sleep(.3 if 'langsam' in str(b['messages'][-1]['content']) else .004)
            w(dict(choices=[dict(delta={},finish_reason=g)]));w(dict(choices=[],usage=dict(prompt_tokens=300,completion_tokens=150)));s.wfile.write(b'data: [DONE]\n\n')
        except OSError:log(dict(abgebrochen=True))
signal.signal(signal.SIGTERM,lambda *x:os._exit(0))
falsch.ThreadingHTTPServer(('127.0.0.1',int(a[a.index('--port')+1])),H).serve_forever()
