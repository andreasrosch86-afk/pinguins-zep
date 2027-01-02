"""Holt Spielplan, Rangliste und Strafen der Pinguins von zep.ch und schreibt docs/index.html
sowie den Kalender docs/pinguins.ics.

Nur Python-Standardbibliothek. Bei jedem Fehler bricht das Programm ab, ohne die
bestehende Seite zu überschreiben: der letzte Stand samt Datum bleibt sichtbar.
"""
import html
import re
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

TEAM = "The Pinguins"
BASIS = "https://www.zep.ch/index.php?target=saison"
PAUSE = 3  # Sekunden zwischen Abrufen, Vorgabe aus robots.txt von zep.ch
ZIEL = Path(__file__).parent / "docs" / "index.html"
KALENDER = ZIEL.with_name("pinguins.ics")

RANG_KOPF = ["Rang", "Team", "AnzahlSpiele", "Punkte", "Siege", "Remis", "Niederl.",
             "Strafen-statistik", "Punktediff.", "Tore +", "Tore -", "Tor diff."]
STRAF_KOPF = ["Rang", "Team", "AnzahlSpiele", "AnzahlStrafen", "TotalMin.", "Strafen-statistik",
              "2 Min", "5 Min", "10 Min", "Spiel", "Match", "Disziplinar"]
SPIEL_KOPF = ["Spieltag", "Startzeit", "Endzeit", "Heimmannschaft", "Gastmannschaft",
              "Spielort", "Ergebnis"]


