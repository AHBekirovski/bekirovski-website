#!/usr/bin/env python3
"""Baut die Website nach _site/.

Aufbau:
  site.json              Firmendaten, Menü, live an/aus
  templates/             Rahmen (Kopf, Fuß), Formular, Vorlagen für Angebote und Städte
  pages/*.html           feste Seiten; erste Zeile <!--{"titel":..,"beschreibung":..}-->
  content/angebote/*.json   je Datei eine Angebots-Landingpage
  content/staedte/*.json    je Datei eine Stadtseite
  content/modelle.json      Modelle für die Startseite
  assets/                Bilder und CSS, werden 1:1 kopiert

Prüfungen: Angebote mit Preis brauchen Verbrauchsangaben (Pkw-EnVKV), sonst bricht der Bau ab.
"""
import html, json, re, shutil, sys, datetime
from pathlib import Path

ROOT = Path(__file__).parent
OUT = ROOT / "_site"
site = json.loads((ROOT / "site.json").read_text("utf-8"))
T = lambda n: (ROOT / "templates" / n).read_text("utf-8")
esc = html.escape
fehler = []
import hashlib
VERSION = hashlib.md5((ROOT / "assets" / "css" / "site.css").read_bytes()).hexdigest()[:8]


def fill(tpl, data):
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(data.get(m.group(1), m.group(0))), tpl)


modelle = json.loads((ROOT / "content" / "modelle.json").read_text("utf-8"))
angebote = [json.loads(p.read_text("utf-8")) for p in sorted((ROOT / "content" / "angebote").glob("*.json"))]
staedte = [json.loads(p.read_text("utf-8")) for p in sorted((ROOT / "content" / "staedte").glob("*.json"))]


# Schnellwahl "Finder" für die Startseite (wie Flugsuche: Kategorie wählen, Ergebnis sehen)
FINDER_KAT = {"tivoli": "suv", "korando": "suv", "torres": "suv hybrid", "actyon": "suv hybrid", "rexton": "suv zug",
              "musso": "pickup zug", "musso-ev": "pickup elektro", "torres-evx": "suv elektro"}
FINDER_BILD = {"tivoli": "tivoli-nomad.jpg", "korando": "korando.jpg", "actyon": "actyon.jpg", "torres-evx": "torres-evx.jpg", "torres": "torres.jpg", "rexton": "rexton.jpg", "musso": "musso.jpg", "musso-ev": "mussoev.jpg"}
FINDER_RATE = {"tivoli": ("199 €", "angebot-tivoli-nomad.html")}
FINDER_REIHE = ["tivoli", "korando", "torres", "actyon", "torres-evx", "rexton", "musso", "musso-ev"]
_fk = {}
for kp in (ROOT / "content" / "konfigurator").glob("*.json"):
    kd = json.loads(kp.read_text("utf-8"))
    ab = min((l["preis"] if l.get("inkl_ueberfuehrung") else l["preis"] + kd["ueberfuehrung"]) for l in kd["linien"])
    _fk[kd["id"]] = (kd, ab)
def _karte(i):
    kd, ab = _fk[i]
    bild = FINDER_BILD.get(i)
    pic = f'<img src="assets/img/{bild}" alt="KGM {esc(kd["modell"])}" loading="lazy">' if bild else f'<span class="ph">{esc(kd["modell"])}</span>'
    rate = FINDER_RATE.get(i)
    rate_html = f'<em>oder {rate[0]}<small> mtl.*</small></em>' if rate else ""
    ziel = rate[1] if rate else f'konfigurator-{i}.html'
    return (f'<a class="fcard" data-k="{FINDER_KAT.get(i, "suv")}" href="{ziel}"><div class="fp">{pic}</div>'
            f'<div class="fb"><b>{esc(kd["modell"])}</b><small>{esc(kd.get("kurz", ""))}</small>'
            f'<span class="fpr">ab {format(ab, ",").replace(",", ".")} €</span>{rate_html}'
            f'<i class="fv">{esc(kd.get("verbrauch", ""))}</i></div></a>')
finder_html = "".join(_karte(i) for i in FINDER_REIHE if i in _fk)

