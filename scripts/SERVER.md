# Abruf der Spieldaten auf dem Server (Schwarmstedt - MJD)

Das Skript `scripts/mtv_scrape.py` läuft auf dem Heimserver genauso wie auf GitHub. Es ruft nuLiga nur ab, wenn etwas fällig ist:
einmal täglich zu einer zufälligen Zeit zwischen 9 und 21 Uhr und einmal ca. 6–20 Minuten nach Ende eines eigenen Spiels.
Die Tabelle nur bei neuen Ergebnissen. Nach einer Ablehnung 24 h Pause. Kennung: `Schwarmstedt - MJD`.

## Einrichten

1. Pakete: `python3-requests` und `python3-bs4` (oder `pip install requests beautifulsoup4`).
2. Repo `semmikgs/public` holen (wie die anderen Repos, `main`, öffentlich).
3. Zielordner, aus dem Caddy `/handball/mtv/` ausliefert, z. B. `/srv/lehrkram/handball/mtv/`.
   Beim ersten Mal die vorhandenen Daten übernehmen: `cp public/mtv/daten.json public/mtv/abruf.json <ziel>/` und `cp -r public/mtv/kalender <ziel>/`.
4. systemd-Dienst und Zeitplan (alle 20 Minuten prüfen; das Skript entscheidet selbst, ob es abruft):

```ini
# /etc/systemd/system/mjd-abruf.service
[Unit]
Description=Spieldaten Schwarmstedt - MJD (nuLiga, nur wenn fällig)
After=network-online.target

[Service]
Type=oneshot
User=<serverbenutzer>
Environment=INFO_URL=https://lehrkram.de/handball/mtv/
ExecStart=/usr/bin/python3 /pfad/zu/public/scripts/mtv_scrape.py --ziel /srv/lehrkram/handball/mtv
```

```ini
# /etc/systemd/system/mjd-abruf.timer
[Unit]
Description=Spieldaten Schwarmstedt - MJD prüfen

[Timer]
OnCalendar=*-*-* 07..22:00/20
RandomizedDelaySec=300
Persistent=false

[Install]
WantedBy=timers.target
```

`systemctl daemon-reload && systemctl enable --now mjd-abruf.timer`

5. Testen: `python3 mtv_scrape.py --ziel <ziel> --jetzt` (ruft sofort ab). Protokoll: `journalctl -u mjd-abruf`.
6. **Läuft es auf dem Server, GitHub abschalten:** Repo-Variable `MTV_ABRUF` = `server` in `semmikgs/public`
   (Settings → Secrets and variables → Actions → Variables). Sonst rufen beide ab.

## Ausgabe im Zielordner
- `daten.json` – Tabelle, Spiele, Hallen (liest die Infoseite und trainerwerk unter `/handball/mtv/daten.json`)
- `kalender/alle.ics`, `kalender/spiel-<nr>.ics`
- `abruf.json` – wann was abgerufen wurde, Pause nach Ablehnung
