# bekirovski-website

Website der Autohaus Bekirovski GmbH, KGM Vertragshändler, Dormagen.

Jede Änderung auf `main` wird automatisch gebaut und veröffentlicht (GitHub Actions → GitHub Pages).

## Wo steht was

| Was | Datei |
|---|---|
| Firmendaten, Telefon, Menü, live an/aus | `site.json` |
| Startseite, Fahrzeuge, Impressum, Datenschutz | `pages/*.html` |
| Modelle auf der Startseite (inkl. Verbrauchsangaben) | `content/modelle.json` |
| Angebots-Landingpages | `content/angebote/*.json` |
| Stadtseiten (Köln, Düsseldorf, Neuss) | `content/staedte/*.json` |
| Bilder | `assets/img/` |
| Farben, Schrift, Layout | `assets/css/site.css` |

## Neue Landingpage anlegen

1. `content/angebote/torres-evx-nomad.json` kopieren, neuen Namen geben.
2. `datei` (Adresse der Seite), Titel, Preis, Vorteile und **Verbrauchsangaben** eintragen.
3. Speichern („Commit changes“). Nach 1–2 Minuten ist die Seite live.

Ein Angebot mit Preis ohne Verbrauchsangaben (Pkw-EnVKV) wird ab dem Livegang nicht veröffentlicht – der Bau bricht ab.

## Vor dem offiziellen Start

- In `site.json` `"live": true` setzen (entfernt Vorschau-Hinweis und „noindex“).
- Impressum (Registergericht) und Datenschutz ergänzen und prüfen lassen.
- Verbrauchsangaben aller Modelle in `content/modelle.json`.
- Automanager-Einbaucode in `pages/fahrzeuge.html`.
- Termin-Link (Microsoft Bookings) in `site.json` → `buchung_url`.
