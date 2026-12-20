"""Fahrzeugbestand aus content/bestand.json (mobile.de Search-API) als HTML aufbereiten."""
import json, html

esc = lambda s: html.escape(str(s if s is not None else ""), quote=True)

KRAFTSTOFF = {"PETROL": "Benzin", "DIESEL": "Diesel", "ELECTRICITY": "Elektro", "HYBRID": "Hybrid (Benzin/Elektro)",
              "HYBRID_DIESEL": "Hybrid (Diesel/Elektro)", "LPG": "Autogas (LPG)", "CNG": "Erdgas (CNG)"}
GETRIEBE = {"AUTOMATIC_GEAR": "Automatik", "MANUAL_GEAR": "Schaltgetriebe", "SEMIAUTOMATIC_GEAR": "Halbautomatik"}
FARBE = {"BLACK": "Schwarz", "WHITE": "Weiß", "GREY": "Grau", "SILVER": "Silber", "BLUE": "Blau", "RED": "Rot",
         "GREEN": "Grün", "BEIGE": "Beige", "BROWN": "Braun", "GOLD": "Gold", "ORANGE": "Orange", "YELLOW": "Gelb"}
ANTRIEB = {"FRONT": "Frontantrieb", "REAR": "Heckantrieb", "ALL_WHEEL": "Allrad"}
ZUSTAND = {"NEW": "Neuwagen", "USED": "Gebrauchtwagen"}
AUSSTATTUNG = {
    "navigationSystem": "Navigationssystem", "carplay": "Apple CarPlay", "androidAuto": "Android Auto",
    "digitalCockpit": "Digitales Cockpit", "touchscreen": "Touchscreen", "wirelessCharging": "Induktives Laden",
    "keylessEntry": "Keyless Entry", "electricHeatedSeats": "Sitzheizung vorn", "electricHeatedRearSeats": "Sitzheizung hinten",
    "ventilatedSeats": "Sitzbelüftung", "heatedSteeringWheel": "Lenkradheizung", "leatherSteeringWheel": "Lederlenkrad",
    "multifunctionalWheel": "Multifunktionslenkrad", "speedControl": "Tempomat", "laneDepartureWarning": "Spurhalteassistent",
    "blindSpotMonitor": "Totwinkelassistent", "collisionAvoidance": "Notbremsassistent", "distanceWarningSystem": "Abstandswarner",
    "trafficSignRecognition": "Verkehrszeichenerkennung", "fatigueWarningSystem": "Müdigkeitswarner",
    "automaticRainSensor": "Regensensor", "lightSensor": "Lichtsensor", "ambientLighting": "Ambientebeleuchtung",
    "alloyWheels": "Leichtmetallfelgen", "roofRails": "Dachreling", "isofix": "Isofix", "voiceControl": "Sprachsteuerung",
    "bluetooth": "Bluetooth", "usb": "USB", "integratedMusicStreaming": "Musik-Streaming", "emergencyCallSystem": "Notrufsystem",
    "tirePressureMonitoring": "Reifendruckkontrolle", "electricExteriorMirrors": "Elektrische Außenspiegel",
    "armRest": "Mittelarmlehne", "cargoBarrier": "Gepäckraumabtrennung", "trailerCoupling": "Anhängerkupplung",
}
PARK = {"FRONT_SENSORS": "Parksensoren vorn", "REAR_SENSORS": "Parksensoren hinten", "REAR_VIEW_CAM": "Rückfahrkamera",
        "CAM_360_DEGREES": "360°-Kamera", "AUTOMATIC_PARKING": "Einparkassistent"}
KLIMA = {"AUTOMATIC_CLIMATISATION": "Klimaautomatik", "AUTOMATIC_CLIMATISATION_2_ZONES": "2-Zonen-Klimaautomatik",
         "AUTOMATIC_CLIMATISATION_3_ZONES": "3-Zonen-Klimaautomatik", "MANUAL_CLIMATISATION": "Klimaanlage"}
LICHT = {"LED_HEADLIGHTS": "LED-Scheinwerfer", "XENON_HEADLIGHTS": "Xenon-Scheinwerfer", "LASER_HEADLIGHTS": "Laserlicht"}