class Tabellen(HTMLParser):
    """Sammelt alle Tabellen als Listen von Zeilen, je mit der letzten h2-Überschrift."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.gefunden, self.titel = [], ""
        self.zeilen = self.zeile = self.zelle = self.h2 = None

    def handle_starttag(self, tag, attrs):
        if tag == "h2":
            self.h2 = ""
        elif tag == "table":
            self.zeilen = []
        elif tag == "tr" and self.zeilen is not None:
            self.zeile = []
        elif tag in ("td", "th") and self.zeile is not None:
            self.zelle = ""

    def handle_endtag(self, tag):
        if tag == "h2" and self.h2 is not None:
            self.titel, self.h2 = self.h2.strip(), None
        elif tag in ("td", "th") and self.zelle is not None:
            self.zeile.append(" ".join(self.zelle.split()))
            self.zelle = None
        elif tag == "tr" and self.zeile is not None:
            self.zeilen.append(self.zeile)
            self.zeile = None
        elif tag == "table" and self.zeilen is not None:
            self.gefunden.append((self.titel, self.zeilen))
            self.zeilen = None

    def handle_data(self, data):
        if self.zelle is not None:
            self.zelle += data
        elif self.h2 is not None:
            self.h2 += data


def tabellen(text):
    p = Tabellen()
    p.feed(text)
    return p.gefunden


def suche(alle, kopf):
    """Die Tabelle mit genau diesem Kopf, in der TEAM vorkommt."""
    for titel, zeilen in alle:
        if zeilen and zeilen[0] == kopf and any(TEAM in z for z in zeilen[1:]):
            daten = zeilen[1:]
            if any(len(z) != len(kopf) for z in daten):
                raise ValueError(f"Unvollständige Zeile in Tabelle {titel!r}")
            return titel, daten
    raise ValueError(f"Tabelle nicht gefunden, Aufbau von zep.ch geändert? Erwartet: {kopf[:4]}")


def lies(rang_html, spiele_html):
    alle = tabellen(rang_html)
    gruppe, rang = suche(alle, RANG_KOPF)
    _, strafen = suche(alle, STRAF_KOPF)
    _, spiele = suche(tabellen(spiele_html), SPIEL_KOPF)
    spiele = [s for s in spiele if TEAM in (s[3], s[4])]
    for z in rang + strafen:
        for wert in z[2:]:
            int(wert)  # wirft einen Fehler, wenn keine Zahl
    for s in spiele:
        datetime.strptime(s[0].split(", ")[-1], "%d.%m.%Y")
    if {z[1] for z in rang} != {z[1] for z in strafen}:
        raise ValueError("Rangliste und Strafen enthalten nicht dieselben Teams")
    return gruppe, rang, strafen, spiele


def farbe(s):
    if not re.fullmatch(r"\d+ : \d+", s[6]):  # offen oder z. B. Forfait
        return ""
    heim, gast = map(int, s[6].split(" : "))
    d = heim - gast if s[3] == TEAM else gast - heim
    return "sieg" if d > 0 else "niederlage" if d < 0 else ""


def startseite(spiele, heute):
    """Die drei nächsten Spiele und die drei letzten Resultate als Tabellenzeilen."""
    e = html.escape
    tag = lambda s: datetime.strptime(s[0].split(", ")[-1], "%d.%m.%Y").date()
    spiele = sorted(spiele, key=tag)
    offen = [s for s in spiele if not s[6] and tag(s) >= heute][:3]
    fertig = [s for s in spiele if s[6]][-3:][::-1]
    wann = lambda s: f"<td><b>{e(s[0])}</b><br>{e(s[1])}, {e(s[5])}</td>"
    gegner = lambda s: "Heimspiel gegen " + e(s[4]) if s[3] == TEAM else "Auswärts gegen " + e(s[3])
    naechste = "".join(f"<tr>{wann(s)}<td>{gegner(s)}</td></tr>" for s in offen)
    letzte = "".join(f'<tr>{wann(s)}<td>{e(s[3])} –<br>{e(s[4])}</td><td class="res {farbe(s)}">'
                     f'{e(s[6].replace(" ", ""))}</td></tr>' for s in fertig)
    return (naechste or "<tr><td>Zurzeit sind keine weiteren Spiele angesetzt.</td></tr>",
            letzte or "<tr><td>Noch keine Resultate in dieser Saison.</td></tr>")


ZEITZONE = """BEGIN:VTIMEZONE
TZID:Europe/Zurich
BEGIN:DAYLIGHT
TZOFFSETFROM:+0100
TZOFFSETTO:+0200
TZNAME:CEST
DTSTART:19700329T020000
RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU
END:DAYLIGHT
BEGIN:STANDARD
TZOFFSETFROM:+0200
TZOFFSETTO:+0100
TZNAME:CET
DTSTART:19701025T030000
RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU
END:STANDARD
END:VTIMEZONE"""


def falte(zeile):
    """Kalenderzeilen dürfen höchstens 75 Bytes lang sein, der Rest folgt eingerückt."""
    teile, teil = [], ""
    for zeichen in zeile:
        if len((teil + zeichen).encode()) > 73:
            teile.append(teil)
            teil = ""
        teil += zeichen
    return "\r\n ".join(teile + [teil])


def kalender(spiele, jetzt):
    """Alle Spiele als Kalender zum Abonnieren (iCalendar, RFC 5545).

    Die UID hängt an Saison und Paarung, nicht am Datum: Ein verschobenes Spiel
    wird beim Abonnenten verschoben statt doppelt eingetragen.
    """
    text = lambda t: re.sub(r"([\\;,])", r"\\\1", t)
    zeilen = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//The Pinguins//Spielplan//DE",
              "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:The Pinguins",
              "X-WR-TIMEZONE:Europe/Zurich", "REFRESH-INTERVAL;VALUE=DURATION:PT12H",
              "X-PUBLISHED-TTL:PT12H", *ZEITZONE.splitlines()]
    anzahl = {}
    for s in spiele:
        if not re.fullmatch(r"\d{1,2}:\d{2}", s[1]):  # Zeit noch offen: kommt erst später in den Kalender
            continue
        zeit = lambda uhr: datetime.strptime(f'{s[0].split(", ")[-1]} {uhr}', "%d.%m.%Y %H:%M")
        beginn = zeit(s[1])
        ende = zeit(s[2]) if re.fullmatch(r"\d{1,2}:\d{2}", s[2]) else beginn + timedelta(hours=2)
        if ende <= beginn:  # Ende nach Mitternacht
            ende += timedelta(days=1)
        saison = beginn.year if beginn.month >= 7 else beginn.year - 1
        paar = re.sub(r"[^a-z0-9]+", "-", f"{saison} {s[3]} {s[4]}".lower())
        anzahl[paar] = anzahl.get(paar, 0) + 1
        titel = f"{s[3]} – {s[4]}" + (f' {s[6].replace(" ", "")}' if s[6] else "")
        zeilen += ["BEGIN:VEVENT", f"UID:{paar}-{anzahl[paar]}@the-pinguins.ch",
                   f"DTSTAMP:{jetzt.astimezone(timezone.utc):%Y%m%dT%H%M%SZ}",
                   f"DTSTART;TZID=Europe/Zurich:{beginn:%Y%m%dT%H%M%S}",
                   f"DTEND;TZID=Europe/Zurich:{ende:%Y%m%dT%H%M%S}",
                   f"SUMMARY:{text(titel)}", f"LOCATION:{text(s[5])}",
                   "DESCRIPTION:" + text("Quelle: zep.ch, ohne Gewähr. Alle Spiele: https://www.the-pinguins.ch/spiele/"),
                   "END:VEVENT"]
    return "\r\n".join(map(falte, zeilen + ["END:VCALENDAR"])) + "\r\n"


def tabelle(kopf, zeilen, klasse):
    e = html.escape
    k = "".join(f"<th>{e(x)}</th>" for x in kopf)
    r = "".join("<tr{}>{}</tr>".format(' class="wir"' if z[1] == TEAM else "",
                                        "".join(f"<td>{e(x)}</td>" for x in z)) for z in zeilen)
    return f'<div class="rolle"><table class="{klasse}"><thead><tr>{k}</tr></thead><tbody>{r}</tbody></table></div>'


def seite(gruppe, rang, strafen, spiele, jetzt):
    e = html.escape
    sp = "".join(
        f"<tr><td><b>{e(s[0])}</b><br>{e(s[1])}, {e(s[5])}</td><td>{e(s[3])} –<br>{e(s[4])}</td>"
        f'<td class="res {farbe(s)}">{e(s[6].replace(" ", "")) or "offen"}</td></tr>' for s in spiele)
    rt = tabelle(["Rang", "Team", "Sp", "S", "R", "N", "Tore", "Pkt"],
                 [[z[0], z[1], z[2], z[4], z[5], z[6], f"{z[9]}:{z[10]}", z[3]] for z in rang], "zahlen")
    st = tabelle(["Rang", "Team", "Sp", "2'", "5'", "10'", "Spiel", "Total"],
                 [[z[0], z[1], z[2], z[6], z[7], z[8], z[9], z[4]] for z in strafen], "zahlen")
    ort = 'Quelle: <a href="https://www.zep.ch/index.php?target=saison" target="_blank" rel="noopener">zep.ch</a>'
    naechste, letzte = startseite(spiele, jetzt.date())
    return VORLAGE.format(gruppe=e(gruppe), naechste=naechste, letzte=letzte, spiele=sp, rang=rt, strafen=st,
                          stand=f"{ort}, Stand {jetzt:%d.%m.%Y, %H:%M} Uhr, ohne Gewähr.")


VORLAGE = """<!DOCTYPE html>
<html lang="de-CH"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The Pinguins: Spiele, Rangliste, Strafen</title>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#fff;color:#101a30;font:16px/1.5 Arial,Helvetica,sans-serif}}
section{{display:none}}body.alle section,section.zeigen{{display:block}}body.alle #start{{display:none}}
.spalten{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,400px),1fr));gap:28px 40px}}
h2{{font-size:26px;line-height:1.15;margin:0 0 12px;color:#0b3d9c}}
body.alle section+section{{margin-top:32px}}
.rolle{{overflow-x:auto}}table{{border-collapse:collapse;width:100%}}
th,td{{text-align:left;padding:9px 10px 9px 0;border-bottom:1px solid #cfd6e4;vertical-align:top}}
th{{font-size:14px;color:#4a5670}}td b{{white-space:nowrap}}
.zahlen th:nth-child(n+3),.zahlen td:nth-child(n+3){{text-align:right;padding:9px 6px;white-space:nowrap}}
.wir td{{background:#e6edfb;font-weight:bold}}
.res{{font-weight:bold;font-size:19px;white-space:nowrap}}.sieg{{color:#0b3d9c}}.niederlage{{color:#b3260e}}
.stand{{font-size:13px;color:#4a5670;margin:10px 0 0}}a{{color:#0b3d9c}}
@media(max-width:520px){{body{{font-size:14px}}.zahlen th,.zahlen td{{padding-right:4px;font-size:13px}}}}
</style></head><body class="alle">
<section id="start"><div class="spalten"><div><h2>Nächste Spiele</h2><table><tbody>{naechste}</tbody></table></div><div><h2>Letzte Resultate</h2><table><tbody>{letzte}</tbody></table></div></div><p class="stand">{stand}</p></section>
<section id="spiele"><h2>Spiele und Resultate</h2><div class="rolle"><table><thead><tr><th>Datum</th><th>Spiel</th><th>Resultat</th></tr></thead><tbody>{spiele}</tbody></table></div><p class="stand">{stand}</p></section>
<section id="rangliste"><h2>Rangliste {gruppe}</h2>{rang}<p class="stand">{stand}</p></section>
<section id="strafen"><h2>Strafen {gruppe}</h2>{strafen}<p class="stand">Anzahl Strafen nach Dauer, Total in Minuten. Rang 1 hat am wenigsten. {stand}</p></section>
<script>
// index.html?zeige=spiele zeigt nur einen Teil, ohne Angabe erscheint alles.
{{const s=document.getElementById(new URLSearchParams(location.search).get('zeige')||'');
if(s&&s.tagName==='SECTION'){{document.body.classList.remove('alle');s.classList.add('zeigen')}}}}
</script></body></html>
"""


def hole(url):
    anfrage = urllib.request.Request(url, headers={"User-Agent": "pinguins-tabellen/1.0"})
    with urllib.request.urlopen(anfrage, timeout=30) as antwort:
        return antwort.read().decode("utf-8")


def main():
    rang_html = hole(BASIS)
    time.sleep(PAUSE)
    spiele_html = hole(BASIS + "&subtarget=gruppenspiele")
    daten = lies(rang_html, spiele_html)
    ZIEL.parent.mkdir(exist_ok=True)
    jetzt = datetime.now()
    inhalt, termine = seite(*daten, jetzt), kalender(daten[3], jetzt)  # erst beides bauen, dann schreiben
    ZIEL.write_text(inhalt, encoding="utf-8", newline="\n")
    KALENDER.write_text(termine, encoding="utf-8", newline="")
    print(f"{daten[0]}: {len(daten[1])} Teams, {len(daten[3])} Spiele geschrieben")


if __name__ == "__main__":
    try:
        main()
    except Exception as fehler:
        sys.exit(f"Abbruch, bestehende Seite bleibt unverändert: {fehler}")
