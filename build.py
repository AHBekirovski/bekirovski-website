import os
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


# Schnellwahl "Finder" für die Startseite: oben Nomad-Sondermodelle, darunter alle Modelle
_fk = {}
for kp in (ROOT / "content" / "konfigurator").glob("*.json"):
    kd = json.loads(kp.read_text("utf-8"))
    _fk[kd["id"]] = kd
def _end(kd, l):
    return l["preis"] if l.get("inkl_ueberfuehrung") else l["preis"] + kd["ueberfuehrung"]
def _ab(mid, nur=None, ohne=("nomad", "nomad-plus", "h-nomad")):
    kd = _fk[mid]
    ls = [l for l in kd["linien"] if (nur is None or l["id"] in nur) and (nur is not None or l["id"] not in ohne)]
    return min(_end(kd, l) for l in ls)
def _eur(x):
    return format(x, ",").replace(",", ".") + " €"
TV = "Kraftstoffverbrauch kombiniert"
def _zus(ab, uf):
    # Aufschlüsselung unter dem Endpreis: UPE + Überführung (Zulassung optional 149 €)
    if not uf: return '<span class="fupe">inkl. Überführung</span>'
    return f'<span class="fupe">UPE {_eur(ab-uf)} + {_eur(uf)} Überführung</span>'
# Finanzierungsraten Creditplus (KESS, Stand 22.12.2026): 20 % Anzahlung, 61 Monate, Schlussrate 50 %
RATEN = {"Tivoli Nomad": ("144,23 €", 1), "Korando Nomad": ("222,39 €", 2), "Torres Nomad": ("275,28 €", 3),
         "Torres Hybrid Nomad": ("310,54 €", 4), "Tivoli Nomad Plus": ("158,85 €", 5), "Korando Nomad Plus": ("244,43 €", 6),
         "Torres EVX Nomad": ("308,44 €", 7)}
RATEN_M = {"Tivoli": ("170,22 €", 8), "Korando": ("266,47 €", 9), "Torres": ("318,56 €", 10), "Actyon": ("335,23 €", 11),
           "Torres EVX": ("389,88 €", 12), "Rexton": ("442,77 €", 13), "Musso": ("381,06 €", 14), "Musso Grand": ("394,29 €", 15), "Musso EV": ("389,88 €", 16), "Torres EVX Cargo Van": ("363,40 €", 17)}
def _rz(n):
    r = RATEN.get(n)
    return f'<small class="rt">oder {r[0]} mtl.<sup>{r[1]}</sup></small>' if r else ""
SOFI = '<span class="sofi">2,99 % Sonderfinanzierung</span>'
FINDER_NOMAD = [
    dict(name="Nomad", sub="Die günstigen Sondermodelle mit 163 PS", bild="tivoli-nomad.jpg", ziel="angebot-tivoli-nomad.html", kat="suv", cta="Tivoli Nomad Angebot ansehen",
         hl=["Vier Modelle zur Wahl: Tivoli, Korando, Torres, Torres Hybrid", "Turbobenziner 163 PS oder Hybrid 204 PS", "Apple CarPlay und Android Auto", "Tivoli: 2,99 % Sonderfinanzierung"],
         uf=1249, ufl={"Torres Nomad": 1249, "Torres Hybrid Nomad": 1249}, linien=[
            ("Tivoli Nomad", _ab("tivoli", ["nomad"]), "konfigurator-tivoli.html?linie=nomad", True),
            ("Korando Nomad", _ab("korando", ["nomad"]), "konfigurator-korando.html?linie=nomad", False),
            ("Torres Nomad", _ab("torres", ["nomad"]), "konfigurator-torres.html?linie=nomad", False),
            ("Torres Hybrid Nomad", _ab("torres", ["h-nomad"]), "konfigurator-torres.html?linie=h-nomad", False)],
         v="Tivoli Nomad 6MT 2WD: " + TV + " 7,1 l/100 km; CO₂ 162 g/km; Klasse F. Korando Nomad 6MT 2WD: 8,7–7,7 l/100 km; CO₂ 199–176 g/km; Klasse G. Torres Nomad 6MT 2WD: 7,9 l/100 km; CO₂ 180 g/km; Klasse G. Torres Hybrid Nomad: 6,1 l/100 km; CO₂ 139 g/km; Klasse E (alle WLTP, kombiniert)."),
    dict(name="Nomad Plus", sub="Mehr Ausstattung: LED, Keyless-Go, schwarze Felgen", bild="korando.jpg", ziel="konfigurator-korando.html?linie=nomad-plus", kat="suv", uf=1249, cta="Nomad Plus konfigurieren",
         hl=["Keyless-Go mit Start-/Stopp-Knopf", "LED-Haupt- und Nebelscheinwerfer", "Schwarze Leichtmetallfelgen, 18 oder 19 Zoll", "Korando zweifarbig mit schwarzem Dach"],
         linien=[
            ("Tivoli Nomad Plus", _ab("tivoli", ["nomad-plus"]), "konfigurator-tivoli.html?linie=nomad-plus", True),
            ("Korando Nomad Plus", _ab("korando", ["nomad-plus"]), "konfigurator-korando.html?linie=nomad-plus", False)],
         v="Tivoli Nomad Plus 6MT 2WD: " + TV + " 7,1 l/100 km; CO₂ 162 g/km; Klasse F. Korando Nomad Plus 6MT 2WD: 8,7–7,7 l/100 km; CO₂ 199–176 g/km; Klasse G (WLTP, kombiniert)."),
    dict(name="Torres EVX Nomad", sub="Vollelektrisch, 503 km Reichweite, Metallic ohne Aufpreis", bild="torres-evx.jpg", ziel="angebot-torres-evx-nomad.html", kat="suv elektro", cta="Torres EVX Nomad Angebot ansehen", flag="Kurzfristig lieferbar",
         hl=["503 km Reichweite (WLTP)", "Wärmepumpe und 360°-Kamera serienmäßig", "12,3\"-Navigation mit Apple CarPlay und Android Auto", "Sitzheizung und -belüftung, Lenkradheizung", "Adaptive Geschwindigkeitsregelung, Keyless-Go", "Kabelloses Laden, 2-Zonen-Klimaautomatik", "Strom für Geräte unterwegs (V2L)", "Metallic-Lack ohne Aufpreis"],
         linien=[("Torres EVX Nomad", _ab("torres-evx", ["nomad"]), "konfigurator-torres-evx.html?linie=nomad", False)],
         v="Torres EVX: Stromverbrauch kombiniert 19,3 kWh/100 km; CO₂-Emissionen kombiniert 0 g/km; CO₂-Klasse A."),
]
def _nverb(c, n):
    """Pflichtangabe Pkw-EnVKV je Zeile: passenden Abschnitt aus c["v"] holen und vollständig ausschreiben."""
    teile = re.split(r"\. (?=(?:Tivoli|Korando|Torres|Musso|Rexton|Actyon))", c["v"].rstrip("."))
    for t in teile:
        kopf = t.split(":")[0]
        if kopf == n or kopf.startswith(n + " "):
            rumpf = t.split(":", 1)[1].strip()
            rumpf = re.sub(r"\s*\((?:alle )?WLTP, kombiniert\)", "", rumpf)
            if "verbrauch" not in rumpf:
                rumpf = "Kraftstoffverbrauch kombiniert " + rumpf
            rumpf = rumpf.replace("Kraftstoffverbrauch kombiniert Kraftstoffverbrauch kombiniert", "Kraftstoffverbrauch kombiniert")
            rumpf = re.sub(r"; CO₂ (?=\d)", "; CO₂-Emissionen kombiniert ", rumpf)
            rumpf = re.sub(r"; Klasse ", "; CO₂-Klasse ", rumpf)
            return f"{kopf}: {rumpf}."
    return ""