def _ja(v):
    return v is True or v == "true"

def _num(v):
    try:
        return float(str(v).replace(",", "."))
    except Exception:
        return None

def _de(x, nk=0):
    s = f"{x:,.{nk}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s

def eur(x):
    return _de(x, 0) + " €"

def basismodell(a):
    """Ordnet ein Inserat der Modell-ID der Website zu (für Überführungskosten und Konfigurator)."""
    m = (a.get("model") or "").lower() + " " + (a.get("modelDescription") or "").lower()
    for key, mid in [("torres evx", "torres-evx"), ("musso ev", "musso-ev"), ("musso", "musso"), ("rexton", "rexton"),
                     ("actyon", "actyon"), ("korando", "korando"), ("torres", "torres"), ("tivoli", "tivoli")]:
        if key in m:
            return mid
    return None

def verbrauch(a):
    """Pflichtangaben nach Pkw-EnVKV als Text, soweit im Inserat vorhanden."""
    name = f'{a.get("make", "")} {a.get("modelDescription") or a.get("model", "")}'.strip()
    co = (a.get("consumptions") or {})
    em = ((a.get("emissions") or {}).get("combined") or {})
    teile = []
    if (co.get("fuel") or {}).get("combined"):
        teile.append(f'Kraftstoffverbrauch kombiniert {_de(_num(co["fuel"]["combined"]), 1)} l/100 km')
    if (co.get("power") or {}).get("combined"):
        teile.append(f'Stromverbrauch kombiniert {_de(_num(co["power"]["combined"]), 1)} kWh/100 km')
    if em.get("co2") is not None:
        teile.append(f'CO₂-Emissionen kombiniert {_de(_num(em["co2"]), 0)} g/km')
    if em.get("co2Class"):
        teile.append(f'CO₂-Klasse {em["co2Class"]}')
    return (name + ": " + "; ".join(teile) + ".") if teile else ""

def aufbereiten(anzeigen, ueberfuehrung):
    """Liefert eine Liste vereinfachter Fahrzeuge."""
    liste = []
    for a in anzeigen:
        preis = _num((a.get("price") or {}).get("consumerPriceGross"))
        mid = basismodell(a)
        uf = 0  # Bestandspreise enthalten die Überführung bereits (Vorgabe Dez 2026)
        ausst = [t for k, t in AUSSTATTUNG.items() if _ja(a.get(k))]
        ausst += [PARK[p] for p in (a.get("parkingAssistants") or []) if p in PARK]
        if a.get("climatisation") in KLIMA: ausst.insert(0, KLIMA[a["climatisation"]])
        if a.get("headlightType") in LICHT: ausst.insert(0, LICHT[a["headlightType"]])
        ps = _num(a.get("power"))
        liste.append(dict(
            id=a["mobileAdId"], nr=a.get("internalNumber", ""), mid=mid,
            titel=f'{a.get("make", "")} {a.get("modelDescription") or a.get("model", "")}'.strip(),
            modell=a.get("model", ""), zustand=ZUSTAND.get(a.get("condition"), a.get("condition", "")),
            neu=a.get("condition") == "NEW", preis=preis, uf=uf, gesamt=(preis + uf) if preis else None,
            km=int(_num(a.get("mileage")) or 0), ez=(a.get("firstRegistration") or "")[:7],
            kw=int(ps) if ps else None, psv=round(ps * 1.35962) if ps else None,
            kraftstoff=KRAFTSTOFF.get(a.get("fuel"), a.get("fuel", "")),
            getriebe=GETRIEBE.get(a.get("gearbox"), a.get("gearbox", "")),
            antrieb=ANTRIEB.get(a.get("driveType"), ""),
            farbe=a.get("manufacturerColorName") or FARBE.get(a.get("exteriorColor"), ""),
            lieferung=(a.get("deliveryDate") or "")[:10], bilder=a.get("_bilder") or [],
            ausstattung=ausst, verbrauch=verbrauch(a), envkv=_ja(a.get("envkvCompliant")),
            akku=a.get("batteryCapacity") if a.get("fuel") == "ELECTRICITY" else None,
        ))
    liste.sort(key=lambda f: (f["modell"], f["gesamt"] or 0))
    return liste

