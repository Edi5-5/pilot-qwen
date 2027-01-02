#!/bin/sh
# Legt eine nachgemachte Bilder-KI an: Dateien in richtiger Größe, aber leer, und ein Programm, das ein buntes Bild schreibt. Aufruf: bilderki.sh <ordner>
mkdir -p "$1/programm"; truncate -s 4300629440 "$1/flux-2-klein-4b-Q8_0.gguf"; truncate -s 2497281312 "$1/Qwen3-4B-Q4_K_M.gguf"; truncate -s 336211292 "$1/flux2-vae.safetensors"
cat > "$1/programm/sd-cli" <<'P'
#!/usr/bin/python3
import sys,zlib,struct,time,os
a=sys.argv;w,h=int(a[a.index('-W')+1]),int(a[a.index('-H')+1]);p=a[a.index('-p')+1];print('  |====>     | 2/4 - 1.0s/it',flush=True);time.sleep(.8)
if 'speicherprobe' in p and '--vae-tiling' not in a:print('ErrorOutOfDeviceMemory');sys.exit(1)
if 'kaputt' in p:sys.exit(1)
r=255 if '-r' in a and os.path.getsize(a[a.index('-r')+1])>100 else 60
z=b''.join(b'\0'+bytes(c for x in range(w) for c in (r,x*255//w,y*255//h)) for y in range(h));k=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
open(a[a.index('-o')+1],'wb').write(b'\x89PNG\r\n\x1a\n'+k(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+k(b'IDAT',zlib.compress(z,1))+k(b'IEND',b''))
P
chmod 755 "$1/programm/sd-cli"
