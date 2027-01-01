# Pilot Qwen
Eine App für Linux, mit der du ein eigenes Qwen in LM Studio benutzt. Alles läuft auf dem eigenen PC.

- `update/`: das aktuelle Update. Die App holt es von selbst und nimmt es nur mit gültiger Unterschrift an.
- `handy/`: die App für Android und ihr Update. Sie zeigt Pilot Qwen vom eigenen PC, nur im eigenen WLAN und nur nach dem Koppeln.
- `quelle/`: der Quelltext. Bauen: `npm install electron@45.8.3 puppeteer-core`, dann `sh bau.sh`.

Chats und Einstellungen bleiben auf dem PC und gehören nicht in dieses Verzeichnis.