def _bild(f, cls=""):
    if f["bilder"]:
        return f'<img src="{esc(f["bilder"][0])}" alt="{esc(f["titel"])}" loading="lazy"{cls}>'
    return '<div class="sb-leer">Bild folgt</div>'

def _preis(f):
    if not f["gesamt"]:
        return '<span class="sb-p">Preis auf Anfrage</span>'
    z = ('<small>inkl. Überführung · Zulassung auf Wunsch zzgl. 149 € inkl. Wunschkennzeichen</small>' if f["neu"] else "")
    return f'<span class="sb-p">{eur(f["gesamt"])}</span>{z}'

def karte(f):
    fakten = " · ".join(x for x in [f["zustand"], f["kraftstoff"], f["getriebe"],
                                     (f'{f["kw"]} kW ({f["psv"]} PS)' if f["kw"] else ""),
                                     ("" if f["neu"] else f'{_de(f["km"])} km'), f["farbe"]] if x)
    return (f'<a class="sb-card" href="fahrzeug-{esc(f["id"])}.html" data-m="{esc(f["modell"])}" data-z="{"neu" if f["neu"] else "gw"}">'
            f'<div class="sb-img">{_bild(f)}</div><div class="sb-b"><b>{esc(f["titel"])}</b>'
            f'<span class="sb-f">{esc(fakten)}</span>{_preis(f)}'
            f'<i class="sb-v">{esc(f["verbrauch"])}</i></div></a>')

def liste_html(fz, nur_gw=False):
    fz = [f for f in fz if (not f["neu"]) or not nur_gw]
    if not fz:
        return ('<div class="box"><h3>Aktuell keine Fahrzeuge online</h3><p>Unser Bestand ändert sich laufend. '
                'Rufen Sie uns an oder vereinbaren Sie einen Termin – wir suchen das passende Fahrzeug für Sie.</p>'
                '<p><a class="btn g" href="#probefahrt">Termin vereinbaren</a></p></div>')
    modelle = sorted({f["modell"] for f in fz})
    chips = '<button type="button" class="on" data-f="">Alle ({})</button>'.format(len(fz)) + "".join(
        f'<button type="button" data-f="{esc(m)}">{esc(m)} ({sum(1 for f in fz if f["modell"] == m)})</button>' for m in modelle)
    return (f'<div class="sb-chips" role="tablist">{chips}</div><div class="sb-grid">{"".join(karte(f) for f in fz)}</div>'
            '<p class="fnote">Alle Preise inkl. 19 % MwSt. und inkl. Überführung. Die Zulassung übernehmen wir auf Wunsch für 149 € inkl. Wunschkennzeichen. '
            'Irrtümer und Zwischenverkauf vorbehalten.</p>'
            '<script>(function(){var b=document.querySelectorAll(".sb-chips button"),c=document.querySelectorAll(".sb-card");'
            'b.forEach(function(x){x.addEventListener("click",function(){b.forEach(function(y){y.classList.toggle("on",y===x)});'
            'var f=x.dataset.f;c.forEach(function(k){k.hidden=f&&k.dataset.m!==f;});});});})();</script>')