def _nkarte(c):
    uf = c.get("uf")
    lis = "".join(f'<li><a href="{z}"><span>{esc(n)}{SOFI if t else ""}</span><b>{('<small class="u">UPE</small> ab ' + _eur(p-c.get("ufl",{}).get(n,uf)) + '<small class="z">zzgl. ' + _eur(c.get("ufl",{}).get(n,uf)) + ' Überführung</small>') if uf else ('ab ' + _eur(p) + '<small class="z">inkl. Überführung</small>')}{_rz(n)}</b></a></li>' for n, p, z, t in c["linien"])
    _p = lis.split("</li>")
    for _i, (_n, _, _, _) in enumerate(c["linien"]):
        _v = _nverb(c, _n)
        if _v: _p[_i] += f'<i class="nv">{esc(_v)}</i>'
    lis = "</li>".join(_p)
    _r = sorted((float(RATEN[n][0][:-2].replace(".", "").replace(",", ".")), RATEN[n]) for n, _, _, _ in c["linien"] if n in RATEN)
    rate = f'<em class="rtk">ab {_r[0][1][0]}<small> mtl.<sup>{_r[0][1][1]}</sup></small><small class="rtz">20 % Anzahlung, 60 Monatsraten, Schlussrate</small></em>' if _r else ""
    ab = min(p for _, p, _, _ in c["linien"])
    return (f'<div class="fcard nk" data-k="{c["kat"]}"><a class="fp" href="{c["ziel"]}"><span class="siegel klein" aria-label="Made in Korea"><img src="assets/img/flagge-korea.png" alt=""><b>MADE IN</b><b>KOREA</b></span><img src="assets/img/{c["bild"]}" alt="KGM {esc(c["name"])}" loading="lazy"><span class="fbadge">Sondermodell</span>{f'<span class="fflag">{esc(c["flag"])}</span>' if c.get("flag") else ""}</a>'
            f'<div class="fb"><b>{esc(c["name"])}</b><small>{esc(c["sub"])}</small>'
            + (f'<ul class="nhl">{"".join(f"<li>{esc(h)}</li>" for h in c["hl"])}</ul>' if c.get("hl") else "")
            + f'<span class="fpr">ab {_eur(ab)}</span>{_zus(ab, c.get("uf"))}{rate}'
            f'<ul class="nlist">{lis}</ul>{"" if all(_nverb(c, n) for n, _, _, _ in c["linien"]) else f'<i class="fv">{esc(c["v"])}</i>'}'
            + (f'<a class="ncta" href="{c["ziel"]}">{esc(c["cta"])} →</a>' if c.get("cta") else "") + '</div></div>')
def _m(mid, **k):
    kd = _fk[mid]
    d = dict(name=kd["modell"], sub=kd.get("kurz", ""), ab=_ab(mid), ziel=f"konfigurator-{mid}.html", v=kd.get("verbrauch", ""), uf=kd["ueberfuehrung"])
    d.update(k); return d
FINDER_MODELLE = [
    _m("tivoli", chips=["Turbobenziner 163 PS", "Schalter oder Automatik", "Kompakt für die Stadt"], bild="tivoli-nomad.jpg", kat="suv", sofi=True),
    _m("korando", chips=["Turbobenziner 163 PS", "Schalter oder Automatik", "Allrad möglich"], bild="korando.jpg", kat="suv"),
    _m("torres", chips=["Benziner 163 PS", "Hybrid 204 PS", "Schalter oder Automatik"], bild="torres-karte.jpg", kat="suv hybrid"),
    _m("actyon", chips=["Benziner oder Hybrid", "Dual-Tech-Hybrid (DHT)", "Schalter oder Automatik"], bild="actyon-karte.jpg", kat="suv hybrid"),
    _m("torres-evx", chips=["503 km Reichweite", "Vollelektrisch", "Drei Ausstattungen"], bild="torres-evx.jpg", kat="suv elektro"),
    dict(name="Torres EVX Cargo Van", sub="Elektro-Transporter für Gewerbe", chips=["Ca. 2.000 l Laderaum", "498 km Reichweite", "Elektro"], ab=38990 + 1249, uf=1249, bild="cargo-van.jpg", ziel="#probefahrt", m="Torres EVX Cargo Van", kat="elektro gewerbe",
         v="Torres EVX Cargo Van: Stromverbrauch kombiniert 19,7 kWh/100 km; CO₂-Emissionen kombiniert 0 g/km; CO₂-Klasse A; elektrische Reichweite 498 km (WLTP)."),
    _m("rexton", chips=["3,5 t Anhängelast", "Allrad und Automatik", "2.2 Diesel"], bild="rexton-karte.jpg", kat="suv zug gewerbe"),
    _m("musso", chips=["Bis 3,5 t mit Automatik", "Allrad", "2.2 Diesel"], sub="Diesel-Pick-up, bis 3,5 t Anhängelast", ab=_ab("musso", ["core", "lux"]), bild="musso-karte.jpg", kat="pickup zug gewerbe",
       v="Musso: " + TV + " 9,6–9,1 l/100 km; CO₂-Emissionen kombiniert 252–238 g/km; CO₂-Klasse G."),
    _m("musso", chips=["Lange Ladefläche", "Bis 3,5 t mit Automatik", "Allrad"], name="Musso Grand", sub="Pick-up mit langer Ladefläche", ab=_ab("musso", ["g-core", "g-lux"]), bild="musso-grand-karte.jpg", ziel="konfigurator-musso.html?linie=g-core", kat="pickup zug gewerbe",
       v=[l for l in _fk["musso"]["linien"] if l["id"] == "g-core"][0].get("verbrauch", "")),
    _m("musso-ev", chips=["Elektro bis 238 PS", "Allrad möglich", "Pick-up"], bild="mussoev-karte.jpg", kat="pickup elektro gewerbe"),
]
def _karte(c, nomad=False):
    _rm = RATEN_M.get(c["name"])
    rate = f'<em class="rtk">oder {_rm[0]}<small> mtl.<sup>{_rm[1]}</sup></small><small class="rtz">20 % Anzahlung, 60 Monatsraten, Schlussrate</small></em>' if _rm else ""
    tag = '<span class="fbadge">Sondermodell</span>' if nomad else (f'<span class="fbadge">{esc(c["badge"])}</span>' if c.get("badge") else "")
    dm = f' data-m="{esc(c["m"])}"' if c.get("m") else ""
    sofi = SOFI if c.get("sofi") else ""
    return (f'<a class="fcard" data-k="{c.get("kat", "suv")}" href="{c["ziel"]}"{dm}><div class="fp"><span class="siegel klein" aria-label="Made in Korea"><img src="assets/img/flagge-korea.png" alt=""><b>MADE IN</b><b>KOREA</b></span><img src="assets/img/{c["bild"]}" alt="KGM {esc(c["name"])}" loading="lazy">{tag}</div>'
            f'<div class="fb"><b>{esc(c["name"])}</b><small>{esc(c["sub"])}</small>'
            + (f'<span class="fchips">{"".join(f"<i>{esc(x)}</i>" for x in c["chips"])}</span>' if c.get("chips") else "") +
            f'<span class="fpr">ab {_eur(c["ab"])}</span>{_zus(c["ab"], c.get("uf"))}{rate}{sofi}'
            f'<i class="fv">{esc(c["v"])}</i></div></a>')
