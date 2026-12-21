# Spieldaten „Schwarmstedt - MJD“ auf dem Server (ab 21.12.2026)

**Kein eigener nuLiga-Abruf mehr.** Die MJD-Seite `/handball/mtv/` nutzt denselben nuLiga-Datensatz wie Teamseite,
trainerwerk und Anwesenheit (`public.tw_nuliga_staffel`, Gruppe 489105). Geholt wird er nur vom Bedarfs-Abruf von
trainerwerk (`trainerwerk/server/nuliga/abruf.py`, Regel-Modus `bedarf`): nur wenn jemand die Daten aktiv aufruft,
und nur wenn nötig. Die Seite selbst ruft `mtvteam_gruppe('489105', 'MTV Schwarmstedt')` auf – das zählt als Aufruf.

Voraussetzung: Die MJD steht als Team auf der Teamseite (`/handball/teams/verwaltung.html`, Link der Staffel, Team „MTV Schwarmstedt“).

## Umstellen (einmalig)

1. Alten Abruf abschalten und entfernen:
   `systemctl disable --now mjd-abruf.timer && rm /etc/systemd/system/mjd-abruf.{timer,service} && systemctl daemon-reload`
   (`scripts/mtv_scrape.py` gibt es nicht mehr.)
2. Neues Ausgabe-Skript `scripts/mjd_export.py` – liest **nur die Datenbank**, ruft nuLiga nie ab, schreibt nur bei neuem Stand:

```ini
# /etc/systemd/system/mjd-export.service
[Unit]
Description=Schwarmstedt - MJD: daten.json und Kalender aus der Datenbank schreiben (kein nuLiga-Abruf)

[Service]
Type=oneshot
User=<serverbenutzer>
# Verbindung NICHT in die Unit schreiben (für alle lesbar): eigene Leserolle (nur SELECT auf public.tw_nuliga_staffel),
# Datei /etc/lehrkram/mjd-export.env mit TW_NULIGA_DB=… und INFO_URL=https://lehrkram.de/handball/mtv/, chmod 600
EnvironmentFile=/etc/lehrkram/mjd-export.env
ExecStart=/usr/bin/python3 /pfad/zu/public/scripts/mjd_export.py --ziel /srv/lehrkram/handball/mtv
```

```ini
# /etc/systemd/system/mjd-export.timer
[Unit]
Description=Schwarmstedt - MJD: Ausgabe aus der Datenbank aktualisieren (nur lokal)

[Timer]
OnCalendar=*:0/5
Persistent=false

[Install]
WantedBy=timers.target
```

`systemctl daemon-reload && systemctl enable --now mjd-export.timer`

3. Testen: `python3 mjd_export.py --ziel <ziel>` – schreibt nur, wenn sich `stand` in der Datenbank geändert hat.

## Ausgabe im Zielordner
- `daten.json` – nur geschrieben, wenn der Stand in der Datenbank **neuer** ist. Tabelle, Spiele, Hallen, Stand (Ersatz für die Seite; trainerwerk liest `/handball/mtv/daten.json`)
- `kalender/alle.ics` (abonnierbar), `kalender/spiel-<nr>.ics` – gleiche UIDs wie bisher, Abos laufen weiter.
  Kalender-Abos holen nur diese Dateien vom eigenen Server und lösen **nie** einen nuLiga-Abruf aus.
- `abruf.json` aus der alten Version wird nicht mehr gebraucht (kann gelöscht werden).
