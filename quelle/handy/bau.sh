#!/bin/sh
# Baut die Handy-App. Braucht aapt2, dalvik-exchange, zipalign, apksigner (Ubuntu-Pakete), ein JDK und android.jar (robolectric android-all 14)
# Aufruf: sh bau.sh <android.jar> <handy.p12> <Passwortdatei>
set -e; cd "$(dirname "$0")"; rm -rf bau; mkdir -p bau/k bau/r
aapt2 compile --dir res -o bau/res.zip; aapt2 link -I "$1" --manifest AndroidManifest.xml --java bau/r -o bau/roh.apk bau/res.zip
javac -nowarn -encoding UTF-8 --release 8 -cp "$1" -d bau/k bau/r/de/pilotqwen/app/R.java java/de/pilotqwen/app/*.java 2>&1 | grep -v "^Picked\|^warning\|^Note\|^[0-9] warning" || true
dalvik-exchange --dex --min-sdk-version=26 --output=bau/classes.dex bau/k 2>&1 | grep -v Picked || true
(cd bau && zip -q roh.apk classes.dex); zipalign -f 4 bau/roh.apk bau/glatt.apk
apksigner sign --ks "$2" --ks-type PKCS12 --ks-pass "file:$3" --min-sdk-version 26 --out bau/Pilot-Qwen.apk bau/glatt.apk 2>&1 | grep -v Picked || true
apksigner verify --print-certs bau/Pilot-Qwen.apk 2>&1 | grep -v Picked | head -3; ls -l bau/Pilot-Qwen.apk