# Einheitliche Modellkarte (Startseite): gleiche Größe und Ansicht für Sondermodelle und alle Modelle
UK_NOMAD = [
    dict(name="Tivoli Nomad", sub="Kompakt-SUV mit 163 PS", bild="tivoli-nomad.jpg", ziel="angebot-tivoli-nomad.html", kat="suv nomad", termin="Tivoli",
         chips=["Turbobenziner 163 PS", "CarPlay und Android Auto", "Rückfahrkamera"], flag="2,99 % Sonderzins", fv=0, li=0),
    dict(name="Tivoli Nomad Plus", sub="Mit LED und Keyless-Go", bild="tivoli-nomad.jpg", ziel="konfigurator-tivoli.html?linie=nomad-plus", kat="suv nomad", termin="Tivoli",
         chips=["LED-Scheinwerfer", "Keyless-Go", "Schwarze Alufelgen"], flag="2,99 % Sonderzins", fv=1, li=0),
    dict(name="Korando Nomad", sub="Familien-SUV mit 163 PS", bild="korando.jpg", ziel="konfigurator-korando.html?linie=nomad", kat="suv nomad", termin="Korando",
         chips=["Turbobenziner 163 PS", "CarPlay und Android Auto", "Viel Platz"], fv=0, li=1),
    dict(name="Korando Nomad Plus", sub="Zweifarbig mit schwarzem Dach", bild="korando.jpg", ziel="konfigurator-korando.html?linie=nomad-plus", kat="suv nomad", termin="Korando",
         chips=["LED-Scheinwerfer", "Keyless-Go", "Schwarzes Dach"], fv=1, li=1),
    dict(name="Torres Nomad", sub="Großer SUV mit 163 PS", bild="torres-karte.jpg", ziel="konfigurator-torres.html?linie=nomad", kat="suv nomad", termin="Torres",
         chips=["Benziner 163 PS", "CarPlay und Android Auto", "Großer Kofferraum"], fv=0, li=2),
    dict(name="Torres Hybrid Nomad", sub="Hybrid mit 204 PS", bild="torres.jpg", ziel="konfigurator-torres.html?linie=h-nomad", kat="suv hybrid nomad", termin="Torres",
         chips=["Hybrid 204 PS", "CO₂-Klasse E", "CarPlay und Android Auto"], fv=0, li=3),
    dict(name="Torres EVX Nomad", sub="Vollelektrisch, Metallic ohne Aufpreis", bild="torres-evx.jpg", ziel="angebot-torres-evx-nomad.html", kat="suv elektro nomad", termin="Torres EVX",
         chips=["503 km Reichweite", "Wärmepumpe", "360°-Kamera"], flag="Kurzfristig lieferbar", fv=2, li=0),
]
import re as _re
FBSP = {int(n): _re.sub(r"<[^>]+>", "", t).strip() for n, t in _re.findall(r'<sup>(\d+)</sup>(.*?)</p>', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "content", "finanzierungsbeispiel.html"), encoding="utf-8").read())}
KACHELN = []
def _eckdaten(t):
    g = lambda p: (re.search(p, t) or [None, None])[1]
    w = [("Anzahlung", g(r"Anzahlung ([\d.,]+ €)")), ("Laufzeit", (g(r"Laufzeit (\d+) Monate") or "") and g(r"Laufzeit (\d+) Monate") + " Monate"),
         ("Schlussrate (50 % UPE)", g(r"Schlussrate von ([\d.,]+ €)")), ("Eff. Jahreszins", g(r"effektiver Jahreszins ([\d,]+ ?%)"))]
    if not all(v for _, v in w): return ""
    return '<dl class="uk-ek">' + "".join(f"<div><dt>{a}</dt><dd>{esc(v)}</dd></div>" for a, v in w) + "</dl>"
def _uk(d):
    r = d.get("rate")
    if r:
        _tiv = d["name"].startswith("Tivoli")
        _eff, _soll = ("2,99", "2,95") if _tiv else ("6,99", "6,77")
        _net = _eur(round(d["preis"] * 0.8, 2)).replace(" €", "") if False else f'{d["preis"]*0.8:,.2f}'.replace(",", "X").replace(".", ",").replace("X", ".") + " €"
    rate = (f'<p class="uk-r"><span>ab</span> {r[0]}<small> mtl.</small></p>{_eckdaten(FBSP.get(r[1], ""))}'
            f'<p class="uk-z">{FBSP.get(r[1], "")} Darlehensgeber: Creditplus Bank AG, Augustenstraße 7, 70178 Stuttgart. Bonität vorausgesetzt.</p>'
            f'<p class="uk-w">Achtung! Kreditaufnahme kostet Geld.</p>'
            f'<a class="uk-wr" href="#probefahrt" data-m="{esc(d["name"])}" data-w="{_eur(d["preis"])}" data-p="{d["preis"]}" data-u="{d["preis"]-(d.get("uf") or 0)}" data-s="{_soll}" data-e="{_eff}" data-r="{r[0].replace(" €","").replace(".","").replace(",",".")}">Wunschrate berechnen<small>Anzahlung und Laufzeit selbst wählen</small></a>'
            if r else (f'<p class="uk-r"><span>ab</span> {_eur(round(d["preis"]/1.19))}<small> netto</small></p>'
                f'<p class="uk-z">Kaufpreis für Gewerbekunden inkl. Überführung, zzgl. 19 % MwSt. Finanzierung und Leasing kalkulieren wir individuell für Ihr Unternehmen. {esc(d.get("v", ""))}</p>'
                f'<a class="uk-wr" href="#probefahrt" data-m="{esc(d["name"])}">Gewerbeangebot anfordern<small>Leasing oder Finanzierung für Ihr Unternehmen</small></a>'))
    uf = d.get("uf") or 0
    preis = f'Kaufpreis ab {_eur(d["preis"])} <small>{"(UPE " + _eur(d["preis"]-uf) + " + " + _eur(uf) + " Überführung)" if uf else "inkl. Überführung"}</small>'
    badge = f'<span class="uk-b">{esc(d["badge"])}</span>' if d.get("badge") else ""
    flag = f'<span class="uk-f">{esc(d["flag"])}</span>' if d.get("flag") else ""
    _id = "m-" + re.sub(r"[^a-z0-9]+", "-", d["name"].lower()).strip("-")
    KACHELN.append(dict(id=_id, name=d["name"], bild=d["bild"], rate=r[0] if r else None, preis=d["preis"], nomad=bool(d.get("badge")), v=d.get("v", "")))
    return (f'<article class="fcard uk" id="{_id}" data-k="{d["kat"]}"><a class="uk-img" href="{d["ziel"]}" tabindex="-1" aria-hidden="true">'
            f'<span class="uk-top"><span class="uk-logo"><img src="assets/img/wort-dunkel.png" alt=""><i></i><img src="assets/img/kgm-dunkel.png" alt=""></span>'
            f'<span class="siegel klein" aria-label="Made in Korea"><img src="assets/img/flagge-korea.png" alt=""><b>MADE IN</b><b>KOREA</b></span></span>'
            f'<img src="assets/img/{d["bild"]}" alt="KGM {esc(d["name"])}" loading="lazy">{badge}{flag}</a>'
            f'<div class="uk-b0"><h4><a href="{d["ziel"]}">{esc(d["name"])}</a></h4><p class="uk-s">{esc(d["sub"])}</p>'
            f'<ul class="uk-c">{"".join(f"<li>{esc(x)}</li>" for x in d.get("chips", [])[:3])}</ul>'
            f'<div class="uk-p">{rate}<p class="uk-k">{preis}</p><!--LAGER:{d["name"]}--></div>'
            f'<div class="uk-a"><a class="btn s" href="#probefahrt" data-m="{esc(d["name"])}">Termin</a><a class="btn p" href="{d["ziel"]}">{esc(d.get("cta", "Ansehen"))}</a></div>'
            + '</div></article>')
