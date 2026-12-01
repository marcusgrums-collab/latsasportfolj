"""Sparar och läser portföljens läge, och skriver Excel-vänliga CSV-filer."""
import json
import os
from pathlib import Path

import pandas as pd

ROT = Path(__file__).resolve().parent.parent
DATA = ROT / "data"
DOCS = ROT / "docs"
TILLSTAND = DATA / "tillstand.json"


def las_tillstand():
    if TILLSTAND.exists():
        return json.loads(TILLSTAND.read_text(encoding="utf-8"))
    return None


def spara_json(sokvag, obj):
    sokvag = Path(sokvag)
    sokvag.parent.mkdir(parents=True, exist_ok=True)
    tmp = sokvag.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, sokvag)   # skriv först till en tillfällig fil, så att filen aldrig blir halvskriven


def spara_tillstand(st):
    spara_json(TILLSTAND, st)


def skriv_csv(st, mapp):
    mapp = Path(mapp)
    mapp.mkdir(parents=True, exist_ok=True)
    def ut(rader, namn, kolumner):
        df = pd.DataFrame(rader, columns=kolumner) if rader else pd.DataFrame(columns=kolumner)
        df.to_csv(mapp / namn, sep=";", decimal=",", index=False, encoding="utf-8-sig")
    p = st["portfolj"]
    ut(p["affarer"], "affarer.csv", ["datum", "typ", "namn", "kod", "marknad", "antal", "kurs_lokal", "valutakurs",
                                     "belopp_sek", "courtage_sek", "valuta_sek", "kassaflode_sek", "resultat_sek",
                                     "beslutsdatum", "motivering"])
    ut(st["dagsvarden"], "dagsvarden.csv", ["datum", "varde", "kassa", "antal_innehav", "valutakurs",
                                            "index_blandat", "index_sverige", "index_usa"])
    ut(st["beslut"], "beslutslogg.csv", ["datum", "typ", "text"])


def skriv_sida(namn, html):
    DOCS.mkdir(parents=True, exist_ok=True)
    (DOCS / ".nojekyll").touch()
    (DOCS / namn).write_text(html, encoding="utf-8")
