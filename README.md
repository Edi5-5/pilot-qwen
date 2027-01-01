# Pilot Qwen
Eine App für Linux, mit der du ein eigenes Qwen in LM Studio benutzt. Alles läuft auf dem eigenen PC.

- `update/`: das aktuelle Update. Die App holt es von selbst und nimmt es nur mit gültiger Unterschrift an.
- `handy/`: die App für Android und ihr Update. Sie zeigt Pilot Qwen vom eigenen PC, nur im eigenen WLAN und nur nach dem Koppeln.
- `quelle/`: der Quelltext. Bauen: `npm install electron@45.8.3 puppeteer-core`, dann `sh bau.sh`.

Einsprechen und Vorlesen laufen auf dem eigenen PC. Die App lädt dafür nach einem Klick sherpa-onnx (Apache 2), Parakeet TDT 0.6b v3 von NVIDIA (CC BY 4.0), die Piper-Stimme Thorsten (CC0) und espeak-ng aus piper-tts (GPL 3) von deren Anbietern.

Chats und Einstellungen bleiben auf dem PC und gehören nicht in dieses Verzeichnis.