_uk_n = []
for d in UK_NOMAD:
    c = FINDER_NOMAD[d["fv"]]; n, p, _, _ = c["linien"][d["li"]]
    _uk_n.append(_uk(dict(d, badge="Sondermodell", preis=p, uf=c.get("ufl", {}).get(n, c.get("uf")) or 0, rate=RATEN.get(n), v=_nverb(c, n) or c["v"])))
_TM = {"Musso Grand": "Musso", "Torres EVX Cargo Van": "Torres EVX"}
_KGM_REIHE = ["Tivoli", "Korando", "Torres", "Torres EVX", "Torres EVX Cargo Van", "Actyon", "Musso EV", "Musso", "Musso Grand", "Rexton"]  # wie kgm.de
FINDER_MODELLE = sorted(FINDER_MODELLE, key=lambda c: _KGM_REIHE.index(c["name"]) if c["name"] in _KGM_REIHE else 99)
_uk_m = [_uk(dict(c, preis=c["ab"], rate=RATEN_M.get(c["name"]), termin=_TM.get(c["name"], c["name"]), cta="Konfigurieren" if c["ziel"].startswith("konfigurator") else "Anfragen")) for c in FINDER_MODELLE]
# Service-Karten im Kartenformat: Kacheln mit allem, was der Interessent braucht
_IC = {
 "telefon": '<path d="M5 4h4l2 5-2.5 1.5a11 11 0 0 0 5 5L15 13l5 2v4a2 2 0 0 1-2 2A16 16 0 0 1 3 6a2 2 0 0 1 2-2"/>',
 "mail": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>',
 "rate": '<path d="M4 4h16v16H4z"/><path d="M8 8h8M8 12h2M12 12h2M16 12h0M8 16h2M12 16h2"/>',
 "tausch": '<path d="M4 8h13l-3-3M20 16H7l3 3"/>',
 "zulassung": '<rect x="3" y="8" width="18" height="8" rx="1.5"/><path d="M7 12h10"/>',
 "lkw": '<path d="M3 7h11v8H3zM14 10h4l3 3v2h-7"/><circle cx="7" cy="17" r="1.6"/><circle cx="17" cy="17" r="1.6"/>',
 "werkstatt": '<path d="M14.5 5.5a4 4 0 0 0-5 5L4 16l4 4 5.5-5.5a4 4 0 0 0 5-5l-2.5 2.5-3-3z"/>',
 "schild": '<path d="M12 3l8 3v6c0 4.5-3.4 7.8-8 9-4.6-1.2-8-4.5-8-9V6z"/><path d="M9 12l2 2 4-4"/>',
 "kalender": '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M3 10h18M8 3v4M16 3v4"/>',
 "video": '<rect x="3" y="6" width="13" height="12" rx="2"/><path d="M16 10l5-3v10l-5-3"/>',
 "dat": '<path d="M5 19V9M10 19V5M15 19v-7M20 19v-4"/>',
 "auto": '<path d="M5 16l1.5-5h11L19 16M4 16h16v3H4z"/><circle cx="8" cy="19" r="1"/><circle cx="16" cy="19" r="1"/>',
}
def _ico(n):
    return f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_IC[n]}</svg>'
KR_Z = "https://www.kroschke.de/zulassungsservice?zulassung=Zulassung"
KR_U = "https://www.kroschke.de/kfz-ueberfuehrung"
_TEL = '<a class="ukx-tel" href="tel:+492133930930">oder anrufen: 02133 930930</a>'
def _ukx(kicker, titel, text, kacheln, link, knopf, kat="alle", zusatz=None):
    zusatz = _TEL if zusatz is None else zusatz
    k = "".join(f'<a class="ukx-t" href="{h}"{" target=_blank rel=noopener" if h.startswith("http") else ""}>{_ico(i)}<b>{esc(t)}</b><small>{esc(u)}</small></a>'
                for i, t, u, h in kacheln)
    return (f'<article class="fcard uk ukx" data-k="{kat}"><div class="ukx-i"><span>{esc(kicker)}</span><h4>{esc(titel)}</h4><p>{esc(text)}</p></div>'
            f'<div class="ukx-g">{k}</div><div class="ukx-a"><a class="btn g" href="{link}">{esc(knopf)}</a>{zusatz}</div></article>')
_uk_n.append(_ukx("Alles aus einer Hand", "Ihr Weg zum neuen KGM", "Beratung, Rate, Inzahlungnahme, Zulassung und Service – alles bei uns.",
    [("rate", "Rate berechnen", "Finanzierung und Leasing", "#finanzierung"),
     ("tausch", "Inzahlungnahme", "Bewertung nach DAT", "#inzahlungnahme"),
     ("zulassung", "Zulassung", "149 € inkl. Wunschkennzeichen", KR_Z),
     ("lkw", "Lieferung", "Bundesweit vor Ihre Tür", KR_U),
     ("schild", "5 Jahre Garantie", "Mit Mobilitätsgarantie", "garantie-service.html"),
     ("werkstatt", "Service", "Wartung und Inspektion", "garantie-service.html")],
    "#probefahrt", "Beratungstermin wählen", "nomad suv hybrid elektro", _TEL))
_uk_m.append(_ukx("Inzahlungnahme", "Was ist Ihr Auto wert?", "Wir bewerten Ihr Fahrzeug neutral nach DAT und verrechnen es direkt mit Ihrem neuen KGM.",
    [("auto", "Daten eingeben", "Marke, Modell, km", "#inzahlungnahme"),
     ("dat", "DAT-Bewertung", "Neutral und nachvollziehbar", "#inzahlungnahme"),
     ("rate", "Als Anzahlung", "Senkt Ihre Monatsrate", "#finanzierung"),
     ("kalender", "Übergabe", "Am Tag der Auslieferung", "#probefahrt"),
     ("tausch", "Reiner Ankauf", "Auch ohne Neukauf", "#inzahlungnahme"),
     ("schild", "Sicher bezahlt", "Per Überweisung, bargeldlos", "#inzahlungnahme")],
    "#inzahlungnahme", "Auto jetzt bewerten", "suv pickup elektro hybrid zug gewerbe"))
