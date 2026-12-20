"""Holt den eigenen Fahrzeugbestand über die mobile.de Search-API (Inserats-Einbindung).
Zugangsdaten kommen ausschließlich aus den Umgebungsvariablen MOBILE_USER / MOBILE_PASS
(GitHub-Secrets). Ergebnis: content/bestand.json (Liste der Inserate, Rohformat JSON)."""
import base64, json, os, sys, urllib.request, urllib.error

KUNDE = os.environ.get("MOBILE_CUSTOMER_ID", "49735792")
user, pw = os.environ.get("MOBILE_USER"), os.environ.get("MOBILE_PASS")
ziel = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "bestand.json")
if not user or not pw:
    print("Keine mobile.de-Zugangsdaten gesetzt – Bestand wird übersprungen.")
    sys.exit(0)
auth = base64.b64encode(f"{user}:{pw}".encode()).decode()

def hole(seite):
    url = f"https://services.mobile.de/search-api/search?customerId={KUNDE}&page.size=100&page.number={seite}"
    req = urllib.request.Request(url, headers={"Authorization": "Basic " + auth,
                                               "Accept": "application/vnd.de.mobile.api+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

anzeigen, seite = [], 1
try:
    while seite <= 20:
        d = hole(seite)
        neu = d.get("ads") or []
        anzeigen += neu
        if len(neu) < 100:
            break
        seite += 1
except urllib.error.HTTPError as e:
    print("mobile.de antwortet mit Fehler", e.code, "– Bestand bleibt unverändert.")
    sys.exit(0)
# Bilder lokal ablegen, damit Besucher keine Verbindung zu mobile.de aufbauen müssen
bild_dir = os.path.join(os.path.dirname(ziel), "..", "assets", "bestand")
os.makedirs(bild_dir, exist_ok=True)
n_bilder = 0
for a in anzeigen:
    lokal = []
    for i, b in enumerate((a.get("images") or [])[:15]):
        url = b.get("xxl") or b.get("xl") or b.get("l")
        if not url:
            continue
        datei = f'{a["mobileAdId"]}-{i + 1}.jpg'
        try:
            with urllib.request.urlopen(url, timeout=60) as r, open(os.path.join(bild_dir, datei), "wb") as f:
                f.write(r.read())
            lokal.append("assets/bestand/" + datei)
            n_bilder += 1
        except Exception as e:
            print("Bild nicht geladen:", datei, type(e).__name__)
    a["_bilder"] = lokal
json.dump(anzeigen, open(ziel, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"{len(anzeigen)} Inserate und {n_bilder} Bilder geladen.")
