"""Einmalig: Farbbilder aus dem KGM-Konfigurator (kgm.de) laden und verkleinert ablegen.
Freigabe Bajram 31.12.2026. Läuft über den Workflow 'KGM-Farbbilder laden'."""
import io, json, pathlib, urllib.request
from PIL import Image
ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://www.kgm.de/konfigurator/images/{ordner}/colors/cars/{datei}.png"
ORDNER = {"tivoli": "tivoli", "korando": "korando", "torres": "torres", "torres-evx": "torres_evx", "actyon": "actyon",
          "musso-ev": "musso_ev", "musso": "musso", "musso-grand": "musso_grand", "rexton": "rexton"}
fehler = []
for kp in sorted((ROOT / "content" / "konfigurator").glob("*.json")):
    kd = json.loads(kp.read_text("utf-8"))
    for s in [kd["id"]] + (["musso-grand"] if kd["id"] == "musso" else []):
        ziel = ROOT / "assets" / "img" / "konf" / s
        ziel.mkdir(parents=True, exist_ok=True)
        for code, f in kd["farben"].items():
            n = (f["name"] if isinstance(f, dict) else f).lower().replace(" ", "_")
            if kd["id"] == "musso-ev":
                n += "_solid" if code == "WAA" else "_metallic"
            for suffix, opt in (("", False), ("_tone", True)):
              url = BASE.format(ordner=ORDNER[s], datei=(n.replace("_solid", "").replace("_metallic", "") + "_tone") if opt else n)
              if (ziel / f"{code}{suffix}.webp").exists():
                  continue
              try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                im = Image.open(io.BytesIO(urllib.request.urlopen(req, timeout=30).read())).convert("RGBA")
                if im.width > 1400:
                    im = im.resize((1400, round(im.height * 1400 / im.width)), Image.LANCZOS)
                im.save(ziel / f"{code}{suffix}.webp", "WEBP", quality=82, method=6)
                print("ok", s, code + suffix)
              except Exception as e:
                if not opt:
                    fehler.append(f"{s} {code} {url}: {e}")
                else:
                    print("kein Zweifarb-Bild", s, code)
print("\n".join(["FEHLER:"] + fehler) if fehler else "alle Bilder geladen")