_uk_m.append(_ukx("Beratung wie Sie wollen", "Termin statt Warteschlange", "Wir nehmen uns Zeit nur für Sie – vor Ort in Dormagen oder bequem von zu Hause.",
    [("kalender", "Vor Ort", "Emdener Str. 13, Dormagen", "#probefahrt"),
     ("video", "Per Video", "Fahrzeug live gezeigt", "#probefahrt"),
     ("auto", "Probefahrt", "Ihr Wunschmodell steht bereit", "#probefahrt"),
     ("schild", "Gebrauchtwagen", "Bekirovski Geprüft", "gebrauchtwagen.html"),
     ("kalender", "Termine", "Mo–Fr 10–17, Sa 10–14 Uhr", "#probefahrt"),
     ("rate", "Papierlos", "Angebot und Vertrag per E-Mail", "#probefahrt")],
    "#probefahrt", "Termin wählen", "suv pickup elektro hybrid zug gewerbe", _TEL))
def _mkv(v):
    a = re.search(r"verbrauch kombiniert ([^;]+);", v); b = re.search(r"CO₂-Emissionen kombiniert ([^;]+);", v); c = re.search(r"CO₂-Klasse ([A-G](?:[–-][A-G])?)", v)
    if not (a and b and c): return ""
    return f'<span class="mk-v">{esc(a.group(1))} · CO₂ {esc(b.group(1))} · Klasse {c.group(1)}</span>'
_kach = "".join(
    f'<a class="mk" href="#{k["id"]}"><span class="mk-i"><img src="assets/img/{k["bild"]}" alt="" loading="lazy">'
    + ('<em>Nomad</em>' if k["nomad"] else '') + f'</span><b>{esc(k["name"])}</b>'
    + (f'<span class="mk-r">ab {k["rate"]} mtl.<sup>*</sup></span>' if k["rate"] else f'<span class="mk-r">ab {_eur(round(k["preis"]/1.19))} netto</span>')
    + f'<span class="mk-p">Kaufpreis ab {_eur(k["preis"])}</span>' + _mkv(k["v"]) + '</a>' for k in KACHELN)
leiste_html = ('<div class="mleiste" aria-label="Alle Modelle auf einen Blick"><button type="button" class="ml-b ml-p" aria-label="Zurück">&#8249;</button>'
    f'<div class="ml-s">{_kach}</div><button type="button" class="ml-b ml-n" aria-label="Weiter">&#8250;</button></div>'
    '<p class="ml-h">* Finanzierungsbeispiel mit allen Angaben beim jeweiligen Angebot unten. Achtung! Kreditaufnahme kostet Geld.</p>')
_cars = {"@context": "https://schema.org", "@type": "ItemList", "name": "KGM Neuwagen beim Autohaus Bekirovski",
    "itemListElement": [{"@type": "ListItem", "position": i + 1, "item": {"@type": "Car", "name": "KGM " + k["name"], "brand": {"@type": "Brand", "name": "KGM"},
        "image": site["domain"] + "/assets/img/" + k["bild"], "url": site["domain"] + "/#" + k["id"], "itemCondition": "https://schema.org/NewCondition",
        "offers": {"@type": "Offer", "price": k["preis"], "priceCurrency": "EUR", "seller": {"@type": "AutoDealer", "name": site["firma"]}}}} for i, k in enumerate(KACHELN)]}
leiste_html = f'<script type="application/ld+json">{json.dumps(_cars, ensure_ascii=False)}</script>' + leiste_html
finder_html = (leiste_html + '<h3 class="fsec">Nomad-Sondermodelle <small>solange der Vorrat reicht</small></h3><div class="fcards ug">' + "".join(_uk_n) + '</div>'
               + '<h3 class="fsec" id="modelle">Alle Modelle</h3><div class="fcards ug zu" id="alle-modelle">' + "".join(_uk_m) + '</div>'
               + '<p class="mod-auf-w"><button type="button" class="btn s mod-auf" aria-controls="alle-modelle" aria-expanded="false">Alle ' + str(sum(1 for x in _uk_m if 'class="fcard uk"' in x)) + ' KGM-Modelle mit Rate anzeigen</button></p>'
               + '<p class="fnote fbsp fbsp-k">Alle Finanzierungsbeispiele stehen direkt beim jeweiligen Angebot und sind zugleich repräsentative Beispiele nach § 17 PAngV. Die Sonderfinanzierung mit 2,99 % effektivem Jahreszins gilt für alle Tivoli-Modelle. Stand 22.12.2026.</p>')

modell_namen = [a["modell"] for a in angebote] + [m["name"] for m in modelle] + ["Gebrauchtwagen"]
buchung = site.get("buchung_url") or ""

# Häufige Fragen auf der Startseite: Auswahl aus content/fragen.json (gleiche freigegebene Antworten)
_fq = json.loads((ROOT / "content" / "fragen.json").read_text("utf-8"))["fragen"]
_start = ["Ist KGM eine chinesische Marke?", "Welcher KGM darf 3,5 Tonnen ziehen?", "Wie lange ist die Garantie bei KGM?", "Kann ich kaufen, finanzieren oder leasen?", "Nehmen Sie mein altes Auto in Zahlung?", "Liefern Sie auch außerhalb der Region?", "Kann ich einen KGM probefahren?", "Kann ich bar bezahlen?"]
_sel = [f for q in _start for f in _fq if f["frage"] == q and f.get("antwort") and not f.get("offen")]
FAQ_START = ('<section class="band light faqs" id="fragen-start" aria-labelledby="fragen-h"><div class="fq-w"><p class="kick">Fragen und Antworten</p><h2 id="fragen-h">Häufige Fragen</h2><div class="fq-l">'
    + "".join(f'<details class="fq"><summary>{esc(f["frage"])}</summary><p>{esc(f["antwort"])}</p></details>' for f in _sel)
    + '</div><p class="fq-m"><a href="fragen.html">Alle Fragen und Antworten</a> · Ihre Frage ist nicht dabei? <a href="#rr">Rückruf anfordern</a> oder <a href="tel:+492133930930">02133 930930</a></p></div></section>')
formular = fill(T("formular.html"), {
    "modell_optionen": "<option>Noch unentschlossen – bitte beraten</option>" + "".join(f"<option>{esc(n)}</option>" for n in dict.fromkeys([k["name"] for k in KACHELN] + modell_namen)),
    "buchung_knopf": f'<p><a class="btn g" href="{esc(buchung)}">Termin online buchen</a></p>' if buchung else "",
})