modell_namen = [a["modell"] for a in angebote] + [m["name"] for m in modelle] + ["Gebrauchtwagen"]
buchung = site.get("buchung_url") or ""
formular = fill(T("formular.html"), {
    "modell_optionen": "".join(f"<option>{esc(n)}</option>" for n in dict.fromkeys(modell_namen)),
    "buchung_knopf": f'<p><a class="btn g" href="{esc(buchung)}">Termin online buchen</a></p>' if buchung else "",
})

schema = json.dumps({
    "@context": "https://schema.org", "@type": "AutoDealer", "name": site["firma"],
    "brand": {"@type": "Brand", "name": "KGM"},
    "address": {"@type": "PostalAddress", "streetAddress": site["strasse"], "postalCode": site["plz"],
                "addressLocality": site["ort"], "addressCountry": "DE"},
    "telephone": site["telefon_link"], "email": site["email"], "url": site["domain"],
    "areaServed": ["Dormagen", "Köln", "Düsseldorf", "Neuss"],
}, ensure_ascii=False)


def seite(datei, titel, beschreibung, inhalt, bild="assets/img/torres.jpg"):
    nav = "".join(f'<li><a href="{esc(h)}">{esc(t)}</a></li>' for t, h in site["nav"])
    data = dict(site)
    data.update({
        "titel": esc(titel), "beschreibung": esc(beschreibung),
        "canonical": f'{site["domain"]}/{"" if datei == "index.html" else datei}',
        "og_bild": f'{site["domain"]}/{bild}',
        "robots": "" if site["live"] else '<meta name="robots" content="noindex, nofollow">',
        "draft": "" if site["live"] else '<div class="draft">Vorschau – diese Seite ist noch nicht offiziell gestartet</div>',
        "nav": nav, "probefahrt": buchung or "#probefahrt", "schema": schema,
        "jahr": max(2027, datetime.date.today().year), "inhalt": inhalt,
        "version": VERSION,
    })
    (OUT / datei).write_text(fill(T("base.html"), data), "utf-8")
    return datei


def li(items):
    return "".join(f"<li>{esc(x)}</li>" for x in items)


def textblock(abschnitte):
    return "".join(f"<h2>{esc(h)}</h2><p>{esc(p)}</p>" for h, p in abschnitte)


# Ausgabe vorbereiten
if OUT.exists():
    shutil.rmtree(OUT)
OUT.mkdir()
shutil.copytree(ROOT / "assets", OUT / "assets")
gebaut = []

# Startseite-Modelle
technik = json.loads((ROOT / "content" / "technik.json").read_text("utf-8"))["modelle"]
technik_datei = {t["id"]: t["datei"] for t in technik}
modell_html = ""
for m in modelle:
    if not m.get("verbrauch"):
        fehler.append(f'Modell "{m["name"]}": Verbrauchsangaben fehlen (content/modelle.json)')
    modell_html += f'''
<section class="model" id="{esc(m["id"])}" style="background-image:url('{esc(m["bild"])}');background-position:{esc(m["pos"])}">
  <div><h2>{esc(m["name"])}</h2><p>{esc(m["sub"])}</p></div>
  <div><div class="row"><a class="btn p" href="#probefahrt" data-m="{esc(m["name"])}">Termin vereinbaren</a>{f'<a class="btn s" href="{esc(technik_datei[m["id"]])}">Technische Daten</a>' if m["id"] in technik_datei else ""}<a class="btn s" href="konfigurator-{esc(m["id"])}.html">Konfigurieren</a></div>
  <p class="env">{esc(m.get("verbrauch") or "Verbrauchsangaben folgen.")}</p></div>
</section>'''

# Feste Seiten
for p in sorted((ROOT / "pages").glob("*.html")):
    raw = p.read_text("utf-8")
    m = re.match(r"\s*<!--(.*?)-->", raw, re.S)
    meta = json.loads(m.group(1)) if m else {}
    body = raw[m.end():] if m else raw
    def _bild(m):
        f = ROOT / "assets" / "img" / (m.group(1) + ".jpg")
        return (f'<a class="pic" href="angebot-{m.group(1)}.html"><img src="assets/img/{m.group(1)}.jpg" alt="KGM {m.group(1).replace("-", " ").title()}"></a>') if f.exists() else ""
    body = re.sub(r"\{\{bild:([a-z0-9-]+)\}\}", _bild, body)
    body = body.replace("{{finder}}", finder_html)
    body = body.replace("{{modelle}}", modell_html).replace("{{formular}}", formular)
    gebaut.append(seite(p.name, meta.get("titel", site["firma"]), meta.get("beschreibung", ""), body))

