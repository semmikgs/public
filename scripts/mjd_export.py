#!/usr/bin/env python3
"""Schwarmstedt - MJD: schreibt daten.json und die Kalenderdateien aus dem GEMEINSAMEN nuLiga-Datensatz.

KEIN Abruf von nuLiga. Das Skript liest nur die Datenbank (public.tw_nuliga_staffel, gefüllt vom sparsamen
Bedarfs-Abruf von trainerwerk – nur wenn jemand Teamseite, trainerwerk, Anwesenheit oder /handball/mtv/ aufruft).
Kalender-Abos (kalender/alle.ics) holen also nur diese Dateien vom eigenen Server und lösen nie einen nuLiga-Abruf aus.
Geschrieben wird nur, wenn sich der Stand in der Datenbank geändert hat – das Skript darf daher oft laufen.

Aufruf:  python3 mjd_export.py --ziel ORDNER     (Ordner, aus dem Caddy /handball/mtv/ ausliefert)
Umgebung: TW_NULIGA_DB  = Datenbank-Verbindung (wie trainerwerk/server/nuliga/abruf.py)
          INFO_URL      = Adresse der Infoseite für die Kalendereinträge (Standard: https://lehrkram.de/handball/mtv/)
"""
import json, os, re, sys, datetime

ORDNER = os.path.abspath(sys.argv[sys.argv.index("--ziel") + 1]) if "--ziel" in sys.argv else \
    os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "mtv")
INFO_URL = os.environ.get("INFO_URL", "https://lehrkram.de/handball/mtv/")
TEAM = "MTV Schwarmstedt"
GROUP = "489105"            # nuLiga-Gruppe der Regionsliga D Süd 26/27 (wie CONFIG.group in mtv/index.html)


def wir(name):
    return TEAM.lower() in (name or "").lower()


def ics_text(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def kurz_halle(name):
    teil = name.split(",", 1)[1].strip() if "," in name else name
    return re.sub(r"\bSH\b", "Sporthalle", teil) or name


def kalender(daten):
    """Schreibt mtv/kalender/spiel-<nr>.ics je MTV-Spiel und mtv/kalender/alle.ics (abonnierbar)."""
    ordner = os.path.join(ORDNER, "kalender")
    os.makedirs(ordner, exist_ok=True)
    stamp = re.sub(r"[-:]", "", str(daten["stand"])[:19]) + "Z"
    events = {}
    for sp in daten["spiele"]:
        if not (wir(sp.get("heim")) or wir(sp.get("gast"))):
            continue
        if not re.fullmatch(r"[0-9A-Za-z-]{1,20}", str(sp.get("nr") or "")):
            continue                                     # Spielnummer geht in den Dateinamen
        try:
            t, m, j = map(int, sp["datum"].split("."))
            h, mi = map(int, sp["zeit"][:5].split(":"))
        except (KeyError, ValueError):
            continue
        start = datetime.datetime(j, m, t, h, mi)
        ende = start + datetime.timedelta(minutes=90)
        hal = (daten.get("hallen") or {}).get(sp.get("location") or "", {})
        name = kurz_halle(hal.get("name", "")) or (sp.get("hallenTitel") or f"Halle {sp.get('hallenNr', '')}")
        ort = name + (", " + hal["adresse"] if hal.get("adresse") else "")
        titel = f"Handball mD: {sp['heim']} – {sp['gast']}"
        if sp.get("erg"):
            titel += f" ({sp['erg']})"
        beschr = f"Anpfiff {sp['zeit']} Uhr\nRegionsliga D Süd, Spiel {sp['nr']}\nInfos: {INFO_URL}"
        f = "%Y%m%dT%H%M%S"
        events[sp["nr"]] = [
            "BEGIN:VEVENT",
            f"UID:mtv-md-2627-spiel-{sp['nr']}@semmikgs.github.io",
            f"DTSTAMP:{stamp}",
            f"DTSTART;TZID=Europe/Berlin:{start.strftime(f)}",
            f"DTEND;TZID=Europe/Berlin:{ende.strftime(f)}",
            f"SUMMARY:{ics_text(titel)}",
            f"LOCATION:{ics_text(ort)}",
            f"DESCRIPTION:{ics_text(beschr)}",
            "END:VEVENT",
        ]
    tz = ["BEGIN:VTIMEZONE", "TZID:Europe/Berlin",
          "BEGIN:DAYLIGHT", "TZOFFSETFROM:+0100", "TZOFFSETTO:+0200", "TZNAME:CEST",
          "DTSTART:19700329T020000", "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU", "END:DAYLIGHT",
          "BEGIN:STANDARD", "TZOFFSETFROM:+0200", "TZOFFSETTO:+0100", "TZNAME:CET",
          "DTSTART:19701025T030000", "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU", "END:STANDARD",
          "END:VTIMEZONE"]

    def datei(name, evs, titel):
        zeilen = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//MTV Schwarmstedt mD//DE",
                  "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{titel}",
                  "X-WR-TIMEZONE:Europe/Berlin", "REFRESH-INTERVAL;VALUE=DURATION:PT6H"] + tz
        for e in evs:
            zeilen += e
        zeilen.append("END:VCALENDAR")
        with open(os.path.join(ordner, name), "w", encoding="utf-8", newline="") as fh:
            fh.write("\r\n".join(zeilen) + "\r\n")

    for nr, ev in events.items():
        datei(f"spiel-{nr}.ics", [ev], "MTV mD")
    datei("alle.ics", list(events.values()), "MTV Schwarmstedt mD")
    for alt in os.listdir(ordner):
        m = re.fullmatch(r"spiel-(.+)\.ics", alt)
        if m and m.group(1) not in events:
            os.remove(os.path.join(ordner, alt))
    print(f"{len(events)} Kalenderdateien geschrieben.")


def main():
    import psycopg2
    dsn = os.environ.get("TW_NULIGA_DB") or os.environ.get("DATABASE_URL")
    if not dsn:
        sys.exit("TW_NULIGA_DB (Verbindung zur Datenbank) ist nicht gesetzt.")
    con = psycopg2.connect(dsn)
    cur = con.cursor()
    cur.execute("""select daten, stand from public.tw_nuliga_staffel
                   where gruppe = %s and daten is not null and stand is not null
                   order by stand desc limit 1""", (GROUP,))
    zeile = cur.fetchone()
    con.close()
    if not zeile:
        print("Keine Daten für die Gruppe in der Datenbank – nichts geschrieben.")
        return
    daten, stand = zeile
    stand = stand.astimezone(datetime.timezone.utc).isoformat(timespec="seconds")
    pfad = os.path.join(ORDNER, "daten.json")
    try:
        with open(pfad, encoding="utf-8") as f:
            alt = json.load(f).get("stand") or ""
        if datetime.datetime.fromisoformat(alt) >= datetime.datetime.fromisoformat(stand):
            return                                       # nicht neuer: nichts tun
    except (OSError, ValueError, TypeError):
        pass
    if not isinstance(daten.get("spiele"), list) or not daten["spiele"]:
        print("Datensatz ohne Spiele – vorhandene Dateien bleiben.")
        return
    aus = {"tabelle": daten.get("tabelle") or [], "spiele": daten["spiele"], "hallen": daten.get("hallen") or {}, "stand": stand}
    os.makedirs(ORDNER, exist_ok=True)
    kalender(aus)
    tmp = pfad + ".neu"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(aus, f, ensure_ascii=False, indent=1)
    os.replace(tmp, pfad)
    print(f"daten.json geschrieben (Stand {stand}).")


if __name__ == "__main__":
    main()