schema = json.dumps({
    "@context": "https://schema.org", "@type": "AutoDealer", "name": site["firma"],
    "brand": {"@type": "Brand", "name": "KGM"},
    "address": {"@type": "PostalAddress", "streetAddress": site["strasse"], "postalCode": site["plz"],
                "addressLocality": site["ort"], "addressCountry": "DE"},
    "telephone": site["telefon_link"], "email": site["email"], "url": site["domain"],
    "areaServed": ["Dormagen", "Köln", "Düsseldorf", "Neuss"],
    "logo": site["domain"] + "/assets/img/wort-dunkel.png",
    "image": site["domain"] + "/assets/img/torres.jpg",
    "openingHoursSpecification": [
        {"@type": "OpeningHoursSpecification", "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"], "opens": "10:00", "closes": "17:00"},
        {"@type": "OpeningHoursSpecification", "dayOfWeek": "Saturday", "opens": "10:00", "closes": "14:00"}],
    "paymentAccepted": "Überweisung, Finanzierung, Leasing",
    **({"sameAs": [u for u in site.get("social", {}).values() if u]} if any(site.get("social", {}).values()) else {}),
}, ensure_ascii=False)
_ICON = {
 "Instagram": '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.3" cy="6.7" r="1" fill="currentColor" stroke="none"/></svg>',
 "Facebook": '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor"><path d="M13.5 21v-7.5h2.6l.4-3h-3V8.6c0-.9.3-1.5 1.6-1.5h1.6V4.4c-.3 0-1.2-.1-2.3-.1-2.3 0-3.9 1.4-3.9 4v2.2H7.9v3h2.6V21z"/></svg>',
 "YouTube": '<svg viewBox="0 0 24 24" width="24" height="22" fill="currentColor"><path d="M21.6 7.2a2.5 2.5 0 0 0-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4A2.5 2.5 0 0 0 2.4 7.2 26 26 0 0 0 2 12a26 26 0 0 0 .4 4.8 2.5 2.5 0 0 0 1.8 1.8C5.8 19 12 19 12 19s6.2 0 7.8-.4a2.5 2.5 0 0 0 1.8-1.8A26 26 0 0 0 22 12a26 26 0 0 0-.4-4.8zM10 15V9l5.2 3z"/></svg>',
 "TikTok": '<svg viewBox="0 0 24 24" width="22" height="22" fill="currentColor"><path d="M16.6 3c.4 2 1.6 3.4 3.6 3.6v3a7 7 0 0 1-3.6-1.1v6.3A5.8 5.8 0 1 1 10.8 9v3.1a2.8 2.8 0 1 0 2.8 2.8V3z"/></svg>',
}
social_html = "".join((f'<a href="{esc(u)}" target="_blank" rel="noopener" aria-label="{esc(n)}">{_ICON[n]}</a>' if u else f'<span class="bald" role="img" title="{esc(n)} – folgt in Kürze" aria-label="{esc(n)} folgt in Kürze">{_ICON[n]}</span>') for n, u in site.get("social", {}).items() if n in _ICON)
social_html = f'<div class="social"><h3>Folgen Sie uns</h3><div class="soc-i">{social_html}</div></div>' if social_html else ""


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
        "version": VERSION, "social": social_html, "staedte_links": " · ".join(f'<a href="{x["datei"]}">{esc(x["ueberschrift"].replace("Ihr KGM-Händler für ","").rstrip("."))}</a>' for x in staedte) + " · Dormagen", "consent_cfg": json.dumps(site.get("consent", {"vorschau": True})), "form_cfg": json.dumps(site.get("formular", {})),
    })
    _html = fill(T("base.html"), data)
    # Korea-Wimpel einheitlich auf allen großen Fahrzeugbildern (wie Karten und Inserate)
    if datei.startswith(("angebot-", "kgm-")) and not datei.startswith("kgm-haendler"):
        _w = '<span class="uk-top gr"><span class="uk-logo"><img src="assets/img/wort-dunkel.png" alt=""><i></i><img src="assets/img/kgm-dunkel.png" alt=""></span><span class="siegel" aria-label="Made in Korea"><img src="assets/img/flagge-korea.png" alt=""><b>MADE IN</b><b>KOREA</b></span></span>'
        _html = re.sub(r'<div class="pic"><img', '<div class="pic wim">' + _w + '<img', _html, count=1)
        _html = re.sub(r'<div><img src="assets/img/([a-z-]+\.jpg)" alt="KGM', '<div class="wim">' + _w + r'<img src="assets/img/\1" alt="KGM', _html, count=1)
    (OUT / datei).write_text(_html, "utf-8")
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
<section class="model" id="{esc(m["id"])}"><span class="siegel" aria-label="Made in Korea"><img src="assets/img/flagge-korea.png" alt=""><b>MADE IN</b><b>KOREA</b></span><div class="mslides">{"".join('<img src="'+esc(x)+'" alt="KGM '+esc(m["name"])+'"'+(' class="on"' if n==0 else ' loading="lazy"')+'>' for n,x in enumerate(m.get("bilder") or [m["bild"]]))}</div>
  <div><h2>{esc(m["name"])}</h2><p>{esc(m["sub"])}</p></div>
  <div><div class="row"><a class="btn p" href="#probefahrt" data-m="{esc(m["name"])}">Termin vereinbaren</a>{f'<a class="btn s" href="{esc(technik_datei[m["id"]])}#daten">Technische Daten</a>' if m["id"] in technik_datei else ""}<a class="btn s" href="konfigurator-{esc(m["id"])}.html">Konfigurieren</a></div>
  <p class="env">{esc(m.get("verbrauch") or "Verbrauchsangaben folgen.")}</p></div>