# Angebots-Landingpages
for a in angebote:
    if a.get("preis") and not a.get("verbrauch"):
        fehler.append(f'Angebot "{a["modell"]}": Preis ohne Verbrauchsangaben – nach Pkw-EnVKV nicht zulässig')
    if not a.get("bild"):
        _slug = a["datei"].replace("angebot-", "").replace(".html", "")
        if (ROOT / "assets" / "img" / f"{_slug}.jpg").exists():
            a["bild"] = f"assets/img/{_slug}.jpg"
    bild = f'<div class="pic"><img src="{esc(a["bild"])}" alt="{esc(a["modell"])}"></div>' if a.get("bild") else ""
    inhalt = fill(T("angebot.html"), {
        "modell": esc(a["modell"]), "unterzeile": esc(a.get("unterzeile", "")),
        "preis": esc(a.get("preis", "")), "preis_hinweis": esc(a.get("preis_hinweis", "")),
        "eckdaten": "".join(f"<li><b>{esc(w)}</b><small>{esc(t)}</small></li>" for w, t in a.get("eckdaten", [])),
        "bild": bild, "box_titel": esc(a.get("box_titel", "Ihre Vorteile")), "vorteile": li(a.get("vorteile", [])),
        "verbrauch": esc(a.get("verbrauch", "")),
        "beispiel": f'<p class="env">{esc(a["beispiel"])}</p>' if a.get("beispiel") else "",
        "preis_zusatz": f'<small>{esc(a["preis_zusatz"])}</small>' if a.get("preis_zusatz") else "",
        "rate_class": "rate" if a.get("preis_zusatz") else "",
        "konf_eigen": f'<p><a class="btn g" href="{esc(a["konfigurator"])}">{esc(a["modell"])} konfigurieren</a></p>' if a.get("konfigurator") else "",
        "text_block": f'<section class="band light"><div class="in text">{a["text"]}</div></section>' if a.get("text") else "",
        "formular": formular,
        "konf_link": next((f'<p><a class="btn g" href="{esc(t["konfigurator"])}?linie=nomad">Nomad konfigurieren</a></p>' for t in technik if a["modell"].startswith(t["name"]) and t.get("konfigurator")), ""),
        "technik_link": next((f'<p style="margin-top:14px"><a href="{esc(t["datei"])}">Technische Daten {esc(t["name"])}</a></p>' for t in technik if a["modell"].startswith(t["name"])), ""),
    })
    gebaut.append(seite(a["datei"], a["titel"], a["beschreibung"], inhalt, a.get("bild") or "assets/img/torres.jpg"))

# Stadtseiten
for s in staedte:
    inhalt = fill(T("stadt.html"), {
        "ueberschrift": esc(s["ueberschrift"]), "einleitung": esc(s["einleitung"]),
        "anfahrt": esc(s.get("anfahrt", "")), "text": textblock(s.get("text", [])), "formular": formular,
    })
    gebaut.append(seite(s["datei"], s["titel"], s["beschreibung"], inhalt))