def detail_html(f, konfig_vorhanden):
    galerie = "".join(f'<img src="{esc(b)}" alt="{esc(f["titel"])} – Bild {i + 1}"{" loading=lazy" if i else ""}>' for i, b in enumerate(f["bilder"])) \
        or '<div class="sb-leer">Bilder folgen</div>'
    daten = [("Zustand", f["zustand"]), ("Kraftstoff", f["kraftstoff"]), ("Getriebe", f["getriebe"]), ("Antrieb", f["antrieb"]),
             ("Leistung", f'{f["kw"]} kW ({f["psv"]} PS)' if f["kw"] else ""), ("Batteriekapazität", f'{f["akku"]} kWh' if f["akku"] else ""),
             ("Kilometerstand", f'{_de(f["km"])} km'), ("Erstzulassung", f["ez"] and f'{f["ez"][5:7]}/{f["ez"][:4]}'),
             ("Farbe", f["farbe"]), ("Lieferbar ab", f["lieferung"] and f'{f["lieferung"][8:10]}.{f["lieferung"][5:7]}.{f["lieferung"][:4]}'),
             ("Fahrzeugnummer", f["nr"])]
    tab = "".join(f"<tr><th>{esc(k)}</th><td>{esc(v)}</td></tr>" for k, v in daten if v)
    aus = "".join(f"<li>{esc(x)}</li>" for x in f["ausstattung"])
    konf = f'<a class="btn s" href="konfigurator-{esc(f["mid"])}.html">Modell konfigurieren</a>' if konfig_vorhanden else ""
    anfrage = f'Anfrage zu {f["titel"]} (Fahrzeug-Nr. {f["nr"]})'
    return f'''<section class="band sb-det"><div class="in">
<p class="sb-back"><a href="fahrzeuge.html">← Alle Fahrzeuge</a></p>
<div class="sb-top"><div class="sb-gal">{galerie}</div>
<div class="sb-info"><span class="eyebrow">{esc(f["zustand"])}</span><h1>{esc(f["titel"])}</h1>
<div class="sb-pr">{_preis(f)}</div>
<div class="row"><a class="btn g" href="#probefahrt" data-m="{esc(f["modell"])}" data-anfrage="{esc(anfrage)}">Anfrage &amp; Probefahrt</a>{konf}<a class="btn s" href="tel:+492133930930">02133 930930</a></div>
<p class="env">{esc(f["verbrauch"] or "Verbrauchsangaben auf Anfrage.")}</p></div></div>
<div class="sb-cols"><div><h2>Fahrzeugdaten</h2><table class="sb-tab">{tab}</table></div>
<div><h2>Ausstattung (Auszug)</h2><ul class="sb-aus">{aus or "<li>Details auf Anfrage</li>"}</ul></div></div>
<p class="fnote">Preis inkl. 19 % MwSt. und inkl. Überführung. Zulassung auf Wunsch zzgl. 149 € inkl. Wunschkennzeichen. Irrtümer, Änderungen und Zwischenverkauf vorbehalten. Wir arbeiten bargeldlos – Zahlung ausschließlich per Überweisung.</p>
</div></section>
<script>document.querySelectorAll('[data-anfrage]').forEach(function(a){{a.addEventListener('click',function(){{var m=document.getElementById('fmsg');if(m&&!m.value)m.value=a.dataset.anfrage;}});}});</script>'''

def schema(f, domain):
    if not f["gesamt"]:
        return ""
    d = {"@context": "https://schema.org", "@type": "Car", "name": f["titel"], "brand": {"@type": "Brand", "name": "KGM"},
         "itemCondition": "https://schema.org/NewCondition" if f["neu"] else "https://schema.org/UsedCondition",
         "mileageFromOdometer": {"@type": "QuantitativeValue", "value": f["km"], "unitCode": "KMT"},
         "offers": {"@type": "Offer", "price": f["gesamt"], "priceCurrency": "EUR", "availability": "https://schema.org/InStock",
                    "url": f'{domain}/fahrzeug-{f["id"]}.html'}}
    if f["bilder"]:
        d["image"] = [f'{domain}/{b}' for b in f["bilder"]]
    return f'<script type="application/ld+json">{json.dumps(d, ensure_ascii=False)}</script>'

def teaser_html(fz, n=4):
    """Je Modell das günstigste Fahrzeug, höchstens n Karten, für die Startseite."""
    wahl, gesehen = [], set()
    for f in sorted(fz, key=lambda f: f["gesamt"] or 1e9):
        if f["modell"] not in gesehen:
            gesehen.add(f["modell"]); wahl.append(f)
    if not wahl:
        return ""
    return (f'<section class="band light sb-teaser"><div class="in"><span class="eyebrow">Aus unserem Bestand</span>'
            f'<h2>Aktuelle Angebote</h2><div class="sb-grid">{"".join(karte(f) for f in wahl[:n])}</div>'
            f'<p style="margin-top:22px"><a class="btn g" href="fahrzeuge.html">Alle {len(fz)} Angebote ansehen</a></p></div></section>')