</section>'''

# Fahrzeugbestand (mobile.de)
import bestand as B
_bp = ROOT / "content" / "bestand.json"
_uf = {}
for _kp in (ROOT / "content" / "konfigurator").glob("*.json"):
    _uf[_kp.stem] = json.loads(_kp.read_text("utf-8")).get("ueberfuehrung", 0)
fahrzeuge = B.aufbereiten(json.loads(_bp.read_text("utf-8")), _uf) if _bp.exists() else []
for f in fahrzeuge:
    if not f["verbrauch"]:
        fehler.append(f'Bestand {f["nr"]}: Verbrauchsangaben fehlen')
    gebaut.append(seite(f'fahrzeug-{f["id"]}.html', f'{f["titel"]} | Autohaus Bekirovski Dormagen',
        f'{f["titel"]}, {f["zustand"]}, {f["kraftstoff"]} – jetzt beim KGM-Vertragshändler in Dormagen anfragen.',
        B.detail_html(f, (ROOT / "content" / "konfigurator" / f"{f['mid']}.json").exists()) + B.schema(f, site["domain"]) + formular,
        bild=(f["bilder"][0] if f["bilder"] else "assets/img/torres.jpg")))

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
    _namen = sorted({k["name"] for k in KACHELN}, key=len, reverse=True)
    _lager = {}
    for _f in fahrzeuge:
        if not _f["neu"] or not _f["gesamt"]: continue
        _t = _f["titel"].removeprefix("KGM ").strip()
        _n = next((n for n in _namen if _t == n or _t.startswith(n + " ")), None)
        if _n: _lager.setdefault(_n, []).append((_f["gesamt"], not _f["lieferung"] or _f["lieferung"] <= datetime.date.today().isoformat(), _f["lieferung"]))
    for _n in _namen:
        _v = _lager.get(_n)
        if _v:
            _jetzt = [x for x in _v if x[1]]
            _kopf = "Sofort verfügbar:" if _jetzt else "Kurzfristig lieferbar:"
            _ab = "" if _jetzt else " – lieferbar ab " + min(x[2] for x in _v)[8:10] + "." + min(x[2] for x in _v)[5:7] + "., jetzt reservieren"
            _txt = f'{len(_v)} {"Fahrzeug" if len(_v) == 1 else "Fahrzeuge"} ab {B.eur(min(x[0] for x in _v))} inkl. Überführung{_ab}'
        body = body.replace(f"<!--LAGER:{_n}-->", (f'<a class="uk-lager" href="fahrzeuge.html"><b>{_kopf}</b> {_txt}</a>') if _v else "")
    body = body.replace("{{bestand_teaser}}", B.teaser_html(fahrzeuge)).replace("{{bestand}}", B.liste_html(fahrzeuge)).replace("{{bestand_gw}}", B.liste_html(fahrzeuge, nur_gw=True))
    body = body.replace("{{modelle}}", modell_html).replace("{{formular}}", formular).replace("{{faq_start}}", FAQ_START)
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
        "rechner": (f'<p><a class="btn s" href="{esc(a["rechner"])}" target="_blank" rel="noopener" data-cp>Jetzt Rate berechnen</a></p><p class="env">{a.get("rechner_hinweis", "")}</p>') if a.get("rechner") else "",
        "konf_eigen": f'<p><a class="btn g" href="{esc(a["konfigurator"])}">{esc(a["modell"])} konfigurieren</a></p>' if a.get("konfigurator") else "",
        "text_block": f'<section class="band light"><div class="in text">{a["text"]}</div></section>' if a.get("text") else "",
        "formular": formular,
        "konf_link": next((f'<p><a class="btn g" href="{esc(t["konfigurator"])}?linie=nomad">Nomad konfigurieren</a></p>' for t in technik if a["modell"].startswith(t["name"]) and t.get("konfigurator")), ""),
        "technik_link": next((f'<p style="margin-top:14px"><a href="{esc(t["datei"])}#daten">Technische Daten {esc(t["name"])}</a></p>' for t in technik if a["modell"].startswith(t["name"])), ""),
    })
    gebaut.append(seite(a["datei"], a["titel"], a["beschreibung"], inhalt, a.get("bild") or "assets/img/torres.jpg"))

# Stadtseiten
for s in staedte:
    inhalt = fill(T("stadt.html"), {
        "ueberschrift": esc(s["ueberschrift"]), "einleitung": esc(s["einleitung"]),
        "anfahrt": esc(s.get("anfahrt", "")), "text": ("".join(f"<h2>{esc(h)}</h2><p>{p}</p>" for h, p in s.get("text", [])) if s.get("html") else textblock(s.get("text", []))), "formular": formular,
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
  <div><p class="kick">KGM Modell</p><h1>{esc(t["name"])}</h1><p class="lead">{esc(t["intro"])}</p>
  <p class="sub">Ausstattungslinien</p><ul class="lines">{"".join(f'<li><a href="{esc(t.get("konfigurator") or "https://www.kgm.de/konfigurator")}">{esc(x)}</a></li>' for x in t["linien"])}</ul>
  <div class="row" style="margin-top:28px"><a class="btn g" href="#probefahrt" data-m="{esc(t["name"])}">Termin vereinbaren</a>{konf_knopf}{knopf2}</div>
  <p class="env">{konf_text}</p></div>
  <div><img src="{esc(t["bild"])}" alt="KGM {esc(t["name"])}"></div>
</div></section>
<section class="band light" id="daten"><div class="in">
  <p class="kick">Daten und Fakten</p>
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
KONF_BILD = {"tivoli": "tivoli-nomad.jpg", "korando": "korando.jpg", "torres": "torres.jpg", "torres-evx": "torres-evx.jpg", "actyon": "actyon.jpg", "musso-ev": "mussoev.jpg", "musso": "musso.jpg", "rexton": "rexton.jpg"}
konfigs = []
for kp in sorted((ROOT / "content" / "konfigurator").glob("*.json")):
    kd = json.loads(kp.read_text("utf-8"))
    if not kd.get("ueberfuehrung"):
        fehler.append(f'Konfigurator {kd["id"]}: Überführungspauschale fehlt')
    if kd.get("pruefen"):
        fehler.append(f'Konfigurator {kd["id"]}: Optionszuordnung vor Livegang mit Original-Preisliste prüfen')
    datei = f'konfigurator-{kd["id"]}.html'
    kd.setdefault("bild", KONF_BILD.get(kd["id"], "torres.jpg"))
    for _l in kd["linien"]:
        if "Grand" in _l["name"]:
            _l.setdefault("bild", "musso-grand.jpg"); _l.setdefault("bildset", "musso-grand")
    kd["farbbilder"] = (ROOT / "assets" / "img" / "konf" / kd["id"]).is_dir()
    kd["tone"] = {f"{p.parent.name}/{p.stem[:-5]}": 1 for p in (ROOT / "assets" / "img" / "konf").glob("*/*_tone.webp")}
    for _l in kd["linien"]:
        if "Zweifarblackierung" in json.dumps(_l, ensure_ascii=False): _l["ztone"] = True
    inhalt = T("konfigurator.html").replace("{{modell}}", esc(kd["modell"])).replace("{{daten}}", json.dumps(kd, ensure_ascii=False))
    ab = min((l["preis"] if l.get("inkl_ueberfuehrung") else l["preis"] + kd["ueberfuehrung"]) for l in kd["linien"])
    konfigs.append((kd, datei, ab))
    gebaut.append(seite(datei, f'KGM {kd["modell"]} konfigurieren | Autohaus Bekirovski Dormagen',
        f'KGM {kd["modell"]} online konfigurieren: Linie, Farbe und Ausstattung wählen, Endpreis inkl. Überführung sehen und Angebot beim KGM-Vertragshändler in Dormagen anfordern.', inhalt))
reihen = ["tivoli", "korando", "torres", "torres-evx", "actyon", "musso-ev", "musso", "rexton"]  # Reihenfolge wie kgm.de, kleinstes Modell zuerst
konfigs.sort(key=lambda k: reihen.index(k[0]["id"]) if k[0]["id"] in reihen else 99)
karten = "".join(f'''<a class="mcard" href="{d}"><img class="mc-i" src="assets/img/{k["bild"]}" alt="KGM {esc(k["modell"])}" loading="lazy"><b>{esc(k["modell"])}</b><small>{esc(k.get("kurz", ""))}</small><span>ab {format(ab, ",").replace(",", ".")} € inkl. Überführung</span><em class="mverb">{esc(k.get("verbrauch", ""))}</em><i>Jetzt konfigurieren</i></a>''' for k, d, ab in konfigs)
inhalt = f'''<section class="band"><div class="in"><p class="kick">KGM Konfigurator</p><h1>Ihren KGM konfigurieren</h1>
<p class="lead">Modell wählen, Ausstattung zusammenstellen, Endpreis inklusive Überführung sehen und Angebot direkt bei uns anfordern.</p>
<div class="mcards">{karten}</div>
<p class="env">Preise: unverbindliche Preisempfehlung der KGM Europe GmbH zzgl. unserer Überführung. Zulassung inkl. Wunschkennzeichen auf Wunsch 149 €. Torres EVX Nomad: unser Angebotspreis.</p>
</div></section>'''
gebaut.append(seite("konfigurator.html", "KGM Konfigurator – alle Modelle | Autohaus Bekirovski Dormagen", "Alle KGM-Modelle online konfigurieren: Tivoli, Korando, Torres, Torres EVX, Actyon, Musso EV, Musso und Rexton – mit Endpreis inkl. Überführung.", inhalt))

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
    inhalt = (f'<section class="band"><div class="in text faq"><p class="kick">Service</p><h1>Fragen und Antworten</h1>'
              f'<p class="sub">Alles Wichtige zu KGM und zum Autohaus Bekirovski in Dormagen.</p>{"".join(teile)}</div></section>'
              f'<script type="application/ld+json">{faq_schema}</script>{formular}')
    gebaut.append(seite("fragen.html", "Fragen und Antworten zu KGM | Autohaus Bekirovski Dormagen",
        "Ist KGM chinesisch? Welcher KGM zieht 3,5 t? Was kostet der Torres EVX? Antworten vom KGM-Vertragshändler in Dormagen.", inhalt))

# Kontaktseite
_maps = "https://www.google.com/maps/search/?api=1&query=" + "Autohaus+Bekirovski+GmbH+Emdener+Str.+13+41540+Dormagen"
_kwege = [
    ("telefon", "Anrufen", esc(site["telefon"]), f'tel:{site["telefon_link"]}', "Mo–Fr 10–17, Sa 10–14 Uhr"),
    ("mail", "E-Mail", esc(site["email"]), f'mailto:{site["email"]}', "Für Anfragen und Unterlagen"),
    ("kalender", "Termin vereinbaren", "Vor Ort, per Video oder Telefon", "index.html#probefahrt", "Ohne Wartezeit, mit Zeit für Sie"),
    ("tausch", "Rückruf anfordern", "Wir melden uns zu Ihrer Wunschzeit", "index.html#rr", "Name und Telefonnummer genügen"),
]
_kk = "".join(f'<a class="kw" href="{h}"><span class="kw-i">{_ico(i)}</span><b>{t}</b><span>{u}</span><small>{z}</small></a>' for i, t, u, h, z in _kwege)
inhalt = f'''<section class="band"><div class="in"><p class="kick">Kontakt</p><h1>So erreichen Sie uns</h1>
<p class="lead">Persönlich, telefonisch oder per Video – wählen Sie, was für Sie am bequemsten ist.</p>
<div class="kwege">{_kk}</div></div></section>
<section class="band"><div class="in kadr"><div><p class="kick">Anfahrt</p><h2>Autohaus Bekirovski GmbH</h2>
<p class="lead">{esc(site["strasse"])}<br>{esc(site["plz"])} {esc(site["ort"])}</p>
<p>Gewerbegebiet Top West, zwischen Köln, Düsseldorf und Neuss.</p>
<p><a class="btn g" href="{_maps}" target="_blank" rel="noopener">Route planen</a></p></div>
<div><p class="kick">Öffnungszeiten</p><h2>Beratung ohne Wartezeit</h2><p class="lead">{esc(site["oeffnungszeiten"])}</p>
<p class="env">Persönliche Beratung ohne Wartezeit: Mit Termin nehmen wir uns Zeit nur für Sie – und Ihr Wunschmodell steht bereit.</p></div></div></section>
{formular}'''
gebaut.append(seite("kontakt.html", "Kontakt | Autohaus Bekirovski Dormagen – KGM Vertragshändler",
    "Kontakt zum KGM-Vertragshändler in Dormagen: Telefon 02133 930930, E-Mail, Rückruf, Termin und Anfahrt Emdener Str. 13.", inhalt))

# Fehlerseite (nicht in die Sitemap)
seite("404.html", "Seite nicht gefunden | Autohaus Bekirovski Dormagen", "Diese Seite gibt es nicht mehr.",
    '<section class="band"><div class="in text"><h1>Diese Seite gibt es nicht (mehr).</h1>'
    '<p class="sub">Vielleicht wurde das Angebot beendet oder der Link ist veraltet.</p>'
    '<p><a class="btn p" href="index.html#finder">Zu allen KGM-Modellen</a> <a class="btn s" href="index.html#rr">Rückruf anfordern</a></p>'
    f'<p>Oder rufen Sie uns an: <a href="tel:{site["telefon_link"]}">{esc(site["telefon"])}</a></p></div></section>')

# Suchmaschinen
(OUT / "robots.txt").write_text(
    f'User-agent: *\nAllow: /\nSitemap: {site["domain"]}/sitemap.xml\n' if site["live"] else "User-agent: *\nDisallow: /\n", "utf-8")
heute = datetime.date.today().isoformat()
_llm_modelle = "\n".join(f"- KGM {k['name']}: Kaufpreis ab {_eur(k['preis'])}" for k in KACHELN)
_llm_orte = ", ".join(x["ueberschrift"].replace("Ihr KGM-Händler für ", "").rstrip(".") for x in staedte)
(OUT / "llms.txt").write_text(f"""# {site['firma']}

> KGM-Vertragshändler (früher SsangYong) in Dormagen zwischen Köln und Düsseldorf. Inhabergeführt, Geschäftsführer Bajram Bekirovski. Neuwagen aller KGM-Modelle, Gebrauchtwagen „Bekirovski Geprüft“, Inzahlungnahme nach DAT, Finanzierung und Leasing, bundesweite Auslieferung auf Wunsch.

## Kontakt
- Adresse: {site['strasse']}, {site['plz']} {site['ort']}
- Telefon: {site['telefon']}
- E-Mail: {site['email']}
- Öffnungszeiten: {site['oeffnungszeiten']}
- Website: {site['domain']}

## Modelle und Preise
{_llm_modelle}

Alle Preise inkl. 19 % MwSt. und Überführung, zzgl. Zulassung. Finanzierung und Leasing mit repräsentativen Beispielen auf der Website; Verbrauchs- und CO₂-Werte beim jeweiligen Modell.

## Leistungen
- Beratung vor Ort, per Video oder Telefon nach Terminvereinbarung, ohne Wartezeit
- Probefahrt, Finanzierung, Leasing, Inzahlungnahme nach DAT, Zulassung
- Pick-ups und SUVs mit bis zu 3,5 t Anhängelast (Rexton, Musso)
- Elektro: Torres EVX, Musso EV
- Bargeldlose Zahlung, Angebot und Vertrag per E-Mail

## Einzugsgebiet
{_llm_orte}, Dormagen und bundesweit

## Wichtige Seiten
- [Modelle und Angebote]({site['domain']}/#finder)
- [Konfigurator]({site['domain']}/konfigurator.html)
- [Gebrauchtwagen]({site['domain']}/gebrauchtwagen.html)
- [Fragen und Antworten]({site['domain']}/fragen.html)
- [Kontakt]({site['domain']}/kontakt.html)
""", "utf-8")
(OUT / "sitemap.xml").write_text(
    '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    + "".join(f'  <url><loc>{site["domain"]}/{"" if d == "index.html" else d}</loc><lastmod>{heute}</lastmod></url>\n' for d in gebaut)
    + "</urlset>\n", "utf-8")
(OUT / ".nojekyll").write_text("", "utf-8")

# Linkprüfung: Termin-Links auf Seiten ohne Terminformular auf die Startseite umleiten, interne Links prüfen
import re as _re
_dateien = {p.name for p in OUT.glob("*.html")}
for _p in OUT.glob("*.html"):
    _h = _p.read_text("utf-8")
    if 'id="probefahrt"' not in _h and 'href="#probefahrt"' in _h:
        _h = _h.replace('href="#probefahrt"', 'href="index.html#probefahrt"')
        _p.write_text(_h, "utf-8")
    for _l in set(_re.findall(r'href="([a-z0-9\-]+\.html)(?:[#?][^"]*)?"', _h)):
        if _l not in _dateien:
            fehler.append(f"{_p.name}: Link auf fehlende Seite {_l}")
    for _a in set(_re.findall(r'href="#([a-z0-9\-]+)"', _h)):
        if f'id="{_a}"' not in _h:
            fehler.append(f"{_p.name}: Sprungmarke #{_a} fehlt")

print(f"{len(gebaut)} Seiten gebaut: " + ", ".join(gebaut))
if fehler:
    print("\nHinweise:\n- " + "\n- ".join(fehler))
    # Solange die Seite nicht live ist, nur warnen. Ab live=true bricht der Bau bei fehlenden Pflichtangaben ab.
    if site["live"]:
        sys.exit(1)