# Modellseiten mit technischen Daten (wie kgm.de)
for t in technik:
    tabellen = "".join(
        f'<table><caption>{esc(g)}</caption>' + "".join(f"<tr><th>{esc(a)}</th><td>{esc(b)}</td></tr>" for a, b in rows) + "</table>"
        for g, rows in t["gruppen"])
    angebot = next((a for a in angebote if a["modell"].startswith(t["name"])), None)
    eigen = t.get("konfigurator")
    konf_knopf = f'<a class="btn s" href="{esc(eigen)}">Jetzt konfigurieren</a>' if eigen else '<a class="btn s" href="https://www.kgm.de/konfigurator" target="_blank" rel="noopener">Jetzt konfigurieren</a>'
    konf_text = ("In unserem Konfigurator wählen Sie Linie, Farbe und Optionen und fordern direkt bei uns Ihr Angebot an." if eigen else
                 "Der Konfigurator von KGM zeigt Ausstattung, Farben und die unverbindliche Preisempfehlung (UPE) des Herstellers zzgl. Überführung. Wählen Sie am Ende „Autohaus Bekirovski“ als Händler – wir melden uns mit Ihrem persönlichen Angebot.")
    knopf2 = f'<a class="btn s" href="{esc(angebot["datei"])}">Aktuelles Angebot</a>' if angebot else '<a class="btn s" href="fahrzeuge.html">Fahrzeuge im Bestand</a>'
    inhalt = f'''<section class="band"><div class="in mhero">
  <div><p class="sub">KGM</p><h1>{esc(t["name"])}</h1><p class="lead">{esc(t["intro"])}</p>
  <p class="sub">Ausstattungslinien</p><ul class="lines">{"".join(f'<li><a href="{esc(t.get("konfigurator") or "https://www.kgm.de/konfigurator")}">{esc(x)}</a></li>' for x in t["linien"])}</ul>
  <div class="row" style="margin-top:28px"><a class="btn g" href="#probefahrt" data-m="{esc(t["name"])}">Termin vereinbaren</a>{konf_knopf}{knopf2}</div>
  <p class="env">{konf_text}</p></div>
  <div><img src="{esc(t["bild"])}" alt="KGM {esc(t["name"])}"></div>
</div></section>
<section class="band light"><div class="in">
  <h2>Technische Daten</h2>
  <div class="spec">{tabellen}</div>
  <h2 style="margin-top:40px">Garantie</h2><p>{esc(t["garantie"])}</p>
  <p class="env">{esc(t["verbrauch"])}</p>
  <p class="env">Angaben laut Hersteller KGM ({esc(t["stand"])}). Änderungen und Irrtümer vorbehalten. Ihr persönliches Angebot mit Preis erhalten Sie bei uns.</p>
</div></section>
{formular}'''
    gebaut.append(seite(t["datei"], f'KGM {t["name"]}: Technische Daten, Anhängelast, Reichweite | Autohaus Bekirovski Dormagen',
        f'KGM {t["name"]} beim KGM-Vertragshändler in Dormagen: technische Daten, Maße, Anhängelast, Garantie und Verbrauch. Beratungstermin vereinbaren.', inhalt, t["bild"]))

# Konfiguratoren je Modell
konfigs = []
for kp in sorted((ROOT / "content" / "konfigurator").glob("*.json")):
    kd = json.loads(kp.read_text("utf-8"))
    if not kd.get("ueberfuehrung"):
        fehler.append(f'Konfigurator {kd["id"]}: Überführungspauschale fehlt')
    if kd.get("pruefen"):
        fehler.append(f'Konfigurator {kd["id"]}: Optionszuordnung vor Livegang mit Original-Preisliste prüfen')
    datei = f'konfigurator-{kd["id"]}.html'
    inhalt = T("konfigurator.html").replace("{{modell}}", esc(kd["modell"])).replace("{{daten}}", json.dumps(kd, ensure_ascii=False))
    ab = min((l["preis"] if l.get("inkl_ueberfuehrung") else l["preis"] + kd["ueberfuehrung"]) for l in kd["linien"])
    konfigs.append((kd, datei, ab))
    gebaut.append(seite(datei, f'KGM {kd["modell"]} konfigurieren | Autohaus Bekirovski Dormagen',
        f'KGM {kd["modell"]} online konfigurieren: Linie, Farbe und Ausstattung wählen, Endpreis inkl. Überführung sehen und Angebot beim KGM-Vertragshändler in Dormagen anfordern.', inhalt))
