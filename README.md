# ZEP-Tabellen für The Pinguins

Holt jede Nacht Spielplan, Resultate, Rangliste und Strafen pro Mannschaft von zep.ch
und stellt sie als Seite bereit, die in Jimdo eingebettet wird.

## Einrichten (einmalig)

1. Auf github.com anmelden, rechts oben **+ → New repository**. Name: `pinguins-zep`, Sichtbarkeit: **Public**, dann **Create repository**.
2. Auf der leeren Projektseite **uploading an existing file** anklicken. Alles aus diesem Ordner hineinziehen (`.github`, `docs`, `README.md`, `zep.py`), dann **Commit changes**.
3. **Settings → Pages → Source: GitHub Actions** wählen.
4. **Actions → ZEP-Daten holen → Run workflow**. Nach etwa einer Minute erscheint ein grüner Haken.
5. Die Seite liegt danach unter `https://andreasrosch86-afk.github.io/pinguins-zep/`.

Prüfen: Liegt nach dem Hochladen die Datei `.github/workflows/zep.yml` im Projekt? Fehlt sie, gibt es unter Actions keinen Ablauf.

## In Jimdo einbetten

Element **Widget/HTML** einfügen:

```html
<iframe src="https://andreasrosch86-afk.github.io/pinguins-zep/?zeige=spiele" title="Spiele und Resultate" style="width:100%;height:1150px;border:0" loading="lazy"></iframe>
```

`zeige=` kann `start` (nächste Spiele und letzte Resultate), `spiele`, `rangliste` oder `strafen` sein. Höhe für Rangliste und Strafen: je etwa 560px.

## Kalender zum Abonnieren

`docs/pinguins.ics` enthält alle Spiele der Saison und wird jede Nacht mit erneuert.
Adresse: `https://andreasrosch86-afk.github.io/pinguins-zep/pinguins.ics`
Verschobene Spiele werden beim Abonnenten verschoben, nicht doppelt eingetragen.

## Wenn etwas nicht stimmt

- **Daten veraltet:** unter Actions den letzten Lauf ansehen. Bei Rot steht die Ursache im Schritt «Daten holen». Die alte Seite bleibt samt Datum online.
- **«Aufbau von zep.ch geändert»:** Die Spaltennamen oben in `zep.py` an die neue Seite anpassen.
- **Neue Saison:** nichts zu tun, die Gruppe wird über den Teamnamen gefunden.
- **Rückgängig:** Widget in Jimdo löschen. Das Projekt lässt sich unter Settings löschen.

Lokal testen: `python zep.py`, dann `docs/index.html` öffnen (nur Python nötig, keine Zusatzpakete).