reihen = ["torres-evx", "torres", "actyon", "musso-ev", "musso", "rexton", "korando", "tivoli"]
konfigs.sort(key=lambda k: reihen.index(k[0]["id"]) if k[0]["id"] in reihen else 99)
karten = "".join(f'''<a class="mcard" href="{d}"><b>{esc(k["modell"])}</b><small>{esc(k.get("kurz", ""))}</small><span>ab {format(ab, ",").replace(",", ".")} € inkl. Überführung</span><i>Jetzt konfigurieren</i></a>''' for k, d, ab in konfigs)
inhalt = f'''<section class="band"><div class="in"><p class="sub">KGM Konfigurator</p><h1 style="font-size:clamp(34px,5vw,56px);margin:0 0 12px">Ihren KGM konfigurieren</h1>
<p class="lead">Modell wählen, Ausstattung zusammenstellen, Endpreis inklusive Überführung sehen und Angebot direkt bei uns anfordern.</p>
<div class="mcards">{karten}</div>
<p class="env">Preise: unverbindliche Preisempfehlung der KGM Europe GmbH zzgl. unserer Überführung inkl. Zulassung. Torres EVX Nomad: unser Angebotspreis.</p></div></section>'''
gebaut.append(seite("konfigurator.html", "KGM Konfigurator – alle Modelle | Autohaus Bekirovski Dormagen", "Alle KGM-Modelle online konfigurieren: Torres EVX, Torres, Actyon, Musso EV, Musso, Rexton, Korando und Tivoli – mit Endpreis inkl. Überführung.", inhalt))

# Fragen und Antworten (FAQ) – auch für Google und KI-Suche
fdat = json.loads((ROOT / "content" / "fragen.json").read_text("utf-8"))
fragen = [f for f in fdat["fragen"] if not f.get("offen") and f.get("antwort")]
for f in fdat["fragen"]:
    if f.get("offen") or not f.get("antwort"):
        fehler.append(f'Frage noch offen, nicht veröffentlicht: "{f["frage"]}" (content/fragen.json)')
if fragen:
    gruppen = list(dict.fromkeys(f["gruppe"] for f in fragen))
    teile = []
    for g in gruppen:
        items = ""
        for f in [f for f in fragen if f["gruppe"] == g]:
            extra = f'<p class="env">{esc(f["verbrauch"])}</p>' if f.get("verbrauch") else ""
            if f.get("link"):
                extra += f'<p><a class="btn g" href="{esc(f["link"][1])}">{esc(f["link"][0])}</a></p>'
            items += f'<details><summary>{esc(f["frage"])}</summary><p>{esc(f["antwort"])}</p>{extra}</details>'
        teile.append(f"<h2>{esc(g)}</h2>{items}")
    faq_schema = json.dumps({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": f["frage"], "acceptedAnswer": {"@type": "Answer",
         "text": f["antwort"] + (" " + f["verbrauch"] if f.get("verbrauch") else "")}} for f in fragen]}, ensure_ascii=False)
    inhalt = (f'<section class="band"><div class="in text faq"><h1>Fragen und Antworten</h1>'
              f'<p class="sub">Alles Wichtige zu KGM und zum Autohaus Bekirovski in Dormagen.</p>{"".join(teile)}</div></section>'
              f'<script type="application/ld+json">{faq_schema}</script>{formular}')
    gebaut.append(seite("fragen.html", "Fragen und Antworten zu KGM | Autohaus Bekirovski Dormagen",
        "Ist KGM chinesisch? Welcher KGM zieht 3,5 t? Was kostet der Torres EVX? Antworten vom KGM-Vertragshändler in Dormagen.", inhalt))

# Suchmaschinen
(OUT / "robots.txt").write_text(
    f'User-agent: *\nAllow: /\nSitemap: {site["domain"]}/sitemap.xml\n' if site["live"] else "User-agent: *\nDisallow: /\n", "utf-8")
heute = datetime.date.today().isoformat()
(OUT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f'  <url><loc>{site["domain"]}/{"" if d == "index.html" else d}</loc><lastmod>{heute}</lastmod></url>\n' for d in gebaut)
    + "</urlset>\n", "utf-8")
(OUT / ".nojekyll").write_text("", "utf-8")

print(f"{len(gebaut)} Seiten gebaut: " + ", ".join(gebaut))
if fehler:
    print("\nHinweise:\n- " + "\n- ".join(fehler))
    # Solange die Seite nicht live ist, nur warnen. Ab live=true bricht der Bau bei fehlenden Pflichtangaben ab.
    if site["live"]:
        sys.exit(1)
